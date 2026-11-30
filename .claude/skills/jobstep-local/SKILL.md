---
name: jobstep-local
description: Open-source local zero-cost job search engine, dual ATS & modern Typst resume generator, Trafilatura web text extractor, recruiter research & outreach generator, submission bundler, STAR interview simulator, and interactive candidate onboarding setup.
---

# CareerForge — Open Source Claude & Agent Skill

`CareerForge` is an open-source, zero-cost, privacy-first local job search engine and AI career co-pilot. It automates job discovery, 4-part category ATS match scoring, personalized dual-resume & dual-cover-letter PDF compilation via Typst, candidate document bundling, recruiter research & cold outreach, and STAR mock interview practice.

---

## 🚀 Interactive Onboarding Protocol (`/setup`)

When a user runs `CareerForge` for the first time (or executes `/setup`), the agent MUST guide them through this **6-step goal-driven onboarding funnel**:

### Step 1: Execution Mode (Automated vs Guided)
Ask the user:
> *"Wie möchtest du mit CareerForge arbeiten?"*
- **Option A — Vollautomatisch (Fully Automated)**: CareerForge handles everything end-to-end (URL extraction, CV tailoring, dual PDF compilation, Anschreiben drafting, document bundling, tracker logging) automatically in one step.
- **Option B — Interaktiv & Geführt (Guided Interactive)**: CareerForge pauses at key steps to present proposed bullet rewrites, Anschreiben drafts, and ATS score breakdowns for your review before compiling final PDFs.

### Step 2: User Goal Selection
Ask the user:
> *"Wie kann CareerForge dir helfen?"*
- **Option 1 — Mehr Einladungen bekommen**: Focus on maximum ATS keyword density & high-impact STAR bullet rewrites.
- **Option 2 — Schneller bewerben**: Focus on instant dual-PDF generation & drag-and-drop submission bundles.
- **Option 3 — Passende Jobs finden**: Focus on multi-platform German job searching (Bundesagentur für Arbeit, StepStone, LinkedIn, Indeed).

### Step 3: Master Resume Setup (Upload or Build From Scratch)
Ask the user:
> *"Möchtest du deinen bestehenden Lebenslauf importieren oder neu erstellen?"*
- **Option A — Bestehenden Lebenslauf importieren**: Provide an existing CV (PDF / Word / Markdown). The agent extracts candidate data and generates a custom Typst template matching your original font choices, color scheme, and section layout.
- **Option B — Von Grund auf neu erstellen**: Guided step-by-step interview to build your first `master_cv.md`.
- **Option C — Inkludierte Templates nutzen**:
  - `modern_design_resume.typ`: 2-column sidebar design with gold accents & candidate photo support.
  - `ats_resume.typ`: Clean single-column format optimized for 100% ATS parser readability.
  - `minimalist_resume.typ`: Clean monochrome executive layout.

### Step 4: Profile Photo (Bewerbungsfoto) Preference
Ask the user:
- **Option A — Mit Bewerbungsfoto**: Include candidate photo in `resume_design.pdf` (Standard for German/EU applications).
- **Option B — Text-Only ohne Foto**: Omit photo across all generated PDFs (Standard for US/UK/International applications).

### Step 5: Cover Letter Style & Tone Training
- **Option A — Bisherige Anschreiben importieren**: Paste past real cover letters into `templates/sample_cover_letters.md`. The agent reads these examples to mirror your personal voice, preferred greetings, bullet point highlights ("Warum ich?"), and closing phrases.
- **Option B — Standard High-Impact Tone**: Use a sharp 3-paragraph structure highlighting candidate accomplishments.

### Step 6: Target Role & Region Setup
Specify target titles (e.g. *"Junior Data Analyst"*, *"Trainee IT"*, *"Software Engineer"*) and locations (e.g. *"NRW"*, *"Köln"*, *"Berlin"*, *"Remote"*).

---

## ⚡ Slash Workflows

### 1. `/setup` — Interactive Onboarding Funnel
Executes `python scripts/setup_environment.py` and guides the user through the 6 onboarding steps.

### 2. `/score <url_or_filepath>` — 4-Category ATS Score Breakdown
- **If URL**: Executes `.venv/bin/python scripts/fetch_job_url.py <URL> -o applications/temp_jd.txt` via Trafilatura.
- **Output Matrix**:
  - 📊 **Overall CV Score**: `88 / 100` (Baseline vs Tailored Potential)
  - 🏗️ **Struktur & Lesbarkeit**: `100%` (Layout readability & OCR parser compatibility)
  - 💼 **Berufserfahrung & Quantifizierung**: `90%` (Action verbs & metrics match)
  - 🛠️ **Fähigkeiten & Key-Matching**: `65%` (Hard skills overlap against JD)
  - **Matched Keywords Matrix** & **Skill Gap Strategy**

### 3. `/tailor <url_or_filepath> [--lang de|en]` — Dual PDF Generation & Drag-and-Drop Bundling
1. Extracts job description text.
2. Customizes experience bullets matching top JD keywords.
3. Reads `templates/sample_cover_letters.md` to preserve authentic tone.
4. Generates application folder `applications/YYYY-MM_Company_Role/` containing:
   - `resume_ats.pdf` & `resume_design.pdf`
   - `cover_letter_design.pdf` & `cover_letter_ats.pdf`
   - `cover_letter.md`
5. **Auto-Bundling**: Runs `.venv/bin/python scripts/bundle_application.py applications/YYYY-MM_Company_Role/` to package all PDFs and master certificates from `documents/` into a clean drag-and-drop folder: `applications/YYYY-MM_Company_Role/submission_bundle/`.
6. Updates `tracker.md`. If `tracker.md` does not exist yet (first use), copy `tracker.template.md` to `tracker.md` first. `tracker.md` holds real applications, is git-ignored and stays local.

### 4. `/outreach <company_or_url> [contact_name]` — Recruiter Research & InMail Generator
1. Research hiring manager or team lead on company site / team info.
2. Generates a personalized 100-word cold InMail message saved to `applications/YYYY-MM_Company_Role/recruiter_outreach.md`.

### 5. `/search <query> <location>` — German & Global Job Search Engine
Executes multi-source job board scraper (Bundesagentur für Arbeit API, StepStone Germany (`--include-stepstone`), RemoteOK API (`--include-remoteok`), and LinkedIn and Indeed via jobspy (default). Glassdoor, ZipRecruiter and Google can be added with `--sites` but currently fail or return nothing).
The script ends with a "SOURCE HEALTH" table. Report to the user any source marked blocked, rate-limited, error, or "page loaded, nothing parsed" instead of presenting an empty result as "no jobs".

### 6. `/interview` — STAR Terminal Mock Interview Simulator
Conducts interactive behavioral and technical interview questions with real-time rubric scoring (Situation, Task, Action, Result).
