import uuid
import logging
from typing import Optional, Dict, Any, Tuple
from app.models.schemas import (
    RoleAnalysis, CandidateAnalysis, InterviewPlan,
    TurnEvaluation, AdaptiveState
)
from app.services.llm import get_llm

logger = logging.getLogger(__name__)


def evaluate_turn_deterministic(
    question_text: str,
    candidate_answer: str,
    competency: str,
    level: int,
    state: AdaptiveState,
    role: Optional[RoleAnalysis] = None,
) -> Tuple[TurnEvaluation, AdaptiveState]:
    """
    Evaluates a candidate turn deterministically based on answer length, key technical terms,
    and current state, returning TurnEvaluation and updated AdaptiveState.
    """
    answer_len = len(candidate_answer.strip())
    
    # 1. Base Score calculation
    if answer_len < 15 or "don't know" in candidate_answer.lower() or "not sure" in candidate_answer.lower():
        rubric_score = 30
        rel, corr, dep, reas, comm, evid, conf = 40, 30, 20, 20, 50, 20, 30
        what_good = "Attempted to respond."
        what_better = "Answer was too brief or lacked technical substance."
        ideal_dir = "Candidate should explain core principles and provide concrete implementation examples."
        decision = "SIMPLIFY"
        rationale = "Candidate provided minimal response or acknowledged lack of knowledge. Providing hints/simplifying topic."
        next_prompt = f"Let's break that down simply. What is the fundamental concept behind {competency}?"
        new_diff = "easy"
    elif answer_len < 60:
        rubric_score = 60
        rel, corr, dep, reas, comm, evid, conf = 70, 65, 50, 50, 65, 40, 60
        what_good = "Stated main concept clearly."
        what_better = "Lacked depth, architectural detail, and specific project evidence."
        ideal_dir = "Include concrete project examples, architectural decisions, and error handling."
        decision = "FOLLOW_UP"
        rationale = "Answer was accurate but surface-level. Probing for specific implementation details."
        next_prompt = f"That makes sense conceptually. Can you give me a specific example of how you implemented {competency} in practice?"
        new_diff = state.current_difficulty
    elif "however" in candidate_answer.lower() or "trade-off" in candidate_answer.lower() or "scale" in candidate_answer.lower() or answer_len > 180:
        rubric_score = 90
        rel, corr, dep, reas, comm, evid, conf = 95, 90, 90, 90, 85, 85, 90
        what_good = "Comprehensive response demonstrating deep technical depth, trade-off analysis, and clear reasoning."
        what_better = "Minor optimization: could elaborate further on monitoring and edge-case failure modes."
        ideal_dir = "Strong response! Excellent breakdown of architectural constraints."
        
        # Decide next state
        if level == 3:
            decision = "CHALLENGE"
            rationale = "Exceptional answer in Deep Dive. Presenting high-scale edge case challenge."
            next_prompt = "Great breakdown. Now, how would your architecture handle a 10x spike in traffic or database network partition?"
            new_diff = "expert"
        else:
            decision = "DEEPEN"
            rationale = "Strong performance. Increasing difficulty to test advanced limits."
            next_prompt = "Excellent insight. Let's push this further: what specific trade-offs did you consider when selecting that architecture?"
            new_diff = "hard" if state.current_difficulty == "medium" else "expert"
    else:
        rubric_score = 75
        rel, corr, dep, reas, comm, evid, conf = 80, 75, 70, 75, 75, 65, 75
        what_good = "Solid explanation covering core requirements."
        what_better = "Could provide deeper evidence of performance metrics and trade-offs."
        ideal_dir = "Detail specific implementation decisions and quantifiable results."
        decision = "SWITCH_COMPETENCY"
        rationale = "Sufficient evidence gathered for this topic. Moving to next target competency."
        next_prompt = "Good summary. Let's move on to the next topic."
        new_diff = state.current_difficulty

    # 2. Level Transition Check
    new_state = state.model_copy(deep=True)
    new_state.total_turns += 1
    new_state.turns_in_current_level += 1
    new_state.current_difficulty = new_diff

    # Accumulate score
    if competency not in new_state.competency_scores_accumulator:
        new_state.competency_scores_accumulator[competency] = []
    new_state.competency_scores_accumulator[competency].append(rubric_score)
    new_state.competency_evidence_count[competency] = new_state.competency_evidence_count.get(competency, 0) + 1

    # Check level progression logic
    if new_state.turns_in_current_level >= 3:
        if new_state.current_level == 1:
            decision = "ADVANCE_LEVEL"
            rationale = "Completed Level 1 Screening criteria. Advancing to Level 2 Competency assessment."
            new_state.current_level = 2
            new_state.turns_in_current_level = 0
            new_prompt = "Thank you for the overview. Now we'll transition to Level 2: Core Competency & Technical Assessment."
            next_prompt = new_prompt
        elif new_state.current_level == 2 and new_state.turns_in_current_level >= 4:
            decision = "ADVANCE_LEVEL"
            rationale = "Completed Level 2 Competency assessment. Advancing to Level 3 Deep Dive."
            new_state.current_level = 3
            new_state.turns_in_current_level = 0
            new_prompt = "Great progress. Now entering Level 3: Deep Dive & Resume Verification."
            next_prompt = new_prompt
        elif new_state.current_level == 3 and new_state.turns_in_current_level >= 4:
            decision = "END_INTERVIEW"
            rationale = "Completed Level 3 Deep Dive assessment. Concluding interview."
            next_prompt = "That concludes all technical sections of the interview. Thank you!"

    turn_eval = TurnEvaluation(
        turn_id=str(uuid.uuid4()),
        level=level,
        competency=competency,
        question_text=question_text,
        candidate_answer=candidate_answer,
        relevance_score=rel,
        correctness_score=corr,
        depth_score=dep,
        reasoning_score=reas,
        communication_score=comm,
        evidence_score=evid,
        confidence_score=conf,
        rubric_score=rubric_score,
        strengths=[what_good] if rubric_score >= 60 else [],
        weaknesses=[what_better] if rubric_score < 75 else [],
        what_was_good=what_good,
        what_could_be_better=what_better,
        ideal_direction=ideal_dir,
        decision=decision,
        decision_rationale=rationale,
        next_action_prompt=next_prompt,
        new_difficulty=new_diff
    )

    new_state.last_decision = decision
    return turn_eval, new_state


