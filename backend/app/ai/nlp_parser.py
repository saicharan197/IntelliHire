from functools import lru_cache
import re
from typing import Any

import spacy
from spacy.language import Language

from app.core.config import get_settings

SKILL_TAXONOMY: dict[str, list[str]] = {
    "python": ["python", "python3"],
    "fastapi": ["fastapi"],
    "django": ["django"],
    "flask": ["flask"],
    "javascript": ["javascript", "js", "es6"],
    "typescript": ["typescript", "ts"],
    "react": ["react", "react.js", "reactjs"],
    "next.js": ["next.js", "nextjs"],
    "node.js": ["node.js", "nodejs", "node"],
    "tailwind css": ["tailwind", "tailwind css", "tailwindcss"],
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "sql": ["sql"],
    "postgresql": ["postgresql", "postgres", "psql"],
    "mysql": ["mysql"],
    "mongodb": ["mongodb", "mongo"],
    "redis": ["redis"],
    "sqlalchemy": ["sqlalchemy"],
    "alembic": ["alembic"],
    "docker": ["docker", "containers"],
    "kubernetes": ["kubernetes", "k8s"],
    "aws": ["aws", "amazon web services", "ec2", "s3", "lambda"],
    "gcp": ["gcp", "google cloud"],
    "azure": ["azure"],
    "git": ["git", "github", "gitlab"],
    "ci/cd": ["ci/cd", "github actions", "jenkins"],
    "rest api": ["rest", "rest api", "restful"],
    "graphql": ["graphql"],
    "jwt": ["jwt", "json web token", "oauth", "oauth2"],
    "machine learning": ["machine learning", "ml"],
    "deep learning": ["deep learning", "dl"],
    "nlp": ["nlp", "natural language processing"],
    "spacy": ["spacy"],
    "sentence transformers": ["sentence transformers", "sentence-transformers"],
    "pytorch": ["pytorch", "torch"],
    "tensorflow": ["tensorflow"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "pymupdf": ["pymupdf", "fitz"],
    "java": ["java", "spring", "spring boot"],
    "c++": ["c++"],
    "go": ["golang", "go"],
    "agile": ["agile", "scrum", "kanban"],
    "leadership": ["leadership", "mentoring", "team lead"],
    "communication": ["communication", "stakeholder management"],
}

DEGREE_PATTERN = re.compile(
    r"\b(ph\.?d|doctorate|m\.?tech|m\.?s\.?|m\.?sc|mba|master(?:'s)?|b\.?tech|b\.?e\.?|b\.?s\.?|b\.?sc|bachelor(?:'s)?)\b[^\n]{0,80}",
    re.IGNORECASE,
)
CERT_PATTERN = re.compile(
    r"\b(?:aws certified|google cloud certified|microsoft certified|azure|cka|ckad|cissp|pmp|oracle certified|comptia|certified scrum master|terraform associate)[^\n]{0,70}",
    re.IGNORECASE,
)
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_PATTERN = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")
URL_PATTERN = re.compile(r"https?://[^\s,)>]+", re.IGNORECASE)
EXPLICIT_YEARS_PATTERN = re.compile(
    r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)?", re.IGNORECASE
)
DATE_RANGE_PATTERN = re.compile(
    r"\b(20\d{2}|19\d{2})\s*[-–—to]+\s*(20\d{2}|present|current|now)\b", re.IGNORECASE
)

SECTION_HEADERS: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "profile", "objective", "about me", "career summary"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tech stack"),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment history",
        "work history",
    ),
    "education": ("education", "academic background", "qualifications", "academic qualifications"),
    "projects": ("projects", "key projects", "personal projects", "selected projects"),
    "certifications": ("certifications", "certificates", "licenses & certifications", "licenses"),
}


@lru_cache(maxsize=1)
def get_nlp() -> Language:
    settings = get_settings()
    try:
        nlp = spacy.load(settings.SPACY_MODEL)
    except OSError:
        nlp = spacy.blank("en")
        if "sentencizer" not in nlp.pipe_names:
            nlp.add_pipe("sentencizer")

    if "skill_ruler" not in nlp.pipe_names:
        ruler = nlp.add_pipe("entity_ruler", name="skill_ruler")
        patterns = []
        for canonical, aliases in SKILL_TAXONOMY.items():
            for alias in aliases:
                tokens = alias.split()
                patterns.append(
                    {
                        "label": "SKILL",
                        "id": canonical,
                        "pattern": [{"LOWER": tok} for tok in tokens],
                    }
                )
        ruler.add_patterns(patterns)

    return nlp


def normalize_skill(skill: str) -> str:
    cleaned = skill.strip().lower()
    for canonical, aliases in SKILL_TAXONOMY.items():
        if cleaned == canonical or cleaned in aliases:
            return canonical
    return cleaned


def _split_sections(raw_text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        cleaned_heading = re.sub(r"[:\-–—]+$", "", line).strip().lower()
        matched_section = None
        if len(cleaned_heading) <= 40:
            for sec_name, aliases in SECTION_HEADERS.items():
                if cleaned_heading in aliases:
                    matched_section = sec_name
                    break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)

    return sections


