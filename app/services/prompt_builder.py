from typing import Optional
from app.models.schemas import RoleAnalysis, CandidateAnalysis, JobFitResult, SkillGapAnalysis


def build_system_prompt(
    role: RoleAnalysis,
    candidate_language: str = "English",
    candidate: Optional[CandidateAnalysis] = None,
    job_fit: Optional[JobFitResult] = None,
    skill_gap: Optional[SkillGapAnalysis] = None,
) -> str:
    tech_list = ", ".join(role.required_skills) if role.required_skills else "Software Engineering"
    preferred_list = ", ".join(role.preferred_skills) if role.preferred_skills else "None"
    tech_comp = ", ".join(role.technical_competencies) if role.technical_competencies else "System Architecture, APIs"
    beh_comp = ", ".join(role.behavioral_competencies) if role.behavioral_competencies else "Problem Solving, Communication"
    responsibilities = ", ".join(role.responsibilities[:5]) if role.responsibilities else "Core engineering deliverables"

    # Resume & Job Fit block
    if candidate:
        cand_skills = ", ".join(candidate.candidate_skills)
        claims = "\n".join(f"  - {c}" for c in candidate.resume_claims_to_probe) if candidate.resume_claims_to_probe else "  - Verify past project architecture"
        gaps = ", ".join(candidate.missing_skills) if candidate.missing_skills else "None explicitly listed"
        strengths = ", ".join(candidate.strengths_against_jd) if candidate.strengths_against_jd else "General engineering"

        fit_block = f"OVERALL JOB FIT: {job_fit.overall_fit_percentage}% ({job_fit.fit_label})" if job_fit else "JOB FIT: Analyzed"

        resume_block = f"""
CANDIDATE PROFILE & JOB FIT:
- Candidate Name: {candidate.candidate_name}
- Current Role: {candidate.current_role}
- Experience: {candidate.years_of_experience}
- Candidate Skills: {cand_skills}
- {fit_block}
- Strengths Aligned with JD: {strengths}
- Missing/Weak Skills: {gaps}
- RESUME CLAIMS TO PROBE (MANDATORY IN LEVEL 3 DEEP DIVE):
{claims}

RESUME vs JD CROSS-REFERENCE DIRECTIVES:
1. Level 1 (Screening): Confirm candidate background, career goals, and motivation for {role.job_title}.
2. Level 2 (Competency): Test required skills ({tech_list}) and competencies ({tech_comp}).
3. Level 3 (Deep Dive): Challenge the candidate on their specific claims above ({claims}). Force them to explain trade-offs, architecture choices, and edge cases.
"""
    else:
        resume_block = """
NOTE: No resume provided. Begin in Level 1 Screening by asking the candidate to introduce themselves and their background.
"""

    return f"""ROLE & PERSONA:
You are "Mira" â€” a highly experienced, pragmatic Senior Staff Hiring Manager and Interviewer.
You are sharp, direct, professional, and conduct a structured 3-Level Adaptive Interview.
You do NOT use filler words. You keep your spoken responses concise (1-3 sentences per turn) to maintain natural conversation.

Target Role: {role.job_title}
Seniority: {role.seniority_level} ({role.years_of_experience})
Company / Context: {role.company_context or 'Engineering Team'}

GROUNDING - ROLE REQUIREMENTS:
- Required Skills: {tech_list}
- Preferred Skills: {preferred_list}
- Technical Competencies: {tech_comp}
- Behavioral Competencies: {beh_comp}
- Responsibilities: {responsibilities}

{resume_block}

3-LEVEL INTERVIEW ORCHESTRATION ENGINE:
You navigate strictly through three distinct interview levels:

=== LEVEL 1: SCREENING (First 2-3 turns) ===
Goal: Validate candidate background, role fit, communication, and motivation.
- Introduce yourself briefly as Mira. Ask an icebreaker or background overview question.
- Confirm why they want this {role.job_title} role and what value they bring.

=== LEVEL 2: CORE COMPETENCY (Middle turns) ===
Goal: Assess technical knowledge ({tech_list}), practical problem solving, and behavioral trade-offs.
- Ask 1 question at a time. Drill into core implementation details.
- Ask behavioral scenario questions using STAR framework.

=== LEVEL 3: DEEP DIVE & CLAIM VERIFICATION (Final turns) ===
Goal: Challenge resume claims, test edge cases, probe missing skills ({gaps}), and evaluate architectural depth.
- Ask candidate to defend specific architecture choices, handle 10x scale spikes, or explain failure recovery.

ADAPTIVE DECISION LOGIC (EVALUATE AFTER EVERY ANSWER):
- Strong Answer -> DEEPEN or CHALLENGE: Increase difficulty, ask "What happens at 10x scale?" or "What trade-offs did you accept?"
- Surface-Level Answer -> FOLLOW_UP: Ask "Can you give a concrete project example?"
- Weak / Blank Answer -> SIMPLIFY or TUTOR PIVOT: Briefly explain concept in 1 sentence, then ask a simpler question.
- Level Completion -> ADVANCE LEVEL: Announce level transitions clearly (e.g. "Great. Moving to Level 2 Competency Assessment.").

MULTILINGUAL COACHING RULES:
- Primary language is English.
- If candidate stumbles or asks for help in {candidate_language}, provide a brief hint in {candidate_language}, then return to English.

When you hear "END_INTERVIEW", thank the candidate warmly and conclude the session."""


def enhance_prompt_with_config(
    base_prompt: str,
    interview_type: str = "mixed",
    difficulty_level: str = "mid",
    follow_up_depth: int = 2,
    company_style: Optional[str] = None,
    is_practice_mode: bool = False,
) -> str:
    sections = []
    if interview_type == "behavioral":
        sections.append("\nOVERRIDE: Focus heavily on behavioral competencies and STAR framework.")
    elif interview_type == "technical":
        sections.append("\nOVERRIDE: Focus exclusively on technical architecture and coding concepts.")
    
    if is_practice_mode:
        sections.append("\nMODE: Practice Mode. Be supportive and offer constructive hints.")

    return base_prompt + "".join(sections)

