# Agent Workflows & Automation Instructions — jobstep-local

This document defines standard operating procedures (SOPs) and context instructions for AI agents operating within the `jobstep-local` engine.

---

## ⚡ Quick-Command Slash Workflows

### Workflow: `/setup` — First-Time Interactive Onboarding
1. Run environment setup script: `python scripts/setup_environment.py`
2. Ask 5 Onboarding Questions:
   - Q1: Resume Import & Formatting Choice (Import existing CV OR choose built-in Typst template).
   - Q2: Candidate Profile Photo Preference (Include photo in `resume_design.pdf` vs text-only).
   - Q3: Cover Letter Tone & Style (Import past cover letters vs standard high-impact tone).
   - Q4: Primary Language (German, English, Dual-Language).
   - Q5: Search Titles & Region Preferences.

### Workflow: `/score <url_or_filepath>`
1. **Extraction**:
   - If input is a URL: Run `.venv/bin/python scripts/fetch_job_url.py <url> -o applications/temp_jd.txt` (or fetch page via browser agent) to extract clean Markdown text into `applications/temp_jd.txt`.
   - If input is a file path: Read job text directly from the specified file.
2. **Analysis**:
   - Calculate **Baseline ATS Match Score (0–100%)** before tailoring by comparing `master_cv.md` to the JD.
3. **Generate ATS Match Analysis**:
   - **Baseline Match Score (0–100%)**
   - **Expected Tailored Match Score (~95%+)**
   - **Core Strengths & Matched Keywords**
   - **Critical Missing Requirements & Skill Gaps**
   - **Tailoring Strategy**

### Workflow: `/tailor <url_or_filepath>`
1. **Extraction**:
   - Extract job text from URL using `.venv/bin/python scripts/fetch_job_url.py <url>` or read local file path.
2. **Resume & Cover Letter Customization**:
   - Rewrite experience bullets in [`master_cv.md`](master_cv.md) to match JD keywords.
   - Read [`templates/sample_cover_letters.md`](templates/sample_cover_letters.md) to mirror candidate's authentic writing style and tone.
   - Create application subfolder `applications/YYYY-MM_Company_Role/`.
3. **Dual Resume & Dual Cover Letter PDF Generation**:
   - **ATS Resume PDF**: Run `typst compile templates/ats_resume.typ applications/YYYY-MM_Company_Role/resume_ats.pdf` (Single-column 100% parser friendly).
   - **Modern Design Resume PDF**: Run `typst compile templates/modern_design_resume.typ applications/YYYY-MM_Company_Role/resume_design.pdf` (Visual 2-column sidebar design with optional photo for recruiters).
   - **Styled Cover Letter PDF**: Run `typst compile templates/ats_cover_letter.typ applications/YYYY-MM_Company_Role/cover_letter_design.pdf` (Styled with warm gold accents & header).
   - **Simple Cover Letter PDF**: Run `typst compile templates/ats_cover_letter.typ applications/YYYY-MM_Company_Role/cover_letter_ats.pdf` (Simple unadorned format for online portals).
4. **Tracker Logging**:
   - Automatically log application in [`tracker.md`](tracker.md).
