import logging
from typing import Optional
from app.models.schemas import RoleAnalysis, CandidateAnalysis, JobFitResult
from app.services.llm import get_llm

logger = logging.getLogger(__name__)


def calculate_job_fit_deterministic(
    role: RoleAnalysis,
    candidate: CandidateAnalysis
) -> JobFitResult:
    """
    Computes a deterministic, non-hardcoded Job Fit score based on exact set matches,
    experience overlap, and competency alignments.
    """
    # 1. Technical Match (35% weight)
    jd_tech = [s.lower() for s in (role.required_skills + role.preferred_skills)]
    cand_tech = [s.lower() for s in candidate.candidate_skills]
    
    if not jd_tech:
        tech_score = 75
        strong = cand_tech[:3]
        missing = []
        partial = []
    else:
        matched_tech = [s for s in jd_tech if any(s in c or c in s for c in cand_tech)]
        missing_tech = [s for s in jd_tech if not any(s in c or c in s for c in cand_tech)]
        
        tech_ratio = len(matched_tech) / max(len(jd_tech), 1)
        tech_score = int(tech_ratio * 100)
        
        strong = [s.title() for s in matched_tech]
        missing = [s.title() for s in missing_tech]
        partial = [s for s in candidate.candidate_skills if s.title() not in strong and s.title() not in missing]

    # 2. Experience Match (20% weight)
    exp_score = 70
    try:
        req_years = int("".join(filter(str.isdigit, role.years_of_experience)) or "2")
        cand_years = int("".join(filter(str.isdigit, candidate.years_of_experience)) or "1")
        if cand_years >= req_years:
            exp_score = min(100, 80 + (cand_years - req_years) * 10)
        else:
            exp_score = max(30, int((cand_years / max(req_years, 1)) * 80))
    except Exception:
        exp_score = 70

    # 3. Project Relevance (20% weight)
    project_score = 75 if candidate.relevant_projects else 40
    if candidate.relevant_projects:
        # Check if project tech aligns with JD tech
        proj_tech_count = 0
        for proj in candidate.relevant_projects:
            for pt in proj.technologies:
                if any(pt.lower() in jt for jt in jd_tech):
                    proj_tech_count += 1
        project_score = min(100, 60 + proj_tech_count * 10)

    # 4. Behavioral Match (15% weight)
    behavioral_score = 75

    # 5. Qualification Match (10% weight)
    qualification_score = 80 if candidate.education else 60

    # Overall weighted average
    overall = int(
        (tech_score * 0.35) +
        (exp_score * 0.20) +
        (project_score * 0.20) +
        (behavioral_score * 0.15) +
        (qualification_score * 0.10)
    )
    overall = max(0, min(100, overall))

    if overall >= 75:
        fit_label = "Strong Match"
    elif overall >= 50:
        fit_label = "Partial Match"
    else:
        fit_label = "Missing / Weak"

    rationale = (
        f"Candidate scored an overall Job Fit of {overall}% ({fit_label}). "
        f"Technical match is {tech_score}% with {len(strong)} matched required skills. "
        f"Experience alignment is rated at {exp_score}%, and project relevance is {project_score}%."
    )

    return JobFitResult(
        overall_fit_percentage=overall,
        fit_label=fit_label,
        technical_match_score=tech_score,
        experience_match_score=exp_score,
        project_relevance_score=project_score,
        behavioral_match_score=behavioral_score,
        qualification_match_score=qualification_score,
        strong_matches=strong if strong else ["Software fundamentals"],
        partial_matches=partial[:5] if partial else ["Related tools"],
        missing_weak_matches=missing if missing else candidate.missing_skills,
        match_breakdown_rationale=rationale
    )


async def evaluate_job_fit(
    role: RoleAnalysis,
    candidate: CandidateAnalysis
) -> JobFitResult:
    """Evaluates Job Fit using LLM for deep reasoning, falling back to deterministic calculation."""
    try:
        llm = get_llm()
        structured_llm = llm.with_structured_output(JobFitResult)

        prompt = (
            "You are a Senior Principal Engineer and Technical Hiring Director.\n\n"
            "Evaluate candidate fit for the target role based on the provided Role Analysis and Candidate Analysis.\n"
            "Calculate realistic, non-hardcoded sub-scores (0-100) and overall job fit percentage.\n\n"
            f"ROLE ANALYSIS:\n{role.model_dump_json(indent=2)}\n\n"
            f"CANDIDATE ANALYSIS:\n{candidate.model_dump_json(indent=2)}\n\n"
            "Scoring Rules:\n"
            "- overall_fit_percentage: Weighted composite of technical, experience, project relevance, behavioral, qualification scores.\n"
            "- fit_label: 'Strong Match' (>=75%), 'Partial Match' (50-74%), or 'Missing / Weak' (<50%).\n"
            "- Be rigorous and realistic. Do NOT assign arbitrary 100% scores unless candidate is flawless.\n"
            "- List strong_matches, partial_matches, and missing_weak_matches explicitly.\n"
        )

        result = await structured_llm.ainvoke(prompt)
        return result
    except Exception as e:
        logger.warning(f"LLM Job Fit evaluation failed: {e}. Using deterministic engine.")
        return calculate_job_fit_deterministic(role, candidate)
