import logging
from typing import Optional
from app.services.llm import get_llm
from app.models.schemas import CandidateAnalysis, RoleAnalysis, CandidateProject

logger = logging.getLogger(__name__)


async def parse_resume(resume_text: str, role_analysis: Optional[RoleAnalysis] = None) -> CandidateAnalysis:
    """Extract structured Candidate Analysis and cross-reference against Role Analysis."""
    if not resume_text or len(resume_text.strip()) < 20:
        return _empty_candidate_analysis()

    try:
        llm = get_llm()
        structured_llm = llm.with_structured_output(CandidateAnalysis)

        jd_context = ""
        if role_analysis:
            jd_context = (
                f"\n\nTarget Job Context:\n"
                f"Role: {role_analysis.job_title}\n"
                f"Required Skills: {', '.join(role_analysis.required_skills)}\n"
                f"Competencies: {', '.join(role_analysis.technical_competencies)}\n"
            )

        prompt = (
            "You are an expert technical recruiter and resume auditor.\n\n"
            "Analyze the candidate's resume and extract structured information, identifying strengths, gaps, "
            "and specific claims that should be probed during an interview.\n\n"
            f"Resume Text:\n{resume_text}\n{jd_context}\n"
            "Rules:\n"
            "- candidate_skills: list of all technical, software, and domain skills found.\n"
            "- relevant_projects: extract title, description, and technologies for key projects.\n"
            "- strengths_against_jd: candidate strengths relevant to technical roles.\n"
            "- resume_claims_to_probe: specific high-impact claims (metrics, architecture choices, specific tech) that an interviewer should challenge during deep-dive.\n"
            "- weak_areas: areas with vague details, short duration, or missing evidence.\n"
            "- preparation_areas: topics the candidate should prepare before the interview.\n"
            "- Do not hallucinate. Extract strictly based on the text.\n"
        )

        result = await structured_llm.ainvoke(prompt)
        return result
    except Exception as e:
        logger.warning(f"Structured Resume parsing LLM failed: {e}. Using deterministic fallback parser.")
        return _fallback_resume_parse(resume_text, role_analysis)


def _empty_candidate_analysis() -> CandidateAnalysis:
    return CandidateAnalysis(
        candidate_name="Candidate",
        current_role="Applicant",
        years_of_experience="0-1 years",
        candidate_skills=["General Software Engineering"],
        relevant_experience=["Academic projects and self-guided learning"],
        relevant_projects=[],
        relevant_achievements=[],
        strengths_against_jd=["Eagerness to learn"],
        missing_skills=["Production experience"],
        weak_areas=["Unverified resume claims"],
        resume_claims_to_probe=["Past project architecture and technical choices"],
        preparation_areas=["Core computer science fundamentals"],
        education="Not specified",
        certifications=[]
    )


def _fallback_resume_parse(resume_text: str, role_analysis: Optional[RoleAnalysis] = None) -> CandidateAnalysis:
    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    candidate_name = lines[0] if lines and len(lines[0]) < 40 else "Candidate"

    keywords = ["Python", "JavaScript", "TypeScript", "React", "FastAPI", "Node.js", "Docker",
                "Kubernetes", "AWS", "GCP", "PostgreSQL", "MongoDB", "PyTorch", "RAG", "LLMs", "APIs", "SQL", "Git"]
    found_skills = [kw for kw in keywords if kw.lower() in resume_text.lower()]
    if not found_skills:
        found_skills = ["Software Development", "Problem Solving"]

    missing = []
    if role_analysis:
        for skill in role_analysis.required_skills:
            if skill.lower() not in resume_text.lower():
                missing.append(skill)

    return CandidateAnalysis(
        candidate_name=candidate_name,
        current_role="Software Engineer",
        years_of_experience="1-2 years",
        candidate_skills=found_skills,
        programming_languages=[s for s in found_skills if s in ["Python", "JavaScript", "TypeScript", "SQL"]],
        frameworks=[s for s in found_skills if s in ["React", "FastAPI", "Node.js", "PyTorch"]],
        tools=[s for s in found_skills if s in ["Docker", "Kubernetes", "Git"]],
        cloud_platforms=[s for s in found_skills if s in ["AWS", "GCP"]],
        databases=[s for s in found_skills if s in ["PostgreSQL", "MongoDB"]],
        relevant_experience=["Software engineering project work"],
        relevant_projects=[CandidateProject(title="Core Project", description="Demonstrated software project", technologies=found_skills[:3])],
        relevant_achievements=["Built functional application prototype"],
        strengths_against_jd=[f"Familiarity with {s}" for s in found_skills[:3]],
        missing_skills=missing if missing else ["Large-scale production deployments"],
        weak_areas=["System architecture at scale"],
        resume_claims_to_probe=[f"Practical experience with {found_skills[0]}" if found_skills else "Project implementation details"],
        preparation_areas=missing if missing else ["System design trade-offs"],
        education="Bachelor's Degree",
        certifications=[]
    )
