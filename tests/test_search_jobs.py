"""Offline tests for scripts/search_jobs.py.

Every HTTP call is replaced by a fake response built from tests/fixtures, so these
tests never touch the network. When a job site changes its markup or API, refresh
the matching fixture from a live response and update the expectations here.
"""

import json
import pathlib
import sys
from datetime import date, timedelta

import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import search_jobs as sj  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
JOB_KEYS = {"id", "title", "company", "location", "date_posted", "job_url", "source", "description", "salary"}


class FakeResponse:
    def __init__(self, status_code=200, text="", content=None):
        self.status_code = status_code
        self.text = text
        self.content = content if content is not None else text.encode("utf-8")

    def json(self):
        return json.loads(self.text)


class FakeGet:
    """Stands in for requests.get and remembers how it was called."""

    def __init__(self, response):
        self.response = response
        self.calls = []

    def __call__(self, url, headers=None, params=None, timeout=None):
        self.calls.append({"url": url, "headers": headers or {}, "params": params or {}})
        return self.response


@pytest.fixture(autouse=True)
def clean_reports():
    sj.SOURCE_REPORTS.clear()
    yield
    sj.SOURCE_REPORTS.clear()


def fake_get(monkeypatch, response):
    getter = FakeGet(response)
    monkeypatch.setattr(sj.requests, "get", getter)
    return getter


def report_for(source):
    matches = [r for r in sj.SOURCE_REPORTS if r.source == source]
    assert matches, f"no health report recorded for {source}"
    return matches[-1]


# ---------------------------------------------------------------------------
# Bundesagentur für Arbeit (v6 API)
# ---------------------------------------------------------------------------

def ba_payload(recent_days_ago=1, old_days_ago=20):
    raw = (FIXTURES / "ba_v6_jobs.json").read_text(encoding="utf-8")
    raw = raw.replace("__RECENT__", (date.today() - timedelta(days=recent_days_ago)).isoformat())
    raw = raw.replace("__OLD__", (date.today() - timedelta(days=old_days_ago)).isoformat())
    return raw


def test_ba_uses_v6_endpoint_and_key(monkeypatch):
    getter = fake_get(monkeypatch, FakeResponse(text=ba_payload()))
    sj.fetch_bundesagentur_jobs("Data Analyst", "Hamburg, Germany")
    call = getter.calls[0]
    assert "/pc/v6/jobs" in call["url"]
    assert call["headers"]["X-API-Key"] == "jobboerse-jobsuche"
    assert call["params"]["was"] == "Data Analyst"
    assert call["params"]["wo"] == "Hamburg"


def test_ba_normalizes_v6_fields(monkeypatch):
    fake_get(monkeypatch, FakeResponse(text=ba_payload()))
    jobs = sj.fetch_bundesagentur_jobs("Data Analyst", "Hamburg, Germany")
    assert [j["title"] for j in jobs] == ["Data Analyst (m/w/d)", "Lagerhelfer (m/w/d)", "Controller (w/m/d)"]
    first, hourly, no_salary = jobs
    assert all(set(j) == JOB_KEYS for j in jobs)
    assert first["id"] == "ba_10000-0000000001-S"
    assert first["company"] == "Beispiel Logistik GmbH"
    assert first["location"] == "Hamburg (+1 more)"
    assert first["salary"] == "65,000 - 78,000 EUR/year"
    assert first["job_url"] == "https://www.arbeitsagentur.de/jobsuche/jobdetail/10000-0000000001-S"
    assert "Home office possible; permanent contract." in first["description"]
    assert hourly["salary"] == "17.35 EUR/hour"
    assert "Fixed-term contract." in hourly["description"]
    assert no_salary["salary"] == "N/A"
    assert no_salary["location"] == "Hamburg"  # falls back to the searched city
    assert report_for("bundesagentur_fuer_arbeit").status == "ok"
    assert report_for("bundesagentur_fuer_arbeit").count == 3


