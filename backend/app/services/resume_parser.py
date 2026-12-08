import io
import re
import unicodedata
from typing import Dict, List

import docx
import fitz  # PyMuPDF

from app.services.skill_taxonomy import extract_skills_from_text


SECTION_HEADERS = {
    "summary": [
        "summary",
        "professional summary",
        "career summary",
        "executive summary",
        "objective",
        "career objective",
        "about",
        "about me",
        "profile",
    ],
    "education": ["education", "academic background", "academics", "qualification", "qualifications"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "skills & tools"],
    "projects": [
        "projects",
        "academic projects",
        "personal projects",
        "key projects",
        "selected projects",
        "academic & personal projects",
        "major projects",
    ],
    "experience": ["experience", "work experience", "internships", "internship", "employment", "work history"],
    "certifications": [
        "certifications",
        "certificates",
        "licenses & certifications",
        "courses & certifications",
        "certifications & courses",
        "certifications & achievements",
        "certifications & awards",
        "online certifications",
        "training & certifications",
    ],
    "achievements": [
        "achievements",
        "awards",
        "honors",
        "honors & awards",
        "awards & achievements",
        "extra curricular activities",
        "extra-curricular activities",
        "extracurricular activities",
        "extracurriculars",
        "extra curricular",
        "co-curricular activities",
        "co-curricular",
        "activities",
        "leadership",
    ],
}


def _append_unique_uri(raw_uri: str, uris: List[str], seen: set[str]) -> None:
    u = (raw_uri or "").strip().rstrip(".,;|")
    if not u or u.startswith(("mailto:", "tel:", "javascript:", "#")):
        return
    if not u.startswith(("http://", "https://")) and "." in u:
        u = f"https://{u.lstrip('/')}"
    key = u.rstrip("/").lower()
    if key not in seen:
        uris.append(u)
        seen.add(key)


def extract_pdf_links(content: bytes) -> List[str]:
    """Extract embedded hyperlink URIs from a PDF file via links, annotations, and PDF action objects."""
    uris: List[str] = []
    seen: set[str] = set()

    try:
        doc = fitz.open(stream=content, filetype="pdf")
        for page in doc:
            for link in page.get_links():
                _append_unique_uri(link.get("uri") or "", uris, seen)
            for annot in page.annots() or []:
                info = getattr(annot, "info", {}) or {}
                if info.get("content"):
                    for m in re.findall(r"https?://[^\s<>\")]+", info["content"]):
                        _append_unique_uri(m, uris, seen)
                try:
                    obj_str = doc.xref_object(annot.xref, compressed=False)
                    for m in re.findall(r"/URI\s*\(([^)]+)\)", obj_str):
                        _append_unique_uri(m, uris, seen)
                except Exception:
                    pass
        doc.close()
    except Exception:
        pass
    return uris


def extract_docx_links(content: bytes) -> List[str]:
    """Extract embedded hyperlink relationship URIs across DOCX body, headers, and footers."""
    uris: List[str] = []
    seen: set[str] = set()
    try:
        word_doc = docx.Document(io.BytesIO(content))
        parts = [word_doc.part]
        for section in word_doc.sections:
            parts.extend([section.header.part, section.footer.part])
        for part in parts:
            for rel in part.rels.values():
                if getattr(rel, "reltype", "").endswith("/hyperlink"):
                    _append_unique_uri(getattr(rel, "target_ref", "") or "", uris, seen)
    except Exception:
        pass
    return uris


def extract_text_from_file(filename: str, content: bytes) -> str:
    """Extract raw plain text from PDF, DOCX, or TXT bytes with Unicode NFKC normalization."""
    lower = filename.lower()
    raw = ""
    if lower.endswith(".pdf"):
        doc = fitz.open(stream=content, filetype="pdf")
        pages = [page.get_text("text") for page in doc]
        doc.close()
        raw = "\n".join(pages).strip()
    elif lower.endswith(".docx"):
        word_doc = docx.Document(io.BytesIO(content))
        lines: List[str] = []
        for section in word_doc.sections:
            for hf in (section.header, section.footer):
                for p in hf.paragraphs:
                    if p.text.strip():
                        lines.append(p.text)
                for table in hf.tables:
                    for row in table.rows:
                        row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                        if row_text:
                            lines.append(row_text)
        lines.extend([p.text for p in word_doc.paragraphs if p.text.strip()])
        for table in word_doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    lines.append(row_text)
        raw = "\n".join(lines).strip()
    else:
        raw = content.decode("utf-8", errors="ignore").strip()

    # Normalize PDF ligatures (e.g. \ufb01 -> fi, \ufb02 -> fl) so headers like "Certifications" match reliably
    return unicodedata.normalize("NFKC", raw)


