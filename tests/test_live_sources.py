"""Live checks against the real job sources.

Skipped unless CAREERFORGE_LIVE=1 is set. GitHub Actions runs them once a day, so a
site that changes its API or page layout shows up as a failed run instead of quietly
returning no jobs. Run locally with:

    CAREERFORGE_LIVE=1 .venv/bin/python -m pytest tests/test_live_sources.py -rs

A source that refuses the request (403/429, common for cloud IPs) is skipped, not
failed: that is a block, not a parser bug, and the tool never tries to get around it.
"""

import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import search_jobs as sj  # noqa: E402

pytestmark = pytest.mark.skipif(os.environ.get("CAREERFORGE_LIVE") != "1", reason="set CAREERFORGE_LIVE=1 to run live checks")

BLOCKED = {"blocked", "rate_limited"}
BADGE_TEXTS = {"neuer als 24h", "schnelle bewerbung", "it", "gehalt anzeigen", ""}


@pytest.fixture(autouse=True)
def clean_reports():
    sj.SOURCE_REPORTS.clear()
    yield
    sj.SOURCE_REPORTS.clear()


def health(source):
    return next(r for r in sj.SOURCE_REPORTS if r.source == source)


def skip_if_blocked(source):
    report = health(source)
    if report.status in BLOCKED:
        pytest.skip(f"{source} refused the request: {report.detail}")
    return report


def test_bundesagentur_api_answers():
    jobs = sj.fetch_bundesagentur_jobs("Software Engineer", "Berlin, Germany", results_wanted=5)
    report = skip_if_blocked("bundesagentur_fuer_arbeit")
    assert report.status == "ok", f"{report.status}: {report.detail}"
    assert all(j["title"] != "N/A" and j["company"] != "N/A" for j in jobs)
    assert all(j["date_posted"] for j in jobs)


def test_stepstone_layout_still_parses():
    jobs = sj.fetch_stepstone_jobs("Software Engineer", "Berlin, Germany", results_wanted=5)
    report = skip_if_blocked("stepstone_de")
    assert report.status == "ok", f"StepStone layout may have changed: {report.status}: {report.detail}"
    assert all(j["title"].casefold() not in BADGE_TEXTS for j in jobs), [j["title"] for j in jobs]
    assert sum(j["company"] != "N/A" for j in jobs) >= len(jobs) // 2, "company names no longer found"


def test_remoteok_api_answers():
    sj.fetch_remoteok_jobs("engineer", results_wanted=5)
    report = skip_if_blocked("remoteok")
    assert report.status in ("ok", "no_results"), f"{report.status}: {report.detail}"