def test_ba_hours_old_uses_day_bucket_and_exact_cutoff(monkeypatch):
    getter = fake_get(monkeypatch, FakeResponse(text=ba_payload(recent_days_ago=1, old_days_ago=5)))
    jobs = sj.fetch_bundesagentur_jobs("Data Analyst", "Hamburg", hours_old=72)
    assert getter.calls[0]["params"]["veroeffentlichtseit"] == 7  # smallest bucket covering 3 days
    assert [j["title"] for j in jobs] == ["Data Analyst (m/w/d)", "Lagerhelfer (m/w/d)"]  # 5-day-old job cut


def test_ba_long_window_has_no_bucket_but_still_cuts_off(monkeypatch):
    getter = fake_get(monkeypatch, FakeResponse(text=ba_payload(recent_days_ago=1, old_days_ago=90)))
    jobs = sj.fetch_bundesagentur_jobs("Data Analyst", "Hamburg", hours_old=24 * 60)
    assert "veroeffentlichtseit" not in getter.calls[0]["params"]  # >28 days: API filter would be ignored
    assert len(jobs) == 2


def test_ba_respects_results_wanted(monkeypatch):
    fake_get(monkeypatch, FakeResponse(text=ba_payload()))
    assert len(sj.fetch_bundesagentur_jobs("Data Analyst", "Hamburg", results_wanted=1)) == 1


def test_ba_zero_hits_is_no_results_not_error(monkeypatch):
    fake_get(monkeypatch, FakeResponse(text='{"maxErgebnisse": 0, "page": 1, "size": 50}'))
    assert sj.fetch_bundesagentur_jobs("xyz", "Hamburg") == []
    assert report_for("bundesagentur_fuer_arbeit").status == "no_results"


def test_ba_unknown_response_shape_is_reported(monkeypatch):
    fake_get(monkeypatch, FakeResponse(text='{"stellenangebote": []}'))  # the old v4 shape
    assert sj.fetch_bundesagentur_jobs("Data Analyst", "Hamburg") == []
    report = report_for("bundesagentur_fuer_arbeit")
    assert report.status == "error"
    assert "API may have changed" in report.detail


@pytest.mark.parametrize("code, status", [(401, "blocked"), (403, "blocked"), (429, "rate_limited"), (500, "http_error")])
def test_http_failures_are_classified(monkeypatch, code, status):
    fake_get(monkeypatch, FakeResponse(status_code=code))
    assert sj.fetch_bundesagentur_jobs("Data Analyst", "Hamburg") == []
    assert report_for("bundesagentur_fuer_arbeit").status == status


def test_network_error_is_reported(monkeypatch):
    def boom(*args, **kwargs):
        raise sj.requests.ConnectionError("DNS resolution failed")

    monkeypatch.setattr(sj.requests, "get", boom)
    assert sj.fetch_bundesagentur_jobs("Data Analyst", "Hamburg") == []
    report = report_for("bundesagentur_fuer_arbeit")
    assert report.status == "error" and "DNS" in report.detail


# ---------------------------------------------------------------------------
# StepStone
# ---------------------------------------------------------------------------

def stepstone_html():
    return (FIXTURES / "stepstone_search.html").read_text(encoding="utf-8")


def test_stepstone_parses_job_cards(monkeypatch):
    fake_get(monkeypatch, FakeResponse(text=stepstone_html()))
    jobs = sj.fetch_stepstone_jobs("Data Analyst", "Hamburg, Germany", results_wanted=10)
    assert [(j["title"], j["company"], j["location"]) for j in jobs] == [
        ("Data Analyst (m/w/d)", "Beispiel Logistik GmbH", "Hamburg"),
        ("Senior BI Analyst (all genders)", "Muster Handel AG", "Hamburg, Bremen"),
        ("Junior Data Analyst (w/m/d)", "Demo Versicherung SE", "Remote, Hamburg"),
    ]
    assert [j["id"] for j in jobs] == ["stepstone_11111111", "stepstone_22222222", "stepstone_33333333"]
    assert all(set(j) == JOB_KEYS for j in jobs)
    assert all(j["job_url"].startswith("https://www.stepstone.de/stellenangebote--") for j in jobs)
    assert report_for("stepstone_de").status == "ok"


def test_stepstone_skips_badges_and_logo_links(monkeypatch):
    fake_get(monkeypatch, FakeResponse(text=stepstone_html()))
    titles = {j["title"] for j in sj.fetch_stepstone_jobs("Data Analyst", "Hamburg", results_wanted=10)}
    assert not titles & {"Neuer als 24h", "IT", "Schnelle Bewerbung", ""}


