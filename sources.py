from __future__ import annotations

import html, json, re, time, urllib.request, xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import Any

USER_AGENT = "SignalJobs-Acdyon-Demo/2.0 (public job feed aggregator; respectful caching)"
TIMEOUT = 10
ATTEMPTS = 2

@dataclass
class Job:
    id: str
    title: str
    company: str
    location: str
    category: str
    published: str
    url: str
    description: str
    source: str
    remote: bool

class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        if data.strip():
            self.parts.append(data.strip())

def clean_html(value: str, limit: int = 320) -> str:
    if not value:
        return ""
    parser = _TextExtractor()
    try:
        parser.feed(html.unescape(value))
        text = " ".join(parser.parts)
    except Exception:
        text = re.sub(r"<[^>]+>", " ", html.unescape(value))
    return " ".join(text.split())[:limit]

def normalized_iso(value: Any) -> str:
    if value in (None, ""):
        return ""
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(value, tz=timezone.utc).isoformat()
        except Exception:
            return ""
    raw = str(value).strip()
    try:
        return parsedate_to_datetime(raw).astimezone(timezone.utc).isoformat()
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        return raw

def fetch_bytes(url: str, accept: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    last = None
    for attempt in range(ATTEMPTS):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
                return response.read()
        except Exception as exc:
            last = exc
            if attempt + 1 < ATTEMPTS:
                time.sleep(1 + attempt)
    raise RuntimeError(f"fetch failed: {last}")

def _xtext(item, tag, default=""):
    child = item.find(tag)
    return child.text.strip() if child is not None and child.text else default

def fetch_remotive(limit=18):
    data = fetch_bytes("https://remotive.com/feed", "application/rss+xml, application/xml, text/xml;q=0.9,*/*;q=0.5")
    root = ET.fromstring(data)
    jobs = []
    for idx, item in enumerate(root.findall(".//item")[:limit]):
        raw_title = _xtext(item, "title", "Remote role")
        title, company = raw_title, "Company on Remotive"
        if " at " in raw_title:
            left, right = raw_title.rsplit(" at ", 1)
            if left.strip() and right.strip():
                title, company = left.strip(), right.strip()
        url = _xtext(item, "link", "https://remotive.com/")
        jobs.append(Job(
            id=f"remotive-{idx}-{abs(hash(url))}",
            title=title,
            company=company,
            location="Remote",
            category=_xtext(item, "category", "Remote"),
            published=normalized_iso(_xtext(item, "pubDate")),
            url=url,
            description=clean_html(_xtext(item, "description")) or "Open the original listing for details.",
            source="Remotive",
            remote=True,
        ))
    return jobs

def fetch_arbeitnow(limit=18):
    data = fetch_bytes("https://www.arbeitnow.com/api/job-board-api", "application/json")
    payload = json.loads(data.decode("utf-8"))
    jobs = []
    for idx, item in enumerate(payload.get("data", [])[:limit]):
        tags = item.get("tags") or []
        job_types = item.get("job_types") or []
        category = tags[0] if tags else (job_types[0] if job_types else "Jobs")
        location = item.get("location") or ("Remote" if item.get("remote") else "Germany")
        url = item.get("url") or f"https://www.arbeitnow.com/jobs/{item.get('slug','')}"
        jobs.append(Job(
            id=f"arbeitnow-{item.get('slug') or idx}",
            title=item.get("title") or "Open role",
            company=item.get("company_name") or "Company on Arbeitnow",
            location=location,
            category=str(category),
            published=normalized_iso(item.get("created_at")),
            url=url,
            description=clean_html(item.get("description") or ""),
            source="Arbeitnow",
            remote=bool(item.get("remote")),
        ))
    return jobs

def fetch_remoteok(limit=18):
    data = fetch_bytes("https://remoteok.com/api", "application/json")
    payload = json.loads(data.decode("utf-8"))
    records = [x for x in payload if isinstance(x, dict) and x.get("position")]
    jobs = []
    for idx, item in enumerate(records[:limit]):
        tags = item.get("tags") or []
        url = item.get("apply_url") or item.get("url") or "https://remoteok.com/"
        jobs.append(Job(
            id=f"remoteok-{item.get('id') or idx}",
            title=item.get("position") or "Remote role",
            company=item.get("company") or "Company on Remote OK",
            location=(item.get("location") or "Remote").strip() or "Remote",
            category=str(tags[0] if tags else "Remote"),
            published=normalized_iso(item.get("date") or item.get("epoch")),
            url=url,
            description=clean_html(item.get("description") or ""),
            source="Remote OK",
            remote=True,
        ))
    return jobs

SOURCE_FETCHERS = {"Remotive": fetch_remotive, "Arbeitnow": fetch_arbeitnow, "Remote OK": fetch_remoteok}

def job_to_dict(job):
    return asdict(job)
