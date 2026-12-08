import io
import os

import docx
import fitz
import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_careerpilot.db"

from app.core.database import Base, engine
from app.main import app


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("test_careerpilot.db"):
        os.remove("test_careerpilot.db")


def _register_and_token(client: TestClient, email: str, name: str) -> str:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": name},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["access_token"]


def _make_sample_pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    lines = [
        "Priya Nair",
        "priya.nair@test.edu | +91-9811122233",
        "Bengaluru, India",
        "Professional Summary",
        "Final-year CSE undergraduate skilled in Python, Pandas, SQL, and data analytics.",
        "Education",
        "State Tech University - B.Tech Computer Science CGPA: 8.6 2023-2027",
        "Skills",
        "Python, Pandas, Excel, SQL, Git",
        "Projects",
        "House Price Prediction",
        "- Built ML regression pipeline with Python, Pandas, and SQL",
        "across multi-year housing datasets.",
        "Certifications",
        "Python Data Science - NPTEL",
    ]
    y = 60
    for line in lines:
        page.insert_text((50, y), line, fontsize=11)
        y += 18
    page.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(50, 45, 200, 65), "uri": "https://github.com/priya-nair"})
    page.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(210, 45, 350, 65), "uri": "https://linkedin.com/in/priya-nair"})
    raw = doc.tobytes()
    doc.close()
    return raw


