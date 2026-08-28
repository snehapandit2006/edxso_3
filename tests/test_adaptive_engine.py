import pytest
from app.models.schemas import (
    RoleAnalysis, CandidateAnalysis, JobFitResult, AdaptiveState
)
from app.services.jd_service import parse_job_description
from app.services.resume_service import parse_resume
from app.services.job_fit_service import evaluate_job_fit
from app.services.interview_planner import create_interview_plan
from app.services.adaptive_engine import evaluate_turn
from app.services.readiness_service import compute_competency_scorecard, compute_readiness_assessment, generate_preparation_gaps
from app.services.longitudinal_service import compute_longitudinal_comparison, HistoricalSessionSummary


@pytest.mark.asyncio
async def test_jd_parsing_fallback():
    jd_text = """
    Job Title: Senior Backend Engineer
    Company: Acme Tech
    Experience: 5+ years
    Required Skills: Python, FastAPI, PostgreSQL, Distributed Systems
    Responsibilities:
    - Design scalable microservices
    - Build real-time streaming pipelines
    """
    role = await parse_job_description(jd_text)
    assert role.job_title is not None
    assert "Python" in role.required_skills or len(role.required_skills) > 0
    assert len(role.responsibilities) > 0


@pytest.mark.asyncio
async def test_job_fit_engine():
    role = RoleAnalysis(
        job_title="Senior Backend Engineer",
        seniority_level="Senior",
        years_of_experience="5+ years",
        required_skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
        preferred_skills=["Kubernetes", "Redis"],
        technical_competencies=["Distributed Systems", "API Design"],
        behavioral_competencies=["Leadership"],
        responsibilities=["Build microservices"],
        important_keywords=["Python"],
        important_concepts=["REST"],
        qualifications_requirements=["CS Degree"],
        domain="Backend Engineering",
        company_context="Acme"
    )

    candidate = CandidateAnalysis(
        candidate_name="Alice Smith",
        current_role="Backend Developer",
        years_of_experience="4 years",
        candidate_skills=["Python", "FastAPI", "PostgreSQL", "Git"],
        strengths_against_jd=["Python", "FastAPI"],
        missing_skills=["Docker", "Kubernetes"],
        resume_claims_to_probe=["Led migration of monolithic database to PostgreSQL microservices"],
        experience_summary="4 years building Python APIs"
    )

    fit = await evaluate_job_fit(role, candidate)
    assert 0 <= fit.overall_fit_percentage <= 100
    assert isinstance(fit.fit_label, str) and len(fit.fit_label) > 0
    assert fit.technical_match_score > 0


@pytest.mark.asyncio
async def test_3_level_interview_planner():
    role = RoleAnalysis(
        job_title="Full Stack AI Engineer",
        seniority_level="Mid-Level",
        years_of_experience="3 years",
        required_skills=["Python", "React", "LLMs"],
        preferred_skills=["TypeScript"],
        technical_competencies=["System Architecture"],
        behavioral_competencies=["Communication"],
        responsibilities=["Develop AI applications"],
        important_keywords=["LLMs"],
        important_concepts=["RAG"],
        qualifications_requirements=["B.S."],
        domain="AI Development",
        company_context="Startup"
    )

    plan = await create_interview_plan(role)
    assert len(plan.levels) == 3
    assert plan.levels[0].level == 1
    assert plan.levels[1].level == 2
    assert plan.levels[2].level == 3


@pytest.mark.asyncio
async def test_adaptive_state_machine_transitions():
    state = AdaptiveState(current_level=1, current_difficulty="medium", turns_in_current_level=2)
    role = RoleAnalysis(
        job_title="Software Engineer",
        seniority_level="Mid",
        years_of_experience="2 years",
        required_skills=["Python"],
        preferred_skills=[],
        technical_competencies=["CS"],
        behavioral_competencies=["Communication"],
        responsibilities=["Coding"],
        important_keywords=["Python"],
        important_concepts=["OOP"],
        qualifications_requirements=["Degree"],
        domain="Software",
        company_context="Tech"
    )

    turn_eval, new_state = await evaluate_turn(
        question_text="Tell me about your Python background.",
        candidate_answer="I have built asynchronous microservices using FastAPI, Redis, and Celery processing 10k requests per minute with structured logging and error handling.",
        competency="Technical Knowledge",
        level=1,
        state=state,
        role=role
    )

    assert turn_eval.rubric_score > 0
    assert turn_eval.decision in [
        "FOLLOW_UP", "DEEPEN", "SIMPLIFY", "CHALLENGE",
        "SWITCH_COMPETENCY", "ADVANCE_LEVEL", "END_INTERVIEW"
    ]
    # Because turns_in_current_level was 2, it should advance level from 1 to 2!
    assert new_state.current_level == 2


@pytest.mark.asyncio
async def test_readiness_and_longitudinal_services():
    scorecard = compute_competency_scorecard([])
    assert len(scorecard) >= 7

    readiness = compute_readiness_assessment(85, scorecard, [])
    assert readiness.readiness_status == "STRONG_CANDIDATE"
    assert readiness.status_icon == "🟢"

    session1 = HistoricalSessionSummary(
        interview_id="1", session_id="s1", date="2026-08-01", job_title="Engineer",
        overall_score=60, job_fit_score=65, readiness_status="NEEDS_PREPARATION",
        competency_scores={"Technical Knowledge": 60, "Communication": 65}
    )
    session2 = HistoricalSessionSummary(
        interview_id="2", session_id="s2", date="2026-08-15", job_title="Engineer",
        overall_score=82, job_fit_score=85, readiness_status="INTERVIEW_READY",
        competency_scores={"Technical Knowledge": 80, "Communication": 85}
    )

    comparison = compute_longitudinal_comparison("cand1", [session1, session2])
    assert comparison.total_interviews == 2
    assert len(comparison.improved_competencies) > 0
