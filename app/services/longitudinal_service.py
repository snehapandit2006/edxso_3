import logging
from typing import List, Dict, Any
from app.models.schemas import (
    LongitudinalComparison, HistoricalSessionSummary
)

logger = logging.getLogger(__name__)


def compute_longitudinal_comparison(
    candidate_id: str,
    historical_sessions: List[HistoricalSessionSummary]
) -> LongitudinalComparison:
    """Computes trends, deltas, and competency progress across multiple interview sessions over time."""
    if not historical_sessions:
        return LongitudinalComparison(
            candidate_id=candidate_id,
            total_interviews=0,
            sessions=[],
            score_trends={},
            improved_competencies=[],
            regressed_competencies=[],
            stagnant_competencies=[],
            longitudinal_summary="No historical sessions recorded yet. Complete multiple interviews to unlock longitudinal progress tracking."
        )

    # Sort sessions chronologically
    sorted_sessions = sorted(historical_sessions, key=lambda s: s.date)
    total = len(sorted_sessions)

    # Extract score trends
    metrics = ["overall_score", "job_fit_score", "Technical Knowledge", "Communication", "Problem Solving", "Confidence", "Depth of Understanding", "Behavioral Fit"]
    score_trends: Dict[str, List[int]] = {m: [] for m in metrics}

    for session in sorted_sessions:
        score_trends["overall_score"].append(session.overall_score)
        score_trends["job_fit_score"].append(session.job_fit_score)
        for comp, score in session.competency_scores.items():
            if comp in score_trends:
                score_trends[comp].append(score)

    improved = []
    regressed = []
    stagnant = []

    if total >= 2:
        first = sorted_sessions[0]
        latest = sorted_sessions[-1]

        for comp in ["Technical Knowledge", "Communication", "Problem Solving", "Confidence", "Depth of Understanding", "Behavioral Fit"]:
            s_first = first.competency_scores.get(comp, 50)
            s_latest = latest.competency_scores.get(comp, 50)
            delta = s_latest - s_first

            if delta >= 5:
                improved.append(f"{comp} (+{delta} pts)")
            elif delta <= -5:
                regressed.append(f"{comp} ({delta} pts)")
            else:
                stagnant.append(comp)

        diff = latest.overall_score - first.overall_score
        trend_word = "improvement" if diff >= 0 else "regression"
        summary = (
            f"Candidate has completed {total} interview sessions. "
            f"Overall performance shows a net {trend_word} of {abs(diff)} points (from {first.overall_score}% to {latest.overall_score}%). "
            f"Improved competencies: {', '.join(improved) if improved else 'None'}. "
            f"Regressed competencies: {', '.join(regressed) if regressed else 'None'}."
        )
    else:
        summary = f"Single session completed with overall score {sorted_sessions[0].overall_score}%. Complete additional sessions to track growth trends."

    return LongitudinalComparison(
        candidate_id=candidate_id,
        total_interviews=total,
        sessions=sorted_sessions,
        score_trends=score_trends,
        improved_competencies=improved,
        regressed_competencies=regressed,
        stagnant_competencies=stagnant,
        longitudinal_summary=summary
    )
