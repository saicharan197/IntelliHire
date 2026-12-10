from dataclasses import dataclass
from functools import lru_cache
import re

from app.ai.embedder import compute_embedding, cosine_similarity
from app.ai.nlp_parser import DEGREE_PATTERN, extract_skills_from_text, normalize_skill
from app.core.config import get_settings


@dataclass
class MatchResult:
    ai_match_score: float
    semantic_similarity_score: float
    skill_match_score: float
    experience_score: float
    education_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    ai_summary: str


def build_job_embedding_text(
    title: str,
    department: str,
    description: str,
    required_skills: list[str],
    preferred_skills: list[str],
) -> str:
    req = ", ".join(required_skills or extract_skills_from_text(description))
    pref = ", ".join(preferred_skills)
    return (
        f"Role: {title}. Department: {department}. "
        f"Required Skills: {req}. Preferred Skills: {pref}."
    )


def build_resume_embedding_text(
    raw_text: str,
    extracted_skills: list[str],
    candidate_experience_years: float = 0.0,
    candidate_education: list[str] | None = None,
) -> str:
    skills_str = ", ".join(extracted_skills)
    return f"Skills: {skills_str}."


def _compute_skill_score(
    candidate_skills: list[str],
    required_skills: list[str],
    preferred_skills: list[str],
) -> tuple[float, list[str], list[str]]:
    cand_set = {normalize_skill(s) for s in candidate_skills if s.strip()}
    req_list = [normalize_skill(s) for s in required_skills if s.strip()]
    pref_list = [normalize_skill(s) for s in preferred_skills if s.strip()]

    req_set = set(req_list)
    pref_set = set(pref_list)

    matched_req = sorted(req_set & cand_set)
    matched_pref = sorted((pref_set - req_set) & cand_set)
    missing_req = sorted(req_set - cand_set)

    if not req_set and not pref_set:
        return 75.0, sorted(cand_set)[:10], []

    req_ratio = (len(matched_req) / len(req_set)) if req_set else 1.0
    pref_ratio = (len(matched_pref) / len(pref_set)) if pref_set else 1.0

    if req_set and pref_set:
        score = (0.80 * req_ratio + 0.20 * pref_ratio) * 100.0
    elif req_set:
        score = req_ratio * 100.0
    else:
        score = pref_ratio * 100.0

    matched = sorted(set(matched_req) | set(matched_pref))
    return round(score, 2), matched, missing_req


def _compute_experience_score(
    candidate_years: float,
    experience_min: float,
    experience_max: float,
) -> float:
    if experience_min <= 0 and candidate_years >= 0:
        return 100.0
    if candidate_years >= experience_min:
        if experience_max > 0 and candidate_years > experience_max + 5:
            return 90.0
        return 100.0
    ratio = max(0.0, candidate_years / max(experience_min, 0.5))
    return round(ratio * 100.0, 2)


def _degree_level(text: str) -> int:
    levels = (
        (5, r"\b(ph\.?d|doctorate|doctoral)\b"),
        (4, r"\b(master(?:'s)?|m\.?s\.?|m\.?sc|mba|m\.?tech)\b"),
        (3, r"\b(bachelor(?:'s)?|b\.?s\.?|b\.?sc|b\.?tech|b\.?e\.?)\b"),
        (2, r"\b(associate(?:'s)?|diploma)\b"),
    )
    return next((level for level, pattern in levels if re.search(pattern, text.lower())), 0)


def _compute_education_score(candidate_education: list[str], job_description: str) -> float:
    requirements = [match.group(0) for match in DEGREE_PATTERN.finditer(job_description)]
    required_levels = [_degree_level(requirement) for requirement in requirements]
    required_levels = [level for level in required_levels if level]
    if not required_levels:
        return 100.0
    if not candidate_education:
        return 0.0

    candidate_level = max((_degree_level(item) for item in candidate_education), default=0)
    required_level = min(required_levels)
    if candidate_level >= required_level:
        return 100.0
    return round(candidate_level / required_level * 100.0, 2)


@lru_cache(maxsize=4096)
def _safe_embedding(text: str) -> list[float]:
    return compute_embedding(text)


def evaluate_candidate_match(
    job_embedding: list[float] | None,
    job_text_fallback: str,
    required_skills: list[str],
    preferred_skills: list[str],
    experience_min: float,
    experience_max: float,
    resume_embedding: list[float] | None,
    resume_text_fallback: str,
    candidate_skills: list[str],
    candidate_experience_years: float,
    candidate_education: list[str] | None = None,
    job_description: str = "",
) -> MatchResult:
    effective_required_skills = required_skills or extract_skills_from_text(job_description)
    # Ignore stored legacy embeddings: earlier versions embedded unfiltered resume text.
    j_vec = _safe_embedding(job_text_fallback)
    safe_resume_text = build_resume_embedding_text(
        raw_text=resume_text_fallback,
        extracted_skills=candidate_skills,
        candidate_experience_years=candidate_experience_years,
        candidate_education=candidate_education,
    )
    r_vec = _safe_embedding(safe_resume_text)

    sim_0_1 = cosine_similarity(j_vec, r_vec)
    semantic_score = round(sim_0_1 * 100.0, 2)

    skill_score, matched_skills, missing_skills = _compute_skill_score(
        candidate_skills=candidate_skills,
        required_skills=effective_required_skills,
        preferred_skills=preferred_skills,
    )
    exp_score = _compute_experience_score(
        candidate_years=candidate_experience_years,
        experience_min=experience_min,
        experience_max=experience_max,
    )

    education_score = _compute_education_score(candidate_education or [], job_description)
    settings = get_settings()
    weights = {
        "semantic": settings.MATCH_WEIGHT_SEMANTIC,
        "skills": settings.MATCH_WEIGHT_SKILLS,
        "experience": settings.MATCH_WEIGHT_EXPERIENCE,
        "education": settings.MATCH_WEIGHT_EDUCATION,
    }
    total_weight = sum(weights.values())
    normalized_weights = {key: value / total_weight for key, value in weights.items()}

    composite = round(
        normalized_weights["semantic"] * semantic_score
        + normalized_weights["skills"] * skill_score
        + normalized_weights["experience"] * exp_score
        + normalized_weights["education"] * education_score,
        2,
    )

    strength_text = (
        f"Matched {len(matched_skills)} key skills ({', '.join(matched_skills[:5])})"
        if matched_skills
        else "Limited direct skill keyword overlap"
    )
    gap_text = (
        f"; missing {', '.join(missing_skills[:4])}"
        if missing_skills
        else "; covers all listed required skills"
    )
    exp_text = f". Experience: {exp_score:.1f}% ({candidate_experience_years:.1f} years; target {experience_min:.1f}-{experience_max:.1f})."
    education_text = f" Education: {education_score:.1f}%."
    component_text = (
        f" Components: semantic {semantic_score:.1f}%, skills {skill_score:.1f}%,"
        f" experience {exp_score:.1f}%, education {education_score:.1f}%."
    )
    weight_text = ", ".join(f"{key} {normalized_weights[key] * 100:.0f}%" for key in weights)
    summary = (
        f"Overall {composite:.1f}% match — {strength_text}{gap_text}{exp_text}"
        f"{education_text}{component_text} Weights: {weight_text}."
    )

    return MatchResult(
        ai_match_score=composite,
        semantic_similarity_score=semantic_score,
        skill_match_score=skill_score,
        experience_score=exp_score,
        education_score=education_score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        ai_summary=summary,
    )
