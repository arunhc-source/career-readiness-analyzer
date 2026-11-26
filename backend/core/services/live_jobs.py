"""Real-time job vacancies from public job APIs (no API key needed for the first three).

Sources
  * Remotive   https://remotive.com/api/remote-jobs        (remote jobs, worldwide)
  * Arbeitnow  https://www.arbeitnow.com/api/job-board-api (Europe + remote)
  * The Muse   https://www.themuse.com/api/public/jobs     (entry-level / internships)
  * Adzuna     https://api.adzuna.com  (OPTIONAL - set ADZUNA_APP_ID / ADZUNA_APP_KEY for India)

Every source is fetched in parallel, failures are isolated (one source being down never
breaks the page) and successful responses are cached for 15 minutes so we stay inside the
providers' rate limits (Remotive asks for at most 2 requests/minute).
"""
import hashlib
import html
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import quote_plus

import requests
from django.conf import settings
from django.core.cache import cache

from . import nlp

HEADERS = {"User-Agent": "CareerReadinessAnalyzer/1.0 (student mini project)"}
TIMEOUT = 8
CACHE_SECONDS = 15 * 60

INDIA_WORDS = ("india", "bengaluru", "bangalore", "mumbai", "delhi", "gurgaon", "gurugram",
               "noida", "hyderabad", "pune", "chennai", "kolkata", "ahmedabad")
WORLDWIDE_WORDS = ("worldwide", "anywhere", "global", "apac", "asia", "remote")


# ------------------------------------------------------------------ helpers ----
def _get_json(url, params=None):
    resp = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def _plain(text):
    text = re.sub(r"<(script|style).*?</\1>", " ", text or "", flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", html.unescape(text))
    return re.sub(r"\s+", " ", text).strip()


def _iso(value):
    """Normalise ISO strings / unix timestamps to an ISO-8601 UTC string."""
    if value in (None, ""):
        return ""
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value, tz=timezone.utc).isoformat()
        text = str(value).replace("Z", "+00:00")
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, OSError):
        return ""


def _tokens(query):
    return [t for t in re.split(r"[^a-z0-9+#.]+", (query or "").lower()) if len(t) > 1]


def _job(source, ext_id, title, company, location, url, posted, job_type, remote, desc, tags):
    return {
        "id": f"{source}:{ext_id}", "source": source, "title": (title or "").strip(),
        "company": (company or "").strip() or "Unknown company",
        "location": (location or "").strip() or "Not specified", "url": url or "",
        "posted": _iso(posted), "job_type": (job_type or "").replace("_", " ").strip(),
        "remote": bool(remote), "description": _plain(desc)[:6000], "tags": tags or [],
    }


# ------------------------------------------------------------------ sources ----
def fetch_remotive(query, location=""):
    data = _get_json("https://remotive.com/api/remote-jobs", {"search": query, "limit": 40})
    return [_job("Remotive", j.get("id"), j.get("title"), j.get("company_name"),
                 j.get("candidate_required_location") or "Worldwide", j.get("url"),
                 j.get("publication_date"), j.get("job_type"), True,
                 j.get("description"), j.get("tags") or [])
            for j in data.get("jobs", [])]


def fetch_arbeitnow(query, location=""):
    data = _get_json("https://www.arbeitnow.com/api/job-board-api")
    words = _tokens(query)
    out = []
    for j in data.get("data", []):
        blob = f"{j.get('title', '')} {j.get('description', '')} {' '.join(j.get('tags') or [])}".lower()
        if words and not any(w in blob for w in words):
            continue
        out.append(_job("Arbeitnow", j.get("slug"), j.get("title"), j.get("company_name"),
                        j.get("location"), j.get("url"), j.get("created_at"),
                        ", ".join(j.get("job_types") or []), j.get("remote"),
                        j.get("description"), j.get("tags") or []))
    return out


def _muse_categories(query):
    q = (query or "").lower()
    cats = []
    if any(k in q for k in ("data", "analyst", "machine", "ml", "ai")):
        cats += ["Data and Analytics", "Data Science"]
    if not cats or any(k in q for k in ("develop", "engineer", "software", "python", "java",
                                         "react", "django", "backend", "frontend", "full")):
        cats.append("Software Engineering")
    return cats[:2]


def fetch_muse(query, location=""):
    out = []
    for cat in _muse_categories(query):
        params = [("page", 1), ("category", cat), ("level", "Entry Level"), ("level", "Internship")]
        data = _get_json("https://www.themuse.com/api/public/jobs", params)
        for j in data.get("results", []):
            locs = [l.get("name") if isinstance(l, dict) else l for l in j.get("locations", [])]
            levels = [l.get("name") if isinstance(l, dict) else l for l in j.get("levels", [])]
            company = (j.get("company") or {}).get("name")
            out.append(_job("The Muse", j.get("id"), j.get("name"), company,
                            ", ".join(x for x in locs if x),
                            (j.get("refs") or {}).get("landing_page"),
                            j.get("publication_date"), ", ".join(x for x in levels if x),
                            any("flexible" in (x or "").lower() or "remote" in (x or "").lower() for x in locs),
                            j.get("contents"), [c.get("name") for c in j.get("categories", []) if isinstance(c, dict)]))
    return out


