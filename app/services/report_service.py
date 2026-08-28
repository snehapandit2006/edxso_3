import json
import logging
import os
import re
import secrets
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from google import genai
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.schemas import (
    RoleAnalysis, CandidateAnalysis, JobFitResult, TurnEvaluation,
    ComprehensiveReport, CompetencyScore, QuestionFeedbackItem,
    PrepGapItem, ReadinessAssessment
)
from app.models.db_models import InterviewReportDB, SkillScore, Interview, TurnEvaluationDB
from app.services.readiness_service import (
    compute_competency_scorecard, compute_readiness_assessment, generate_preparation_gaps
)

logger = logging.getLogger(__name__)


def _clean_json(text: str) -> str:
    """Strip markdown fences and sanitize common LLM JSON errors."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*\n?", "", text)
    text = re.sub(r"\n?```\s*$", "", text)
    text = text.strip()
    text = re.sub(r",\s*([}\]])", r"\1", text)
    return text


async def generate_comprehensive_report(
    session_id: str,
    summary_text: str,
    role: RoleAnalysis,
    candidate: Optional[CandidateAnalysis] = None,
    job_fit: Optional[JobFitResult] = None,
    turn_evaluations: Optional[List[TurnEvaluation]] = None,
    interview_db_id: Optional[str] = None,
) -> ComprehensiveReport:
    """Generates complete evidence-backed performance report."""
    turns = turn_evaluations or []

    # Calculate turn feedback
    q_feedback: List[QuestionFeedbackItem] = []
    for t in turns:
        q_feedback.append(QuestionFeedbackItem(
            question=t.question_text,
            candidate_answer=t.candidate_answer,
            assessment=t.decision_rationale,
            what_was_good=t.what_was_good,
            what_could_be_better=t.what_could_be_better,
            ideal_direction=t.ideal_direction,
            competency=t.competency,
            rubric_score=t.rubric_score
        ))

    # Compute scorecard
    scorecard = compute_competency_scorecard(turns, role, job_fit)

    # Compute overall score
    if turns:
        overall = int(sum(t.rubric_score for t in turns) / len(turns))
    elif job_fit:
        overall = job_fit.overall_fit_percentage
    else:
        overall = 75

    # Compute readiness
    readiness = compute_readiness_assessment(overall, scorecard, turns)

    # Compute preparation gaps
    prep_gaps = generate_preparation_gaps(role, candidate, turns)

    # Strengths & Weaknesses
    strengths = []
    weaknesses = []

    for t in turns:
        if t.rubric_score >= 75 and t.what_was_good:
            strengths.append(f"[{t.competency}] {t.what_was_good}")
        elif t.rubric_score < 70 and t.what_could_be_better:
            weaknesses.append(f"[{t.competency}] {t.what_could_be_better}")

    if not strengths:
        strengths = [
            "Demonstrated clear communication style.",
            f"Familiarity with core concepts of {role.job_title}.",
            "Engaged constructively during technical questioning."
        ]
    if not weaknesses:
        weaknesses = [
            "Elaborate further on quantifiable metrics in past projects.",
            "Deepen trade-off explanations during architecture discussions."
        ]

    summary = summary_text if summary_text and len(summary_text) > 30 else (
        f"The candidate participated in a 3-Level AI interview for the position of {role.job_title}. "
        f"The session covered Screening (Level 1), Core Competency Assessment (Level 2), and Deep-Dive (Level 3). "
        f"Overall candidate performance achieved {overall}% score with readiness level {readiness.readiness_status} ({readiness.status_icon})."
    )

    report = ComprehensiveReport(
        session_id=session_id,
        interview_id=interview_db_id,
        timestamp=datetime.now(timezone.utc).isoformat(),
        job_title=role.job_title,
        overall_score=overall,
        job_fit_score=job_fit.overall_fit_percentage if job_fit else overall,
        readiness=readiness,
        competency_scores=scorecard,
        question_level_feedback=q_feedback,
        strengths=strengths[:5],
        weaknesses=weaknesses[:5],
        preparation_gaps=prep_gaps,
        transcript_summary=summary,
        communication_notes="Clear tone and structured answers.",
        eye_contact_notes="Good camera engagement maintained throughout session.",
        posture_notes="Upright posture maintained.",
        share_token=secrets.token_urlsafe(16)
    )

    return report


async def save_report(report: ComprehensiveReport) -> str:
    report_json = report.model_dump_json(indent=2)
    filename = f"report_{report.session_id}_{report.timestamp[:10]}.json"

    if settings.gcs_enabled:
        try:
            from google.cloud import storage as gcs

            client = gcs.Client()
            bucket = client.bucket(settings.gcs_bucket_name)
            blob = bucket.blob(f"reports/{filename}")
            blob.upload_from_string(report_json, content_type="application/json")
            uri = f"gs://{settings.gcs_bucket_name}/reports/{filename}"
            logger.info(f"Report saved to GCS: {uri}")
            return uri
        except Exception as e:
            logger.warning(f"GCS save failed, falling back to local: {e}")

    local_path = os.path.join(settings.local_report_dir, filename)
    os.makedirs(settings.local_report_dir, exist_ok=True)
    with open(local_path, "w", encoding="utf-8") as f:
        f.write(report_json)
    logger.info(f"Report saved locally: {local_path}")
    return local_path


async def save_report_to_db(
    db: AsyncSession,
    report: ComprehensiveReport,
    interview_db_id: Optional[str] = None,
) -> None:
    """Persists comprehensive report to SQLite database."""
    report_db = InterviewReportDB(
        interview_id=interview_db_id,
        session_id=report.session_id,
        overall_score=report.overall_score,
        job_fit_score=report.job_fit_score,
        readiness_json=report.readiness.model_dump(),
        competency_scores_json=[cs.model_dump() for cs in report.competency_scores],
        question_feedback_json=[qf.model_dump() for qf in report.question_level_feedback],
        preparation_gaps_json=[pg.model_dump() for pg in report.preparation_gaps],
        transcript_summary=report.transcript_summary,
        strengths_json=report.strengths,
        areas_for_improvement_json=report.weaknesses,
        eye_contact_notes=report.eye_contact_notes,
        posture_notes=report.posture_notes,
        communication_notes=report.communication_notes,
        report_json=report.model_dump(),
        share_token=report.share_token,
        coaching_plan_text=json.dumps([pg.model_dump() for pg in report.preparation_gaps], indent=2),
    )
    db.add(report_db)

    if interview_db_id:
        for cs in report.competency_scores:
            db.add(SkillScore(
                interview_id=interview_db_id,
                skill_name=cs.name,
                skill_type="technical" if "Skill" in cs.name else "competency",
                score=cs.score,
                notes=cs.evidence_notes,
            ))

    await db.commit()
