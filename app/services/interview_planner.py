import uuid
import logging
from typing import Optional
from app.models.schemas import (
    RoleAnalysis, CandidateAnalysis, JobFitResult,
    InterviewPlan, InterviewLevelPlan, QuestionTopicPlan
)
from app.services.llm import get_llm

logger = logging.getLogger(__name__)


def generate_default_interview_plan(
    role: RoleAnalysis,
    candidate: Optional[CandidateAnalysis] = None,
    job_fit: Optional[JobFitResult] = None
) -> InterviewPlan:
    """Generates a structured 3-level interview plan deterministically."""
    cand_name = candidate.candidate_name if candidate else "Candidate"
    tech_skills = role.required_skills if role.required_skills else ["Software Engineering"]

    # Level 1: Screening Topics
    l1_topics = [
        QuestionTopicPlan(
            topic="Background & Motivation",
            target_competency="Role Fit",
            difficulty="easy",
            question_purpose="Assess communication clarity, self-awareness, and motivation for the role",
            rubric_criteria="Clear concise summary of background, realistic career alignment with job requirements",
            possible_followups=["Why are you interested in this specific role?", "What key technical strength do you bring?"],
            initial_question=f"Welcome! To start off, walk me through your background and why you're interested in the {role.job_title} role."
        ),
        QuestionTopicPlan(
            topic="High-Level Experience Overview",
            target_competency="Communication",
            difficulty="easy",
            question_purpose="Verify candidate can summarize past technical work effectively",
            rubric_criteria="Articulates responsibilities and technologies used clearly without jargon overload",
            possible_followups=["What was the biggest technical challenge in your last project?"],
            initial_question="Can you give me a high-level overview of the most impactful software project you've worked on recently?"
        )
    ]

    # Level 2: Competency Topics
    l2_topics = []
    for skill in tech_skills[:3]:
        l2_topics.append(
            QuestionTopicPlan(
                topic=f"Core Skill: {skill}",
                target_competency="Technical Knowledge",
                difficulty="medium",
                question_purpose=f"Evaluate practical implementation depth and conceptual understanding of {skill}",
                rubric_criteria=f"Accurate technical explanation of {skill}, production best practices, and real-world usage",
                possible_followups=[f"How do you handle error management in {skill}?", f"What are common pitfalls when using {skill}?"],
                initial_question=f"Let's discuss your experience with {skill}. Can you explain how you've used it in production or project environments?"
            )
        )
    
    # Behavioral Competency
    l2_topics.append(
        QuestionTopicPlan(
            topic="Problem Solving & Trade-offs",
            target_competency="Problem Solving",
            difficulty="medium",
            question_purpose="Assess how candidate approaches complex engineering decisions and trade-offs",
            rubric_criteria="Structured STAR response, clear rationale for technical decisions made under constraints",
            possible_followups=["How did you measure the outcome?", "What would you do differently today?"],
            initial_question="Tell me about a time when you had to make a tough technical trade-off under tight deadlines."
        )
    )

    # Level 3: Deep Dive Topics
    claims_to_probe = candidate.resume_claims_to_probe if candidate and candidate.resume_claims_to_probe else [f"Deep dive into {tech_skills[0]} architecture"]
    missing_gaps = candidate.missing_skills if candidate and candidate.missing_skills else ["Scalability"]

    l3_topics = [
        QuestionTopicPlan(
            topic=f"Resume Claim Verification: {claims_to_probe[0]}",
            target_competency="Depth of Understanding",
            difficulty="hard",
            question_purpose="Verify real practical experience vs resume padding on key claims",
            rubric_criteria="Demonstrates deep architectural understanding, edge case awareness, and performance tuning",
            possible_followups=["Why did you choose that design over alternatives?", "How did you monitor performance?"],
            initial_question=f"Regarding your work on {claims_to_probe[0]}: walk me through the system architecture, data flow, and key trade-offs."
        ),
        QuestionTopicPlan(
            topic=f"Gap Assessment: {missing_gaps[0]}",
            target_competency="Technical Depth & Adaptability",
            difficulty="expert",
            question_purpose=f"Probe understanding and learning capacity around required skill gap: {missing_gaps[0]}",
            rubric_criteria="Strong technical reasoning, willingness to learn, structured approach to unblocking",
            possible_followups=["How would you test that under load?", "What edge cases might break your design?"],
            initial_question=f"The role requires {missing_gaps[0]}. If you were asked to design a system using {missing_gaps[0]} tomorrow, how would you approach it?"
        )
    ]

    levels = [
        InterviewLevelPlan(
            level=1,
            level_name="Screening",
            goal="Evaluate communication, motivation, background, and initial role alignment.",
            competencies=["Role Fit", "Communication"],
            question_topics=l1_topics
        ),
        InterviewLevelPlan(
            level=2,
            level_name="Competency",
            goal="Assess core technical skills, practical execution, problem solving, and behavioral alignment.",
            competencies=["Technical Knowledge", "Problem Solving", "Behavioral Fit"],
            question_topics=l2_topics
        ),
        InterviewLevelPlan(
            level=3,
            level_name="Deep Dive",
            goal="Challenge resume claims, probe weak/missing areas, test architectural depth and edge-case handling.",
            competencies=["Depth of Understanding", "System Architecture", "Adaptability"],
            question_topics=l3_topics
        )
    ]

    return InterviewPlan(
        plan_id=str(uuid.uuid4()),
        job_title=role.job_title,
        candidate_name=cand_name,
        overall_strategy=f"3-Level adaptive assessment targeting {role.job_title} competencies.",
        levels=levels
    )


async def create_interview_plan(
    role: RoleAnalysis,
    candidate: Optional[CandidateAnalysis] = None,
    job_fit: Optional[JobFitResult] = None
) -> InterviewPlan:
    """Generates an interview plan using LLM with deterministic fallback."""
    try:
        llm = get_llm()
        structured_llm = llm.with_structured_output(InterviewPlan)

        cand_info = candidate.model_dump_json(indent=2) if candidate else "No candidate resume available"
        fit_info = job_fit.model_dump_json(indent=2) if job_fit else "No job fit data available"

        prompt = (
            "You are an expert Lead Interview Architect.\n\n"
            "Create a personalized 3-Level Interview Plan for the target candidate and role.\n\n"
            f"ROLE ANALYSIS:\n{role.model_dump_json(indent=2)}\n\n"
            f"CANDIDATE ANALYSIS:\n{cand_info}\n\n"
            f"JOB FIT:\n{fit_info}\n\n"
            "Plan Structure Requirements:\n"
            "- Level 1: Screening (Role Fit, Background, Motivation, General Communication)\n"
            "- Level 2: Competency (Technical Knowledge, Core Skills, Problem Solving, Behavioral)\n"
            "- Level 3: Deep Dive (Probe Resume Claims, Test Edge Cases, Trade-offs, Weak Areas)\n"
            "- Specify exact question purpose, rubric criteria, and follow-up directions for each topic.\n"
        )

        result = await structured_llm.ainvoke(prompt)
        return result
    except Exception as e:
        logger.warning(f"LLM Interview Plan generation failed: {e}. Generating default 3-level plan.")
        return generate_default_interview_plan(role, candidate, job_fit)
