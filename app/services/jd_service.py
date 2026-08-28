import logging
from app.services.llm import get_llm
from app.models.schemas import RoleAnalysis

logger = logging.getLogger(__name__)


async def parse_job_description(jd_text: str) -> RoleAnalysis:
    """Extract comprehensive structured Role Analysis from Job Description text."""
    try:
        llm = get_llm()
        structured_llm = llm.with_structured_output(RoleAnalysis)

        prompt = (
            "You are an expert technical hiring manager and staff recruiter.\n\n"
            "Thoroughly analyze the Job Description provided below and extract structured role requirements.\n\n"
            f"Job Description:\n{jd_text}\n\n"
            "Requirements:\n"
            "- job_title: Specific job title\n"
            "- seniority_level: Intern, Junior, Mid, Senior, Lead, etc.\n"
            "- years_of_experience: Required experience string (e.g. 0-2 years, 3+ years)\n"
            "- required_skills: Mandatory technical skills\n"
            "- preferred_skills: Optional/bonus skills\n"
            "- technical_competencies: Key technical capabilities (e.g. RAG Pipeline Design, API Development, System Optimization)\n"
            "- behavioral_competencies: Key soft skills and behaviors (e.g. Problem Solving, Ownership, Communication, Adaptability)\n"
            "- responsibilities: Concise, actionable responsibilities\n"
            "- important_keywords: High-signal keywords\n"
            "- important_concepts: Core theoretical or domain concepts required\n"
            "- qualifications_requirements: Educational degree or certification requirements\n"
            "- domain: Industry domain (e.g. AI/ML, Cloud Infrastructure, Fullstack, Fintech)\n"
            "- company_context: Brief summary of what this company/team builds\n"
        )

        result = await structured_llm.ainvoke(prompt)
        return result
    except Exception as e:
        logger.warning(f"Structured JD parsing LLM failed: {e}. Using deterministic fallback parser.")
        return _fallback_jd_parse(jd_text)


def _fallback_jd_parse(jd_text: str) -> RoleAnalysis:
    """Fallback rule-based parser when LLM API is unavailable."""
    lines = [line.strip() for line in jd_text.splitlines() if line.strip()]
    first_line = lines[0] if lines else "Software Engineer"
    job_title = first_line if len(first_line) < 60 else "AI & Software Engineer"
    
    # Common tech keywords
    skills_found = []
    keywords = ["Python", "JavaScript", "TypeScript", "React", "FastAPI", "Node.js", "Docker", 
                "Kubernetes", "AWS", "GCP", "PostgreSQL", "MongoDB", "PyTorch", "RAG", "LLMs", "APIs", "SQL", "Git"]
    for kw in keywords:
        if kw.lower() in jd_text.lower():
            skills_found.append(kw)
    if not skills_found:
        skills_found = ["Software Engineering", "Problem Solving", "APIs"]

    return RoleAnalysis(
        job_title=job_title,
        seniority_level="Mid-Level",
        years_of_experience="1-3 years",
        required_skills=skills_found[:5],
        preferred_skills=skills_found[5:8] if len(skills_found) > 5 else ["System Architecture"],
        technical_competencies=["Software Development", "System Design", "API Integration"],
        behavioral_competencies=["Problem Solving", "Communication", "Team Collaboration"],
        responsibilities=lines[1:5] if len(lines) > 4 else ["Design and implement scalable software systems"],
        important_keywords=skills_found,
        important_concepts=["Data Structures", "Algorithms", "Clean Code"],
        qualifications_requirements=["Bachelor's degree in CS, STEM, or equivalent practical experience"],
        domain="Technology & Software",
        company_context="Innovating software platform focused on engineering excellence."
    )
