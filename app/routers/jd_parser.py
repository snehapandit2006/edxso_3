import asyncio
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.schemas import (
    ParseJDRequest, InterviewConfig, RoleAnalysis, CandidateAnalysis, JobFitResult, InterviewPlan
)
from app.models.db_models import Interview
from app.services.jd_service import parse_job_description
from app.services.resume_service import parse_resume
from app.services.job_fit_service import evaluate_job_fit
from app.services.interview_planner import create_interview_plan
from app.services.prompt_builder import build_system_prompt, enhance_prompt_with_config

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/parse-jd")
@router.post("/api/analyze")
async def parse_and_analyze(request: ParseJDRequest, db: AsyncSession = Depends(get_db)):
    if not request.job_description or len(request.job_description.strip()) < 20:
        raise HTTPException(status_code=400, detail="Job description text is too short")

    has_resume = bool(request.resume_text and len(request.resume_text.strip()) > 20)

    # 1. Parse Role Analysis
    role_analysis: RoleAnalysis = await parse_job_description(request.job_description)

    # 2. Parse Candidate Analysis
    candidate_analysis: Optional[CandidateAnalysis] = None
    if has_resume:
        candidate_analysis = await parse_resume(request.resume_text, role_analysis)

    # 3. Calculate Job Fit Engine results
    job_fit: Optional[JobFitResult] = None
    if candidate_analysis:
        job_fit = await evaluate_job_fit(role_analysis, candidate_analysis)

    # 4. Generate 3-Level Interview Plan
    interview_plan: InterviewPlan = await create_interview_plan(role_analysis, candidate_analysis, job_fit)

    # 5. Build System Prompt
    system_prompt = build_system_prompt(
        role=role_analysis,
        candidate_language=request.candidate_language,
        candidate=candidate_analysis,
        job_fit=job_fit,
    )

    config = getattr(request, 'config', None) or InterviewConfig()
    system_prompt = enhance_prompt_with_config(
        system_prompt,
        interview_type=config.interview_type,
        difficulty_level=config.difficulty_level,
        follow_up_depth=config.follow_up_depth,
        company_style=config.company_style,
        is_practice_mode=config.is_practice_mode,
    )

    # 6. Save Interview Record to DB
    interview = Interview(
        job_title=role_analysis.job_title,
        job_description_text=request.job_description,
        resume_text_used=request.resume_text if has_resume else None,
        skills_json=role_analysis.model_dump(),
        role_analysis_json=role_analysis.model_dump(),
        candidate_analysis_json=candidate_analysis.model_dump() if candidate_analysis else None,
        job_fit_json=job_fit.model_dump() if job_fit else None,
        interview_plan_json=interview_plan.model_dump(),
        adaptive_state_json={"current_level": 1, "turns_in_current_level": 0, "current_difficulty": config.difficulty_level},
        current_level=1,
        current_difficulty=config.difficulty_level,
        system_prompt=system_prompt,
        interview_type=config.interview_type,
        difficulty_level=config.difficulty_level,
        follow_up_depth=config.follow_up_depth,
        company_style=config.company_style,
        is_practice_mode=config.is_practice_mode,
        duration_minutes=config.duration_minutes,
        candidate_id=getattr(request, 'candidate_id', None),
    )
    db.add(interview)
    await db.commit()
    await db.refresh(interview)

    return {
        "role_analysis": role_analysis.model_dump(),
        "skills": role_analysis.model_dump(),  # Backward compatibility
        "candidate_analysis": candidate_analysis.model_dump() if candidate_analysis else None,
        "resume": candidate_analysis.model_dump() if candidate_analysis else None,  # Backward compatibility
        "job_fit": job_fit.model_dump() if job_fit else None,
        "interview_plan": interview_plan.model_dump(),
        "system_prompt": system_prompt,
        "interview_db_id": interview.id,
    }
