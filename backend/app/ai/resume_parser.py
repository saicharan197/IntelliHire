from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.ai.embedder import compute_embedding
from app.ai.nlp_parser import parse_resume_nlp
from app.ai.pdf_extractor import inspect_and_extract_pdf
from app.ai.ranker import build_resume_embedding_text


@dataclass
class ParsedResumeBundle:
    raw_text: str
    structured_data: dict[str, Any]
    extracted_skills: list[str]
    estimated_experience_years: float
    embedding: list[float]
    page_count: int


class ResumeParserService:
    """Modular AI service for extracting, structuring, and embedding PDF resumes."""

    def parse_pdf(self, file_path: str | Path) -> ParsedResumeBundle:
        extraction = inspect_and_extract_pdf(file_path)
        structured = parse_resume_nlp(extraction.text)
        skills = structured.get("skills", [])
        est_years = float(structured.get("estimated_experience_years", 0.0))
        embed_text = build_resume_embedding_text(extraction.text, skills)
        embedding = compute_embedding(embed_text)

        return ParsedResumeBundle(
            raw_text=extraction.text,
            structured_data=structured,
            extracted_skills=skills,
            estimated_experience_years=est_years,
            embedding=embedding,
            page_count=extraction.page_count,
        )


resume_parser_service = ResumeParserService()
