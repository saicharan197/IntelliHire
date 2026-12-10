from pathlib import Path
from types import SimpleNamespace

import pymupdf

from app.ai import ranker
from app.ai.nlp_parser import parse_resume_nlp
from app.core.security import hash_password
from app.models.user import User, UserRole


def _build_pdf_bytes(lines: list[str], tmp_path: Path, name: str = "cv.pdf") -> bytes:
    path = tmp_path / name
    doc = pymupdf.open()
    page = doc.new_page()
    y = 50
    for line in lines:
        page.insert_text((50, y), line, fontsize=11)
        y += 16
    doc.save(str(path))
    doc.close()
    return path.read_bytes()


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_matching_engine_uses_job_relevant_fields_and_configurable_weights(monkeypatch):
    monkeypatch.setattr(ranker, "_safe_embedding", lambda text: [1.0, 0.0])
    monkeypatch.setattr(
        ranker,
        "get_settings",
        lambda: SimpleNamespace(
            MATCH_WEIGHT_SEMANTIC=0.0,
            MATCH_WEIGHT_SKILLS=1.0,
            MATCH_WEIGHT_EXPERIENCE=0.0,
            MATCH_WEIGHT_EDUCATION=0.0,
        ),
    )

    result = ranker.evaluate_candidate_match(
        job_embedding=None,
        job_text_fallback="Python FastAPI role",
        required_skills=[],
        preferred_skills=[],
        experience_min=1,
        experience_max=3,
        resume_embedding=None,
        resume_text_fallback="Age: 25; gender: female; religion: sample",
        candidate_skills=["python"],
        candidate_experience_years=2,
        candidate_education=["M.S. in Computer Science"],
        job_description="Python and FastAPI required. Bachelor's degree preferred.",
    )

    assert result.skill_match_score == 50.0
    assert result.ai_match_score == 50.0
    assert result.matched_skills == ["python"]
    assert result.missing_skills == ["fastapi"]
    assert result.education_score == 100.0
    assert ranker.build_resume_embedding_text("Age: 25", ["python"]) == ranker.build_resume_embedding_text(
        "Age: 60; gender: male", ["python"]
    )
    assert ranker._compute_education_score(["B.S. in Computer Science"], "Master's degree required") == 75.0