def test_stepstone_respects_results_wanted(monkeypatch):
    fake_get(monkeypatch, FakeResponse(text=stepstone_html()))
    assert len(sj.fetch_stepstone_jobs("Data Analyst", "Hamburg", results_wanted=2)) == 2


def test_stepstone_prefers_json_ld_job_postings(monkeypatch):
    posting = {
        "@context": "https://schema.org", "@type": "JobPosting", "title": "Data Engineer (m/w/d)",
        "url": "https://www.stepstone.de/stellenangebote--Data-Engineer--44444444-inline.html",
        "hiringOrganization": {"@type": "Organization", "name": "Beispiel Daten GmbH"},
        "datePosted": "2026-11-29", "description": "<p>Build <b>pipelines</b>.</p>",
    }
    html = f'<html><head><script type="application/ld+json">{json.dumps(posting)}</script></head><body></body></html>'
    fake_get(monkeypatch, FakeResponse(text=html))
    [job] = sj.fetch_stepstone_jobs("Data Engineer", "Hamburg")
    assert (job["title"], job["company"], job["date_posted"]) == ("Data Engineer (m/w/d)", "Beispiel Daten GmbH", "2026-11-29")
    assert job["description"] == "Build pipelines ."
    assert job["id"] == "stepstone_44444444"


def test_stepstone_page_without_cards_is_parsed_nothing(monkeypatch):
    fake_get(monkeypatch, FakeResponse(text="<html><body><h1>Bitte bestätigen Sie, dass Sie kein Roboter sind</h1></body></html>"))
    assert sj.fetch_stepstone_jobs("Data Analyst", "Hamburg") == []
    assert report_for("stepstone_de").status == "parsed_nothing"


def test_stepstone_block_is_reported(monkeypatch):
    fake_get(monkeypatch, FakeResponse(status_code=403))
    assert sj.fetch_stepstone_jobs("Data Analyst", "Hamburg") == []
    assert report_for("stepstone_de").status == "blocked"


# ---------------------------------------------------------------------------
# RemoteOK
# ---------------------------------------------------------------------------

def remoteok_response():
    content = (FIXTURES / "remoteok.json").read_bytes()
    # requests often guesses ISO-8859-1 for this API; .text would then be mojibake.
    return FakeResponse(text=content.decode("latin-1"), content=content)


def test_remoteok_requires_all_words_in_title_or_tags(monkeypatch):
    fake_get(monkeypatch, remoteok_response())
    jobs = sj.fetch_remoteok_jobs("Data Analyst")
    # "Appointment Setter" mentions "data analyst" only in its description; "Metadata" is not the word "data".
    assert [j["title"] for j in jobs] == ["Senior Data Analyst"]


def test_remoteok_word_boundaries_and_utf8(monkeypatch):
    fake_get(monkeypatch, remoteok_response())
    titles = [j["title"] for j in sj.fetch_remoteok_jobs("data")]
    assert titles == ["Senior Data Analyst", "Data Engineer – Platform"]  # real en dash, no "â€“"


def test_remoteok_normalizes_fields(monkeypatch):
    fake_get(monkeypatch, remoteok_response())
    first, second = sj.fetch_remoteok_jobs("data")
    assert set(first) == JOB_KEYS
    assert first["id"] == "remoteok_1001"
    assert first["date_posted"] == "2026-11-28"
    assert first["description"] == "Work with dashboards & SQL."
    assert second["date_posted"] == ""  # missing date stays empty, like every other source


def test_remoteok_unexpected_payload_is_reported(monkeypatch):
    fake_get(monkeypatch, FakeResponse(text='{"error": "maintenance"}'))
    assert sj.fetch_remoteok_jobs("data") == []
    assert report_for("remoteok").status == "error"


# ---------------------------------------------------------------------------
# jobspy wrapper (LinkedIn, Indeed, ...)
# ---------------------------------------------------------------------------

class FakeScrape:
    def __init__(self, frame):
        self.frame = frame
        self.kwargs = None

    def __call__(self, **kwargs):
        self.kwargs = kwargs
        return self.frame