def fetch_adzuna(query, location=""):
    app_id, app_key = settings.ADZUNA_APP_ID, settings.ADZUNA_APP_KEY
    if not (app_id and app_key):
        raise RuntimeError("Not configured (set ADZUNA_APP_ID and ADZUNA_APP_KEY for India jobs)")
    params = {"app_id": app_id, "app_key": app_key, "what": query, "results_per_page": 30,
              "content-type": "application/json"}
    if location:
        params["where"] = location
    data = _get_json(f"https://api.adzuna.com/v1/api/jobs/{settings.ADZUNA_COUNTRY}/search/1", params)
    return [_job("Adzuna", j.get("id"), j.get("title"), (j.get("company") or {}).get("display_name"),
                 (j.get("location") or {}).get("display_name"), j.get("redirect_url"),
                 j.get("created"), j.get("contract_time") or j.get("contract_type"), False,
                 j.get("description"), []) for j in data.get("results", [])]


SOURCES = {"Remotive": fetch_remotive, "Arbeitnow": fetch_arbeitnow,
           "The Muse": fetch_muse, "Adzuna": fetch_adzuna}


# --------------------------------------------------------------- aggregation ---
def _cached_fetch(name, query, location):
    key = "livejobs:" + hashlib.md5(f"{name}|{query}|{location}".encode()).hexdigest()
    hit = cache.get(key)
    if hit is not None:
        return name, hit, None, True
    try:
        jobs = SOURCES[name](query, location)
    except Exception as exc:  # network, JSON, rate-limit ... isolate per source
        return name, [], str(exc)[:160], False
    cache.set(key, jobs, CACHE_SECONDS)
    return name, jobs, None, False


def search(query, location=""):
    """Fetch all sources in parallel. Returns {'jobs': [...], 'sources': {...}}."""
    with ThreadPoolExecutor(max_workers=len(SOURCES)) as pool:
        results = list(pool.map(lambda n: _cached_fetch(n, query, location), SOURCES))
    jobs, status, seen = [], {}, set()
    for name, items, error, cached in results:
        status[name] = {"ok": error is None, "count": len(items), "cached": cached, "error": error}
        for j in items:
            k = (j["title"].lower(), j["company"].lower())
            if j["title"] and k not in seen:
                seen.add(k)
                jobs.append(j)
    return {"jobs": jobs, "sources": status}


def enrich(jobs, skills, user_skill_ids):
    """Attach detected skills + personal match score (NLP on the job text)."""
    out = []
    for j in jobs:
        text = f"{j['title']} {' '.join(j['tags'])} {j['description']}"
        found = nlp.extract_skills(text, skills)
        have = [s for s in found if s.id in user_skill_ids]
        missing = [s for s in found if s.id not in user_skill_ids]
        item = {k: v for k, v in j.items() if k != "description"}
        item["snippet"] = j["description"][:260] + ("…" if len(j["description"]) > 260 else "")
        item["skills"] = [s.name for s in found]
        item["matched"] = [s.name for s in have]
        item["missing"] = [{"id": s.id, "name": s.name} for s in missing]
        item["match_percentage"] = round(100 * len(have) / len(found)) if found else None
        out.append(item)
    return out


def apply_scope(jobs, scope):
    if scope == "remote":
        return [j for j in jobs if j["remote"]]
    if scope == "india":
        def ok(j):
            loc = j["location"].lower()
            return any(w in loc for w in INDIA_WORDS + WORLDWIDE_WORDS)
        return [j for j in jobs if ok(j)]
    return jobs


def sort_jobs(jobs, by="match"):
    if by == "recent":
        return sorted(jobs, key=lambda j: j["posted"], reverse=True)
    return sorted(jobs, key=lambda j: (j["match_percentage"] is None,
                                        -(j["match_percentage"] or 0), -len(j["skills"])))


def platform_links(query, city="Bengaluru"):
    """Deep links to the big job boards, pre-filled with the search."""
    q, slug, c = quote_plus(query), re.sub(r"[^a-z0-9]+", "-", query.lower()).strip("-"), quote_plus(city)
    cslug = re.sub(r"[^a-z0-9]+", "-", city.lower()).strip("-")
    return [
        {"name": "LinkedIn", "url": f"https://www.linkedin.com/jobs/search/?keywords={q}&location={c}%2C+India&f_E=1%2C2"},
        {"name": "Naukri", "url": f"https://www.naukri.com/{slug}-jobs-in-{cslug}"},
        {"name": "Indeed India", "url": f"https://in.indeed.com/jobs?q={q}&l={c}"},
        {"name": "Internshala", "url": f"https://internshala.com/internships/keywords-{slug}/"},
        {"name": "foundit", "url": f"https://www.foundit.in/srp/results?query={q}&locations={c}"},
        {"name": "Google Jobs", "url": f"https://www.google.com/search?q={q}+jobs+{c}&ibp=htl;jobs"},
    ]