async def evaluate_turn(
    question_text: str,
    candidate_answer: str,
    competency: str,
    level: int,
    state: AdaptiveState,
    role: Optional[RoleAnalysis] = None,
    candidate: Optional[CandidateAnalysis] = None,
) -> Tuple[TurnEvaluation, AdaptiveState]:
    """
    Evaluates turn using LLM for deep adaptive reasoning, falling back to deterministic engine.
    """
    try:
        llm = get_llm()
        structured_llm = llm.with_structured_output(TurnEvaluation)

        role_info = role.model_dump_json(indent=2) if role else "N/A"
        cand_info = candidate.model_dump_json(indent=2) if candidate else "N/A"

        prompt = (
            "You are an expert AI Technical Interview Orchestrator & Assessor.\n\n"
            "Evaluate the candidate's response to the last interview question.\n"
            "Produce granular scores (0-100), evidence feedback, and choose the optimal ADAPTIVE DECISION.\n\n"
            f"Context:\n"
            f"- Current Level: Level {level}\n"
            f"- Current Competency: {competency}\n"
            f"- Current Difficulty: {state.current_difficulty}\n"
            f"- Turns in Level: {state.turns_in_current_level}\n"
            f"- Question Asked: {question_text}\n"
            f"- Candidate Answer: {candidate_answer}\n"
            f"- Role Requirements:\n{role_info}\n\n"
            "Adaptive Decision Rules:\n"
            "- FOLLOW_UP: Answer was good but missing specific details or metrics. Ask for clarification.\n"
            "- DEEPEN: Answer was strong. Increase technical depth, ask for architectural trade-offs.\n"
            "- SIMPLIFY: Candidate struggled, gave wrong/blank answer. Break concept down simply or offer hint.\n"
            "- CHALLENGE: Candidate gave textbook answer or made big claim. Test edge cases, scale constraints.\n"
            "- SWITCH_COMPETENCY: Sufficient evidence gathered for current competency. Move to next.\n"
            "- ADVANCE_LEVEL: Level objectives met (e.g. 3+ turns in L1 -> L2, or L2 -> L3).\n"
            "- END_INTERVIEW: Completed Level 3 requirements.\n"
        )

        turn_eval = await structured_llm.ainvoke(prompt)

        # Update state
        new_state = state.model_copy(deep=True)
        new_state.total_turns += 1
        new_state.turns_in_current_level += 1
        new_state.current_difficulty = turn_eval.new_difficulty
        new_state.last_decision = turn_eval.decision

        if competency not in new_state.competency_scores_accumulator:
            new_state.competency_scores_accumulator[competency] = []
        new_state.competency_scores_accumulator[competency].append(turn_eval.rubric_score)

        # State transition triggers
        if turn_eval.decision == "ADVANCE_LEVEL":
            if new_state.current_level < 3:
                new_state.current_level += 1
                new_state.turns_in_current_level = 0
        elif turn_eval.decision == "END_INTERVIEW":
            new_state.current_level = 3

        return turn_eval, new_state

    except Exception as e:
        logger.warning(f"LLM Turn Evaluation failed: {e}. Falling back to deterministic engine.")
        return evaluate_turn_deterministic(question_text, candidate_answer, competency, level, state, role)