def fake_jobspy(monkeypatch, frame):
    import jobspy

    scraper = FakeScrape(frame)
    monkeypatch.setattr(jobspy, "scrape_jobs", scraper)
    return scraper


def test_jobspy_rows_are_normalized_and_sites_reported(monkeypatch):
    frame = pd.DataFrame([
        {"id": "li-1", "site": "linkedin", "title": "Data Analyst", "company": "Beispiel GmbH", "location": "Hamburg",
         "job_url": "https://example.com/1", "date_posted": float("nan"), "description": None,
         "min_amount": 50000.0, "max_amount": 60000.0, "currency": "EUR"},
        {"id": None, "site": "indeed", "title": "BI Analyst", "company": float("nan"), "location": None,
         "job_url": "https://example.com/2", "date_posted": "2026-11-28", "description": "Text",
         "min_amount": float("nan"), "max_amount": float("nan"), "currency": None},
    ])
    scraper = fake_jobspy(monkeypatch, frame)
    jobs = sj.fetch_jobspy_jobs("Data Analyst", "Hamburg, Deutschland", sites=["linkedin", "indeed", "glassdoor"])
    linkedin, indeed = jobs
    assert all(set(j) == JOB_KEYS for j in jobs)
    assert (linkedin["id"], linkedin["date_posted"], linkedin["salary"]) == ("linkedin_li-1", "", "50000.0 - 60000.0 EUR")
    assert (indeed["company"], indeed["location"], indeed["salary"]) == ("N/A", "N/A", "N/A")
    assert indeed["id"].startswith("indeed_") and len(indeed["id"]) == len("indeed_") + 12
    assert scraper.kwargs["country_indeed"] == "germany"
    assert "google_search_term" not in scraper.kwargs
    assert report_for("linkedin").status == "ok"
    assert report_for("glassdoor").status == "no_results"


def test_jobspy_logged_errors_explain_empty_sites(monkeypatch):
    import logging

    import jobspy

    def scrape(**kwargs):
        logging.getLogger("JobSpy:ZipRecruiter").error(
            'ZipRecruiter response status code 403 with response: {"error_code":"forbidden"}')
        logging.getLogger("JobSpy:Glassdoor").error("Glassdoor: location not parsed")
        logging.getLogger("JobSpy:Indeed").error("Indeed response status code 429")
        return pd.DataFrame()

    monkeypatch.setattr(jobspy, "scrape_jobs", scrape)
    sj.fetch_jobspy_jobs("x", "Berlin", sites=["zip_recruiter", "glassdoor", "indeed", "linkedin"])
    zip_report = report_for("zip_recruiter")
    assert zip_report.status == "blocked"
    assert zip_report.detail == "jobspy: ZipRecruiter response status code 403"  # response body dropped
    assert report_for("glassdoor").status == "error"
    assert "location not parsed" in report_for("glassdoor").detail
    assert report_for("indeed").status == "rate_limited"
    assert report_for("linkedin").status == "no_results"
    # the collector is detached afterwards
    assert not any(isinstance(h, sj._JobspyLogCollector) for jl in sj._jobspy_loggers() for h in jl.handlers)


def test_jobspy_passes_google_search_term_only_for_google(monkeypatch):
    scraper = fake_jobspy(monkeypatch, pd.DataFrame())
    sj.fetch_jobspy_jobs("Data Analyst", "Hamburg, Germany", sites=["google"])
    assert scraper.kwargs["google_search_term"] == "Data Analyst jobs near Hamburg, Germany"


def test_jobspy_crash_is_reported_per_site(monkeypatch):
    import jobspy

    def boom(**kwargs):
        raise RuntimeError("upstream changed")

    monkeypatch.setattr(jobspy, "scrape_jobs", boom)
    assert sj.fetch_jobspy_jobs("x", "Berlin", sites=["linkedin", "indeed"]) == []
    assert [(r.source, r.status) for r in sj.SOURCE_REPORTS] == [("linkedin", "error"), ("indeed", "error")]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("location, expected", [
    ("Hamburg, Germany", "germany"),
    ("Hamburg, Deutschland", "germany"),
    ("Wien, Österreich", "austria"),
    ("Zürich, CH", "switzerland"),
    ("London, UK", "uk"),
    ("Paris, France", "france"),
    ("Berlin", "germany"),          # unrecognized -> German fallback
    ("NRW, Germany", "germany"),
])
def test_detect_country(location, expected):
    assert sj.detect_country(location) == expected


