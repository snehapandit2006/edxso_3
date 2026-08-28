import logging
from typing import List, Dict, Any, Optional
from app.models.schemas import (
    RoleAnalysis, CandidateAnalysis, JobFitResult, TurnEvaluation,
    CompetencyScore, ReadinessAssessment, PrepGapItem, QuestionFeedbackItem
)
from app.services.llm import get_llm

logger = logging.getLogger(__name__)


def compute_competency_scorecard(
    turn_evaluations: List[TurnEvaluation],
    role: Optional[RoleAnalysis] = None,
    job_fit: Optional[JobFitResult] = None
) -> List[CompetencyScore]:
    """Computes evidence-backed competency scores (0-100) across required categories."""
    categories = [
        "Role Fit",
        "Technical Knowledge",
        "Problem Solving",
        "Communication",
        "Confidence",
        "Depth of Understanding",
        "Behavioral Fit"
    ]

    # Map turn scores into categories
    cat_scores: Dict[str, List[int]] = {c: [] for c in categories}
    cat_evidence: Dict[str, List[str]] = {c: [] for c in categories}

    for turn in turn_evaluations:
        comp = turn.competency
        # Map specific turn scores to core categories
        cat_scores["Communication"].append(turn.communication_score)
        cat_scores["Confidence"].append(turn.confidence_score)
        cat_scores["Technical Knowledge"].append(turn.correctness_score)
        cat_scores["Depth of Understanding"].append(turn.depth_score)
        cat_scores["Problem Solving"].append(turn.reasoning_score)

        if turn.level == 1:
            cat_scores["Role Fit"].append(turn.rubric_score)
        elif turn.level == 2:
            cat_scores["Behavioral Fit"].append(turn.rubric_score)

        if turn.what_was_good:
            cat_evidence["Technical Knowledge"].append(turn.what_was_good)
        if turn.what_could_be_better:
            cat_evidence["Depth of Understanding"].append(turn.what_could_be_better)

    # Calculate average per category
    result = []
    base_default = job_fit.overall_fit_percentage if job_fit else 70

    for cat in categories:
        scores = cat_scores[cat]
        if scores:
            avg_score = int(sum(scores) / len(scores))
        else:
            avg_score = base_default

        if avg_score >= 85:
            label = "Exceptional"
        elif avg_score >= 70:
            label = "Strong"
        elif avg_score >= 55:
            label = "Adequate"
        elif avg_score >= 40:
            label = "Weak"
        else:
            label = "Poor"

        evidence = "; ".join(cat_evidence[cat][:2]) if cat_evidence[cat] else f"Performance aligned with {avg_score}% rubric baseline."

        result.append(CompetencyScore(
            name=cat,
            score=avg_score,
            label=label,
            evidence_notes=evidence
        ))

    # Add specific technical skills scores if role available
    if role and role.required_skills:
        for skill in role.required_skills[:3]:
            # find turn matching skill
            matching_turns = [t for t in turn_evaluations if skill.lower() in t.question_text.lower() or skill.lower() in t.competency.lower()]
            if matching_turns:
                score = int(sum(t.rubric_score for t in matching_turns) / len(matching_turns))
            else:
                score = base_default
            result.append(CompetencyScore(
                name=f"Skill: {skill}",
                score=score,
                label="Strong" if score >= 70 else "Needs Work",
                evidence_notes=f"Assessed against required skill {skill}."
            ))

    return result


def compute_readiness_assessment(
    overall_score: int,
    competency_scores: List[CompetencyScore],
    turn_evaluations: List[TurnEvaluation]
) -> ReadinessAssessment:
    """Computes status (🔴 🟠 🟡 🟢), score, rationale, blockers, and recommendations."""
    if overall_score >= 85:
        status = "STRONG_CANDIDATE"
        icon = "🟢"
        rationale = "Candidate demonstrated exceptional technical depth, clear communication, and strong architectural reasoning across all 3 levels."
    elif overall_score >= 70:
        status = "INTERVIEW_READY"
        icon = "🟡"
        rationale = "Candidate meets core role requirements and is prepared for real interviews, with minor areas for refinement."
    elif overall_score >= 50:
        status = "NEEDS_PREPARATION"
        icon = "🟠"
        rationale = "Candidate exhibits potential but has noticeable gaps in technical depth, trade-off reasoning, or resume claim verification."
    else:
        status = "NOT_READY"
        icon = "🔴"
        rationale = "Significant technical and communication gaps identified. Focused preparation required before interview readiness."

    blockers = []
    recommendations = []

    for comp in competency_scores:
        if comp.score < 55:
            blockers.append(f"Low performance in {comp.name} ({comp.score}%): {comp.evidence_notes}")
            recommendations.append(f"Review core concepts and practice mock interviews specifically for {comp.name}.")

    if not blockers:
        blockers = ["No critical blockers identified."]
    if not recommendations:
        recommendations = ["Conduct high-scale mock architecture deep-dives.", "Refine 1-minute elevator pitch for past project achievements."]

    return ReadinessAssessment(
        readiness_status=status,
        status_icon=icon,
        readiness_score=overall_score,
        rationale=rationale,
        blockers=blockers,
        recommended_actions=recommendations
    )


def generate_preparation_gaps(
    role: RoleAnalysis,
    candidate: Optional[CandidateAnalysis],
    turn_evaluations: List[TurnEvaluation]
) -> List[PrepGapItem]:
    """Generates structured, actionable preparation gaps with priority, subtopics, and practice tasks."""
    gaps: List[PrepGapItem] = []

    # 1. Evaluate weak turns from interview
    weak_turns = [t for t in turn_evaluations if t.rubric_score < 70]
    for turn in weak_turns[:3]:
        gaps.append(PrepGapItem(
            priority="HIGH",
            topic=turn.competency,
            jd_requirement=f"Role requires proficiency in {turn.competency}",
            candidate_evidence=turn.candidate_answer[:100] + "..." if len(turn.candidate_answer) > 100 else turn.candidate_answer,
            interview_evidence=turn.what_could_be_better,
            what_to_study=f"Deep-dive into {turn.competency} implementation patterns and edge cases.",
            subtopics=["Architecture design", "Error handling & retries", "Performance optimization"],
            practice_task=f"Build a miniature prototype or write a design document covering {turn.competency}."
        ))

    # 2. Add missing candidate skills
    if candidate and candidate.missing_skills:
        for skill in candidate.missing_skills[:2]:
            gaps.append(PrepGapItem(
                priority="MEDIUM",
                topic=skill,
                jd_requirement=f"Mandatory JD requirement: {skill}",
                candidate_evidence="Skill missing from candidate resume.",
                interview_evidence="Not demonstrated during interview turns.",
                what_to_study=f"Study core documentation and fundamental architectural patterns for {skill}.",
                subtopics=[f"{skill} fundamentals", "Production use cases", "Integration with existing stack"],
                practice_task=f"Complete a hands-on tutorial and implement a sample repository using {skill}."
            ))

    if not gaps:
        gaps.append(PrepGapItem(
            priority="LOW",
            topic="Advanced System Design & Scalability",
            jd_requirement="Required for senior engineering progression",
            candidate_evidence="Solid baseline performance observed",
            interview_evidence="Minor opportunity to deepen trade-off explanations",
            what_to_study="Study distributed systems, caching strategies, and database sharding.",
            subtopics=["CAP Theorem", "Consistent Hashing", "Rate Limiting"],
            practice_task="Design a distributed URL shortener or rate limiter on a whiteboard."
        ))

    return gaps
