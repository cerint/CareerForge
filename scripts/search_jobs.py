#!/usr/bin/env python3
"""
CareerForge: Multi-Source Job Search Engine
Scrapes jobs from LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google Jobs, RemoteOK API,
official German Bundesagentur für Arbeit REST API, StepStone Germany, Jobvector.de, and Meinestadt.de.
"""

import argparse
import hashlib
import re
import json
import logging
import math
import os
import sys
import time
import urllib.parse
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, List, Any, Optional
import requests
from bs4 import BeautifulSoup
import pandas as pd

# Setup Logging
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger("careerforge-search")

# v4 of this API was switched off (it answers 403 to every key); v6 is the current one.
BA_API_URL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs"
BA_API_KEY = "jobboerse-jobsuche"
# The only "published within N days" values v6 honours; any other value is silently ignored.
BA_DAY_FILTERS = (1, 7, 14, 28)
BA_SALARY_UNITS = {"JAHRESGEHALT": "EUR/year", "MONATSGEHALT": "EUR/month", "STUNDENLOHN": "EUR/hour"}
REMOTEOK_API_URL = "https://remoteok.com/api"

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7",
}


# ---------------------------------------------------------------------------
# Source health: every source records what actually happened, so a blocked or
# broken source is reported instead of looking like "no jobs found".
# ---------------------------------------------------------------------------

@dataclass
class SourceReport:
    source: str
    status: str  # ok | no_results | parsed_nothing | blocked | rate_limited | http_error | error
    count: int = 0
    detail: str = ""


SOURCE_REPORTS: List[SourceReport] = []

STATUS_LABELS = {
    "ok": ("✓", "ok"),
    "no_results": ("·", "no results"),
    "parsed_nothing": ("!", "page loaded, nothing parsed"),
    "blocked": ("✗", "blocked"),
    "rate_limited": ("✗", "rate-limited"),
    "http_error": ("✗", "HTTP error"),
    "error": ("✗", "error"),
}


def report_source(source: str, status: str, count: int = 0, detail: str = "") -> None:
    SOURCE_REPORTS.append(SourceReport(source, status, count, detail))


def report_http_failure(source: str, response: requests.Response) -> None:
    code = response.status_code
    if code in (401, 403):
        status, detail = "blocked", f"HTTP {code}: request refused (bot protection, or the endpoint changed)"
    elif code == 429:
        status, detail = "rate_limited", "HTTP 429: too many requests, try again later"
    else:
        status, detail = "http_error", f"HTTP {code}"
    logger.warning(f"{source}: {detail}")
    report_source(source, status, 0, detail)


def report_result(source: str, jobs: List[Dict[str, Any]], empty_status: str = "no_results", empty_detail: str = "") -> None:
    if jobs:
        report_source(source, "ok", len(jobs))
    else:
        report_source(source, empty_status, 0, empty_detail)


def print_source_health() -> None:
    if not SOURCE_REPORTS:
        return
    print("SOURCE HEALTH")
    for r in SOURCE_REPORTS:
        icon, label = STATUS_LABELS.get(r.status, ("?", r.status))
        line = f"  {icon} {r.source:<28} {r.count:>4}  {label}"
        if r.detail and r.status != "ok":
            line += f" — {r.detail}"
        print(line)
    failing = list(dict.fromkeys(
        r.source for r in SOURCE_REPORTS if r.status in ("blocked", "rate_limited", "http_error", "error", "parsed_nothing")
    ))
    if failing:
        print(f"\n  {len(failing)} source(s) need attention: {', '.join(failing)}")
    print()


def clean_field(value: Any, default: str = "") -> str:
    return default if value is None or pd.isna(value) else str(value).strip() or default


def stable_id(source: str, job_url: str, native_id: Any = None) -> str:
    key = clean_field(native_id) or hashlib.sha1(job_url.encode("utf-8")).hexdigest()[:12]
    return f"{source}_{key}"


