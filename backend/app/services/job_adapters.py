from dataclasses import dataclass
import html
import re
from typing import List

import httpx

TECH_TITLE_KEYWORDS = (
    "developer",
    "engineer",
    "data",
    "analyst",
    "scientist",
    "ml",
    "ai",
    "software",
    "backend",
    "frontend",
    "full-stack",
    "fullstack",
    "python",
    "react",
    "java",
    "devops",
    "cloud",
    "qa",
    "intern",
    "werkstudent",
    "working student",
    "architect",
    "security",
    "analytics",
)


@dataclass
class NormalizedJobRecord:
    external_id: str
    source: str
    title: str
    company: str
    location: str
    work_mode: str
    job_type: str
    experience_level: str
    salary_or_stipend: str
    description: str
    original_url: str


def _clean_html(raw_html: str) -> str:
    """Strip HTML tags and decode entities into clean readable plain text."""
    if not raw_html:
        return ""
    text = re.sub(r"<(br|p|li|h[1-6]|div)[^>]*>", "\n", raw_html, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _is_tech_role(title: str, tags_or_cat: str = "") -> bool:
    blob = f"{title} {tags_or_cat}".lower()
    return any(k in blob for k in TECH_TITLE_KEYWORDS)


def _infer_experience_level(title: str, desc: str) -> str:
    blob = f"{title} {desc}".lower()
    if any(k in blob for k in ["intern", "internship", "working student", "werkstudent"]):
        return "Fresher / Intern"
    if any(k in blob for k in ["junior", "entry", "graduate", "fresher", "0-1", "0-2", "associate"]):
        return "Fresher / 0-2 years"
    if any(k in blob for k in ["senior", "staff", "principal", "lead", "5+ years"]):
        return "Mid-Senior"
    return "Entry / Mid-Level"


class BaseJobAdapter:
    """Base adapter interface separating job source ingestion from application logic."""

    source_name: str = "Base"

    def fetch_jobs(self) -> List[NormalizedJobRecord]:
        raise NotImplementedError


class RemotivePublicJobAdapter(BaseJobAdapter):
    """Live public Remotive API adapter filtered to software, AI, and data roles."""

    source_name = "Remotive Live API"

    def fetch_jobs(self) -> List[NormalizedJobRecord]:
        records: List[NormalizedJobRecord] = []
        with httpx.Client(timeout=15.0) as client:
            resp = client.get("https://remotive.com/api/remote-jobs")
            resp.raise_for_status()
            for item in resp.json().get("jobs", []):
                title = (item.get("title") or "").strip()
                cat = (item.get("category") or "").strip()
                if not _is_tech_role(title, cat):
                    continue
                desc = _clean_html(item.get("description", ""))
                if len(desc) < 40:
                    continue
                jtype_raw = (item.get("job_type") or "full_time").lower()
                job_type = "Internship" if ("intern" in title.lower() or "intern" in jtype_raw) else "Full-Time"
                records.append(
                    NormalizedJobRecord(
                        external_id=f"remotive-{item['id']}",
                        source=self.source_name,
                        title=title,
                        company=(item.get("company_name") or "Unknown").strip(),
                        location=(item.get("candidate_required_location") or "Worldwide Remote").strip(),
                        work_mode="Remote",
                        job_type=job_type,
                        experience_level=_infer_experience_level(title, desc),
                        salary_or_stipend=(item.get("salary") or "Not disclosed").strip(),
                        description=desc[:4500],
                        original_url=item.get("url") or "https://remotive.com",
                    )
                )
        return records


class ArbeitnowPublicJobAdapter(BaseJobAdapter):
    """Live public Arbeitnow Job Board API adapter filtered to software/data/engineering roles."""

    source_name = "Arbeitnow Live API"

    def __init__(self, max_jobs: int = 18):
        self.max_jobs = max_jobs

    def fetch_jobs(self) -> List[NormalizedJobRecord]:
        records: List[NormalizedJobRecord] = []
        with httpx.Client(timeout=15.0) as client:
            resp = client.get("https://www.arbeitnow.com/api/job-board-api")
            resp.raise_for_status()
            for item in resp.json().get("data", []):
                title = (item.get("title") or "").strip()
                tags = item.get("tags") or []
                if not _is_tech_role(title, " ".join(tags)):
                    continue
                desc = _clean_html(item.get("description", ""))
                if len(desc) < 40:
                    continue
                tag_suffix = f"\nSkills / Tags: {', '.join(tags)}" if tags else ""
                full_desc = f"{desc[:4200]}{tag_suffix}"
                jtypes = " ".join(item.get("job_types") or []).lower()
                is_intern = "intern" in title.lower() or "working student" in jtypes or "werkstudent" in title.lower()
                records.append(
                    NormalizedJobRecord(
                        external_id=f"arbeitnow-{item.get('slug', '')[:120]}",
                        source=self.source_name,
                        title=title,
                        company=(item.get("company_name") or "Unknown").strip(),
                        location=(item.get("location") or "Remote").strip(),
                        work_mode="Remote" if item.get("remote") else "Hybrid",
                        job_type="Internship" if is_intern else "Full-Time",
                        experience_level=_infer_experience_level(title, full_desc),
                        salary_or_stipend="Competitive / Not disclosed",
                        description=full_desc,
                        original_url=item.get("url") or "https://www.arbeitnow.com",
                    )
                )
                if len(records) >= self.max_jobs:
                    break
        return records


class RemoteOKPublicJobAdapter(BaseJobAdapter):
    """Live public RemoteOK JSON API adapter for remote software & data jobs."""

    source_name = "RemoteOK Live API"

    def __init__(self, max_jobs: int = 12):
        self.max_jobs = max_jobs

    def fetch_jobs(self) -> List[NormalizedJobRecord]:
        records: List[NormalizedJobRecord] = []
        with httpx.Client(timeout=15.0, headers={"User-Agent": "AICareerPilot/1.0"}) as client:
            resp = client.get("https://remoteok.com/api")
            resp.raise_for_status()
            for item in resp.json():
                if not isinstance(item, dict) or not item.get("position"):
                    continue
                title = (item.get("position") or "").strip()
                tags = item.get("tags") or []
                if not _is_tech_role(title, " ".join(tags)):
                    continue
                desc = _clean_html(item.get("description", ""))
                if len(desc) < 40:
                    continue
                tag_suffix = f"\nSkills / Tags: {', '.join(tags)}" if tags else ""
                salary_min = item.get("salary_min")
                salary_max = item.get("salary_max")
                sal = f"${salary_min:,} - ${salary_max:,}" if salary_min and salary_max else "Not disclosed"
                records.append(
                    NormalizedJobRecord(
                        external_id=f"remoteok-{item.get('id')}",
                        source=self.source_name,
                        title=title,
                        company=(item.get("company") or "Unknown").strip(),
                        location=(item.get("location") or "Worldwide Remote").strip(),
                        work_mode="Remote",
                        job_type="Internship" if "intern" in title.lower() else "Full-Time",
                        experience_level=_infer_experience_level(title, desc),
                        salary_or_stipend=sal,
                        description=f"{desc[:4200]}{tag_suffix}",
                        original_url=item.get("url") or "https://remoteok.com",
                    )
                )
                if len(records) >= self.max_jobs:
                    break
        return records


def fetch_all_live_jobs() -> List[NormalizedJobRecord]:
    """Fetch and combine real tech & data jobs from live public adapters."""
    combined: List[NormalizedJobRecord] = []
    for adapter in (RemotivePublicJobAdapter(), RemoteOKPublicJobAdapter(), ArbeitnowPublicJobAdapter()):
        try:
            combined.extend(adapter.fetch_jobs())
        except Exception:
            continue
    return deduplicate_jobs(combined)


def deduplicate_jobs(records: List[NormalizedJobRecord]) -> List[NormalizedJobRecord]:
    """Deduplicate normalized job listings by (title, company) case-insensitively."""
    seen = set()
    unique: List[NormalizedJobRecord] = []
    for rec in records:
        key = (rec.title.strip().lower(), rec.company.strip().lower())
        if key not in seen:
            seen.add(key)
            unique.append(rec)
    return unique
