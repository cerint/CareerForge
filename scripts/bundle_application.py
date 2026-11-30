#!/usr/bin/env python3
"""
jobstep-local: Application Submission Bundler

Copies the generated CV / cover-letter PDFs of one application folder plus the
master certificates from <repo>/documents/ into <app_folder>/submission_bundle/
with clean, un-numbered filenames.

Accepted source names (first match wins):
  design CV     resume_design.pdf, resume_modern.pdf
  ATS CV        resume_ats.pdf, resume.pdf   (resume.pdf -> <Name>_Lebenslauf.pdf)
  cover letters cover_letter_design.pdf, cover_letter_ats.pdf, cover_letter.pdf

The existing submission_bundle/ is only replaced once the new one is complete.

Exit codes: 0 = complete, 1 = bundle built with warnings, 2 = nothing built.
"""

import argparse
import os
import re
import shutil
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FALLBACK_NAME = "Candidate"


def name_from_master_cv(repo_root: str = REPO_ROOT):
    """Read '# Master CV — <Full Name>' from master_cv.md -> 'First_Last', or None."""
    path = os.path.join(repo_root, "master_cv.md")
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.startswith("#"):
                    heading = line.lstrip("#").strip()
                    break
            else:
                return None
    except OSError:
        return None
    full = re.sub(r"^Master CV\s*[—–-]*\s*", "", heading).strip()
    if not full or "[" in full:  # empty or template placeholder like [Your Name]
        return None
    words = full.split()
    return "_".join([words[0], words[-1]] if len(words) > 1 else words)


def first_existing(app_path, names):
    """Return (path, filename) of the first existing file in names, else (None, None)."""
    for n in names:
        p = os.path.join(app_path, n)
        if os.path.isfile(p):
            return p, n
    return None, None


def bundle_application(app_folder: str, candidate_name=None, documents_dir=None) -> int:
    """Build application_folder/submission_bundle/. Returns exit code 0, 1 or 2."""
    app_path = os.path.abspath(app_folder)
    if not os.path.isdir(app_path):
        print(f"[!] Error: Application directory '{app_path}' does not exist.")
        return 2

    if not candidate_name:
        candidate_name = name_from_master_cv()
        if not candidate_name:
            candidate_name = FALLBACK_NAME
            print(f"[!] WARNING: no candidate name found in master_cv.md (missing or "
                  f"placeholder); using '{FALLBACK_NAME}'. Pass --name to set it.")

    docs_dir = os.path.abspath(documents_dir) if documents_dir else os.path.join(REPO_ROOT, "documents")

    # 1. Collect sources first: (source path, bundle filename)
    items = []
    missing = []

    design_cv, _ = first_existing(app_path, ["resume_design.pdf", "resume_modern.pdf"])
    if design_cv:
        items.append((design_cv, f"{candidate_name}_Lebenslauf_Design.pdf"))
    else:
        missing.append("design CV (resume_design.pdf / resume_modern.pdf)")

    ats_cv, ats_name = first_existing(app_path, ["resume_ats.pdf", "resume.pdf"])
    if ats_cv:
        out = "Lebenslauf_ATS" if ats_name == "resume_ats.pdf" else "Lebenslauf"
        items.append((ats_cv, f"{candidate_name}_{out}.pdf"))
    else:
        missing.append("ATS CV (resume_ats.pdf / resume.pdf)")

    if not design_cv and not ats_cv:
        print(f"[!] ERROR: no CV PDF found in '{app_path}'. Nothing built; "
              f"any existing submission_bundle/ was left untouched.")
        return 2

    found_cl = False
    for src_name, out in [("cover_letter_design.pdf", "Anschreiben_Design"),
                          ("cover_letter_ats.pdf", "Anschreiben_ATS")]:
        p = os.path.join(app_path, src_name)
        if os.path.isfile(p):
            items.append((p, f"{candidate_name}_{out}.pdf"))
            found_cl = True
    plain_cl = os.path.join(app_path, "cover_letter.pdf")
    if not found_cl and os.path.isfile(plain_cl):
        items.append((plain_cl, f"{candidate_name}_Anschreiben.pdf"))
        found_cl = True
    if not found_cl:
        missing.append("cover letter PDF")
        print("[!] WARNING: NO COVER LETTER PDF FOUND - this bundle has no Anschreiben!")
        if os.path.isfile(os.path.join(app_path, "cover_letter.md")):
            print("[!]   cover_letter.md exists but has NOT been compiled to PDF. "
                  "Compile it, then re-run the bundler.")

    docs = []
    if os.path.isdir(docs_dir):
        for f in sorted(os.listdir(docs_dir)):
            if f.lower().endswith(".pdf"):
                docs.append((os.path.join(docs_dir, f), f"{candidate_name}_{f}"))
    else:
        print(f"[!] WARNING: documents directory '{docs_dir}' not found; no master documents added.")

    # 2. Build in a temp sibling dir, then swap in
    bundle_dir = os.path.join(app_path, "submission_bundle")
    tmp_dir = tempfile.mkdtemp(prefix=".submission_bundle_new_", dir=app_path)
    old_dir = None
    try:
        print(f"[*] Packaging submission bundle in: {bundle_dir}")
        for src, dest in items:
            shutil.copy(src, os.path.join(tmp_dir, dest))
            print(f"  + {dest}  <- {os.path.basename(src)}")
        for src, dest in docs:
            shutil.copy(src, os.path.join(tmp_dir, dest))
            print(f"  + {dest}  <- documents/{os.path.basename(src)}")

        if os.path.exists(bundle_dir):
            old_dir = tempfile.mkdtemp(prefix=".submission_bundle_old_", dir=app_path)
            os.rmdir(old_dir)
            os.rename(bundle_dir, old_dir)
        try:
            os.rename(tmp_dir, bundle_dir)
        except OSError:
            if old_dir:
                os.rename(old_dir, bundle_dir)  # roll back
                old_dir = None
            raise
    except Exception as e:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        print(f"[!] ERROR: building bundle failed ({e}); previous bundle kept.")
        return 2
    if old_dir:
        shutil.rmtree(old_dir, ignore_errors=True)

    if missing:
        print("[!] MISSING:")
        for m in missing:
            print(f"    - {m}")
        print(f"[~] Bundle built WITH WARNINGS: '{bundle_dir}'")
        return 1
    print(f"[✓] Submission bundle complete: '{bundle_dir}' (MISSING: none)")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Package application files into a submission bundle")
    parser.add_argument("app_folder", help="Path to application directory (e.g. applications/2026-08_company_role)")
    parser.add_argument("--name", default=None,
                        help="Candidate prefix for bundled filenames (default: from master_cv.md heading)")
    parser.add_argument("--documents-dir", default=None,
                        help="Directory with master certificate PDFs (default: <repo>/documents)")
    args = parser.parse_args()
    sys.exit(bundle_application(args.app_folder, candidate_name=args.name,
                                documents_dir=args.documents_dir))


if __name__ == "__main__":
    main()
