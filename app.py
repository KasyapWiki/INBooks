# -*- coding: utf-8 -*-
import os, re, time, uuid, shutil, tempfile, subprocess, threading
from datetime import datetime
from flask import Flask, request, jsonify, send_file, render_template_string, abort
from google import genai
from google.genai import types
from languages import LANGUAGES
from master_prompt import build_master_prompt

MAX_UPLOAD_MB = 50
INLINE_LIMIT_MB = 15.0
MIN_HTML_LEN = 300
MAX_ATTEMPTS = 8
MAX_CONCURRENT_JOBS = 3
JOB_TTL_SECONDS = 3600
MODELS = [
    "gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.6-flash",
    "gemini-3.5-flash-lite", "gemini-3.1-flash-lite",
    "gemma-4-26b-a4b-it", "gemma-4-31b-it",
    "gemini-2.5-flash", "gemini-2.5-flash-lite",
]

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024
JOBS = {}
JOBS_LOCK = threading.Lock()
SLOTS = threading.Semaphore(MAX_CONCURRENT_JOBS)


def max_tokens(m):
    return 16384 if "gemma-4" in m else 65536


def retry_delay(err, default=30):
    m = re.search(r"retry in ([\d.]+)s", err, re.I) or re.search(r"retryDelay['\"]?\s*[:=]\s*['\"]?(\d+)", err)
    return float(m.group(1)) + 2 if m else default


def is_daily_quota(err):
    return "429" in err and "perday" in err.lower().replace("_", "").replace(" ", "")


def is_auth_error(err):
    e = err.lower()
    return ("api key not valid" in e or "api_key_invalid" in e or "permission_denied" in e
            or "401" in err or "403" in err)


def is_billing(err):
    e = err.lower()
    return "402" in err or "payment required" in e or "prepayment credits are depleted" in e


def is_model_missing(err):
    e = err.lower()
    return ("404" in e and "model" in e) or "no longer available" in e or "not found for api" in e


def extract_html(text):
    if not text:
        return ""
    text = text.strip()
    m = re.search(r"```html\s*(.*?)```", text, re.S | re.I) or re.search(r"```html\s*(.*)", text, re.S | re.I)
    if m:
        return m.group(1).strip()
    if "<html" in text.lower() or "<!doctype html" in text.lower():
        return text
    return ""


def response_text(resp):
    try:
        if getattr(resp, "text", None):
            return resp.text
    except Exception:
        pass
    out = []
    for c in getattr(resp, "candidates", None) or []:
        for p in getattr(getattr(c, "content", None), "parts", None) or []:
            if getattr(p, "text", None):
                out.append(p.text)
    return "\n".join(out)


def finish_reason(resp):
    try:
        return str(resp.candidates[0].finish_reason or "")
    except Exception:
        return ""


def compress_pdf(src, dst, quality):
    if not shutil.which("gs"):
        return False
    try:
        r = subprocess.run(
            ["gs", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.4", f"-dPDFSETTINGS={quality}",
             "-dNOPAUSE", "-dQUIET", "-dBATCH", f"-sOutputFile={dst}", src],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        return r.returncode == 0 and os.path.getsize(dst) > 0
    except Exception:
        return False


def set_job(job_id, **kw):
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id].update(kw)


def log(job_id, msg):
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id]["log"].append(f"{datetime.now().strftime('%H:%M:%S')}  {msg}")


def prepare_pdf(client, pdf_path, workdir, job_id):
    size_mb = os.path.getsize(pdf_path) / 1048576
    if size_mb <= INLINE_LIMIT_MB:
        log(job_id, f"PDF {size_mb:.1f}MB -> inline")
        return types.Part.from_bytes(data=open(pdf_path, "rb").read(), mime_type="application/pdf"), None
    for tag, q in (("ebook", "/ebook"), ("screen", "/screen")):
        out = os.path.join(workdir, f"c_{tag}.pdf")
        if compress_pdf(pdf_path, out, q) and os.path.getsize(out) / 1048576 <= INLINE_LIMIT_MB:
            log(job_id, f"Compressed ({tag}) -> inline")
            return types.Part.from_bytes(data=open(out, "rb").read(), mime_type="application/pdf"), None
    log(job_id, "Uploading via Files API...")
    up = client.files.upload(file=pdf_path, config=types.UploadFileConfig(mime_type="application/pdf"))
    waited = 0
    while "ACTIVE" not in str(getattr(up, "state", "")).upper():
        if "FAILED" in str(getattr(up, "state", "")).upper():
            raise RuntimeError("Files API processing failed")
        if waited > 300:
            raise TimeoutError("Files API processing timed out")
        time.sleep(3); waited += 3
        up = client.files.get(name=up.name)
    return up, up.name


