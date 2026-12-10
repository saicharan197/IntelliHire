from pathlib import Path

import pymupdf

from app.ai.resume_parser import resume_parser_service


def _create_text_resume_pdf(path: Path) -> Path:
    lines = [
        "Priya Nair",
        "Email: priya.nair@example.com | Phone: +1-555-310-8899",
        "Summary",
        "Applied NLP and Backend Engineer with 4 years of experience.",
        "Technical Skills",
        "Python, FastAPI, PostgreSQL, SQLAlchemy, spaCy, PyMuPDF, Docker, AWS",
        "Experience",
        "Senior AI Engineer at LexiAI (2022 - Present)",
        "Built PDF parsing and semantic matching services using Python and spaCy.",
        "Backend Engineer at CloudPulse (2020 - 2022)",
        "Education",
        "M.S. in Computer Science, UT Austin (2020)",
        "Projects",
        "IntelliHire Resume Ranker - Automated PDF extraction and semantic scoring engine.",
        "Certifications",
        "AWS Certified Solutions Architect - Associate",
    ]
    doc = pymupdf.open()
    page = doc.new_page()
    y = 45
    for line in lines:
        page.insert_text((45, y), line, fontsize=10.5)
        y += 16
    doc.save(str(path))
    doc.close()
    return path


def _create_scanned_image_pdf(path: Path) -> Path:
    """Create a genuine image-only PDF with embedded raster pixels and zero text."""
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 100), False)
    pix.clear_with(245)
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(pymupdf.Rect(50, 50, 250, 150), pixmap=pix)
    doc.save(str(path))
    doc.close()
    return path


def _create_blank_pdf(path: Path) -> Path:
    doc = pymupdf.open()
    doc.new_page()
    doc.save(str(path))
    doc.close()
    return path


def test_modular_resume_parser_service_structured_json(tmp_path):
    pdf_path = _create_text_resume_pdf(tmp_path / "priya_resume.pdf")
    bundle = resume_parser_service.parse_pdf(pdf_path)

    data = bundle.structured_data
    assert data["name"] == "Priya Nair"
    assert data["email"] == "priya.nair@example.com"
    assert "555-310-8899" in data["phone"]
    assert "python" in data["skills"]
    assert "fastapi" in data["skills"]
    assert "spacy" in data["skills"]
    assert "pymupdf" in data["skills"]
    assert any("M.S. in Computer Science" in ed for ed in data["education"])
    assert any("LexiAI" in exp for exp in data["experience"])
    assert any("IntelliHire Resume Ranker" in proj for proj in data["projects"])
    assert any("AWS Certified Solutions Architect" in cert for cert in data["certifications"])


def test_resume_upload_and_direct_parse_endpoints(client, tmp_path):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "priya.cand@example.com",
            "password": "StrongTestPassword!",
            "full_name": "Priya Nair",
        },
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    pdf_path = _create_text_resume_pdf(tmp_path / "priya_resume.pdf")
    pdf_bytes = pdf_path.read_bytes()

    # Direct stateless parse endpoint
    parse_res = client.post(
        "/api/v1/resumes/parse",
        headers=headers,
        files={"file": ("priya_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert parse_res.status_code == 200
    parsed = parse_res.json()
    assert parsed["name"] == "Priya Nair"
    assert parsed["email"] == "priya.nair@example.com"
    assert len(parsed["skills"]) >= 5
    assert len(parsed["education"]) >= 1
    assert len(parsed["experience"]) >= 1
    assert len(parsed["projects"]) >= 1
    assert len(parsed["certifications"]) >= 1

    # Persisted upload endpoint
    up_res = client.post(
        "/api/v1/resumes/upload?sync=true",
        headers=headers,
        files={"file": ("priya_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_res.status_code == 201
    stored = up_res.json()
    assert stored["parsing_status"] == "completed"
    assert stored["parsed_data"]["projects"] == parsed["projects"]
    assert stored["parsed_data"]["certifications"] == parsed["certifications"]

    # Reparse stored resume via /parse endpoint
    reparse_res = client.post(f"/api/v1/resumes/{stored['id']}/parse", headers=headers)
    assert reparse_res.status_code == 200
    assert reparse_res.json()["parsing_status"] == "completed"


def test_scanned_and_invalid_pdfs_handled_safely(client, tmp_path):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "scanner@example.com",
            "password": "StrongTestPassword!",
            "full_name": "Scanner Test",
        },
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    scanned_bytes = _create_scanned_image_pdf(tmp_path / "scanned.pdf").read_bytes()
    blank_bytes = _create_blank_pdf(tmp_path / "blank.pdf").read_bytes()

    # Direct parse rejects scanned PDF with meaningful message
    direct_scanned = client.post(
        "/api/v1/resumes/parse",
        headers=headers,
        files={"file": ("scanned.pdf", scanned_bytes, "application/pdf")},
    )
    assert direct_scanned.status_code == 422
    assert "Scanned PDF detected" in direct_scanned.json()["detail"]

    # Upload marks scanned PDF separately without fabricating candidate info
    up_scanned = client.post(
        "/api/v1/resumes/upload?sync=true",
        headers=headers,
        files={"file": ("scanned.pdf", scanned_bytes, "application/pdf")},
    )
    assert up_scanned.status_code == 201
    scanned_body = up_scanned.json()
    assert scanned_body["parsing_status"] == "scanned"
    assert scanned_body["parsed_data"] is None
    assert scanned_body["extracted_skills"] == []
    assert "Scanned PDF detected" in scanned_body["parsing_error"]

    # Blank textless PDF marks failed with meaningful message
    up_blank = client.post(
        "/api/v1/resumes/upload?sync=true",
        headers=headers,
        files={"file": ("blank.pdf", blank_bytes, "application/pdf")},
    )
    assert up_blank.status_code == 201
    assert up_blank.json()["parsing_status"] == "failed"
    assert up_blank.json()["parsed_data"] is None
    assert "No readable text" in up_blank.json()["parsing_error"]

    # Non-PDF or spoofed extension rejected at validation layer
    bad_ext = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("resume.txt", b"plain text", "text/plain")},
    )
    assert bad_ext.status_code == 400

    spoofed_pdf = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("fake.pdf", b"NOT_A_PDF_HEADER", "application/pdf")},
    )
    assert spoofed_pdf.status_code == 400