def detect_country(location: str, override: Optional[str] = None) -> str:
    from jobspy.model import Country
    aliases = {
        "deutschland": "germany", "de": "germany", "us": "usa",
        "österreich": "austria", "at": "austria",
        "schweiz": "switzerland", "suisse": "switzerland", "svizzera": "switzerland", "ch": "switzerland",
        "gb": "uk", "great britain": "uk", "vereinigtes königreich": "uk",
        "nederland": "netherlands", "niederlande": "netherlands", "nl": "netherlands",
        "frankreich": "france", "fr": "france", "españa": "spain", "spanien": "spain", "es": "spain",
        "italia": "italy", "italien": "italy", "it": "italy", "united states of america": "usa",
    }
    for member in Country:
        canonical = member.value[0].split(",")[0]
        for alias in member.value[0].split(","):
            aliases[alias] = canonical
    candidate = (override or location.rsplit(",", 1)[-1]).strip().casefold()
    country = aliases.get(candidate)
    if country is None:
        if override:
            raise ValueError(f"Unsupported country override: {override}")
        logger.info("Country unrecognized in %r; falling back to germany", location)
        country = "germany"
    logger.info("Indeed country: %s", country)
    return country


def deduplicate_jobs(jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    def key(job):
        title = re.sub(r"\(\s*(?:[mwfdx]\s*/\s*[mwfdx]\s*/\s*[mwfdx]|all\s+genders|gn)\s*\)", " ", job["title"].casefold())
        company = re.sub(r"\be\s*\.\s*v\s*\.", " ", job["company"].casefold())
        company = re.sub(r"\b(?:gmbh|ag|se|kg|mbh|co|inc|ltd|llc)\b\.?", " ", company)
        normalize = lambda text: " ".join(re.sub(r"[^\w\s]", " ", text).split())
        return normalize(title), normalize(company)

    def quality(job):
        salary = clean_field(job.get("salary")).casefold()
        return (salary not in ("", "n/a", "nan", "none", "0", "0.0"), len(job.get("description") or ""))

    unique = {}
    for job in jobs:
        k = key(job)
        if k not in unique or quality(job) > quality(unique[k]):
            unique[k] = job
    logger.info("Removed %d duplicate job listings", len(jobs) - len(unique))
    return list(unique.values())


def _ba_salary(job: Dict[str, Any]) -> str:
    unit = BA_SALARY_UNITS.get(job.get("verguetungsangabe") or "", "EUR")
    low, high, fixed = job.get("gehaltsspanneVon"), job.get("gehaltsspanneBis"), job.get("festgehalt")
    fmt = lambda v: f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, (int, float)) else str(v)
    if low and high:
        return f"{fmt(low)} - {fmt(high)} {unit}"
    if fixed:
        return f"{fmt(fixed)} {unit}"
    if low:
        return f"from {fmt(low)} {unit}"
    return "N/A"