def _extract_name(raw_text: str, sections: dict[str, list[str]], nlp: Language) -> str:
    header_lines = sections.get("header") or [l.strip() for l in raw_text.splitlines() if l.strip()][:5]

    for line in header_lines[:5]:
        if EMAIL_PATTERN.search(line) or PHONE_PATTERN.search(line) or URL_PATTERN.search(line):
            continue
        left = re.split(r"\s[-–—|]\s", line)[0].strip()
        line_doc = nlp(left)
        for ent in line_doc.ents:
            if ent.label_ == "PERSON":
                candidate = ent.text.splitlines()[0].strip()
                if 2 <= len(candidate.split()) <= 4 and "@" not in candidate:
                    return candidate

    for line in header_lines[:4]:
        if EMAIL_PATTERN.search(line) or PHONE_PATTERN.search(line) or URL_PATTERN.search(line):
            continue
        left = re.split(r"\s[-–—|]\s", line)[0].strip()
        words = left.split()
        if 1 < len(words) <= 4 and all(re.match(r"^[A-Za-z.'-]+$", w) for w in words):
            return left

    return ""


def _extract_skills(text: str, doc: spacy.tokens.Doc) -> list[str]:
    found: set[str] = set()

    for ent in doc.ents:
        if ent.label_ == "SKILL":
            found.add(ent.ent_id_ or normalize_skill(ent.text))

    lowered = text.lower()
    for canonical, aliases in SKILL_TAXONOMY.items():
        for alias in aliases:
            escaped = re.escape(alias)
            if re.search(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", lowered):
                found.add(canonical)
                break

    return sorted(found)


def extract_skills_from_text(text: str) -> list[str]:
    nlp = get_nlp()
    return _extract_skills(text, nlp(text[:100_000]))


def _clean_bullet_items(lines: list[str], limit: int = 12) -> list[str]:
    items: list[str] = []
    for line in lines:
        cleaned = re.sub(r"^[•\-*▪◦]+\s*", "", line).strip()
        if len(cleaned) >= 3 and cleaned not in items:
            items.append(cleaned)
        if len(items) >= limit:
            break
    return items


def _extract_education(raw_text: str, sections: dict[str, list[str]]) -> list[str]:
    sec_lines = _clean_bullet_items(sections.get("education", []), limit=8)
    regex_hits = [m.group(0).strip() for m in DEGREE_PATTERN.finditer(raw_text)]
    combined: list[str] = []
    for item in sec_lines + regex_hits:
        if item not in combined and not any(item.lower() in existing.lower() for existing in combined):
            combined.append(item)
    return combined[:8]


def _extract_experience(raw_text: str, sections: dict[str, list[str]]) -> list[str]:
    sec_lines = _clean_bullet_items(sections.get("experience", []), limit=12)
    if sec_lines:
        return sec_lines

    fallback_lines: list[str] = []
    for line in raw_text.splitlines():
        s = line.strip()
        if DATE_RANGE_PATTERN.search(s) or EXPLICIT_YEARS_PATTERN.search(s):
            if s not in fallback_lines:
                fallback_lines.append(s)
    return fallback_lines[:8]


def _extract_projects(sections: dict[str, list[str]]) -> list[str]:
    return _clean_bullet_items(sections.get("projects", []), limit=10)


def _extract_certifications(raw_text: str, sections: dict[str, list[str]]) -> list[str]:
    sec_lines = _clean_bullet_items(sections.get("certifications", []), limit=8)
    regex_hits = [m.group(0).strip() for m in CERT_PATTERN.finditer(raw_text)]
    combined: list[str] = []
    for item in sec_lines + regex_hits:
        if item not in combined:
            combined.append(item)
    return combined[:8]


def _estimate_experience_years(text: str) -> float:
    explicit_matches = [float(m.group(1)) for m in EXPLICIT_YEARS_PATTERN.finditer(text)]
    explicit_max = max(explicit_matches) if explicit_matches else 0.0

    ranges: list[tuple[int, int]] = []
    current_year = 2026
    for match in DATE_RANGE_PATTERN.finditer(text):
        start_y = int(match.group(1))
        end_raw = match.group(2).lower()
        end_y = current_year if end_raw in {"present", "current", "now"} else int(end_raw)
        if 1980 <= start_y <= end_y <= current_year + 1:
            ranges.append((start_y, end_y))

    span_years = 0.0
    if ranges:
        ranges.sort()
        merged: list[list[int]] = []
        for s, e in ranges:
            if not merged or s > merged[-1][1]:
                merged.append([s, e])
            else:
                merged[-1][1] = max(merged[-1][1], e)
        span_years = float(sum(max(1, e - s) for s, e in merged))

    return round(min(40.0, max(explicit_max, span_years)), 1)


def parse_resume_nlp(raw_text: str) -> dict[str, Any]:
    nlp = get_nlp()
    doc = nlp(raw_text[:100_000])
    sections = _split_sections(raw_text)

    name = _extract_name(raw_text, sections, nlp)
    skills = _extract_skills(raw_text, doc)
    emails = sorted(set(EMAIL_PATTERN.findall(raw_text)))
    phones = sorted(set(PHONE_PATTERN.findall(raw_text)))
    urls = sorted(set(URL_PATTERN.findall(raw_text)))
    education = _extract_education(raw_text, sections)
    experience = _extract_experience(raw_text, sections)
    projects = _extract_projects(sections)
    certifications = _extract_certifications(raw_text, sections)
    organizations = sorted(
        {ent.text.strip() for ent in doc.ents if ent.label_ == "ORG" and 2 <= len(ent.text.strip()) <= 50}
    )[:10]
    estimated_years = _estimate_experience_years(raw_text)

    first_lines = [line.strip() for line in raw_text.splitlines() if line.strip()][:3]
    summary_snippet = " ".join(first_lines)[:300]

    return {
        "name": name,
        "email": emails[0] if emails else "",
        "phone": phones[0] if phones else "",
        "skills": skills,
        "education": education,
        "experience": experience,
        "projects": projects,
        "certifications": certifications,
        "urls": urls[:5],
        "organizations": organizations,
        "estimated_experience_years": estimated_years,
        "summary_snippet": summary_snippet,
    }
