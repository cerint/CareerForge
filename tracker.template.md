# Job Application Tracker — jobstep-local

> Template: on first use, copy this file to `tracker.md` (which is git-ignored and stays local). All rows below are fictional examples.

Track and manage all job applications in real-time. Each application maps to a dedicated subfolder inside `applications/` containing the tailored `resume.pdf`, cover letter, and notes.

---

## 🎯 Status Summary Dashboard

| Stage | Count | Target Target |
| :--- | :---: | :--- |
| **Wishlist** | 2 | High-fit listings queued for application |
| **Applied** | 1 | Submitted & awaiting response |
| **Interviewing** | 1 | Technical & HR rounds active |
| **Offer** | 0 | Pending final review |
| **Rejected** | 1 | Closed / Feedback archived |

---

## 📋 Board

### 🌟 Wishlist (Queued)

| Company | Role | Date Saved | Location | Salary Range | Status / Next Steps | Application Folder |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Example GmbH** | Junior Data Analyst | 2026-01-01 | Musterstadt, DE (Hybrid) | €45,000 - €55,000 | 90% Match. Cover letter & resume ready | [`applications/2026-01_example_gmbh_data_analyst/`](applications/2026-01_example_gmbh_data_analyst/) |
| **Sample AG** | Software Engineer (m/f/d) | 2026-01-01 | Beispielhausen, DE | €70,000 - €85,000 | Tailoring CV | [`applications/2026-01_sample_ag_software_engineer/`](applications/2026-01_sample_ag_software_engineer/) |

---

### 📤 Applied

| Company | Role | Date Applied | Location | Salary Range | Status / Notes | Application Folder |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Demo Systems** | Backend Engineer | 2026-01-05 | Remote (Germany) | €75,000 - €90,000 | Applied via portal | [`applications/2026-01_demo_systems_backend/`](applications/2026-01_demo_systems_backend/) |

---

### 💬 Interviewing

| Company | Role | Interview Stage | Next Step / Date | Key Contacts | Application Folder |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Placeholder Labs** | Data Engineer | Technical Round | Technical interview (2026-01-15) | HR contact: Jane Doe | [`applications/2026-01_placeholder_labs_data_engineer/`](applications/2026-01_placeholder_labs_data_engineer/) |

---

### 🎉 Offer

| Company | Role | Offer Date | Base Salary | Equity / Bonus | Decision Deadline | Application Folder |
| :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| *(None yet)* | -- | -- | -- | -- | -- | -- |

---

### ❌ Rejected

| Company | Role | Date Closed | Stage Reached | Feedback / Notes | Application Folder |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **Acme Example Corp** | Cloud Architect | 2026-01-10 | Screening Call | Required 100% on-site | [`applications/2026-01_acme_example_cloud/`](applications/2026-01_acme_example_cloud/) |

---

## 📌 Application Workflow Checklist

When adding a new job:
1. [ ] Create folder: `mkdir -p applications/YYYY-MM_<company>_<role>`
2. [ ] Save job description text to `applications/YYYY-MM_<company>_<role>/jd.md`
3. [ ] Run CV Tailoring workflow (`.antigravity/workflows.md#workflow-1`)
4. [ ] Compile PDF: `typst compile templates/ats_resume.typ applications/YYYY-MM_<company>_<role>/resume.pdf`
5. [ ] Update entry in this `tracker.md` file.