def fetch_bundesagentur_jobs(
    search_term: str,
    location: str,
    results_wanted: int = 20,
    hours_old: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Fetch job listings from the official German Bundesagentur für Arbeit API (v6).
    """
    source = "bundesagentur_fuer_arbeit"
    logger.info(f"Querying Bundesagentur für Arbeit API for '{search_term}' in '{location}'...")
    headers = {
        "X-API-Key": BA_API_KEY,
        "User-Agent": DEFAULT_HEADERS["User-Agent"],
        "Accept": "application/json",
    }

    city = location.split(",")[0].strip()
    params: Dict[str, Any] = {
        "was": search_term,
        "wo": city,
        "page": 1,
        # Fetch a full page so the client-side date filter below still leaves enough results.
        "size": min(100, max(results_wanted, 50)),
    }

    # The API only filters by a few day buckets, so ask for the smallest bucket that covers
    # hours_old, then cut down to the exact window using each job's first publication date.
    cutoff: Optional[str] = None
    if hours_old:
        days = math.ceil(hours_old / 24)
        bucket = next((b for b in BA_DAY_FILTERS if b >= days), None)
        if bucket:
            params["veroeffentlichtseit"] = bucket
        cutoff = (date.today() - timedelta(days=days)).isoformat()

    try:
        response = requests.get(BA_API_URL, headers=headers, params=params, timeout=15)
        if response.status_code != 200:
            report_http_failure(source, response)
            return []

        data = response.json()
        # Zero hits come back as {"maxErgebnisse": 0, ...} with no "ergebnisliste" key.
        if "ergebnisliste" not in data and "maxErgebnisse" not in data:
            detail = f"unexpected response shape (keys: {', '.join(list(data)[:5])}); the API may have changed again"
            logger.warning(f"{source}: {detail}")
            report_source(source, "error", 0, detail)
            return []
        raw_jobs = data.get("ergebnisliste") or []

        normalized_jobs = []
        for job in raw_jobs:
            pub_date = job.get("datumErsteVeroeffentlichung") or ""
            if cutoff and pub_date and pub_date < cutoff:
                continue

            ref_nr = job.get("referenznummer", "")
            title = job.get("stellenangebotsTitel") or job.get("hauptberuf") or "N/A"
            company = job.get("firma") or "N/A"
            places = [
                (loc.get("adresse") or {}).get("ort")
                for loc in (job.get("stellenlokationen") or [])
            ]
            places = [p for p in places if p]
            job_loc = places[0] if places else city
            if len(places) > 1:
                job_loc += f" (+{len(places) - 1} more)"
            job_url = f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{ref_nr}" if ref_nr else "https://www.arbeitsagentur.de/jobsuche"

            extras = []
            if job.get("homeofficemoeglich"):
                extras.append("home office possible")
            if job.get("vertragsdauer") == "UNBEFRISTET":
                extras.append("permanent contract")
            elif job.get("vertragsdauer") == "BEFRISTET":
                extras.append("fixed-term contract")
            extra_text = f" {'; '.join(extras).capitalize()}." if extras else ""

            normalized_jobs.append({
                "id": f"ba_{ref_nr}" if ref_nr else f"ba_{time.time()}",
                "title": title,
                "company": company,
                "location": job_loc,
                "date_posted": pub_date,
                "job_url": job_url,
                "source": source,
                "description": f"Position: {title} at {company} ({job_loc}).{extra_text} Reference: {ref_nr}",
                "salary": _ba_salary(job),
            })
            if len(normalized_jobs) >= results_wanted:
                break

        logger.info(f"Retrieved {len(normalized_jobs)} jobs from Bundesagentur für Arbeit.")
        report_result(source, normalized_jobs)
        return normalized_jobs

    except Exception as e:
        logger.error(f"Error querying Bundesagentur für Arbeit API: {e}")
        report_source(source, "error", 0, str(e))
        return []


def fetch_stepstone_jobs(
    search_term: str,
    location: str,
    results_wanted: int = 10,
) -> List[Dict[str, Any]]:
    """
    Fetch job listings from StepStone Germany (stepstone.de).
    """
    source = "stepstone_de"
    logger.info(f"Querying StepStone Germany for '{search_term}' in '{location}'...")
    city = location.split(",")[0].strip()
    encoded_q = urllib.parse.quote(search_term)
    encoded_loc = urllib.parse.quote(city)
    url = f"https://www.stepstone.de/jobs/{encoded_q}/in-{encoded_loc}"

    try:
        res = requests.get(url, headers=DEFAULT_HEADERS, timeout=10)
        if res.status_code != 200:
            report_http_failure(source, res)
            return []

        soup = BeautifulSoup(res.text, "html.parser")
        jobs = []
        seen = set()

        def add_job(title, href, company="N/A", posted="", description="", native_id=None, job_location=""):
            title = clean_field(title)
            href = urllib.parse.urljoin("https://www.stepstone.de", clean_field(href))
            # Job detail URLs look like /stellenangebote--<Title>-<City>-<Company>--<id>-inline.html
            if not title or not re.search(r"/stellenangebote--|/(?:stellenangebote|jobs)/.*(?:inline|\d{5,})", href, re.I):
                return
            if href in seen or len(jobs) >= results_wanted:
                return
            seen.add(href)
            match = re.search(r"--(\d+)-inline", href)
            jobs.append({
                "id": stable_id("stepstone", href, native_id or (match.group(1) if match else None)),
                "title": title, "company": clean_field(company, "N/A"), "location": clean_field(job_location) or city,
                "date_posted": clean_field(posted), "job_url": href, "source": source,
                "description": BeautifulSoup(description, "html.parser").get_text(" ", strip=True)[:500],
                "salary": "N/A",
            })

        def walk(value):
            if isinstance(value, list):
                for item in value:
                    walk(item)
            elif isinstance(value, dict):
                types = value.get("@type", [])
                if types == "JobPosting" or isinstance(types, list) and "JobPosting" in types:
                    org = value.get("hiringOrganization") or {}
                    identifier = value.get("identifier") or {}
                    add_job(value.get("title"), value.get("url"),
                            org.get("name") if isinstance(org, dict) else org,
                            value.get("datePosted"), value.get("description") or "",
                            identifier.get("value") if isinstance(identifier, dict) else identifier)
                for child in value.values():
                    if isinstance(child, (dict, list)):
                        walk(child)

        for script in soup.select('script[type="application/ld+json"], script[type="application/json"]'):
            try:
                walk(json.loads(script.string or script.get_text()))
            except (ValueError, TypeError):
                continue

        if not jobs:
            for article in soup.find_all("article"):
                # StepStone marks card parts with stable data-at attributes; prefer those.
                link = article.select_one('a[data-at="job-item-title"][href]')
                if link is None:
                    links = article.select('a[href*="/stellenangebote--"], a[href*="/stellenangebote/"]')
                    link = next((a for a in links if a.get_text(" ", strip=True)
                                 and (a.find_parent(["h2", "h3"]) or a.find(["h2", "h3"]) or "title" in a.get("data-at", ""))), None)
                if link is None:
                    continue
                company = article.select_one('[data-at="job-item-company-name"], [data-at="job-item-company-name-link"], [itemprop="hiringOrganization"]')
                place = article.select_one('[data-at="job-item-location"]')
                add_job(link.get_text(" ", strip=True), link["href"],
                        company.get_text(" ", strip=True) if company else "N/A",
                        job_location=place.get_text(" ", strip=True) if place else "")

        logger.info(f"Retrieved {len(jobs)} jobs from StepStone Germany.")
        report_result(source, jobs, "parsed_nothing", "no job cards recognized (layout changed, bot wall, or genuinely empty)")
        return jobs
    except Exception as e:
        logger.error(f"Error querying StepStone Germany: {e}")
        report_source(source, "error", 0, str(e))
        return []


def fetch_jobvector_jobs(
    search_term: str,
    location: str,
    results_wanted: int = 10,
) -> List[Dict[str, Any]]:
    """
    Fetch specialist IT/STEM job listings from Jobvector Germany (jobvector.de).
    """
    source = "jobvector_de"
    logger.info(f"Querying Jobvector.de (IT & STEM) for '{search_term}'...")
    encoded_q = urllib.parse.quote(search_term)
    url = f"https://www.jobvector.de/search/?q={encoded_q}"

    try:
        res = requests.get(url, headers=DEFAULT_HEADERS, timeout=10)
        if res.status_code != 200:
            report_http_failure(source, res)
            return []

        soup = BeautifulSoup(res.text, "html.parser")
        items = soup.find_all("div", class_=lambda c: c and "job-item" in c.lower()) or soup.find_all("article")
        
        jobs = []
        for idx, item in enumerate(items[:results_wanted]):
            link_tag = item.find("a", href=True)
            title = link_tag.get_text(strip=True) if link_tag else "N/A"
            href = link_tag["href"] if link_tag else ""
            if href.startswith("/"):
                href = f"https://www.jobvector.de{href}"

            if title and title != "N/A":
                jobs.append({
                    "id": stable_id("jobvector", href),
                    "title": title,
                    "company": "N/A",
                    "location": location,
                    "date_posted": "Recent",
                    "job_url": href,
                    "source": source,
                    "description": f"IT & STEM Position: {title} via Jobvector.de",
                    "salary": "N/A",
                })

        logger.info(f"Retrieved {len(jobs)} jobs from Jobvector.de.")
        report_result(source, jobs, "parsed_nothing", "no job cards recognized (layout changed, bot wall, or genuinely empty)")
        return jobs
    except Exception as e:
        logger.error(f"Error querying Jobvector.de: {e}")
        report_source(source, "error", 0, str(e))
        return []


def fetch_remoteok_jobs(
    search_term: str,
    results_wanted: int = 10,
) -> List[Dict[str, Any]]:
    """
    Fetch remote tech jobs from RemoteOK API.
    """
    source = "remoteok"
    logger.info(f"Querying RemoteOK API for '{search_term}'...")
    try:
        res = requests.get(REMOTEOK_API_URL, headers=DEFAULT_HEADERS, timeout=10)
        if res.status_code != 200:
            report_http_failure(source, res)
            return []
        jobs = json.loads(res.content.decode("utf-8-sig"))
        if isinstance(jobs, list) and len(jobs) > 1:
            jobs = jobs[1:]
        else:
            report_source(source, "error", 0, "unexpected API response (expected a list of jobs)")
            return []

        search_words = [re.compile(r"(?<!\w)" + re.escape(w) + r"(?!\w)", re.I) for w in search_term.split()]
        matched = []
        for j in jobs:
            title = j.get("position", "")
            tags = " ".join(j.get("tags", []))
            desc = j.get("description", "")
            full_text = f"{title} {tags}"
            desc = BeautifulSoup(desc, "html.parser").get_text(" ", strip=True)

            if all(word.search(full_text) for word in search_words):
                matched.append({
                    "id": stable_id("remoteok", j.get("url", "https://remoteok.com"), j.get("id")),
                    "title": title,
                    "company": j.get("company", "N/A"),
                    "location": "Remote (Worldwide)",
                    "date_posted": j.get("date", "")[:10] if j.get("date") else "N/A",
                    "job_url": j.get("url", "https://remoteok.com"),
                    "source": "remoteok",
                    "description": desc[:500] + ("..." if len(desc) > 500 else ""),
                    "salary": j.get("salary", "N/A"),
                })
                if len(matched) >= results_wanted:
                    break

        logger.info(f"Retrieved {len(matched)} jobs from RemoteOK.")
        report_result(source, matched)
        return matched
    except Exception as e:
        logger.error(f"Error querying RemoteOK API: {e}")
        report_source(source, "error", 0, str(e))
        return []


def fetch_jobspy_jobs(
    search_term: str,
    location: str,
    results_wanted: int = 20,
    hours_old: int = 72,
    sites: Optional[List[str]] = None,
    country: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Fetch job listings using python-jobspy (LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google).
    """
    if not sites:
        sites = ["linkedin", "indeed", "glassdoor", "zip_recruiter"]

    try:
        from jobspy import scrape_jobs
    except ImportError:
        logger.error("python-jobspy is not installed. Run: pip install python-jobspy")
        for site in sites:
            report_source(site, "error", 0, "python-jobspy is not installed")
        return []

    logger.info(f"Querying python-jobspy on sites {sites} for '{search_term}' in '{location}'...")
    
    try:
        jobs_df = scrape_jobs(
            site_name=sites,
            search_term=search_term,
            location=location,
            results_wanted=results_wanted,
            hours_old=hours_old,
            country_indeed=detect_country(location, country),
            **({"google_search_term": f"{search_term} jobs near {location}"} if "google" in sites else {}),
        )
        
        # jobspy catches per-site failures (blocks, 429s) itself and just returns fewer rows,
        # so the best available signal is which requested sites came back empty.
        site_counts: Dict[str, int] = {}
        if jobs_df is not None and not jobs_df.empty and "site" in jobs_df.columns:
            site_counts = jobs_df["site"].astype(str).value_counts().to_dict()
        for site in sites:
            n = site_counts.get(site, 0)
            if n:
                report_source(site, "ok", n)
            else:
                report_source(site, "no_results", 0, "jobspy hides the cause (could be a block); check its log lines above")

        if jobs_df is None or jobs_df.empty:
            logger.info("No jobs returned by jobspy scraper.")
            return []

        normalized_jobs = []
        for idx, row in jobs_df.iterrows():
            title = clean_field(row.get("title"), "N/A")
            company = clean_field(row.get("company"), "N/A")
            job_loc = clean_field(row.get("location"), "N/A")
            job_url = clean_field(row.get("job_url"), "")
            site = clean_field(row.get("site"), "jobspy")
            date_posted = clean_field(row.get("date_posted"), "")
            description = str(row.get("description", "")) if pd.notna(row.get("description")) else ""
            
            min_amount = row.get("min_amount")
            max_amount = row.get("max_amount")
            currency = clean_field(row.get("currency"))
            salary_str = "N/A"
            if pd.notna(min_amount) and pd.notna(max_amount):
                salary_str = f"{min_amount} - {max_amount} {currency}"

            normalized_jobs.append({
                "id": stable_id(site, job_url, row.get("id")),
                "title": title,
                "company": company,
                "location": job_loc,
                "date_posted": date_posted,
                "job_url": job_url,
                "source": site,
                "description": description[:500] + ("..." if len(description) > 500 else ""),
                "salary": salary_str,
            })
            
        logger.info(f"Retrieved {len(normalized_jobs)} jobs from JobSpy ({', '.join(sites)}).")
        return normalized_jobs
        
    except Exception as e:
        logger.error(f"Error executing python-jobspy scraper: {e}")
        already = {r.source for r in SOURCE_REPORTS}
        for site in sites:
            if site not in already:
                report_source(site, "error", 0, f"jobspy failed: {e}")
        return []


def main():
    parser = argparse.ArgumentParser(
        description="CareerForge: Multi-Source Job Search Engine Script",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-q", "--search-term", type=str, default="Software Engineer", help="Job title or search query"
    )
    parser.add_argument(
        "-l", "--location", type=str, default="Berlin, Germany", help="Target city or country location"
    )
    parser.add_argument(
        "-n", "--results-wanted", type=int, default=15, help="Number of job results per engine"
    )
    parser.add_argument(
        "--hours-old", type=int, default=72, help="Filter jobs posted within the last N hours"
    )
    parser.add_argument(
        "--sites",
        nargs="+",
        default=["linkedin", "indeed", "glassdoor", "zip_recruiter", "google"],
        help="Space-separated list of job boards for JobSpy (linkedin, indeed, glassdoor, zip_recruiter, google)",
    )
    parser.add_argument(
        "--include-stepstone", action="store_true", help="Include StepStone Germany scraper"
    )
    parser.add_argument(
        "--include-jobvector", action="store_true", help="Include Jobvector.de IT/STEM scraper"
    )
    parser.add_argument(
        "--include-remoteok", action="store_true", help="Include RemoteOK API search"
    )
    parser.add_argument(
        "--skip-ba", action="store_true", help="Skip Bundesagentur für Arbeit API query"
    )
    parser.add_argument(
        "-o", "--output", type=str, default="jobs_results.json", help="Path to save output JSON results"
    )
    
    parser.add_argument("--country", help="Indeed country override (English/native name or ISO code)")
    args = parser.parse_args()

    all_jobs: List[Dict[str, Any]] = []

    # 1. Query Bundesagentur für Arbeit
    if not args.skip_ba:
        ba_jobs = fetch_bundesagentur_jobs(
            search_term=args.search_term,
            location=args.location,
            results_wanted=args.results_wanted,
            hours_old=args.hours_old,
        )
        all_jobs.extend(ba_jobs)

    # 2. Query StepStone Germany if requested
    if args.include_stepstone:
        stepstone_jobs = fetch_stepstone_jobs(
            search_term=args.search_term,
            location=args.location,
            results_wanted=args.results_wanted,
        )
        all_jobs.extend(stepstone_jobs)

    # 3. Query Jobvector.de if requested
    if args.include_jobvector:
        jobvector_jobs = fetch_jobvector_jobs(
            search_term=args.search_term,
            location=args.location,
            results_wanted=args.results_wanted,
        )
        all_jobs.extend(jobvector_jobs)

    # 4. Query RemoteOK API if requested
    if args.include_remoteok:
        remote_jobs = fetch_remoteok_jobs(
            search_term=args.search_term,
            results_wanted=args.results_wanted,
        )
        all_jobs.extend(remote_jobs)

    # 5. Query python-jobspy
    jobspy_jobs = fetch_jobspy_jobs(
        search_term=args.search_term,
        location=args.location,
        results_wanted=args.results_wanted,
        hours_old=args.hours_old,
        sites=args.sites,
        country=args.country,
    )
    all_jobs.extend(jobspy_jobs)

    all_jobs = deduplicate_jobs(all_jobs)

    logger.info(f"Total merged job listings collected: {len(all_jobs)}")

    # Display Summary Table
    if all_jobs:
        df = pd.DataFrame(all_jobs)
        summary_cols = ["source", "title", "company", "location", "date_posted"]
        display_df = df[[c for c in summary_cols if c in df.columns]]
        print("\n" + "="*80)
        print(f" CAREERFORGE SEARCH RESULTS ({len(all_jobs)} LISTINGS FOUND)")
        print("="*80)
        print(display_df.head(30).to_string(index=False))
        print("="*80 + "\n")
    else:
        print("\nNo jobs were found matching the search criteria.\n")

    print_source_health()

    # Output to JSON
    output_path = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_jobs, f, indent=2, ensure_ascii=False)
    
    logger.info(f"Saved complete JSON results to: {output_path}")

if __name__ == "__main__":
    main()
