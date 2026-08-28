import json
import logging
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.schemas import (
    ReportRequest, ComprehensiveReport, RoleAnalysis, CandidateAnalysis, JobFitResult,
    TurnEvaluateRequest, TurnEvaluation, AdaptiveState, LongitudinalComparison, HistoricalSessionSummary
)
from app.models.db_models import Interview, InterviewReportDB, TurnEvaluationDB
from app.services.report_service import (
    generate_comprehensive_report, save_report, save_report_to_db
)
from app.services.adaptive_engine import evaluate_turn
from app.services.longitudinal_service import compute_longitudinal_comparison

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/report")
@router.post("/api/report")
async def create_report_endpoint(request: ReportRequest, db: AsyncSession = Depends(get_db)):
    try:
        interview_db_id = getattr(request, 'interview_db_id', None)
        interview: Optional[Interview] = None

        if interview_db_id:
            result = await db.execute(select(Interview).where(Interview.id == interview_db_id))
            interview = result.scalar_one_or_none()
        elif request.session_id:
            result = await db.execute(select(Interview).where(Interview.session_id == request.session_id))
            interview = result.scalar_one_or_none()

        role: Optional[RoleAnalysis] = None
        candidate: Optional[CandidateAnalysis] = None
        job_fit: Optional[JobFitResult] = None
        turn_evals: List[TurnEvaluation] = []

        if interview:
            if interview.role_analysis_json:
                role = RoleAnalysis.model_validate(interview.role_analysis_json)
            elif interview.skills_json:
                role = RoleAnalysis.model_validate(interview.skills_json)
            
            if interview.candidate_analysis_json:
                candidate = CandidateAnalysis.model_validate(interview.candidate_analysis_json)
            if interview.job_fit_json:
                job_fit = JobFitResult.model_validate(interview.job_fit_json)

            # Load turn evaluations from DB
            result_turns = await db.execute(
                select(TurnEvaluationDB)
                .where(TurnEvaluationDB.interview_id == interview.id)
                .order_by(TurnEvaluationDB.timestamp)
            )
            turns_db = result_turns.scalars().all()
            for tdb in turns_db:
                turn_evals.append(TurnEvaluation(
                    turn_id=tdb.id,
                    interview_id=tdb.interview_id,
                    level=tdb.level,
                    competency=tdb.competency,
                    question_text=tdb.question_text,
                    candidate_answer=tdb.candidate_answer,
                    relevance_score=tdb.relevance_score or 75,
                    correctness_score=tdb.correctness_score or 75,
                    depth_score=tdb.depth_score or 75,
                    reasoning_score=tdb.reasoning_score or 75,
                    communication_score=tdb.communication_score or 75,
                    evidence_score=tdb.evidence_score or 75,
                    confidence_score=tdb.confidence_score or 75,
                    rubric_score=tdb.rubric_score,
                    strengths=tdb.strengths_json or [],
                    weaknesses=tdb.weaknesses_json or [],
                    what_was_good=tdb.what_was_good or "",
                    what_could_be_better=tdb.what_could_be_better or "",
                    ideal_direction=tdb.ideal_direction or "",
                    decision=tdb.decision,
                    decision_rationale=tdb.decision_rationale or "",
                    next_action_prompt=tdb.next_action_prompt or "",
                    new_difficulty=tdb.new_difficulty or "medium"
                ))

        if not role and request.skills_json:
            try:
                role = RoleAnalysis.model_validate_json(request.skills_json)
            except Exception:
                pass

        if not role:
            role = RoleAnalysis(
                job_title="Software Engineer",
                seniority_level="Mid-Level",
                years_of_experience="1-3 years",
                required_skills=["Python", "System Design"],
                preferred_skills=[],
                technical_competencies=["Software Engineering"],
                behavioral_competencies=["Problem Solving"],
                responsibilities=["Develop backend services"],
                important_keywords=["Python", "FastAPI"],
                important_concepts=["REST APIs"],
                qualifications_requirements=["CS Degree"],
                domain="Software Development",
                company_context="Engineering team"
            )

        report = await generate_comprehensive_report(
            session_id=request.session_id,
            summary_text=request.summary_text or "",
            role=role,
            candidate=candidate,
            job_fit=job_fit,
            turn_evaluations=turn_evals,
            interview_db_id=interview.id if interview else None
        )

        location = await save_report(report)
        await save_report_to_db(db, report, interview.id if interview else None)

        return {
            "report": report.model_dump(),
            "storage_location": location,
            "share_token": report.share_token
        }
    except Exception as e:
        logger.error(f"Error creating report: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/report/{session_or_interview_id}")