def test_end_to_end_live_student_journey(client: TestClient):
    # 1. Register & login a brand-new real user
    token = _register_and_token(client, "student1@test.edu", "Priya Nair")
    headers = {"Authorization": f"Bearer {token}"}

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "student1@test.edu", "password": "Password123!"},
    )
    assert login_resp.status_code == 200

    # 2. Upload real PDF resume and verify PyMuPDF + NLP extraction
    pdf_bytes = _make_sample_pdf_bytes()
    pdf_upload = client.post(
        "/api/v1/profile/upload-resume",
        headers=headers,
        files={"file": ("priya_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert pdf_upload.status_code == 200, pdf_upload.text
    parsed_pdf = pdf_upload.json()
    assert "Python" in parsed_pdf["skills"]
    assert "SQL" in parsed_pdf["skills"]
    assert "Final-year CSE undergraduate" in parsed_pdf["extracted_summary"]
    assert parsed_pdf["extracted_location"] == "Bengaluru, India"
    assert parsed_pdf["extracted_github"] == "https://github.com/priya-nair"
    assert parsed_pdf["extracted_linkedin"] == "https://linkedin.com/in/priya-nair"
    assert len(parsed_pdf["projects"]) == 1
    assert len(parsed_pdf["certifications"]) == 1

    # 3. Also verify DOCX resume parsing
    doc = docx.Document()
    doc.add_paragraph("Priya Nair")
    doc.add_paragraph("priya.nair@test.edu | +91-9811122233")
    doc.add_paragraph("Skills")
    doc.add_paragraph("Python, Pandas, Excel, SQL, Git")
    buf = io.BytesIO()
    doc.save(buf)
    docx_upload = client.post(
        "/api/v1/profile/upload-resume",
        headers=headers,
        files={"file": ("priya_resume.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert docx_upload.status_code == 200

    # 4. Verify & save candidate profile
    upd = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "phone": "+91-9811122233",
            "location": "Bengaluru",
            "headline": "B.Tech CSE Student",
            "summary": "Data analytics enthusiast with Python, Pandas, Excel, and SQL skills.",
            "linkedin_url": "https://linkedin.com/in/priya-nair",
            "github_url": "https://github.com/priya-nair",
            "portfolio_url": "https://priyanair.dev",
            "other_links": [{"label": "LeetCode", "url": "https://leetcode.com/u/priya"}],
            "preferred_roles": ["Data Analyst Intern"],
            "work_mode_preference": "Remote",
            "education": [
                {"institution": "State Tech University", "degree": "B.Tech", "field_of_study": "Computer Science", "start_year": "2023", "end_year": "2027", "cgpa": 8.6}
            ],
            "skills": [
                {"name": "Python", "proficiency": "Advanced", "verified": True},
                {"name": "Pandas", "proficiency": "Intermediate", "verified": True},
                {"name": "Excel", "proficiency": "Intermediate", "verified": True},
                {"name": "SQL", "proficiency": "Intermediate", "verified": True},
            ],
            "projects": [
                {"title": "Sales Dashboard", "description": "Analyzed sales CSVs in Python and Excel", "tech_stack": ["Python", "Pandas", "Excel"], "highlights": ["Automated KPI summary"]}
            ],
        },
    )
    assert upd.status_code == 200
    upd_json = upd.json()
    assert upd_json["completion_percent"] == 90
    missing_keys = [i["key"] for i in upd_json["completion_checklist"] if not i["completed"]]
    assert missing_keys == ["certifications_or_experience"]

    # Adding a certification completes 100%
    upd2 = client.put(
        "/api/v1/profile",
        headers=headers,
        json={"certifications": ["Python Data Science — NPTEL"]},
    )
    assert upd2.status_code == 200
    assert upd2.json()["completion_percent"] == 100
    assert all(i["completed"] for i in upd2.json()["completion_checklist"])

    # 5. Live jobs fetched from public APIs (Remotive & Arbeitnow) + sync endpoint
    sync_resp = client.post("/api/v1/jobs/sync", headers=headers)
    assert sync_resp.status_code == 200
    assert sync_resp.json()["total_jobs"] >= 5

    jobs_resp = client.get("/api/v1/jobs?matched_only=false", headers=headers)
    assert jobs_resp.status_code == 200
    live_jobs = jobs_resp.json()
    assert len(live_jobs) >= 5
    assert any("Live API" in j["source"] for j in live_jobs)

    matched_resp = client.get("/api/v1/jobs", headers=headers)
    assert matched_resp.status_code == 200
    assert len(matched_resp.json()) >= 1
    assert all((j.get("requirements") or {}).get("required_skills") for j in matched_resp.json())

    # 6. User-Provided JD ingestion (real custom job)
    ingest_resp = client.post(
        "/api/v1/jobs/ingest",
        headers=headers,
        json={
            "title": "Data Analyst Intern",
            "company": "Acme Analytics",
            "location": "Remote",
            "work_mode": "Remote",
            "job_type": "Internship",
            "experience_level": "Fresher",
            "salary_or_stipend": "20000/month",
            "description": "Required skills: Python, Pandas, Excel, SQL, Power BI, Tableau. Bachelor's student.",
            "original_url": "https://careers.acme-analytics.example/intern",
        },
    )
    assert ingest_resp.status_code == 201
    da_job = ingest_resp.json()
    assert da_job["match"]["overall_score"] > 50
    assert "Python" in da_job["match"]["matching_skills"]
    assert "Power BI" in da_job["match"]["missing_skills"]

    # 7. Generate tailored job-ready LaTeX resume (must NOT invent Power BI or Tableau!)
    gen_resp = client.post(
        "/api/v1/resumes/generate",
        headers=headers,
        json={"job_id": da_job["id"], "template": "latex-classic"},
    )
    assert gen_resp.status_code == 201
    resume = gen_resp.json()
    assert "Power BI" not in resume["content_json"]["skills"]
    assert "Python" in resume["content_json"]["skills"]

    # 8. Export LaTeX (.tex), PDF, and DOCX
    latex_json = client.get(f"/api/v1/resumes/{resume['id']}/latex", headers=headers)
    assert latex_json.status_code == 200
    assert "\\documentclass" in latex_json.json()["latex"]
    assert "\\section{Projects}" in latex_json.json()["latex"]
    assert "https://github.com/priya-nair" in latex_json.json()["latex"]
    assert "LeetCode" in latex_json.json()["latex"]

    tex_resp = client.get(f"/api/v1/resumes/{resume['id']}/export?format=tex", headers=headers)
    assert tex_resp.status_code == 200
    assert b"\\begin{document}" in tex_resp.content

    pdf_resp = client.get(f"/api/v1/resumes/{resume['id']}/export?format=pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF")

    docx_resp = client.get(f"/api/v1/resumes/{resume['id']}/export?format=docx", headers=headers)
    assert docx_resp.status_code == 200
    assert len(docx_resp.content) > 1000

    # 9. Run ATS Analysis
    ats_resp = client.post(
        f"/api/v1/resumes/{resume['id']}/analyze",
        headers=headers,
        json={"job_id": da_job["id"]},
    )
    assert ats_resp.status_code == 200
    assert ats_resp.json()["contact_info_status"] == "Complete"

    # 10. Skill Gap Coach
    gap_resp = client.get(f"/api/v1/jobs/{da_job['id']}/skill-gaps", headers=headers)
    assert gap_resp.status_code == 200
    gap = gap_resp.json()
    assert "Power BI" in gap["missing_skills"]
    powerbi_item = next(i for i in gap["items"] if i["skill"] == "Power BI")
    assert len(powerbi_item["resources"]) >= 1

    # 11. Application Tracker + Unsave by job + Dashboard + Integrations
    app_resp = client.post(
        "/api/v1/applications",
        headers=headers,
        json={"job_id": da_job["id"], "resume_id": resume["id"], "status": "Saved", "notes": "Learning Power BI"},
    )
    assert app_resp.status_code == 201
    app_id = app_resp.json()["id"]

    # Unsave by job_id and re-save
    unsave_resp = client.delete(f"/api/v1/applications/by-job/{da_job['id']}", headers=headers)
    assert unsave_resp.status_code == 204
    job_check = client.get(f"/api/v1/jobs/{da_job['id']}", headers=headers).json()
    assert job_check["is_saved"] is False
    assert job_check["application_status"] is None

    app_resp2 = client.post(
        "/api/v1/applications",
        headers=headers,
        json={"job_id": da_job["id"], "resume_id": resume["id"], "status": "Saved", "notes": "Learning Power BI"},
    )
    assert app_resp2.status_code == 201
    app_id = app_resp2.json()["id"]

    patch_resp = client.patch(
        f"/api/v1/applications/{app_id}",
        headers=headers,
        json={"status": "Applied", "applied_date": "2026-12-08"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "Applied"

    dash_resp = client.get("/api/v1/dashboard", headers=headers)
    assert dash_resp.status_code == 200
    assert dash_resp.json()["applications_count"] == 1

    int_resp = client.put(
        "/api/v1/integrations",
        headers=headers,
        json=[{"provider": "github", "handle_or_url": "https://github.com/priya", "authorized": True}],
    )
    assert int_resp.status_code == 200

    # 12. User isolation security check
    token2 = _register_and_token(client, "other@test.edu", "Other Student")
    headers2 = {"Authorization": f"Bearer {token2}"}
    assert client.get(f"/api/v1/resumes/{resume['id']}/export?format=pdf", headers=headers2).status_code == 404
    assert client.patch(f"/api/v1/applications/{app_id}", headers=headers2, json={"status": "Rejected"}).status_code == 404


def test_ligature_and_summary_resume_parser():
    from app.services.resume_parser import parse_resume_text

    raw = (
        "Vaibhav Bhawsar\n+91 7389681346\nIndore, M.P\nvaibhav@example.com | linkedin.com/in/vaibhav-b | github.com/vaibhav1 | mydemo.vercel.app\n"
        "Professional Summary\nCSE student skilled in Python and SQL.\n"
        "Projects\nTrading System\n• Built pipeline for signal\ngeneration.\n"
        "Certi\ufb01cations\nDSA Certi\ufb01cation in C++\n"
        "Extra Curricular Activities\nSports Captain\n• Led team.\n"
    )
    parsed = parse_resume_text("sample.pdf", raw)
    assert parsed["extracted_location"] == "Indore, M.P"
    assert parsed["extracted_linkedin"] == "https://linkedin.com/in/vaibhav-b"
    assert parsed["extracted_github"] == "https://github.com/vaibhav1"
    assert parsed["extracted_portfolio"] == "https://mydemo.vercel.app"
    assert "CSE student skilled in Python and SQL." in parsed["extracted_summary"]
    assert len(parsed["projects"]) == 1
    assert parsed["projects"][0]["highlights"] == ["Built pipeline for signal generation."]
    assert parsed["certifications"] == ["DSA Certification in C++"]
    assert parsed["achievements"] == ["Sports Captain"]


def _add_docx_hyperlink(paragraph, url: str, text: str) -> None:
    part = paragraph.part
    r_id = part.relate_to(
        url,
        docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK,
        is_external=True,
    )
    hyperlink = docx.oxml.shared.OxmlElement("w:hyperlink")
    hyperlink.set(docx.oxml.shared.qn("r:id"), r_id)
    new_run = docx.oxml.shared.OxmlElement("w:r")
    rPr = docx.oxml.shared.OxmlElement("w:rPr")
    new_run.append(rPr)
    t = docx.oxml.shared.OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def test_resume_auto_link_hydration_and_cross_module_sync(client: TestClient):
    token = _register_and_token(client, "syncuser@test.edu", "Aarav Verma")
    headers = {"Authorization": f"Bearer {token}"}

    # Save baseline profile without links
    client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "phone": "+91-9988776655",
            "location": "Pune, India",
            "skills": [
                {"name": "Python", "proficiency": "Advanced", "verified": True},
                {"name": "FastAPI", "proficiency": "Intermediate", "verified": True},
            ],
            "projects": [
                {
                    "title": "Career Engine",
                    "description": "Built API service in Python and FastAPI.",
                    "tech_stack": ["Python", "FastAPI"],
                    "highlights": ["Implemented REST endpoints with FastAPI"],
                }
            ],
        },
    )

    # Generate resume before adding any links
    gen = client.post("/api/v1/resumes/generate", headers=headers, json={"template": "latex-classic"})
    assert gen.status_code == 201
    resume_id = gen.json()["id"]
    assert not gen.json()["content_json"]["contact"].get("linkedin")

    # ATS should suggest adding professional links while missing
    ats_before = client.post(f"/api/v1/resumes/{resume_id}/analyze", headers=headers, json={})
    assert ats_before.status_code == 200
    assert any("LinkedIn" in rec for rec in ats_before.json()["recommendations"])

    # Verify DOCX header text + hyperlink extraction (with custom .dev domain too)
    d = docx.Document()
    hdr_p = d.sections[0].header.paragraphs[0]
    _add_docx_hyperlink(hdr_p, "https://linkedin.com/in/aarav-verma", "LinkedIn")
    _add_docx_hyperlink(hdr_p, "https://github.com/aaravverma", "GitHub")
    d.add_paragraph("Aarav Verma | aarav.dev")
    d.add_paragraph("Skills\nPython, FastAPI, Docker")
    buf = io.BytesIO()
    d.save(buf)
    docx_res = client.post(
        "/api/v1/profile/upload-resume",
        headers=headers,
        files={"file": ("aarav_updated.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert docx_res.status_code == 200
    parsed = docx_res.json()
    assert parsed["extracted_linkedin"] == "https://linkedin.com/in/aarav-verma"
    assert parsed["extracted_github"] == "https://github.com/aaravverma"
    assert parsed["extracted_portfolio"] == "https://aarav.dev"

    # Save updated links + new skill on Profile -> existing resumes must auto-hydrate!
    upd = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "linkedin_url": "https://linkedin.com/in/aarav-verma",
            "github_url": "https://github.com/aaravverma",
            "portfolio_url": "https://aarav.dev",
            "other_links": [{"label": "LeetCode", "url": "https://leetcode.com/u/aarav"}],
            "skills": [
                {"name": "Python", "proficiency": "Advanced", "verified": True},
                {"name": "FastAPI", "proficiency": "Intermediate", "verified": True},
                {"name": "Docker", "proficiency": "Intermediate", "verified": True},
            ],
        },
    )
    assert upd.status_code == 200

    resumes_list = client.get("/api/v1/resumes", headers=headers).json()
    contact = resumes_list[0]["content_json"]["contact"]
    assert contact["linkedin"] == "https://linkedin.com/in/aarav-verma"
    assert contact["github"] == "https://github.com/aaravverma"
    assert contact["portfolio"] == "https://aarav.dev"
    assert contact["other_links"] == [{"label": "LeetCode", "url": "https://leetcode.com/u/aarav"}]

    latex_res = client.get(f"/api/v1/resumes/{resume_id}/latex", headers=headers).json()["latex"]
    assert "https://linkedin.com/in/aarav-verma" in latex_res
    assert "https://aarav.dev" in latex_res

    pdf_res = client.get(f"/api/v1/resumes/{resume_id}/export?format=pdf", headers=headers)
    assert pdf_res.status_code == 200
    pdf_doc = fitz.open(stream=pdf_res.content, filetype="pdf")
    pdf_uris = {lnk.get("uri") for lnk in pdf_doc[0].get_links() if lnk.get("uri")}
    pdf_doc.close()
    assert "https://linkedin.com/in/aarav-verma" in pdf_uris
    assert "https://github.com/aaravverma" in pdf_uris
    assert "https://aarav.dev" in pdf_uris

    ats_after = client.post(f"/api/v1/resumes/{resume_id}/analyze", headers=headers, json={})
    assert not any("LinkedIn" in rec for rec in ats_after.json()["recommendations"])

    # One-click Sync Profile updates skills/sections too
    synced = client.post(f"/api/v1/resumes/{resume_id}/sync-profile", headers=headers)
    assert synced.status_code == 200
    assert "Docker" in synced.json()["content_json"]["skills"]

    # Updating authorized integration in Settings propagates to Profile & existing Resumes
    int_upd = client.put(
        "/api/v1/integrations",
        headers=headers,
        json=[
            {"provider": "github", "handle_or_url": "https://github.com/aarav-new", "authorized": True},
            {"provider": "portfolio", "handle_or_url": "https://aarav.dev", "authorized": False},
        ],
    )
    assert int_upd.status_code == 200
    prof_after = client.get("/api/v1/profile", headers=headers).json()
    assert prof_after["github_url"] == "https://github.com/aarav-new"
    assert prof_after["portfolio_url"] == ""
    res_after_int = client.get("/api/v1/resumes", headers=headers).json()
    assert res_after_int[0]["content_json"]["contact"]["github"] == "https://github.com/aarav-new"


def test_heal_mixed_projects_and_separate_certifications(client: TestClient):
    token = _register_and_token(client, "cleanresume@test.edu", "Meera Joshi")
    headers = {"Authorization": f"Bearer {token}"}

    # Save clean profile with distinct projects, certifications, and achievements
    client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "phone": "+91-9000011111",
            "location": "Indore, India",
            "skills": [
                {"name": "Python", "proficiency": "Advanced", "verified": True},
                {"name": "Pandas", "proficiency": "Intermediate", "verified": True},
                {"name": "SQL", "proficiency": "Intermediate", "verified": True},
            ],
            "projects": [
                {
                    "title": "Hybrid Trading System",
                    "description": "Developed an ML quantitative trading system for automated trade signal generation.",
                    "tech_stack": ["Python", "Pandas"],
                    "highlights": [
                        "Developed an ML quantitative trading system for automated trade signal generation."
                    ],
                }
            ],
            "certifications": [
                "DSA Certification in C/C++ — CodeBetter Institute.",
                "Certified in Introduction to Data Science — Infosys SpringBoard.",
            ],
            "achievements": ["Sports Captain"],
        },
    )

    gen = client.post("/api/v1/resumes/generate", headers=headers, json={"template": "latex-classic"})
    assert gen.status_code == 201
    resume_id = gen.json()["id"]

    # Simulate legacy resume snapshot where projects mixed fragments and certifications
    corrupted_content = dict(gen.json()["content_json"])
    corrupted_content["projects"] = [
        {"id": 99, "title": "generation.", "description": "", "tech_stack": ["Pandas"], "url": "", "highlights": []},
        {"id": 100, "title": "Certifications", "description": "", "tech_stack": [], "url": "", "highlights": []},
        {
            "id": 101,
            "title": "DSA Certification in C/C++ — CodeBetter Institute.",
            "description": "",
            "tech_stack": ["C++"],
            "url": "",
            "highlights": [],
        },
        {"id": 102, "title": "Sports Captain", "description": "", "tech_stack": [], "url": "", "highlights": []},
        corrupted_content["projects"][0],
    ]
    corrupted_content["certifications"] = []
    corrupted_content["achievements"] = []

    put_bad = client.put(
        f"/api/v1/resumes/{resume_id}",
        headers=headers,
        json={"title": gen.json()["title"], "template": "latex-classic", "content_json": corrupted_content},
    )
    assert put_bad.status_code == 200

    # Reading resumes, LaTeX, PDF, and DOCX automatically heals and separates sections
    healed_resume = client.get("/api/v1/resumes", headers=headers).json()[0]
    proj_titles = [p["title"] for p in healed_resume["content_json"]["projects"]]
    assert proj_titles == ["Hybrid Trading System"]
    assert healed_resume["content_json"]["certifications"] == [
        "DSA Certification in C/C++ — CodeBetter Institute.",
        "Certified in Introduction to Data Science — Infosys SpringBoard.",
    ]
    assert healed_resume["content_json"]["achievements"] == ["Sports Captain"]

    tex = client.get(f"/api/v1/resumes/{resume_id}/latex", headers=headers).json()["latex"]
    assert r"\section{Certifications}" in tex
    assert r"\section{Achievements \& Activities}" in tex
    assert r"\resumeItem{DSA Certification in C/C++ — CodeBetter Institute.}" in tex
    assert r"\textbf{DSA Certification" not in tex

    pdf_res = client.get(f"/api/v1/resumes/{resume_id}/export?format=pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")

    docx_res = client.get(f"/api/v1/resumes/{resume_id}/export?format=docx", headers=headers)
    assert docx_res.status_code == 200
    assert len(docx_res.content) > 1000


class _InMemoryRedisFake:
    def __init__(self):
        self.store = {}

    def ping(self):
        return True

    def get(self, key):
        return self.store.get(key)

    def setex(self, key, ttl, val):
        self.store[key] = val
        return True

    def delete(self, *keys):
        removed = 0
        for k in keys:
            if k in self.store:
                del self.store[k]
                removed += 1
        return removed

    def scan_iter(self, match="*", count=100):
        import fnmatch

        for k in list(self.store.keys()):
            if fnmatch.fnmatch(k, match):
                yield k

    def close(self):
        pass


def test_redis_caching_health_and_sqlite_migration(client: TestClient, tmp_path):
    from sqlalchemy import create_engine, func, select

    from app.core.database import Base
    from app.core.redis_client import reset_redis_client, set_redis_client_for_tests
    from app.services.db_migration import migrate_sqlite_to_engine

    fake_redis = _InMemoryRedisFake()
    set_redis_client_for_tests(fake_redis)
    try:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        hjson = health.json()
        assert hjson["database"]["status"] == "connected"
        assert hjson["redis"]["status"] == "connected"

        token = _register_and_token(client, "rediscache@test.edu", "Karan Patel")
        headers = {"Authorization": f"Bearer {token}"}

        # First dashboard + jobs fetch writes Redis cache entries
        d1 = client.get("/api/v1/dashboard", headers=headers)
        assert d1.status_code == 200
        assert any(k.startswith("careerpilot:dashboard:") for k in fake_redis.store)

        j1 = client.get("/api/v1/jobs", headers=headers)
        assert j1.status_code == 200
        assert any(k.startswith("careerpilot:jobs:") for k in fake_redis.store)

        # Updating profile invalidates user caches cleanly
        client.put("/api/v1/profile", headers=headers, json={"headline": "Backend & Redis Engineer"})
        assert not any(k.startswith("careerpilot:dashboard:") for k in fake_redis.store)
        assert not any(k.startswith("careerpilot:jobs:") for k in fake_redis.store)
    finally:
        reset_redis_client()

    # Verify SQLite -> target engine migration preserves rows & skips duplicate imports cleanly
    target_db = tmp_path / "migrated_target.db"
    target_engine = create_engine(f"sqlite:///{target_db}", connect_args={"check_same_thread": False})
    try:
        copied = migrate_sqlite_to_engine("test_careerpilot.db", target_engine)
        assert copied["users"] >= 1
        assert copied["jobs"] >= 1
        with target_engine.connect() as conn:
            u_count = conn.execute(select(func.count()).select_from(Base.metadata.tables["users"])).scalar()
            assert u_count == copied["users"]
        second_run = migrate_sqlite_to_engine("test_careerpilot.db", target_engine)
        assert second_run["skipped_existing_users"] == copied["users"]
    finally:
        target_engine.dispose()


def test_session_boot_id_non_polluting_upload_and_profile_reset(client: TestClient):
    health = client.get("/api/v1/health").json()
    assert isinstance(health.get("boot_id"), str) and len(health["boot_id"]) >= 16

    token = _register_and_token(client, "freshuser@test.edu", "Rohan Kulkarni")
    headers = {"Authorization": f"Bearer {token}"}

    # Save baseline profile & create a resume
    client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "phone": "+91-9123456789",
            "location": "Mumbai",
            "skills": [{"name": "Python", "proficiency": "Advanced", "verified": True}],
            "certifications": ["AWS Cloud Practitioner"],
        },
    )
    gen = client.post("/api/v1/resumes/generate", headers=headers, json={"template": "latex-classic"})
    assert gen.status_code == 201

    # Uploading a different person's resume to preview must NOT mutate saved DB profile before Apply
    other_pdf = _make_sample_pdf_bytes()
    up = client.post(
        "/api/v1/profile/upload-resume",
        headers=headers,
        files={"file": ("someone_else.pdf", other_pdf, "application/pdf")},
    )
    assert up.status_code == 200
    assert up.json()["extracted_email"] == "priya.nair@test.edu"
    prof_after_upload = client.get("/api/v1/profile", headers=headers).json()
    assert prof_after_upload["email"] == "freshuser@test.edu"
    assert prof_after_upload["resume_filename"] == ""

    # Reset clears all saved profile data including Full Name, Email, skills, certifications, and resumes cleanly
    reset_resp = client.delete("/api/v1/profile/reset", headers=headers)
    assert reset_resp.status_code == 200
    reset_json = reset_resp.json()
    assert reset_json["full_name"] == ""
    assert reset_json["email"] == ""
    assert reset_json["phone"] == ""
    assert reset_json["skills"] == []
    assert reset_json["certifications"] == []
    assert reset_json["resume_filename"] == ""
    assert client.get("/api/v1/resumes", headers=headers).json() == []


def test_job_recommendations_require_skills_and_user_data(client: TestClient):
    from app.services.matching_engine import compute_job_match

    # Empty profile -> 0 score; empty job skills -> 0 score
    assert compute_job_match({"skills": ["Python"], "projects": []}, {"title": "Coordinator", "description": "Scheduling", "required_skills": []})["overall_score"] == 0.0
    assert compute_job_match({"skills": [], "projects": [], "experiences": []}, {"title": "Python Dev", "description": "Python SQL", "required_skills": ["Python", "SQL"]})["overall_score"] == 0.0

    token = _register_and_token(client, "matchfilter@test.edu", "Neha Sharma")
    headers = {"Authorization": f"Bearer {token}"}

    # Clear profile data completely so user has zero entered data
    assert client.delete("/api/v1/profile/reset", headers=headers).status_code == 200

    # Create 3 distinct jobs: (1) zero required skills, (2) unrelated skills, (3) matching Python/SQL skills
    client.post(
        "/api/v1/jobs/ingest",
        headers=headers,
        json={
            "title": "Campus Ambassador",
            "company": "Generic Co",
            "location": "Remote",
            "work_mode": "Remote",
            "job_type": "Internship",
            "experience_level": "Fresher",
            "description": "Organize campus events, coordinate student outreach, and manage schedules.",
            "original_url": "https://example.com/ambassador",
        },
    )
    client.post(
        "/api/v1/jobs/ingest",
        headers=headers,
        json={
            "title": "Embedded Kernel Developer",
            "company": "LowLevel Corp",
            "location": "Remote",
            "work_mode": "Remote",
            "job_type": "Full-Time",
            "experience_level": "Fresher",
            "description": "Required skills: Rust, Kubernetes, Docker, Go.",
            "original_url": "https://example.com/kernel",
        },
    )
    client.post(
        "/api/v1/jobs/ingest",
        headers=headers,
        json={
            "title": "Python Data Engineer",
            "company": "Insight Data",
            "location": "Remote",
            "work_mode": "Remote",
            "job_type": "Internship",
            "experience_level": "Fresher",
            "description": "Required skills: Python, SQL, Pandas.",
            "original_url": "https://example.com/python-data",
        },
    )

    # With zero user data, nothing is suggested anywhere
    dash_empty = client.get("/api/v1/dashboard", headers=headers).json()
    assert dash_empty["top_recommendations"] == []
    assert dash_empty["average_match_score"] == 0.0
    assert client.get("/api/v1/recommendations", headers=headers).json() == []
    assert client.get("/api/v1/jobs", headers=headers).json() == []

    # Add Python & SQL to user profile -> only skill-requiring job matching user data is suggested
    client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "skills": [
                {"name": "Python", "proficiency": "Advanced", "verified": True},
                {"name": "SQL", "proficiency": "Intermediate", "verified": True},
            ]
        },
    )

    dash_filled = client.get("/api/v1/dashboard", headers=headers).json()
    rec_titles = [j["title"] for j in dash_filled["top_recommendations"]]
    assert "Python Data Engineer" in rec_titles
    assert "Campus Ambassador" not in rec_titles
    assert "Embedded Kernel Developer" not in rec_titles

    matched_jobs = [j["title"] for j in client.get("/api/v1/jobs", headers=headers).json()]
    assert "Python Data Engineer" in matched_jobs
    assert "Campus Ambassador" not in matched_jobs
    assert "Embedded Kernel Developer" not in matched_jobs

    all_skilled = [j["title"] for j in client.get("/api/v1/jobs?matched_only=false", headers=headers).json()]
    assert "Embedded Kernel Developer" in all_skilled
    assert "Campus Ambassador" not in all_skilled

    # Preferred role + location + work mode preferences save cleanly & boost matching explanation
    pref_save = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "preferred_roles": ["data analyst"],
            "preferred_locations": ["Indore"],
            "work_mode_preference": "Onsite",
        },
    )
    assert pref_save.status_code == 200
    assert pref_save.json()["preferred_roles"] == ["data analyst"]
    assert pref_save.json()["preferred_locations"] == ["Indore"]
    assert pref_save.json()["work_mode_preference"] == "Onsite"

    indore_job = client.post(
        "/api/v1/jobs/ingest",
        headers=headers,
        json={
            "title": "Data Analyst Trainee",
            "company": "Indore Tech",
            "location": "Indore, India",
            "work_mode": "Onsite",
            "job_type": "Internship",
            "experience_level": "Fresher",
            "description": "Required skills: Python, SQL.",
            "original_url": "https://example.com/indore-da",
        },
    )
    assert indore_job.status_code == 201
    assert any("preferred location" in reason.lower() for reason in indore_job.json()["match"]["why_matches"])