def generate(client, part, pdf_name, lang_code, models, job_id):
    lang = LANGUAGES[lang_code]
    prompt = build_master_prompt(lang_code)
    msg = (f"Source PDF File Name: {pdf_name}\n"
           f"Selected Language: {lang['name']} ({lang['native']})\n"
           f"Current Date (for Metadata Record Created/Last Modified): {datetime.now():%Y-%m-%d}\n\n"
           f"Process the attached {lang['name']} PDF completely and return the final HTML inside ```html ... ```.")
    cooldown = {m: 0.0 for m in models}
    dead = set()
    for attempt in range(1, MAX_ATTEMPTS * len(models) + 1):
        live = [m for m in models if m not in dead]
        if not live:
            raise RuntimeError("All models are quota-exhausted or unavailable. Please try again later.")
        now = time.monotonic()
        ready = [m for m in live if cooldown[m] <= now]
        if not ready:
            time.sleep(min(max(0.5, min(cooldown[m] for m in live) - now), 30))
            continue
        model = ready[0]
        try:
            log(job_id, f"Trying {model}...")
            resp = client.models.generate_content(
                model=model, contents=[part, msg],
                config=types.GenerateContentConfig(
                    system_instruction=prompt, temperature=0.35,
                    max_output_tokens=max_tokens(model)))
            html = extract_html(response_text(resp))
            if html and len(html) >= MIN_HTML_LEN:
                return html, model, "MAX_TOKENS" in finish_reason(resp).upper()
            cooldown[model] = time.monotonic() + 5
        except Exception as e:
            err = str(e)
            if is_auth_error(err) and not is_model_missing(err):
                raise RuntimeError("API key is invalid or lacks permission. Please check your key.")
            if is_billing(err):
                raise RuntimeError("API key billing/credits issue (402).")
            if is_model_missing(err):
                dead.add(model); continue
            if is_daily_quota(err):
                dead.add(model); log(job_id, f"{model}: daily quota finished"); continue
            if "429" in err or "RESOURCE_EXHAUSTED" in err:
                cooldown[model] = time.monotonic() + retry_delay(err); log(job_id, f"{model}: rate-limited"); continue
            cooldown[model] = time.monotonic() + (10 + attempt * 2)
            log(job_id, f"{model}: error, retrying")
    raise RuntimeError("Could not generate HTML. Please try again after a short while.")


def run_job(job_id, api_key, pdf_path, pdf_name, lang_code, models, workdir):
    uploaded = None
    client = None
    try:
        set_job(job_id, status="queued")
        SLOTS.acquire()
        try:
            set_job(job_id, status="running")
            client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=600_000))
            part, uploaded = prepare_pdf(client, pdf_path, workdir, job_id)
            html, model, truncated = generate(client, part, pdf_name, lang_code, models, job_id)
            out = os.path.join(workdir, f"{os.path.splitext(pdf_name)[0]}_{lang_code}.html")
            with open(out, "w", encoding="utf-8") as f:
                f.write(html)
            set_job(job_id, status="done", model=model, truncated=truncated, result=out,
                    result_name=os.path.basename(out))
            log(job_id, f"Done with {model}" + (" (TRUNCATED)" if truncated else ""))
        finally:
            SLOTS.release()
    except Exception as e:
        set_job(job_id, status="error", error=str(e)[:400])
    finally:
        if uploaded and client:
            try: client.files.delete(name=uploaded)
            except Exception: pass
        try: os.remove(pdf_path)
        except Exception: pass


def cleanup_loop():
    while True:
        time.sleep(300)
        cutoff = time.time() - JOB_TTL_SECONDS
        with JOBS_LOCK:
            old = [j for j, v in JOBS.items() if v["created"] < cutoff]
            for j in old:
                shutil.rmtree(JOBS[j]["workdir"], ignore_errors=True)
                del JOBS[j]

threading.Thread(target=cleanup_loop, daemon=True).start()


PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>INBooks — PDF to HTML Archive</title>
<style>
body{font-family:system-ui,sans-serif;background:#f7f3ec;color:#241f1c;margin:0;padding:16px}
.card{max-width:720px;margin:0 auto;background:#fff;border-top:5px solid #6b2737;border-radius:12px;padding:24px;box-shadow:0 6px 24px #0001}
h1{font-size:1.3rem;color:#6b2737;margin-top:0}label{display:block;margin:14px 0 4px;font-weight:600}
input[type=password],input[type=file],select{width:100%;padding:10px;border:1px solid #e6dac3;border-radius:8px;box-sizing:border-box}
button{margin-top:18px;background:#6b2737;color:#fff;border:0;padding:12px 22px;border-radius:8px;font-size:1rem;cursor:pointer}
button:disabled{opacity:.5}.note{color:#5c534c;font-size:.9rem;background:#f6ebd0;padding:10px;border-radius:8px}
#log{white-space:pre-wrap;background:#16181d;color:#d7dae0;padding:12px;border-radius:8px;font:12px monospace;max-height:240px;overflow:auto;margin-top:14px;display:none}
#out a{display:inline-block;margin:14px 8px 0 0;background:#c59b27;color:#000;padding:10px 18px;border-radius:8px;text-decoration:none}
.err{color:#b00020;margin-top:12px}
</style></head><body><div class="card">
<h1>INBooks — PDF to HTML Archive Generator</h1>
<p class="note">Your Gemini API key is held in memory only for the duration of this job; it is never saved. Get a free key at <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">Google AI Studio</a>. Keep this tab open until the file is ready.</p>
<form id="f">
<label>Gemini API Key</label><input type="password" name="api_key" autocomplete="off" required>
<label>Book Language</label>
<select name="lang" required>{% for code,l in languages.items() %}<option value="{{code}}">{{l.name}} — {{l.native}}</option>{% endfor %}</select>
<label>PDF File (max {{max_mb}} MB)</label><input type="file" name="pdf" accept="application/pdf" required>
<label>Model (optional)</label>
<select name="model"><option value="">Auto (failover)</option>{% for m in models %}<option>{{m}}</option>{% endfor %}</select>
<button id="go">Generate HTML</button></form>
<div id="status"></div><pre id="log"></pre><div id="out"></div></div>
<script>
const f=document.getElementById('f'),st=document.getElementById('status'),lg=document.getElementById('log'),out=document.getElementById('out'),go=document.getElementById('go');
f.onsubmit=async e=>{e.preventDefault();go.disabled=true;out.innerHTML='';st.textContent='Uploading...';lg.style.display='block';lg.textContent='';
const r=await fetch('/start',{method:'POST',body:new FormData(f)});const j=await r.json();
if(!r.ok){st.innerHTML='<div class="err">'+j.error+'</div>';go.disabled=false;return}
f.querySelector('[name=api_key]').value='';
const t=setInterval(async()=>{const s=await (await fetch('/status/'+j.job_id)).json();
st.textContent='Status: '+s.status;lg.textContent=s.log.join('\n');lg.scrollTop=lg.scrollHeight;
if(s.status==='done'){clearInterval(t);go.disabled=false;
out.innerHTML=(s.truncated?'<div class="err">Warning: output may be truncated.</div>':'')+
'<a href="/download/'+j.job_id+'">⬇ Download</a><a href="/preview/'+j.job_id+'" target="_blank">Preview</a>'}
if(s.status==='error'){clearInterval(t);go.disabled=false;st.innerHTML='<div class="err">'+s.error+'</div>'}},3000)};
</script></body></html>"""


@app.get("/")
def index():
    return render_template_string(PAGE, languages=LANGUAGES, models=MODELS, max_mb=MAX_UPLOAD_MB)


@app.post("/start")
def start():
    api_key = (request.form.get("api_key") or "").strip()
    lang_code = (request.form.get("lang") or "").strip()
    pdf = request.files.get("pdf")
    if not api_key or lang_code not in LANGUAGES or not pdf or not pdf.filename.lower().endswith(".pdf"):
        return jsonify(error="API key, language and PDF file are required."), 400
    job_id = uuid.uuid4().hex
    workdir = tempfile.mkdtemp(prefix="job_")
    pdf_path = os.path.join(workdir, "input.pdf")
    pdf.save(pdf_path)
    with open(pdf_path, "rb") as fh:
        head = fh.read(5)
    if head != b"%PDF-":
        shutil.rmtree(workdir, ignore_errors=True)
        return jsonify(error="This is not a valid PDF file."), 400
    chosen = request.form.get("model", "").strip()
    models = [chosen] if chosen in MODELS else list(MODELS)
    safe_name = re.sub(r"[^\w\-. ]", "_", os.path.basename(pdf.filename), flags=re.U)[:100] or "book.pdf"
    with JOBS_LOCK:
        JOBS[job_id] = dict(status="queued", log=[], created=time.time(), workdir=workdir)
    threading.Thread(target=run_job, args=(job_id, api_key, pdf_path, safe_name, lang_code, models, workdir), daemon=True).start()
    return jsonify(job_id=job_id)


def get_job(job_id):
    with JOBS_LOCK:
        j = JOBS.get(job_id)
    if not j:
        abort(404)
    return j


@app.get("/status/<job_id>")
def status(job_id):
    j = get_job(job_id)
    return jsonify({k: j.get(k) for k in ("status", "log", "error", "model", "truncated", "result_name")})


@app.get("/download/<job_id>")
def download(job_id):
    j = get_job(job_id)
    if j["status"] != "done":
        abort(404)
    return send_file(j["result"], as_attachment=True, download_name=j["result_name"], mimetype="text/html")


@app.get("/preview/<job_id>")
def preview(job_id):
    j = get_job(job_id)
    if j["status"] != "done":
        abort(404)
    return send_file(j["result"], mimetype="text/html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