def test_health_swagger_and_cors(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    docs = client.get("/docs")
    assert docs.status_code == 200

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert openapi.json()["info"]["title"].startswith("IntelliHire")

    cors = client.options(
        "/api/v1/jobs",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert cors.status_code == 200
    assert cors.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_auth_validation_and_rbac(client):
    # Input validation error formatting
    bad = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "123", "full_name": "A"},
    )
    assert bad.status_code == 422
    assert bad.json()["error"] == "validation_error"

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "jane.doe@example.com",
            "password": "StrongTestPassword!",
            "full_name": "Jane Doe",
        },
    )
    assert reg.status_code == 201
    tokens = reg.json()
    assert tokens["user"]["role"] == "candidate"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "jane.doe@example.com", "password": "StrongTestPassword!"},
    )
    assert login.status_code == 200

    me = client.get("/api/v1/auth/me", headers=_auth_header(tokens["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "jane.doe@example.com"

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    assert "access_token" in refreshed.json()

    forbidden = client.post(
        "/api/v1/jobs",
        headers=_auth_header(tokens["access_token"]),
        json={
            "title": "Blocked Job",
            "description": "Candidate should not be able to create jobs in IntelliHire.",
        },
    )
    assert forbidden.status_code == 403


def test_users_candidates_and_recruiters_crud(client, db_session):
    admin = User(
        email="admin@corp.ai",
        password_hash=hash_password("AdminTestPass!"),
        full_name="System Admin",
        role=UserRole.ADMIN.value,
    )
    db_session.add(admin)
    db_session.commit()

    admin_token = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@corp.ai", "password": "AdminTestPass!"},
    ).json()["access_token"]

    # Admin creates a recruiter via /users
    created_rec = client.post(
        "/api/v1/users",
        headers=_auth_header(admin_token),
        json={
            "email": "rec1@corp.ai",
            "password": "RecruitTestPass!",
            "full_name": "Jordan Recruiter",
            "role": "recruiter",
        },
    )
    assert created_rec.status_code == 201
    rec_id = created_rec.json()["id"]

    # Admin lists & gets & updates user
    users_list = client.get("/api/v1/users", headers=_auth_header(admin_token))
    assert users_list.status_code == 200
    assert len(users_list.json()) == 2

    user_detail = client.get(f"/api/v1/users/{rec_id}", headers=_auth_header(admin_token))
    assert user_detail.status_code == 200

    # Recruiter logs in and updates recruiter profile
    rec_token = client.post(
        "/api/v1/auth/login",
        json={"email": "rec1@corp.ai", "password": "RecruitTestPass!"},
    ).json()["access_token"]

    rec_profile_up = client.put(
        "/api/v1/recruiters/me",
        headers=_auth_header(rec_token),
        json={"company_name": "Acme AI", "department": "Platform", "job_title": "Lead Recruiter"},
    )
    assert rec_profile_up.status_code == 200
    assert rec_profile_up.json()["company_name"] == "Acme AI"

    recs = client.get("/api/v1/recruiters", headers=_auth_header(admin_token))
    assert recs.status_code == 200
    assert len(recs.json()) == 1

    # Candidate registers & updates candidate profile
    cand_reg = client.post(
        "/api/v1/auth/register",
        json={"email": "cand1@example.com", "password": "CandTestPass!", "full_name": "Sam Candidate"},
    ).json()
    cand_token = cand_reg["access_token"]
    cand_id = cand_reg["user"]["id"]

    cand_prof = client.put(
        "/api/v1/candidates/me",
        headers=_auth_header(cand_token),
        json={"headline": "Backend Developer", "location": "Austin, TX", "total_experience_years": 4.5},
    )
    assert cand_prof.status_code == 200
    assert cand_prof.json()["headline"] == "Backend Developer"

    cands_for_rec = client.get("/api/v1/candidates", headers=_auth_header(rec_token))
    assert cands_for_rec.status_code == 200
    assert len(cands_for_rec.json()) == 1

    cand_one = client.get(f"/api/v1/candidates/{cand_id}", headers=_auth_header(rec_token))
    assert cand_one.status_code == 200

    # Admin deletes candidate user
    del_user = client.delete(f"/api/v1/users/{cand_id}", headers=_auth_header(admin_token))
    assert del_user.status_code == 204


def test_nlp_parser_extracts_skills_and_experience():
    text = (
        "Alex Rivera\n"
        "Email: alex.rivera@example.com | Phone: +1-555-234-5678\n"
        "5 years of experience in Python, FastAPI, PostgreSQL, Docker, and spaCy.\n"
        "Education: B.S. in Computer Science\n"
        "2021 - Present: Senior Software Engineer"
    )
    parsed = parse_resume_nlp(text)
    assert parsed["email"] == "alex.rivera@example.com"
    assert "python" in parsed["skills"]
    assert "fastapi" in parsed["skills"]
    assert "postgresql" in parsed["skills"]
    assert "spacy" in parsed["skills"]
    assert parsed["estimated_experience_years"] >= 5.0


def test_end_to_end_all_modules_pipeline(client, db_session, tmp_path):
    recruiter = User(
        email="recruiter@corp.ai",
        password_hash=hash_password("RecruitTestPass!"),
        full_name="Taylor Recruiter",
        role=UserRole.RECRUITER.value,
    )
    db_session.add(recruiter)
    db_session.commit()

    rec_token = client.post(
        "/api/v1/auth/login",
        json={"email": "recruiter@corp.ai", "password": "RecruitTestPass!"},
    ).json()["access_token"]

    # Create and update job
    job_res = client.post(
        "/api/v1/jobs",
        headers=_auth_header(rec_token),
        json={
            "title": "Python AI Engineer",
            "department": "AI",
            "location": "Remote",
            "employment_type": "full_time",
            "experience_min": 3,
            "experience_max": 6,
            "description": "Build FastAPI services, PyMuPDF PDF extraction, spaCy NLP pipelines, and PostgreSQL storage.",
            "required_skills": ["python", "fastapi", "postgresql", "spacy"],
            "preferred_skills": ["docker", "pymupdf"],
            "status": "open",
        },
    )
    assert job_res.status_code == 201
    job_id = job_res.json()["id"]

    job_upd = client.put(
        f"/api/v1/jobs/{job_id}",
        headers=_auth_header(rec_token),
        json={"salary_range": "$150k - $180k"},
    )
    assert job_upd.status_code == 200
    assert job_upd.json()["salary_range"] == "$150k - $180k"

    c1 = client.post(
        "/api/v1/auth/register",
        json={"email": "strong@example.com", "password": "StrongTestPassword!", "full_name": "Strong Match"},
    ).json()
    c2 = client.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.com", "password": "StrongTestPassword!", "full_name": "Weak Match"},
    ).json()

    pdf1 = _build_pdf_bytes(
        [
            "Strong Match - Senior Python Engineer",
            "4 years of experience building FastAPI, PostgreSQL, spaCy, PyMuPDF, and Docker applications.",
        ],
        tmp_path,
        "strong.pdf",
    )
    pdf2 = _build_pdf_bytes(
        [
            "Weak Match - Graphic Designer",
            "1 year of experience in branding, typography, and print layout design.",
        ],
        tmp_path,
        "weak.pdf",
    )

    r1 = client.post(
        "/api/v1/resumes/upload?sync=true",
        headers=_auth_header(c1["access_token"]),
        files={"file": ("strong.pdf", pdf1, "application/pdf")},
    )
    assert r1.status_code == 201
    r1_id = r1.json()["id"]

    r2 = client.post(
        "/api/v1/resumes/upload?sync=true",
        headers=_auth_header(c2["access_token"]),
        files={"file": ("weak.pdf", pdf2, "application/pdf")},
    )
    assert r2.status_code == 201
    r2_id = r2.json()["id"]

    assert client.patch(f"/api/v1/resumes/{r1_id}/primary", headers=_auth_header(c1["access_token"])).status_code == 200

    # AI Matching module: score preview, candidate job recommendations, recruiter talent recommendations
    preview = client.post(
        "/api/v1/matching/score",
        headers=_auth_header(c1["access_token"]),
        json={"job_id": job_id, "resume_id": r1_id},
    )
    assert preview.status_code == 200
    assert preview.json()["ai_match_score"] > 50
    assert 0 <= preview.json()["education_score"] <= 100
    assert "Weights:" in preview.json()["ai_summary"]

    analyzed = client.post(
        "/api/v1/matching/analyze",
        headers=_auth_header(c1["access_token"]),
        json={"job_id": job_id, "resume_id": r1_id},
    )
    assert analyzed.status_code == 200
    saved_match = client.get(
        f"/api/v1/matching/results/{job_id}/{r1_id}",
        headers=_auth_header(c1["access_token"]),
    )
    assert saved_match.status_code == 200
    assert saved_match.json()["ai_match_score"] == analyzed.json()["ai_match_score"]
    assert saved_match.json()["education_score"] == analyzed.json()["education_score"]
    assert saved_match.json()["explanation"] == analyzed.json()["ai_summary"]

    cand_recs = client.get("/api/v1/matching/candidates/me/recommended-jobs", headers=_auth_header(c1["access_token"]))
    assert cand_recs.status_code == 200
    assert len(cand_recs.json()) == 1

    rec_talent = client.get(f"/api/v1/matching/jobs/{job_id}/recommendations", headers=_auth_header(rec_token))
    assert rec_talent.status_code == 200
    assert rec_talent.json()[0]["candidate_name"] == "Strong Match"

    # Applications + ranking
    app1 = client.post(
        "/api/v1/applications",
        headers=_auth_header(c1["access_token"]),
        json={"job_id": job_id, "resume_id": r1_id},
    )
    assert app1.status_code == 201

    app2 = client.post(
        "/api/v1/applications",
        headers=_auth_header(c2["access_token"]),
        json={"job_id": job_id, "resume_id": r2_id},
    )
    assert app2.status_code == 201

    rerank = client.post(f"/api/v1/matching/jobs/{job_id}/rank", headers=_auth_header(rec_token))
    assert rerank.status_code == 200
    ranked_list = rerank.json()
    assert ranked_list[0]["candidate_name"] == "Strong Match"
    assert ranked_list[0]["rank_position"] == 1
    assert ranked_list[0]["ai_match_score"] > ranked_list[1]["ai_match_score"]
    assert "education_score" in ranked_list[0]

    # Stage transition + Interview CRUD
    app1_id = ranked_list[0]["id"]
    stage_res = client.patch(
        f"/api/v1/applications/{app1_id}/stage",
        headers=_auth_header(rec_token),
        json={"stage": "shortlisted", "note": "Top #1 ranked fit"},
    )
    assert stage_res.status_code == 200
    assert stage_res.json()["stage"] == "shortlisted"

    iv_res = client.post(
        "/api/v1/interviews",
        headers=_auth_header(rec_token),
        json={
            "application_id": app1_id,
            "interviewer_name": "Taylor Recruiter",
            "scheduled_at": "2026-12-20T15:00:00Z",
            "duration_minutes": 45,
            "interview_type": "technical",
        },
    )
    assert iv_res.status_code == 201
    iv_id = iv_res.json()["id"]

    assert client.get(f"/api/v1/interviews/{iv_id}", headers=_auth_header(rec_token)).status_code == 200
    assert client.patch(
        f"/api/v1/interviews/{iv_id}",
        headers=_auth_header(rec_token),
        json={"status": "completed", "rating": 5, "feedback": "Strong system design"},
    ).status_code == 200

    # Analytics endpoints
    overview = client.get("/api/v1/analytics/overview", headers=_auth_header(rec_token))
    assert overview.status_code == 200
    assert overview.json()["total_applications"] == 2
    assert client.get("/api/v1/analytics/funnel", headers=_auth_header(rec_token)).status_code == 200
    assert client.get("/api/v1/analytics/score-distribution", headers=_auth_header(rec_token)).status_code == 200
    assert client.get("/api/v1/analytics/hiring-trends", headers=_auth_header(rec_token)).status_code == 200
    assert client.get("/api/v1/analytics/top-jobs", headers=_auth_header(rec_token)).status_code == 200

    # Candidate withdraws weak application & deletes interview/job cleanup checks
    app2_id = ranked_list[1]["id"]
    assert client.delete(f"/api/v1/applications/{app2_id}", headers=_auth_header(c2["access_token"])).status_code == 204
    assert client.delete(f"/api/v1/interviews/{iv_id}", headers=_auth_header(rec_token)).status_code == 204
