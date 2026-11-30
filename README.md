# ⚡ CareerForge

<p align="center">
  <img src="assets/hero_banner.jpg" alt="CareerForge Laptop Hero Banner" width="100%" />
</p>

<p align="center">
  <b>Local, Zero-Cost, Privacy-First AI Job Search Engine & Career Co-Pilot</b><br>
  <span>Packageable as an Open-Source Skill for <b>Claude Code</b>, <b>Gemini / Antigravity</b>, and <b>OpenAI Codex / Cursor</b>.</span>
</p>

<p align="center">
  <a href="https://cerint.github.io/CareerForge/"><img src="https://img.shields.io/badge/Website-Live_Site-38bdf8?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Live Website"></a>
  <a href="https://github.com/cerint/CareerForge"><img src="https://img.shields.io/badge/GitHub-Repository-b48a3c?style=for-the-badge&logo=github&logoColor=white" alt="GitHub Repository"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="MIT License"></a>
</p>

---

## 🌐 Live Website & Documentation
Visit the interactive website and full visual guide at:  
👉 **[https://cerint.github.io/CareerForge/](https://cerint.github.io/CareerForge/)**

---

## 🤖 Multi-Agent Compatibility Matrix

`CareerForge` natively supports all major AI agent platforms:

| AI Agent Engine | Skill Location Supported | Auto-Discovery Status |
| :--- | :--- | :---: |
| **Claude Code** | `.claude/skills/careerforge/SKILL.md` | ✅ Native |
| **Gemini / Antigravity** | `.agents/skills/careerforge/SKILL.md` | ✅ Native |
| **OpenAI Codex / Cursor** | `.codex/skills/careerforge/SKILL.md` | ✅ Native |

---

## ✨ Features

- 🔎 **Multi-Platform Scraper**: Queries LinkedIn, Indeed, Glassdoor, ZipRecruiter (`python-jobspy`) and the official German Bundesagentur für Arbeit REST API.
- ⚡ **URL Text Extractor**: Uses `trafilatura` to strip ads, headers, and navigation menus from any job URL.
- 📄 **Dual Typst Resume Generator**:
  - `resume_ats.pdf`: Single-column 100% ATS parser friendly.
  - `resume_design.pdf`: Visual 2-column sidebar design with accent typography and candidate photo support.
- 📝 **Dual Cover Letter Generator**:
  - `cover_letter_design.pdf`: Formatted cover letter matching CV visual typography.
  - `cover_letter_ats.pdf`: Simple unadorned cover letter for portal uploads.
- 📁 **Automated Submission Bundling (`submission_bundle/`)**: Packages your tailored CVs, Anschreiben, and master certificates from [`documents/`](documents/) into a single drag-and-drop subfolder with clean filenames ready for portal uploads.
- 📩 **Recruiter Research & Cold Outreach (`/outreach`)**: Researches hiring managers or team leads on company pages and drafts 100-word personalized InMail messages.
- 🎨 **Authentic Tone & Photo Support**: Reads your past real cover letters to mirror your personal voice, preferred greetings, and bullet structures.
- 📊 **ATS Match Scoring**: Calculates Baseline Match % (before tailoring) and Tailored Potential % (~95%+).
- 🎤 **STAR Mock Interview Simulator**: Interactive terminal interview prep with Situation-Task-Action-Result scoring.
- 📋 **Markdown Kanban Tracker**: Live application status board (`tracker.md`, local-only and git-ignored; created on first use from [`tracker.template.md`](tracker.template.md)).

---

## 🛠️ Quickstart & Environment Setup

### 1. Clone & Bootstrap Environment
```bash
git clone https://github.com/cerint/CareerForge.git
cd CareerForge

# Run cross-platform setup script
python scripts/setup_environment.py
```

### 2. First-Time Interactive Onboarding
Launch your AI agent (Claude Code, Gemini, Antigravity, Codex) and run:
> `/setup`

During onboarding, you will be guided through 5 structured setup questions:
1. **Choose Resume Setup**: Import your existing CV (preserves your custom fonts/colors/design) or select a built-in Typst template.
2. **Profile Photo Preference**: Include candidate photo on visual design resume vs text-only.
3. **Import Cover Letter Tone**: Paste past cover letters into `templates/sample_cover_letters.md` to train the agent on your voice.
4. **Language Preference**: German, English, or Dual-Language setup.
5. **Set Search Preferences**: Specify target job titles and regions.

---

## ⚡ Slash Command Reference

| Command | Action | Example |
| :--- | :--- | :--- |
| `/setup` | Run 5-question interactive onboarding protocol | `/setup` |
| `/score <url_or_filepath>` | Calculate Baseline & Tailored ATS Match Score | `/score https://linkedin.com/jobs/view/12345` |
| `/tailor <url_or_filepath>` | Tailor bullets, compile dual PDFs (`ats` + `design`), package `submission_bundle/` & log in tracker | `/tailor https://boards.greenhouse.io/stripe/jobs/6789` |
| `/outreach <company_or_url> [name]` | Research hiring manager and generate 100-word cold InMail | `/outreach "Example GmbH" "Alex"` |
| `/search <query> <location>` | Run multi-source job scraper | `/search "Junior Data Analyst" "NRW, Germany"` |
| `/interview` | Start interactive STAR mock interview session | `/interview` |

---

## 🧪 Running Tests

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

The tests run offline against saved copies of real API responses and pages in `tests/fixtures/`. A separate live check runs daily on GitHub Actions, so a job site that changes its API or layout shows up as a failed run. Run it locally with:

```bash
CAREERFORGE_LIVE=1 .venv/bin/python -m pytest tests/test_live_sources.py -rs
```

---

## 📄 License

MIT License — 100% Free & Open Source.
