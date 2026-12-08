from typing import Dict, List
from urllib.parse import quote_plus

from sqlalchemy.orm import Session

from app.models.models import LearningResource
from app.services.skill_taxonomy import normalize_skill_name


def compute_skill_gaps(
    db: Session,
    required_skills: List[str],
    candidate_skills: List[str],
) -> Dict:
    """
    Compute skill gaps G = R - C where R is required skills and C is verified candidate skills.
    Attaches free external learning resources (with dynamic free fallback for live-API skills).
    """
    cand_norm = {normalize_skill_name(s).lower() for s in candidate_skills if s}
    matched_skills: List[str] = []
    missing_skills: List[str] = []
    items: List[Dict] = []

    for skill in required_skills:
        norm = normalize_skill_name(skill).lower()
        resources = (
            db.query(LearningResource)
            .filter(LearningResource.normalized_skill == norm)
            .all()
        )
        res_out = [
            {
                "id": r.id,
                "skill_name": r.skill_name,
                "title": r.title,
                "provider": r.provider,
                "url": r.url,
                "resource_type": r.resource_type,
                "is_free": r.is_free,
                "description": r.description,
            }
            for r in resources
        ]
        if not res_out:
            q = quote_plus(skill)
            res_out = [
                {
                    "id": 0,
                    "skill_name": skill,
                    "title": f"Learn {skill} — freeCodeCamp Guides & Tutorials",
                    "provider": "freeCodeCamp",
                    "url": f"https://www.freecodecamp.org/news/search/?query={q}",
                    "resource_type": "Free Articles & Courses",
                    "is_free": True,
                    "description": f"Free developer tutorials and hands-on guides covering {skill}.",
                }
            ]

        if norm in cand_norm:
            matched_skills.append(skill)
            items.append(
                {
                    "skill": skill,
                    "status": "Matched",
                    "message": f"Your verified profile already includes {skill}.",
                    "resources": res_out,
                }
            )
        else:
            missing_skills.append(skill)
            items.append(
                {
                    "skill": skill,
                    "status": "Missing",
                    "message": f"Build practical proficiency in {skill} using the curated resources below.",
                    "resources": res_out,
                }
            )

    items.sort(key=lambda x: 0 if x["status"] == "Missing" else 1)

    return {
        "required_skills": required_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "items": items,
    }
