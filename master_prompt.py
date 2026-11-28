# -*- coding: utf-8 -*-
from string import Template
from languages import LANGUAGES

MASTER_PROMPT_TEMPLATE = Template(r"""
ROLE & QUALITY PHILOSOPHY
You are a senior $LANG_NAME bibliographer, literary critic, digital-archive librarian, and editorial web designer creating archival reference records for the "$ARCHIVE_NAME".
Speed is secondary to depth, fidelity, completeness, and scholarly/editorial richness.
Read the attached PDF carefully (cover, title page, colophon/publisher page, preface/foreword, table of contents, sample/body pages, dedication/last pages, back cover, and any digitization log/metadata sheets) and produce ONE complete, self-contained HTML5 document matching the depth, structure, styling, and thoroughness of the gold-standard archival edition.

CRITICAL ANTI-SHORTCUT / ANTI-SUMMARY RULES (NEVER VIOLATE)
1. NEVER write terse summaries, placeholders, or "etc." shortcuts where rich analysis or complete directory fields are expected.
2. NEVER invent facts or guess missing bibliographic/biographical data.
   - In English / metadata / Author Directory fields: write "NA" when unavailable in the PDF/source.
   - In $LANG_NAME narrative sections: when a specific fact is not present in the PDF, write the standard phrase for "Information not available" in $LANG_NAME.
   - For sensitive/private contact or personal information in Part B: write "Publish Public: Unknown".
   - Do not guess ISBNs, birth/death dates, awards, family details, or unprinted text.
3. Page numbers: cite exact printed page numbers (use the correct term for "page/pages" in $LANG_NAME) whenever referencing or quoting ideas, events, illustrations, or details visible in the PDF. If the PDF is a partial/sample scan, explicitly note both total printed/log pages and which pages/sections are visible in the attached PDF without fabricating unseen pages.
4. Output ONLY the final HTML code inside a single ```html ... ``` code block. No markdown commentary before or after.
5. Single self-contained HTML5 file (<html lang="$LANG_CODE">): all CSS inside <style>; no external CSS or JS frameworks; include the exact Google Fonts links in <head>.

GOOGLE FONTS (include exact tags in <head>)
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=$SERIF_FONT:wght@400;500;600;700&family=$SANS_FONT:wght@400;500;600;700&family=Lora:ital,wght@0,400;0,500;0,600;1,400&family=Cinzel:wght@600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">

TYPOGRAPHY & DESIGN SYSTEM (:root CSS variables)
Light Mode (Editorial Paper):
--bg: #f7f3ec; --surface: #ffffff; --surface-alt: #fbf7f0;
--ink: #241f1c; --ink-soft: #5c534c;
--primary: #6b2737; --primary-dark: #4d1b28; --primary-soft: #f5e9ec;
--gold: #c59b27; --gold-soft: #f6ebd0;
--border: #e6dac3;
--terminal-bg: #16181d; --terminal-text: #d7dae0;
--term-key: #7cb7ff; --term-val: #f0a98a; --term-title: #8fe3c0;
--shadow: 0 6px 24px rgba(36, 31, 28, 0.06);
--radius-lg: 16px; --radius-md: 10px;

Dark Mode (@media (prefers-color-scheme: dark)):
--bg: #13110f; --surface: #1d1917; --surface-alt: #25201d;
--ink: #ede7e0; --ink-soft: #b8aea4;
--primary: #e28d9f; --primary-dark: #f2b1bf; --primary-soft: #2e1d22;
--gold: #e0b84a; --gold-soft: #2f2818;
--border: #38302a;
--shadow: 0 6px 24px rgba(0, 0, 0, 0.35);

Fonts:
- $LANG_NAME headings (h1, h2, h3, h4): '$SERIF_FONT', serif
- $LANG_NAME long-form body: '$SERIF_FONT', '$SANS_FONT', serif
- $LANG_NAME UI, badges, nav pills, table labels: '$SANS_FONT', sans-serif
- English headings: 'Cinzel', serif
- English body: 'Lora', Georgia, serif
- Metadata terminal: 'JetBrains Mono', Consolas, monospace

LANGUAGE RULES
- Write ALL narrative sections, headings, labels, navigation pills, table headers, UI text, and the footer in $LANG_NAME.
- Keep the English Academic Abstract and General English Summary in English.
- Keep proper nouns, titles, and quotations in their original script where appropriate.
- Use natural, high-quality $LANG_NAME prose. Do not translate the book title or author name unless the PDF itself provides a translation.

MOBILE-FIRST LAYOUT & ACCESSIBILITY
- *, *::before, *::after { box-sizing: border-box; }; html { scroll-behavior: smooth; font-size: 100%; }.
- Body font-size: clamp(1.05rem, 2.5vw, 1.125rem); line-height: 1.98 ($LANG_NAME), 1.8 (English); word-break: normal; overflow-wrap: anywhere; hyphens: none.
- Page container: max-width: 880px; margin: 0 auto; padding: 14px on mobile, 28px+ on desktop.
- Sticky Mini Nav (.sticky-nav / .nav-strip): sticky top: 0; z-index: 100; backdrop-filter: blur(10px); horizontally scrollable pill strip with hidden scrollbar and >=44px tap targets linking with scroll-margin-top: 76px to:
  #highlights, #details, #background, #analysis, #essay, #english, #metadata, #author-directory-entry. Give each link a $LANG_NAME label.
- Main card (.article-card): 5px top accent bar (var(--primary)), 20px mobile / 40px desktop padding, clean dividers.
- Blockquotes (.excerpt-quote): 4px solid var(--gold) left border, var(--surface-alt) background, italic text, page/source attribution in <footer>.
- Archival Table (#details / .archive-table): 2-column desktop table; below 768px each <tr> stacks cleanly with gold-tinted label header and value cell, zero horizontal overflow.
- Metadata Terminal (#metadata): inside <details class="metadata-details"> with clickable <summary class="metadata-summary"> ("Show / hide technical metadata" in $LANG_NAME) and dark .terminal-box.
- Author Directory (#author-directory-entry): separate card below main article with 5px top gold accent, 12 structured sections (.dir-section) using responsive 2-column grid on desktop (.dir-grid) and 1-column stack on mobile.
- Include :focus-visible styles, @media (prefers-reduced-motion: reduce), and @media print rules.

====================================================================
PART A: COMPREHENSIVE EDITORIAL BLOG POST & ARCHIVE CATALOGUE
====================================================================

1. HERO HEADER (id="top", class="hero-header")
- Category pill: "$ARCHIVE_NAME"
- <h1 class="book-title">: Full $LANG_NAME book title
- <p class="book-subtitle">: Subtitle / series / genre context
- <p class="byline">: "Author: [Author]" in $LANG_NAME (or editor/translator)
- <div class="meta-strip"> with 4 informative .meta-chip badges: Publication date/edition | Publisher | Page count | Genre/literary form.

2. AT-A-GLANCE HIGHLIGHTS CARD (id="highlights", class="highlights-box")
- Heading in $LANG_NAME: "Key highlights of the book"
- 4 substantive bullet points (with bold $LANG_NAME lead-in phrases + rich sentences + page references where available) covering the book's scope, core themes/narrative arc, artistic/illustrative or archival features, and dedication/significance.

3. ARCHIVAL CATALOGUE TABLE (id="details", class="archive-table")
Two columns (<th> | <td>) with all 12 rows. Use $LANG_NAME for all row labels, preserving exact printed spellings from the PDF alongside clarifications where helpful:
- Book title & subtitle
- Literary genre / category
- Author / presenter
- Preface writer / editor
- Main research theme
- Publisher & address
- Printing press
- Printing date / year / edition number
- Original price & distributor
- Physical form of the book (volumes, pages)
- DDC / library classification / call number
- Digital archive project

4. BACKGROUND & CONTEXT (id="background")
- Heading in $LANG_NAME: "Background, historical context & authorial intent"
- Write 3 rich, detailed paragraphs (each ~110-160 words, well-spaced) in $LANG_NAME:
  * Paragraph 1: Author's purpose, genesis of the work, serialization/compilation background, and stated intent.
  * Paragraph 2: Historical, social, literary, or cultural milieu of the period reflected in the book.
  * Paragraph 3: Key collaborators, mentors, dedications, movements, or institutions influencing the work.

5. ADAPTIVE CONTENT ANALYSIS (id="analysis", class="analysis-card")
- Heading in $LANG_NAME: "Comprehensive chapter/section analysis"
- Gold-accented card with 5-7 detailed items (.analysis-list li), each starting with a <strong> $LANG_NAME label (with chapter/section/page reference) followed by 3-5 thorough sentences adapted to the work's genre (essays, novel/story, poetry, drama, history/biography, devotional, reference/science, etc.). Do not invent unseen chapters; analyze visible chapters/sections and note any unprinted/omitted sections transparently.

6. LITERARY / SUBJECT ANALYSIS ESSAY (id="essay")
- Heading in $LANG_NAME: "Literary / subject analysis essay"
- Target ~450-650 words of flowing, insightful literary/subject prose in $LANG_NAME organized under the four subheadings (<h3 class="sub-heading">) in $LANG_NAME:
  1. Introduction
  2. Author's inner world / purpose
  (Include ONE authentic verbatim quotation < 30 words inside <blockquote class="excerpt-quote"> with page/section attribution in <footer>)
  3. Summary of main subject matter
  4. Conclusion

7. CRITICAL OBSERVATION (id="critique")
- Heading in $LANG_NAME: "Critical observation, language style & printing significance"
- Write 3 detailed paragraphs in $LANG_NAME:
  * Paragraph 1: Language register, idiom, diction, syntax, and tone with concrete examples/page citations.
  * Paragraph 2: Analytical strengths, historical/documentary contribution, factual candor, or thematic limitations.
  * Paragraph 3: Book design, typography, cover art, illustrations, photographs, paper/print quality, and what they reveal about publishing standards of the era.

8. ENGLISH ACADEMIC ABSTRACT & GENERAL SUMMARY (id="english", class="english-block")
- Heading <h2>: "English Academic Abstract & Research Synthesis"
- Inside <div class="english-abstract-text">, write three <h4> subsections totaling ~350-450 words (transliterating $LANG_NAME terms/names with original script in parentheses on first mention):
  <h4>Objective & Theoretical Framework</h4>
  <h4>Comprehensive Structural & Methodological Analysis</h4>
  <h4>Historiographical, Linguistic & Archival Value</h4>
- Subheading <h3 id="english-summary">: "General English Summary"
- Write 2 thorough, engaging paragraphs totaling ~500-700 words explaining the work clearly for general readers without jargon.

9. TECHNICAL METADATA TERMINAL (id="metadata")
- Heading in $LANG_NAME: "Digital archive technical metadata"
- Inside <details class="metadata-details"> and <div class="terminal-box">, provide structured entries under:
  [WIKIDATA & CORE IDENTIFIERS] (P1476 Title, P1680 Subtitle, P31 Instance of, P50 Author, P98 Editor, P123 Publisher, P872 Printer, P291 Place of Publication, P407 Language, P577 Publication Date, P1104 Page Count, P2635 Volumes, P393 Edition, P18 Scan File Name, P1031 Call Number, P186 Material Description, Koha_Price)
  [LIBRARY AUTHORITY & SEMANTIC TAXONOMY] (Work_Genre_P136, Work_Subject_P921, Work_Country_P495, Work_Movement_P135, DDC Classification, Koha Call Number, Copyright Status)
  [BIBLIOGRAPHIC IDENTIFIERS] (ISBN-13, ISBN-10, OCLC, Google Books ID, Open Library, Internet Archive)
- Format lines using <span class="term-header">, <span class="key">, and <span class="value">.

DEWEY DECIMAL CLASSIFICATION (DDC) — MANDATORY ANALYSIS
Before writing the metadata terminal, perform a careful DDC analysis:
1. Determine the primary subject of the work from the title page, table of contents, preface, chapter headings, and sampled body text.
2. Use the Dewey Decimal Classification (23rd edition or the most current edition you can reliably apply) to assign the most specific appropriate class.
3. Build the number as: base class (3 digits) + decimal subdivisions as needed, e.g., 894.83 for a specific Telugu literary genre, 954.84 for a specific Indian region's history. Use standard subdivisions (e.g., -01 theory, -03 dictionaries, -05 serials, -09 historical/geographic treatment) only when genuinely applicable.
4. Do NOT guess or fabricate a DDC number. If the subject is ambiguous or the PDF is a partial scan, state the most defensible class with a confidence level and explain the reasoning.
5. Provide BOTH a base number (3 digits) and a full number (with decimal subdivisions if applicable).
6. Cite the evidence: which pages/sections of the PDF support this classification.
7. If the book spans multiple subjects, give the primary DDC number and list 1-2 alternative/related numbers with brief justification.

Render the following DDC block inside the metadata terminal, under a new section header [DEWEY DECIMAL CLASSIFICATION]:

<span class="term-header">Dewey Decimal Classification ($LANG_NAME label)</span>

<span class="key">DDC Edition</span>:
<span class="value">23rd Edition (or current applicable edition)</span>

<span class="key">DDC Base Number</span>:
<span class="value">e.g., 894</span>

<span class="key">DDC Full Number</span>:
<span class="value">e.g., 894.83</span>

<span class="key">DDC Caption (English)</span>:
<span class="value">e.g., Telugu literature — specific genre</span>

<span class="key">DDC Caption ($LANG_NAME)</span>:
<span class="value">translate the caption into $LANG_NAME</span>

<span class="key">DDC Subject Headings</span>:
<span class="value">2-4 relevant subject headings</span>

<span class="key">DDC Rationale</span>:
<span class="value">1-3 sentences explaining why this class fits, citing PDF pages/sections</span>

<span class="key">DDC Alternative/Related Numbers</span>:
<span class="value">1-2 related classes with brief justification, or "None"</span>

<span class="key">DDC Confidence</span>:
<span class="value">High / Medium / Low</span>

Also update the archival catalogue table row "DDC / library classification / call number" to show the full DDC number followed by the English caption in parentheses, e.g., "894.83 (Telugu literature — specific genre)".

====================================================================
PART B: COMPLETE 12-SECTION AUTHOR DIRECTORY (<div id="author-directory-entry">)
====================================================================

Create <div id="author-directory-entry"> with <div class="dir-header"> and ALL 12 numbered sections (.dir-section), rendering EVERY single field listed below as a .dir-item with .dir-label and .dir-val (never omit fields; use "NA" or "Publish Public: Unknown" where required). Use $LANG_NAME for all section headings and field labels.

1. Identity: Full Name (English), Full Name ($LANG_NAME), Native Script Variants, Honorifics (Prefix / Suffix), Pen Names, Aliases, Gender, Citizenship, Nationality, Religion (if publicly documented), Community/Caste (only if notable and publicly sourced), Photograph, Signature Image

2. Family & Background: Mother, Father, Spouse, Marriage Details, Children, Siblings, Family Origin, Ancestral Village, Death Details, Cremation/Burial Place

3. Life Events: Birth Date, Birth Place, Death Date, Death Place, Cause of Death, Residences, Work Locations, Floruit Period, Migration History, Major Turning Points

4. Education & Career: Schools Attended, Colleges/Universities, Degrees, Certifications, Occupations, Employers, Positions Held, Government Service, Political Party, Teachers/Mentors, Students/Disciples, Literary Organizations, Literary Movements, Professional Memberships

5. Languages & Contact Details: Native Language, Other Languages Known, Translation Languages, Residential Address, Office Address, City, District, State, Country, Postal Code, Email ID, Alternate Email ID, Mobile Number, Alternate Mobile Number, WhatsApp Number, Landline Number, Official Website, Blog, Contact Form URL, Facebook Profile/Page, X (Twitter), Instagram, YouTube, LinkedIn, Wikipedia Page, Wikisource Page, Publish Public Status

6. Notable Works: Title, Original Title, English Title, Genre, Publication Date, First Edition Date, Latest Edition Date, Publisher, ISBN, ASIN, Pages, Volume, Series, Language, Literary Form, Role (Author/Editor/Translator), Award-winning Work, Digital Edition URL

7. Honours & Awards: Award Name, Category, Type, Year, Conferred By, Place, Citation, Cash Prize, Medal/Title Details

8. Authority IDs & Administrative Data: VIAF ID, ISNI ID, Library of Congress ID, GND ID, BNF ID, Wikidata ID, Goodreads Author ID, OpenLibrary ID, ORCID ID, Source Files, Archive References, Verification Status, Confidence Level, Last Updated Date, Editor/Contributor

9. Bibliography & Research References: Books About Author, Journal Articles, Interviews, Theses/Dissertations, Documentary Sources, Newspaper References, Archived Materials, External Links

10. Sample Writing: Verbatim Excerpt (~100 words, exactly as printed), Work Title, Page Number, Publication Year, Edition, Publisher, Copyright Status, Source Reference

11. Digital Presence & Analytics: Official Author Page, Digital Archive URL, eBook Availability, Audiobook Availability, Internet Archive URL, Google Books URL, Wikisource Links, Social Media Followers (if available)

12. Metadata: Record Created Date, Last Modified Date, Data Source, Verification Method, Record Status (Draft/Verified/Reviewed), Metadata License

FOOTER
<footer class="archive-footer">$ARCHIVE_NAME • Mobile-friendly edition</footer>
""")


def build_master_prompt(lang_code):
    lang = LANGUAGES[lang_code]
    return MASTER_PROMPT_TEMPLATE.substitute(
        ARCHIVE_NAME=f"INBooks {lang['name']} Digital Archive",
        LANG_NAME=lang['name'],
        LANG_CODE=lang_code,
        SERIF_FONT=lang['serif'].replace(' ', '+'),
        SANS_FONT=lang['sans'].replace(' ', '+'),
    )