def _split_sections(text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {
        "header": [],
        "summary": [],
        "education": [],
        "skills": [],
        "projects": [],
        "experience": [],
        "certifications": [],
        "achievements": [],
    }
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        clean_lower = re.sub(r"[:\-_|]+", "", line).strip().lower()
        matched_section = None
        if len(clean_lower.split()) <= 5:
            for sec, aliases in SECTION_HEADERS.items():
                if clean_lower in aliases:
                    matched_section = sec
                    break
        if matched_section:
            current = matched_section
            continue
        sections[current].append(line)
    return sections


def _join_wrapped_bullets(lines: List[str]) -> List[tuple[bool, str]]:
    """
    Merge wrapped continuation lines that belong to a bullet point so multi-line
    PDF bullets are not misclassified as separate project/experience headings.
    Returns list of (is_bullet, text).
    """
    merged: List[tuple[bool, str]] = []
    bullet_chars = ("-", "•", "*", "▪", "◦")
    for line in lines:
        if line.startswith(bullet_chars):
            merged.append((True, line.lstrip("-•*▪◦ ").strip()))
        elif merged and merged[-1][0]:
            # If the previous line was a bullet and didn't end cleanly OR this line looks like a wrapped sentence fragment
            prev_text = merged[-1][1]
            looks_like_continuation = (
                not prev_text.endswith((".", "!", "?"))
                or line[0].islower()
                or line.startswith("(")
                or len(line.split()) <= 2 and line.endswith(".")
            )
            if looks_like_continuation:
                merged[-1] = (True, f"{prev_text} {line}".strip())
                continue
            merged.append((False, line))
        else:
            merged.append((False, line))
    return merged


def _extract_location_from_header(header_lines: List[str], full_name: str, email: str, phone: str) -> str:
    for line in header_lines:
        if full_name and line.strip() == full_name:
            continue
        if email and email in line:
            continue
        if phone and phone in line:
            continue
        if any(tok in line.lower() for tok in ["linkedin", "github", "portfolio", "http", "@"]):
            continue
        if re.search(r"[A-Za-z]{2,},\s*[A-Za-z.]{2,}", line) and len(line) <= 60:
            return line.strip(" |•#")
    return ""


def _classify_profile_links(raw_text: str, extra_uris: List[str] | None = None) -> Dict:
    urls: List[str] = []
    seen_keys: set[str] = set()
    for raw_u in extra_uris or []:
        _append_unique_uri(raw_u, urls, seen_keys)

    for m in re.findall(r"https?://[^\s<>\")]+", raw_text):
        _append_unique_uri(m, urls, seen_keys)

    # Also match schemeless profile/portfolio URLs in plain text (e.g. linkedin.com/in/..., github.com/...)
    schemeless_pattern = (
        r"(?<![A-Za-z0-9@.])(?:www\.)?(?:"
        r"linkedin\.com/(?:in|pub)/[A-Za-z0-9._-]+|"
        r"github\.com/[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)?|"
        r"(?:leetcode|kaggle|hackerrank|codeforces|medium)\.com/[A-Za-z0-9._/-]+|"
        r"(?:linktr\.ee|bento\.me|read\.cv|topmate\.io|huggingface\.co)/[A-Za-z0-9._/-]+|"
        r"[A-Za-z0-9-]+\.(?:vercel\.app|netlify\.app|github\.io|pages\.dev|onrender\.com)(?:/[A-Za-z0-9._/-]*)?|"
        r"[A-Za-z0-9-]+\.(?:dev|me|tech)(?:/[A-Za-z0-9._/-]*)?"
        r")"
    )
    for m in re.findall(schemeless_pattern, raw_text, flags=re.IGNORECASE):
        _append_unique_uri(f"https://{m}", urls, seen_keys)

    linkedin = ""
    github = ""
    portfolio = ""
    other_links: List[Dict[str, str]] = []
    known_other_hosts = {
        "leetcode.com": "LeetCode",
        "kaggle.com": "Kaggle",
        "hackerrank.com": "HackerRank",
        "codeforces.com": "Codeforces",
        "medium.com": "Medium",
        "behance.net": "Behance",
        "dribbble.com": "Dribbble",
        "huggingface.co": "Hugging Face",
    }

    for u in urls:
        low = u.lower()
        if "linkedin.com" in low:
            if not linkedin or ("/in/" in low and "/in/" not in linkedin.lower()):
                linkedin = u
        elif "github.com" in low:
            path_part = low.split("github.com", 1)[1].split("?")[0].strip("/")
            segments = [s for s in path_part.split("/") if s]
            existing_segments = [
                s for s in github.lower().split("github.com", 1)[-1].split("?")[0].strip("/").split("/") if s
            ] if github else []
            if not github:
                github = u
            elif len(existing_segments) > 1 and len(segments) == 1:
                other_links.append({"label": "GitHub Repo", "url": github})
                github = u
            elif u.rstrip("/").lower() != github.rstrip("/").lower():
                other_links.append({"label": "GitHub Repo", "url": u})
        else:
            matched_label = None
            for host, label in known_other_hosts.items():
                if host in low:
                    matched_label = label
                    break
            if matched_label:
                other_links.append({"label": matched_label, "url": u})
            elif not portfolio:
                portfolio = u
            else:
                other_links.append({"label": "Website", "url": u})

    return {
        "linkedin": linkedin,
        "github": github,
        "portfolio": portfolio,
        "other_links": other_links,
    }


def parse_resume_text(filename: str, raw_text: str, pdf_links: List[str] | None = None) -> Dict:
    """Parse unstructured resume text into structured candidate profile fields."""
    normalized_text = unicodedata.normalize("NFKC", raw_text)
    lines = [l.strip() for l in normalized_text.splitlines() if l.strip()]
    sections = _split_sections(normalized_text)

    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", normalized_text)
    phone_match = re.search(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4,5}", normalized_text)

    extracted_name = ""
    for line in (sections["header"] or lines[:4]):
        if "@" not in line and not re.search(r"\d{5,}", line) and len(line.split()) <= 5:
            extracted_name = re.sub(r"[^A-Za-z\s.]", "", line).strip()
            if extracted_name:
                break

    extracted_email = email_match.group(0) if email_match else ""
    extracted_phone = phone_match.group(0).strip() if phone_match else ""
    extracted_location = _extract_location_from_header(
        sections["header"], extracted_name, extracted_email, extracted_phone
    )
    extracted_summary = " ".join(sections["summary"]).strip()

    tech_skills, _ = extract_skills_from_text(normalized_text)

    # Parse education entries
    edu_items = []
    edu_lines = sections["education"]
    if edu_lines:
        # Group into blocks when a degree or year range appears
        edu_blob = "\n".join(edu_lines)
        cgpa_match = re.search(r"(?:CGPA|GPA)\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(?:/\s*10|/\s*4)?", edu_blob, re.IGNORECASE)
        cgpa_val = float(cgpa_match.group(1)) if cgpa_match else None
        degree_match = re.search(
            r"(B\.?\s*Tech|B\.?\s*E\.?|B\.?\s*Sc|M\.?\s*Tech|MCA|Bachelor(?:'s)?(?:\s+of\s+Technology)?|Master(?:'s)?)",
            edu_blob,
            re.IGNORECASE,
        )
        inst = edu_lines[0][:120]
        degree = degree_match.group(0) if degree_match else "B.Tech"
        field = ""
        field_match = re.search(
            r"(?:in|of)\s+(Computer Science(?:\s*(?:&|and)\s*Engineering)?|Information Technology|Data Science|Artificial Intelligence|CSE|IT)",
            edu_blob,
            re.IGNORECASE,
        )
        if field_match:
            field = field_match.group(1).strip()
        elif re.search(r"computer|cse|cs|it|data", edu_blob, re.IGNORECASE):
            field = "Computer Science & Engineering"
        year_matches = re.findall(r"20\d{2}", edu_blob)
        edu_items.append(
            {
                "institution": inst,
                "degree": degree,
                "field_of_study": field,
                "start_year": year_matches[0] if len(year_matches) >= 1 else "",
                "end_year": year_matches[1] if len(year_matches) >= 2 else "",
                "cgpa": cgpa_val,
            }
        )

    # Parse projects with wrapped-bullet joining & guard against certifications/fragments leaking in
    all_section_aliases = {alias for aliases in SECTION_HEADERS.values() for alias in aliases}
    cert_hint_re = re.compile(
        r"\b(certif(?:ied|ication|icate)|coursera|udemy|nptel|infosys springboard|datacamp|edx)\b",
        re.IGNORECASE,
    )
    extra_certifications: List[str] = []
    projects = []
    if sections["projects"]:
        merged_proj = _join_wrapped_bullets(sections["projects"])
        current_proj = None
        for is_bullet, line in merged_proj:
            cleaned_cmp = re.sub(r"[:\-_|]+", "", line).strip().lower()
            if cleaned_cmp in all_section_aliases:
                continue
            looks_like_fragment = (
                line[0].islower()
                or line.startswith("(")
                or (len(line.split()) <= 2 and line.endswith("."))
            )
            if is_bullet or (looks_like_fragment and current_proj):
                target_proj = current_proj
                if target_proj:
                    if not is_bullet and target_proj["highlights"]:
                        target_proj["highlights"][-1] = f"{target_proj['highlights'][-1]} {line}".strip()
                    else:
                        target_proj["highlights"].append(line)
                    if target_proj["highlights"] and not target_proj["description"]:
                        target_proj["description"] = target_proj["highlights"][0]
                    elif target_proj["highlights"]:
                        target_proj["description"] = target_proj["highlights"][0]
                    extra_tech, _ = extract_skills_from_text(line)
                    for t in extra_tech:
                        if t not in target_proj["tech_stack"]:
                            target_proj["tech_stack"].append(t)
            elif not is_bullet and len(line) < 120 and not looks_like_fragment:
                if cert_hint_re.search(line) and not current_proj:
                    extra_certifications.append(line.lstrip("-•*▪ ").strip())
                    continue
                if current_proj and cert_hint_re.search(line):
                    extra_certifications.append(line.lstrip("-•*▪ ").strip())
                    continue
                if current_proj:
                    projects.append(current_proj)
                proj_tech, _ = extract_skills_from_text(line)
                current_proj = {
                    "title": line.split("|")[0].strip(),
                    "description": "",
                    "tech_stack": proj_tech,
                    "url": "",
                    "highlights": [],
                }
        if current_proj:
            projects.append(current_proj)

    projects = [
        p for p in projects
        if p["highlights"] or (len(p["title"].split()) >= 2 and not p["title"].endswith("."))
    ]

    # Parse experiences with wrapped-bullet joining
    experiences = []
    if sections["experience"]:
        merged_exp = _join_wrapped_bullets(sections["experience"])
        current_exp = None
        for is_bullet, line in merged_exp:
            if not is_bullet and len(line) < 110:
                if current_exp:
                    experiences.append(current_exp)
                parts = [p.strip() for p in re.split(r"\||@|—|-", line, maxsplit=1)]
                current_exp = {
                    "role": parts[0],
                    "company": parts[1] if len(parts) > 1 else "Organization",
                    "location": "",
                    "start_date": "",
                    "end_date": "",
                    "is_internship": "intern" in line.lower(),
                    "description": "",
                    "highlights": [],
                }
            elif current_exp:
                current_exp["highlights"].append(line)
                if not current_exp["description"]:
                    current_exp["description"] = line
        if current_exp:
            experiences.append(current_exp)

    raw_cert_lines = _join_wrapped_bullets(sections["certifications"]) if sections["certifications"] else []
    certifications = [
        line.lstrip("-•*▪ ").strip()
        for _, line in raw_cert_lines
        if line.strip() and re.sub(r"[:\-_|]+", "", line).strip().lower() not in all_section_aliases
    ]
    for ec in extra_certifications:
        if ec and ec not in certifications:
            certifications.append(ec)
    certifications = certifications[:12]

    # Achievements / Extra-Curriculars (keep headings clean)
    achievements = []
    if sections["achievements"]:
        merged_ach = _join_wrapped_bullets(sections["achievements"])
        for is_bullet, line in merged_ach:
            if not is_bullet:
                achievements.append(line)

    extracted_headline = ""
    if edu_items and tech_skills:
        extracted_headline = f"{edu_items[0]['degree']} {edu_items[0]['field_of_study']} | {', '.join(tech_skills[:4])}".strip()

    parsed_links = _classify_profile_links(normalized_text, pdf_links)

    return {
        "filename": filename,
        "extracted_name": extracted_name,
        "extracted_email": extracted_email,
        "extracted_phone": extracted_phone,
        "extracted_location": extracted_location,
        "extracted_headline": extracted_headline,
        "extracted_summary": extracted_summary,
        "extracted_linkedin": parsed_links["linkedin"],
        "extracted_github": parsed_links["github"],
        "extracted_portfolio": parsed_links["portfolio"],
        "extracted_other_links": parsed_links["other_links"],
        "education": edu_items,
        "skills": tech_skills,
        "projects": projects,
        "experiences": experiences,
        "certifications": certifications,
        "achievements": achievements,
        "raw_text_preview": normalized_text[:1500],
    }
