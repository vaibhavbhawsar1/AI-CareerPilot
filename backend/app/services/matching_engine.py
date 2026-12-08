import re
from typing import Dict, List, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import settings
from app.services.skill_taxonomy import normalize_skill_name

_SENTENCE_MODEL = None


def _get_sentence_model():
    global _SENTENCE_MODEL
    if settings.USE_SENTENCE_TRANSFORMERS and _SENTENCE_MODEL is None:
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            _SENTENCE_MODEL = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception:
            _SENTENCE_MODEL = False
    return _SENTENCE_MODEL


def compute_semantic_similarity(text_a: str, text_b: str) -> float:
    """Compute semantic similarity (0..100) between candidate profile text and job description."""
    if not text_a.strip() or not text_b.strip():
        return 0.0

    model = _get_sentence_model()
    if model:
        emb = model.encode([text_a, text_b], normalize_embeddings=True)
        sim = float(emb[0] @ emb[1])
        return round(max(0.0, min(100.0, sim * 100.0)), 1)

    # TF-IDF (unigrams + bigrams) cosine similarity calibrated for short-vs-medium documents
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    tfidf = vectorizer.fit_transform([text_a, text_b])
    raw_sim = float(cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0])
    # Smoothly scale typical TF-IDF overlap (0.05 - 0.55) into intuitive 0-100 percentage
    scaled = min(100.0, (raw_sim ** 0.6) * 115.0)
    return round(max(0.0, scaled), 1)