def test_detect_country_override():
    assert sj.detect_country("Berlin, Germany", override="USA") == "usa"
    with pytest.raises(ValueError):
        sj.detect_country("Berlin", override="Atlantis")


def job(**fields):
    base = {"id": "x", "title": "", "company": "", "location": "", "date_posted": "", "job_url": "",
            "source": "test", "description": "", "salary": "N/A"}
    base.update(fields)
    return base


def test_deduplicate_merges_same_job_across_sources():
    jobs = [
        job(id="ba_1", title="Data Analyst (m/w/d)", company="Beispiel GmbH", source="ba"),
        job(id="li_1", title="Data Analyst (all genders)", company="Beispiel", source="linkedin",
            salary="50k", description="longer text"),
        job(id="ss_1", title="Data Analyst (w/m/d)", company="Beispiel G.m.b.H.", source="stepstone"),
        job(id="ba_2", title="Data Engineer (m/w/d)", company="Beispiel GmbH", source="ba"),
    ]
    unique = sj.deduplicate_jobs(jobs)
    ids = [j["id"] for j in unique]
    assert "li_1" in ids and "ba_1" not in ids  # the entry with a salary wins
    assert "ba_2" in ids                        # a different title is a different job


def test_stable_id_is_deterministic():
    assert sj.stable_id("stepstone", "https://x/1", "123") == "stepstone_123"
    hashed = sj.stable_id("stepstone", "https://x/1")
    assert hashed == sj.stable_id("stepstone", "https://x/1") != sj.stable_id("stepstone", "https://x/2")


def test_health_summary_lists_each_failing_source_once(capsys):
    sj.report_source("bundesagentur_fuer_arbeit", "ok", 4)
    sj.report_source("stepstone_de", "blocked", 0, "HTTP 403")
    sj.report_source("stepstone_de", "blocked", 0, "HTTP 403")
    sj.report_source("remoteok", "no_results")
    sj.print_source_health()
    out = capsys.readouterr().out
    assert "✓ bundesagentur_fuer_arbeit" in out and "✗ stepstone_de" in out
    assert "1 source(s) need attention: stepstone_de" in out


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def run_main(monkeypatch, tmp_path, *argv):
    calls = {}

    def record(name, result):
        def fn(*args, **kwargs):
            calls[name] = kwargs
            return list(result)
        return fn

    sample = [job(id="ba_1", title="Data Analyst", company="Beispiel GmbH", source="bundesagentur_fuer_arbeit")]
    monkeypatch.setattr(sj, "fetch_bundesagentur_jobs", record("ba", sample))
    monkeypatch.setattr(sj, "fetch_stepstone_jobs", record("stepstone", []))
    monkeypatch.setattr(sj, "fetch_remoteok_jobs", record("remoteok", []))
    monkeypatch.setattr(sj, "fetch_jobspy_jobs", record("jobspy", sample))  # duplicate of the BA job
    out_file = tmp_path / "jobs.json"
    monkeypatch.setattr(sys, "argv", ["search_jobs.py", "-o", str(out_file), *argv])
    sj.main()
    return calls, json.loads(out_file.read_text(encoding="utf-8"))


def test_main_defaults_use_working_sites_and_dedupe_output(monkeypatch, tmp_path):
    calls, saved = run_main(monkeypatch, tmp_path)
    assert calls["jobspy"]["sites"] == ["linkedin", "indeed"]  # glassdoor/zip_recruiter/google are broken upstream
    assert "stepstone" not in calls and "remoteok" not in calls  # opt-in sources
    assert len(saved) == 1 and set(saved[0]) == JOB_KEYS


def test_main_accepts_removed_jobvector_flag(monkeypatch, tmp_path, caplog):
    run_main(monkeypatch, tmp_path, "--include-jobvector")
    assert "Jobvector.de was removed" in caplog.text
    assert not hasattr(sj, "fetch_jobvector_jobs")
