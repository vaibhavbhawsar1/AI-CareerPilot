r"""
Quantitative AI & NLP Evaluation Script for AI CareerPilot (Section 12 Metrics).
Run with:
    backend\.venv\Scripts\python.exe backend\scripts\evaluate_ai.py
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.ats_analyzer import analyze_resume_ats
from app.services.matching_engine import compute_job_match
from app.services.resume_studio import generate_tailored_resume_content
from app.services.skill_taxonomy import extract_skills_from_text


def evaluate_skill_extraction():
    samples = [
        (
            "Looking for a Data Analyst Intern skilled in Python, Pandas, SQL, Excel, and Power BI.",
            {"Python", "Pandas", "SQL", "Excel", "Power BI"},
        ),
        (
            "Build modern UI using React, TypeScript, Tailwind CSS, HTML, CSS, and Git.",
            {"React", "TypeScript", "Tailwind CSS", "HTML", "CSS", "Git"},
        ),
        (
            "Backend engineer proficient in FastAPI, PostgreSQL, Docker, REST API, and Python.",
            {"FastAPI", "PostgreSQL", "Docker", "REST API", "Python"},
        ),
        (
            "ML intern with scikit-learn, NLP, spaCy, PyTorch, and NumPy experience.",
            {"scikit-learn", "NLP", "spaCy", "PyTorch", "NumPy"},
        ),
    ]
    tp = fp = fn = 0
    for text, gold in samples:
        pred_tech, _ = extract_skills_from_text(text)
        pred = set(pred_tech)
        tp += len(pred & gold)
        fp += len(pred - gold)
        fn += len(gold - pred)

    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = (2 * precision * recall) / max(1e-9, precision + recall)
    return precision, recall, f1


def evaluate_job_matching_ranking():
    profile = {
        "headline": "B.Tech CSE Student | Data Analytics & Python",
        "summary": "Skilled in Python, Pandas, SQL, Excel, and data analysis.",
        "preferred_roles": ["Data Analyst Intern"],
        "work_mode_preference": "Remote",
        "skills": ["Python", "Pandas", "SQL", "Excel", "Git"],
        "education": [{"degree": "B.Tech", "field_of_study": "Computer Science", "cgpa": 8.4}],
        "projects": [
            {
                "title": "Sales Analytics Dashboard",
                "description": "Analyzed sales CSVs with Python, Pandas, SQL, and Excel.",
                "tech_stack": ["Python", "Pandas", "SQL", "Excel"],
                "highlights": [],
            }
        ],
        "experiences": [],
    }
    # Ground-truth relevance grades (2=highly relevant, 1=partial, 0=unrelated)
    jobs = [
        (
            {"title": "Data Analyst Intern", "company": "Example Tech", "description": "Python Pandas SQL Excel Power BI", "required_skills": ["Python", "Pandas", "SQL", "Excel", "Power BI"], "preferred_skills": ["Tableau"], "experience_level": "Fresher", "work_mode": "Remote"},
            2,
        ),
        (
            {"title": "BI & SQL Analyst", "company": "RetailIQ", "description": "SQL Excel Python reporting", "required_skills": ["SQL", "Excel", "Power BI"], "preferred_skills": ["Python"], "experience_level": "Fresher", "work_mode": "Hybrid"},
            2,
        ),
        (
            {"title": "Backend Python Intern", "company": "CloudPulse", "description": "Python FastAPI SQL Docker", "required_skills": ["Python", "FastAPI", "SQL", "Docker"], "preferred_skills": ["Git"], "experience_level": "Fresher", "work_mode": "Remote"},
            1,
        ),
        (
            {"title": "Java Spring Boot Trainee", "company": "CoreStack", "description": "Java Spring Boot microservices", "required_skills": ["Java", "Spring Boot", "Docker"], "preferred_skills": [], "experience_level": "Fresher", "work_mode": "Onsite"},
            0,
        ),
    ]
    scored = []
    for j, rel in jobs:
        res = compute_job_match(profile, j)
        scored.append((res["overall_score"], rel, j["title"]))
    scored.sort(key=lambda x: x[0], reverse=True)

    k = 3
    top_k = scored[:k]
    precision_at_3 = sum(1 for _, rel, _ in top_k if rel >= 1) / k

    dcg = sum((2 ** rel - 1) / math.log2(idx + 2) for idx, (_, rel, _) in enumerate(top_k))
    ideal_rels = sorted([rel for _, rel in jobs], reverse=True)[:k]
    idcg = sum((2 ** rel - 1) / math.log2(idx + 2) for idx, rel in enumerate(ideal_rels))
    ndcg_at_3 = dcg / max(1e-9, idcg)
    return precision_at_3, ndcg_at_3, scored


def evaluate_factual_resume_generation():
    profile = {
        "full_name": "Aarav Sharma",
        "email": "aarav@example.com",
        "phone": "9876543210",
        "location": "Bengaluru",
        "skills": ["Python", "Pandas", "SQL", "Excel"],
        "education": [{"institution": "NIT", "degree": "B.Tech", "field_of_study": "CSE", "cgpa": 8.4}],
        "projects": [{"title": "Placement Analytics", "description": "SQL and Pandas reporting", "tech_stack": ["Python", "Pandas", "SQL"], "highlights": []}],
        "experiences": [],
        "certifications": [],
        "achievements": [],
    }
    job = {
        "title": "Data Analyst Intern",
        "company": "Example Tech",
        "required_skills": ["Python", "Pandas", "SQL", "Excel", "Power BI", "Tableau"],
        "preferred_skills": [],
    }
    res = generate_tailored_resume_content(profile, job)
    # Factual check: missing job skills (Power BI, Tableau) must NEVER be injected into candidate skills
    hallucinated = set(res["skills"]) - set(profile["skills"])
    return len(hallucinated) == 0


def evaluate_ats_issue_detection():
    weak_resume = {
        "contact": {"full_name": "Test Student", "email": "", "phone": ""},
        "summary": "",
        "skills": ["Python"],
        "education": [],
        "experiences": [],
        "projects": [],
        "certifications": [],
        "achievements": [],
    }
    job = {"required_skills": ["Python", "SQL", "Power BI", "Excel"], "preferred_skills": []}
    report = analyze_resume_ats(weak_resume, job)
    return (
        report["contact_info_status"] != "Complete"
        and report["section_structure"] != "Good"
        and len(report["missing_keywords"]) == 3
        and report["overall_score"] < 65
    )


if __name__ == "__main__":
    p, r, f1 = evaluate_skill_extraction()
    p3, ndcg3, ranked = evaluate_job_matching_ranking()
    factual_ok = evaluate_factual_resume_generation()
    ats_ok = evaluate_ats_issue_detection()

    print("=== AI CareerPilot Quantitative Evaluation ===")
    print(f"Skill Extraction  -> Precision: {p:.2f}, Recall: {r:.2f}, F1: {f1:.2f}")
    print(f"Job Matching      -> Precision@3: {p3:.2f}, NDCG@3: {ndcg3:.2f}")
    for score, rel, title in ranked:
        print(f"   - {title}: {score}% (ground-truth rel={rel})")
    print(f"Resume Factual Guard (zero hallucinated skills): {'PASS' if factual_ok else 'FAIL'}")
    print(f"ATS Defect Detection on Weak Resume:             {'PASS' if ats_ok else 'FAIL'}")
