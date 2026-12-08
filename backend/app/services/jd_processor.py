import re
from typing import Dict, List, Optional

from app.services.skill_taxonomy import extract_skills_from_text


def parse_job_description(title: str, description: str, experience_level: str = "Fresher") -> Dict:
    """Clean and extract structured requirements from an unstructured job description."""
    normalized = re.sub(r"\s+", " ", description).strip()
    combined = f"{title}. {normalized}"

    # Split preferred/bonus clauses if explicitly marked
    preferred_split = re.split(
        r"(?:preferred|nice to have|good to have|bonus|plus)\s*[:\-]?",
        normalized,
        maxsplit=1,
        flags=re.IGNORECASE,
    )
    core_text = f"{title}. {preferred_split[0]}"
    preferred_text = preferred_split[1] if len(preferred_split) > 1 else ""

    required_skills, soft_skills = extract_skills_from_text(core_text)
    preferred_skills, soft_extra = extract_skills_from_text(preferred_text)
    for s in soft_extra:
        if s not in soft_skills:
            soft_skills.append(s)

    # Avoid putting required skills into preferred
    preferred_skills = [s for s in preferred_skills if s not in required_skills]

    # CGPA detection
    cgpa_match = re.search(r"(?:CGPA|GPA)\s*(?:of|>=|>|above|at least)?\s*(\d+(?:\.\d+)?)", normalized, re.IGNORECASE)
    min_cgpa: Optional[float] = float(cgpa_match.group(1)) if cgpa_match else None

    # Education requirement
    edu_req = "Bachelor's degree in CS/IT or related field"
    if re.search(r"any graduate|bachelor|b\.?tech|b\.?e\.?|degree", normalized, re.IGNORECASE):
        if re.search(r"b\.?tech|computer science|cse|engineering", normalized, re.IGNORECASE):
            edu_req = "B.Tech / Bachelor's in Computer Science or related field"
        else:
            edu_req = "Bachelor's degree"

    # Experience requirement
    exp_req = experience_level or "Fresher / 0-1 years"
    exp_match = re.search(r"(\d+\s*[-–to]+\s*\d+\s*years?|\d+\+?\s*years?|fresher|0-1\s*years?|final[- ]year)", normalized, re.IGNORECASE)
    if exp_match:
        exp_req = exp_match.group(0).strip()

    return {
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "soft_skills": soft_skills,
        "min_cgpa": min_cgpa,
        "education_requirement": edu_req,
        "experience_requirement": exp_req,
    }