async def get_report_by_id(session_or_interview_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(InterviewReportDB).where(
            (InterviewReportDB.session_id == session_or_interview_id) |
            (InterviewReportDB.interview_id == session_or_interview_id)
        )
    )
    report_db = result.scalar_one_or_none()
    if not report_db:
        raise HTTPException(status_code=404, detail="Report not found")

    return report_db.report_json


@router.post("/api/evaluate-turn")
async def evaluate_turn_endpoint(req: TurnEvaluateRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Interview).where(Interview.id == req.interview_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    role = RoleAnalysis.model_validate(interview.role_analysis_json) if interview.role_analysis_json else None
    candidate = CandidateAnalysis.model_validate(interview.candidate_analysis_json) if interview.candidate_analysis_json else None

    raw_state = interview.adaptive_state_json or {}
    state = AdaptiveState(
        current_level=interview.current_level or 1,
        current_difficulty=interview.current_difficulty or "medium",
        turns_in_current_level=raw_state.get("turns_in_current_level", 0),
        total_turns=raw_state.get("total_turns", 0)
    )

    turn_eval, new_state = await evaluate_turn(
        question_text=req.question_text,
        candidate_answer=req.candidate_answer,
        competency=req.competency,
        level=req.level,
        state=state,
        role=role,
        candidate=candidate
    )

    # Persist turn evaluation to DB
    tdb = TurnEvaluationDB(
        interview_id=req.interview_id,
        level=req.level,
        competency=req.competency,
        question_text=req.question_text,
        candidate_answer=req.candidate_answer,
        rubric_score=turn_eval.rubric_score,
        relevance_score=turn_eval.relevance_score,
        correctness_score=turn_eval.correctness_score,
        depth_score=turn_eval.depth_score,
        reasoning_score=turn_eval.reasoning_score,
        communication_score=turn_eval.communication_score,
        evidence_score=turn_eval.evidence_score,
        confidence_score=turn_eval.confidence_score,
        strengths_json=turn_eval.strengths,
        weaknesses_json=turn_eval.weaknesses,
        what_was_good=turn_eval.what_was_good,
        what_could_be_better=turn_eval.what_could_be_better,
        ideal_direction=turn_eval.ideal_direction,
        decision=turn_eval.decision,
        decision_rationale=turn_eval.decision_rationale,
        next_action_prompt=turn_eval.next_action_prompt,
        new_difficulty=turn_eval.new_difficulty
    )
    db.add(tdb)

    # Update interview current state
    interview.current_level = new_state.current_level
    interview.current_difficulty = new_state.current_difficulty
    interview.adaptive_state_json = new_state.model_dump()
    await db.commit()

    return {
        "turn_evaluation": turn_eval.model_dump(),
        "updated_state": new_state.model_dump()
    }


@router.get("/api/history/longitudinal")
async def get_longitudinal_history(candidate_id: str = Query("default"), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(InterviewReportDB)
        .order_by(InterviewReportDB.timestamp.asc())
    )
    reports_db = result.scalars().all()

    historical_sessions: List[HistoricalSessionSummary] = []
    for r in reports_db:
        comp_dict = {}
        if r.competency_scores_json:
            for cs in r.competency_scores_json:
                comp_dict[cs.get("name")] = cs.get("score", 50)
        
        readiness_status = "INTERVIEW_READY"
        if r.readiness_json:
            readiness_status = r.readiness_json.get("readiness_status", "INTERVIEW_READY")

        historical_sessions.append(HistoricalSessionSummary(
            interview_id=r.interview_id or r.id,
            session_id=r.session_id,
            date=r.timestamp.isoformat() if r.timestamp else "2026-08-28",
            job_title=r.report_json.get("job_title", "Software Engineer") if r.report_json else "Software Engineer",
            overall_score=r.overall_score or 75,
            job_fit_score=r.job_fit_score or 75,
            readiness_status=readiness_status,
            competency_scores=comp_dict
        ))

    comparison = compute_longitudinal_comparison(candidate_id, historical_sessions)
    return comparison.model_dump()
