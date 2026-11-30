"""Tests for scripts/bundle_application.py.

Each test copies the script into a throwaway repo layout under tmp_path, because the
bundler finds master_cv.md and documents/ relative to its own location. The real
applications/ and documents/ folders are never touched.
"""

import pathlib
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "bundle_application.py"


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "scripts").mkdir()
    shutil.copy(SCRIPT, tmp_path / "scripts" / SCRIPT.name)
    (tmp_path / "documents").mkdir()
    (tmp_path / "documents" / "Zeugnis.pdf").write_bytes(b"%PDF cert")
    (tmp_path / "documents" / "README.md").write_text("not a pdf")
    (tmp_path / "master_cv.md").write_text("# Master CV — Alex J. Mercer\n\n## Contact\n", encoding="utf-8")
    return tmp_path


def make_app(repo, *files):
    app = repo / "applications" / "2026-12_example_analyst"
    app.mkdir(parents=True)
    for name in files:
        (app / name).write_bytes(b"%PDF dummy" if name.endswith(".pdf") else b"# draft")
    return app


def bundle(repo, app, *extra):
    result = subprocess.run(
        [sys.executable, str(repo / "scripts" / SCRIPT.name), str(app), *extra],
        capture_output=True, text=True, cwd=repo,
    )
    return result.returncode, result.stdout + result.stderr


def bundled(app):
    return sorted(p.name for p in (app / "submission_bundle").iterdir())


def test_complete_new_naming_scheme(repo):
    app = make_app(repo, "resume_ats.pdf", "resume_design.pdf", "cover_letter_ats.pdf", "cover_letter_design.pdf")
    code, out = bundle(repo, app)
    assert code == 0, out
    assert bundled(app) == [
        "Alex_Mercer_Anschreiben_ATS.pdf", "Alex_Mercer_Anschreiben_Design.pdf",
        "Alex_Mercer_Lebenslauf_ATS.pdf", "Alex_Mercer_Lebenslauf_Design.pdf",
        "Alex_Mercer_Zeugnis.pdf",
    ]


def test_legacy_names_bundle_both_cvs_and_warn_about_cover_letter(repo):
    app = make_app(repo, "resume.pdf", "resume_modern.pdf", "cover_letter.md")
    code, out = bundle(repo, app)
    assert code == 1, out
    assert bundled(app) == ["Alex_Mercer_Lebenslauf.pdf", "Alex_Mercer_Lebenslauf_Design.pdf", "Alex_Mercer_Zeugnis.pdf"]
    assert "NO COVER LETTER PDF" in out
    assert "cover_letter.md exists but has NOT been compiled" in out


def test_no_cv_keeps_existing_bundle(repo):
    app = make_app(repo, "cover_letter.md")
    (app / "submission_bundle").mkdir()
    (app / "submission_bundle" / "sent_version.pdf").write_bytes(b"keep me")
    code, out = bundle(repo, app)
    assert code == 2, out
    assert bundled(app) == ["sent_version.pdf"]


def test_rebuild_replaces_bundle_and_leaves_no_temp_dirs(repo):
    app = make_app(repo, "resume_ats.pdf", "resume_design.pdf", "cover_letter_ats.pdf")
    assert bundle(repo, app)[0] in (0, 1)
    (app / "resume_design.pdf").unlink()
    code, out = bundle(repo, app)
    assert code == 1, out  # design CV now missing -> warning
    assert "Alex_Mercer_Lebenslauf_Design.pdf" not in bundled(app)
    assert not [p for p in app.iterdir() if p.name.startswith(".submission_bundle")]


def test_name_override_and_placeholder_fallback(repo):
    app = make_app(repo, "resume.pdf", "resume_modern.pdf", "cover_letter.pdf")
    assert bundle(repo, app, "--name", "Zed_Q")[0] == 0
    assert "Zed_Q_Lebenslauf.pdf" in bundled(app)

    (repo / "master_cv.md").write_text("# Master CV — [Your Name]\n", encoding="utf-8")
    code, out = bundle(repo, app)
    assert code == 0, out
    assert "Candidate_Lebenslauf.pdf" in bundled(app)


def test_documents_dir_override(repo, tmp_path_factory):
    other = tmp_path_factory.mktemp("certs")
    (other / "Diplom.pdf").write_bytes(b"%PDF")
    app = make_app(repo, "resume.pdf", "resume_modern.pdf", "cover_letter.pdf")
    assert bundle(repo, app, "--documents-dir", str(other))[0] == 0
    assert "Alex_Mercer_Diplom.pdf" in bundled(app)
    assert "Alex_Mercer_Zeugnis.pdf" not in bundled(app)


def test_missing_application_folder(repo):
    code, out = bundle(repo, repo / "applications" / "does_not_exist")
    assert code == 2
