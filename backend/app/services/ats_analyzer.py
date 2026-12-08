from typing import Any, Dict, List, Optional

from app.services.skill_taxonomy import extract_skills_from_text, normalize_skill_name


def flatten_resume_text(content: Dict[str, Any]) -> str:
    """Flatten structured resume JSON into plain text for NLP keyword & readability checks."""
    parts: List[str] = []
    contact = content.get("contact", {})
    other_links_text = " ".join(
        f"{item.get('label', '')} {item.get('url', '')}"
        for item in (contact.get("other_links") or [])
        if isinstance(item, dict)
    )
    parts.extend([
        contact.get("full_name", ""),
        contact.get("email", ""),
        contact.get("phone", ""),
        contact.get("location", ""),
        contact.get("linkedin", ""),
        contact.get("github", ""),
        contact.get("portfolio", ""),
        other_links_text,
    ])
    parts.append(content.get("summary", ""))
    parts.append(" ".join(content.get("skills", [])))
    for edu in content.get("education", []):
        parts.append(f"{edu.get('degree', '')} {edu.get('field_of_study', '')} {edu.get('institution', '')}")
    for exp in content.get("experiences", []):
        parts.append(f"{exp.get('role', '')} {exp.get('company', '')} {exp.get('description', '')} {' '.join(exp.get('highlights', []))}")
    for proj in content.get("projects", []):
        parts.append(f"{proj.get('title', '')} {proj.get('description', '')} {' '.join(proj.get('tech_stack', []))} {' '.join(proj.get('highlights', []))}")
    parts.extend(content.get("certifications", []))
    parts.extend(content.get("achievements", []))
    return "\n".join(p for p in parts if p).strip()


def analyze_resume_ats(content: Dict[str, Any], job_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Rule-based + NLP ATS compatibility analysis.
    Reports estimated compatibility without claiming to replicate proprietary employer ATS software.
    """
    text = flatten_resume_text(content)
    resume_tech, _ = extract_skills_from_text(text)
    explicit_skills = [normalize_skill_name(s) for s in content.get("skills", [])]
    resume_skill_set = {normalize_skill_name(s).lower() for s in (resume_tech + explicit_skills) if s}

    # Keyword coverage
    target_keywords: List[str] = []
    if job_data:
        target_keywords = list(dict.fromkeys((job_data.get("required_skills") or []) + (job_data.get("preferred_skills") or [])))
    if not target_keywords:
        target_keywords = explicit_skills[:8] or ["Python", "SQL", "Git"]

    matched_keywords: List[str] = []
    missing_keywords: List[str] = []
    for kw in target_keywords:
        if normalize_skill_name(kw).lower() in resume_skill_set or kw.lower() in text.lower():
            matched_keywords.append(kw)
        else:
            missing_keywords.append(kw)

    keyword_coverage = int(round((len(matched_keywords) / max(1, len(target_keywords))) * 100))

    # Section structure check
    has_summary = bool((content.get("summary") or "").strip())
    has_skills = len(content.get("skills", [])) > 0
    has_edu = len(content.get("education", [])) > 0
    has_proj_or_exp = len(content.get("projects", [])) > 0 or len(content.get("experiences", [])) > 0
    sec_count = sum([has_summary, has_skills, has_edu, has_proj_or_exp])
    section_structure = "Good" if sec_count == 4 else ("Fair" if sec_count >= 2 else "Needs Improvement")

    # Contact info check
    contact = content.get("contact", {})
    has_name = bool((contact.get("full_name") or "").strip())
    has_email = bool((contact.get("email") or "").strip())
    has_phone = bool((contact.get("phone") or "").strip())
    has_prof_links = any(
        bool((contact.get(k) or "").strip()) for k in ("linkedin", "github", "portfolio")
    ) or bool(contact.get("other_links"))
    contact_count = sum([has_name, has_email, has_phone])
    contact_info_status = "Complete" if contact_count == 3 else ("Partial" if contact_count >= 1 else "Missing")

    # Formatting consistency check
    proj_descs = [bool(p.get("description") or p.get("highlights")) for p in content.get("projects", [])]
    formatting_status = "Good" if (all(proj_descs) if proj_descs else has_skills) else "Fair"

    # Readability & length check
    word_count = len(text.split())
    if 120 <= word_count <= 750:
        readability_status = "Good"
        readability_score = 92
    elif word_count >= 60:
        readability_status = "Fair"
        readability_score = 72
    else:
        readability_status = "Too Short"
        readability_score = 45

    sec_score = {
        "Good": 95,
        "Fair": 70,
        "Needs Improvement": 40,
    }[section_structure]
    contact_score = {
        "Complete": 100,
        "Partial": 65,
        "Missing": 20,
    }[contact_info_status]
    fmt_score = 92 if formatting_status == "Good" else 70

    overall_score = int(
        round(
            0.45 * keyword_coverage
            + 0.20 * sec_score
            + 0.15 * contact_score
            + 0.10 * fmt_score
            + 0.10 * readability_score
        )
    )

    recommendations: List[str] = []
    if missing_keywords:
        recommendations.append(
            f"Add relevant keywords where truthful ({', '.join(missing_keywords[:5])})."
        )
    if contact_info_status != "Complete":
        recommendations.append("Complete contact details (full name, email, and phone number).")
    if not has_prof_links:
        recommendations.append("Add clickable LinkedIn, GitHub, or Portfolio links in your profile or Resume Studio header.")
    if not has_summary:
        recommendations.append("Add a concise 2-3 sentence summary tailored to the target role.")
    if not has_proj_or_exp or not all(proj_descs):
        recommendations.append("Improve project descriptions with measurable outcomes and technologies used.")
    if word_count < 120:
        recommendations.append("Expand project or coursework bullet points so ATS parsers have enough context.")
    if not recommendations:
        recommendations.append("Use standard section headings and maintain consistent bullet formatting.")

    return {
        "overall_score": max(0, min(100, overall_score)),
        "keyword_coverage": keyword_coverage,
        "section_structure": section_structure,
        "contact_info_status": contact_info_status,
        "formatting_status": formatting_status,
        "readability_status": readability_status,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "recommendations": recommendations,
    }