def compute_job_match(profile_data: Dict, job_data: Dict) -> Dict:
    """
    Calculate AI job compatibility score using:
        M = 0.40 * K + 0.30 * S + 0.20 * P + 0.10 * E
    where K=required skill coverage, S=semantic similarity,
    P=project & experience relevance, E=eligibility compatibility.
    """
    candidate_skills_raw: List[str] = profile_data.get("skills", [])
    candidate_norm = {normalize_skill_name(s).lower(): normalize_skill_name(s) for s in candidate_skills_raw if s}

    required_skills: List[str] = job_data.get("required_skills", []) or []
    preferred_skills: List[str] = job_data.get("preferred_skills", []) or []

    matching_skills: List[str] = []
    missing_skills: List[str] = []
    for req in required_skills:
        norm = normalize_skill_name(req).lower()
        if norm in candidate_norm:
            matching_skills.append(req)
        else:
            missing_skills.append(req)

    # Build candidate text corpus for semantic similarity S
    edu_texts = [
        f"{e.get('degree', '')} {e.get('field_of_study', '')} {e.get('institution', '')}"
        for e in profile_data.get("education", [])
    ]
    proj_texts = [
        f"{p.get('title', '')} {p.get('description', '')} {' '.join(p.get('tech_stack', []))} {' '.join(p.get('highlights', []))}"
        for p in profile_data.get("projects", [])
    ]
    exp_texts = [
        f"{ex.get('role', '')} {ex.get('company', '')} {ex.get('description', '')} {' '.join(ex.get('highlights', []))}"
        for ex in profile_data.get("experiences", [])
    ]
    has_user_data = bool(
        candidate_norm
        or proj_texts
        or exp_texts
        or profile_data.get("preferred_roles")
        or (profile_data.get("summary") or "").strip()
        or (profile_data.get("headline") or "").strip()
    )

    if not required_skills:
        return {
            "overall_score": 0.0,
            "skill_coverage_k": 0.0,
            "semantic_similarity_s": 0.0,
            "project_relevance_p": 0.0,
            "eligibility_e": 0.0,
            "matching_skills": [],
            "missing_skills": [],
            "why_matches": ["This listing does not specify required technical skills."],
        }

    if not has_user_data:
        return {
            "overall_score": 0.0,
            "skill_coverage_k": 0.0,
            "semantic_similarity_s": 0.0,
            "project_relevance_p": 0.0,
            "eligibility_e": 0.0,
            "matching_skills": [],
            "missing_skills": list(required_skills),
            "why_matches": ["Add your skills, projects, or upload a resume in My Profile to match with relevant roles."],
        }

    # K: Required skill coverage (0-100)
    k_score = (len(matching_skills) / len(required_skills)) * 100.0

    # Preferred skills give a slight bonus inside K up to 100
    if preferred_skills:
        pref_matched = sum(1 for p in preferred_skills if normalize_skill_name(p).lower() in candidate_norm)
        k_score = min(100.0, k_score + (pref_matched / len(preferred_skills)) * 8.0)
    candidate_corpus = " ".join(
        [
            profile_data.get("headline", ""),
            profile_data.get("summary", ""),
            " ".join(profile_data.get("preferred_roles", [])),
            " ".join(candidate_skills_raw),
            " ".join(edu_texts),
            " ".join(proj_texts),
            " ".join(exp_texts),
        ]
    )
    job_corpus = " ".join(
        [
            job_data.get("title", ""),
            job_data.get("company", ""),
            job_data.get("description", ""),
            " ".join(required_skills),
            " ".join(preferred_skills),
        ]
    )
    s_score = compute_semantic_similarity(candidate_corpus, job_corpus)

    # P: Project & experience relevance (0-100)
    req_set = {normalize_skill_name(r).lower() for r in (required_skills + preferred_skills)}
    title_tokens = set(re.findall(r"[a-z]{3,}", job_data.get("title", "").lower()))
    relevance_hits = 0
    total_artifacts = len(profile_data.get("projects", [])) + len(profile_data.get("experiences", []))
    if total_artifacts > 0:
        artifact_scores = []
        for p in profile_data.get("projects", []):
            p_stack = {normalize_skill_name(t).lower() for t in p.get("tech_stack", [])}
            p_words = set(re.findall(r"[a-z]{3,}", f"{p.get('title', '')} {p.get('description', '')}".lower()))
            skill_overlap = len(p_stack & req_set) / max(1, min(len(req_set), 4))
            title_overlap = len(p_words & title_tokens) / max(1, len(title_tokens))
            artifact_scores.append(min(100.0, (0.65 * skill_overlap + 0.35 * title_overlap) * 120.0))
        for ex in profile_data.get("experiences", []):
            ex_words = set(re.findall(r"[a-z]{3,}", f"{ex.get('role', '')} {ex.get('description', '')}".lower()))
            title_overlap = len(ex_words & title_tokens) / max(1, len(title_tokens))
            skill_hits = sum(1 for r in req_set if r in f"{ex.get('description', '')} {' '.join(ex.get('highlights', []))}".lower())
            skill_ratio = skill_hits / max(1, min(len(req_set), 4))
            artifact_scores.append(min(100.0, (0.55 * skill_ratio + 0.45 * title_overlap) * 125.0))
        p_score = round(min(100.0, max(artifact_scores) * 0.7 + (sum(artifact_scores) / len(artifact_scores)) * 0.3), 1)
    else:
        p_score = 35.0 if matching_skills else 15.0

    # E: Eligibility compatibility (0-100)
    e_components = []
    # Education check
    has_edu = len(profile_data.get("education", [])) > 0
    e_components.append(100.0 if has_edu else 50.0)
    # CGPA check
    min_cgpa: Optional[float] = job_data.get("min_cgpa")
    cand_cgpas = [e.get("cgpa") for e in profile_data.get("education", []) if e.get("cgpa") is not None]
    if min_cgpa is not None and cand_cgpas:
        e_components.append(100.0 if max(cand_cgpas) >= min_cgpa else 45.0)
    else:
        e_components.append(90.0 if cand_cgpas else 75.0)
    # Experience level check
    exp_level = (job_data.get("experience_level") or "Fresher").lower()
    if any(w in exp_level for w in ["fresher", "intern", "0-1", "entry", "student"]):
        e_components.append(100.0)
    else:
        e_components.append(85.0 if profile_data.get("experiences") else 60.0)
    # Work mode alignment
    pref_mode = (profile_data.get("work_mode_preference") or "Any").lower()
    job_mode = (job_data.get("work_mode") or "Remote").lower()
    e_components.append(100.0 if pref_mode in {"any", "", job_mode} else 75.0)
    # Preferred location alignment
    pref_locs = [
        loc.strip().lower()
        for loc in (profile_data.get("preferred_locations") or [])
        if loc and loc.strip()
    ]
    job_loc = (job_data.get("location") or "").lower()
    loc_matched = False
    if pref_locs:
        loc_matched = any(loc in job_loc or (loc == "remote" and job_mode == "remote") for loc in pref_locs)
        e_components.append(100.0 if loc_matched else 55.0)
    e_score = round(sum(e_components) / len(e_components), 1)

    overall = round(0.40 * k_score + 0.30 * s_score + 0.20 * p_score + 0.10 * e_score, 1)

    why_matches: List[str] = []
    if has_edu:
        deg = profile_data["education"][0].get("degree", "Relevant degree")
        field = profile_data["education"][0].get("field_of_study", "")
        why_matches.append(f"Relevant educational background ({deg} {field})".strip())
    if matching_skills:
        why_matches.append(f"Matching technical skills ({', '.join(matching_skills[:6])})")
    if loc_matched:
        why_matches.append(f"Matches preferred location ({job_data.get('location', 'Remote')})")
    if p_score >= 55.0 and profile_data.get("projects"):
        why_matches.append(f"Relevant academic projects ({profile_data['projects'][0].get('title', 'Portfolio project')})")
    if e_score >= 80.0:
        why_matches.append(f"Suitable experience & eligibility level ({job_data.get('experience_level', 'Fresher')})")
    if not why_matches:
        why_matches.append("Partial keyword overlap; review missing skills to strengthen candidacy")

    return {
        "overall_score": overall,
        "skill_coverage_k": round(k_score, 1),
        "semantic_similarity_s": round(s_score, 1),
        "project_relevance_p": round(p_score, 1),
        "eligibility_e": round(e_score, 1),
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "why_matches": why_matches,
    }
