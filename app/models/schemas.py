from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


# --- ROLE ANALYSIS SCHEMAS ---

class RoleAnalysis(BaseModel):
    job_title: str = Field(description="The job title from the job description")
    seniority_level: str = Field(description="Seniority level (e.g. Intern, Junior, Mid, Senior, Lead)")
    years_of_experience: str = Field(description="Required years of experience")
    required_skills: List[str] = Field(description="Mandatory technical skills")
    preferred_skills: List[str] = Field(description="Nice-to-have skills")
    technical_competencies: List[str] = Field(description="Core technical competencies required")
    behavioral_competencies: List[str] = Field(description="Core behavioral competencies required")
    responsibilities: List[str] = Field(description="Key job responsibilities")
    important_keywords: List[str] = Field(description="Critical keywords for hiring signals")
    important_concepts: List[str] = Field(description="Key concepts candidate must understand")
    qualifications_requirements: List[str] = Field(description="Degrees, certifications, or strict requirements")
    domain: str = Field(default="Software Engineering", description="Industry domain")
    company_context: str = Field(default="", description="Summary of role/company context")

    @property
    def technical_skills(self) -> List[str]:
        return self.required_skills


# Backward compatibility alias
ExtractedSkills = RoleAnalysis


# --- CANDIDATE ANALYSIS SCHEMAS ---

class CandidateProject(BaseModel):
    title: str = Field(description="Project title")
    description: str = Field(description="Summary of project work")
    technologies: List[str] = Field(default_factory=list, description="Technologies used")


class CandidateAnalysis(BaseModel):
    candidate_name: str = Field(default="Candidate", description="Candidate's name")
    current_role: str = Field(default="", description="Current or recent role")
    years_of_experience: str = Field(default="0 years", description="Total experience")
    candidate_skills: List[str] = Field(description="All technical and domain skills found in resume")
    programming_languages: List[str] = Field(default_factory=list)
    frameworks: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    cloud_platforms: List[str] = Field(default_factory=list)
    databases: List[str] = Field(default_factory=list)
    relevant_experience: List[str] = Field(default_factory=list, description="Summary of relevant past roles/experiences")
    relevant_projects: List[CandidateProject] = Field(default_factory=list, description="Key projects from resume")
    relevant_achievements: List[str] = Field(default_factory=list, description="Key metrics or achievements")
    strengths_against_jd: List[str] = Field(default_factory=list, description="Demonstrated strengths aligned with JD")
    missing_skills: List[str] = Field(default_factory=list, description="JD required skills not present on resume")
    weak_areas: List[str] = Field(default_factory=list, description="Vague or insufficient areas in candidate background")
    resume_claims_to_probe: List[str] = Field(default_factory=list, description="Claims on resume requiring verification during deep-dive")
    preparation_areas: List[str] = Field(default_factory=list, description="Topics candidate should prepare before interview")
    education: str = Field(default="", description="Education details")
    certifications: List[str] = Field(default_factory=list)

    @property
    def skills(self) -> List[str]:
        return self.candidate_skills


# Backward compatibility alias
ParsedResume = CandidateAnalysis


# --- JOB FIT ENGINE SCHEMAS ---

class JobFitResult(BaseModel):
    overall_fit_percentage: int = Field(ge=0, le=100, description="Overall Job Fit percentage derived from actual analysis")
    fit_label: str = Field(description="Strong Match (>=75%), Partial Match (50-74%), or Missing/Weak (<50%)")
    technical_match_score: int = Field(ge=0, le=100, description="Technical skill overlap score")
    experience_match_score: int = Field(ge=0, le=100, description="Experience level & depth match score")
    project_relevance_score: int = Field(ge=0, le=100, description="Relevance of past projects to JD tasks")
    behavioral_match_score: int = Field(ge=0, le=100, description="Behavioral competency match score")
    qualification_match_score: int = Field(ge=0, le=100, description="Education & certification match score")
    strong_matches: List[str] = Field(description="Skills & requirements where candidate is strongly qualified")
    partial_matches: List[str] = Field(description="Areas where candidate has partial alignment")
    missing_weak_matches: List[str] = Field(description="Critical gaps or unverified claims")
    match_breakdown_rationale: str = Field(description="Detailed narrative explanation of the fit score")


class SkillGapAnalysis(BaseModel):
    matching_skills: List[str] = Field(description="Skills present in both JD and resume")
    missing_skills: List[str] = Field(description="Skills required by JD but missing from resume")
    focus_areas: List[str] = Field(description="Key areas to focus on during the interview")


# --- INTERVIEW PLAN SCHEMAS ---

class QuestionTopicPlan(BaseModel):
    topic: str
    target_competency: str
    difficulty: str = "medium"  # easy, medium, hard, expert
    question_purpose: str
    rubric_criteria: str
    possible_followups: List[str] = Field(default_factory=list)
    initial_question: Optional[str] = None


class InterviewLevelPlan(BaseModel):
    level: int  # 1, 2, 3
    level_name: str  # Screening, Competency, Deep Dive
    goal: str
    competencies: List[str]
    question_topics: List[QuestionTopicPlan]


class InterviewPlan(BaseModel):
    plan_id: str
    job_title: str
    candidate_name: str
    overall_strategy: str
    levels: List[InterviewLevelPlan]


# --- ADAPTIVE INTERVIEW & TURN EVALUATION SCHEMAS ---

class TurnEvaluation(BaseModel):
    turn_id: str
    interview_id: Optional[str] = None
    level: int = Field(ge=1, le=3, description="Current interview level (1=Screening, 2=Competency, 3=Deep Dive)")
    competency: str = Field(description="Competency evaluated in this turn")
    question_text: str = Field(description="The question asked by AI")
    candidate_answer: str = Field(description="Candidate's transcript answer")
    
    # Granular 0-100 scores
    relevance_score: int = Field(ge=0, le=100)
    correctness_score: int = Field(ge=0, le=100)
    depth_score: int = Field(ge=0, le=100)
    reasoning_score: int = Field(ge=0, le=100)
    communication_score: int = Field(ge=0, le=100)
    evidence_score: int = Field(ge=0, le=100)
    confidence_score: int = Field(ge=0, le=100)
    rubric_score: int = Field(ge=0, le=100, description="Overall rubric score for turn")
    
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    what_was_good: str = Field(description="Specific evidence of good performance")
    what_could_be_better: str = Field(description="Specific actionable criticism")
    ideal_direction: str = Field(description="What a stronger answer should have covered")
    
    decision: str = Field(description="FOLLOW_UP, DEEPEN, SIMPLIFY, CHALLENGE, SWITCH_COMPETENCY, ADVANCE_LEVEL, END_INTERVIEW")
    decision_rationale: str = Field(description="Reasoning behind the adaptive choice")
    next_action_prompt: str = Field(description="Directive or question prompt for next turn")
    new_difficulty: str = Field(default="medium", description="easy, medium, hard, expert")


class AdaptiveState(BaseModel):
    current_level: int = 1  # 1: Screening, 2: Competency, 3: Deep Dive
    current_competency_index: int = 0
    current_difficulty: str = "medium"  # easy, medium, hard, expert
    turns_in_current_level: int = 0
    total_turns: int = 0
    competency_evidence_count: Dict[str, int] = Field(default_factory=dict)
    competency_scores_accumulator: Dict[str, List[int]] = Field(default_factory=dict)
    covered_topics: List[str] = Field(default_factory=list)
    uncovered_topics: List[str] = Field(default_factory=list)
    last_decision: Optional[str] = None
    claims_probed: List[str] = Field(default_factory=list)


# --- PERFORMANCE REPORT & READINESS SCHEMAS ---

class CompetencyScore(BaseModel):
    name: str = Field(description="Competency name (e.g. Role Fit, Technical Knowledge, Problem Solving, Communication, Confidence, Depth of Understanding, Behavioral Fit)")
    score: int = Field(ge=0, le=100, description="Score out of 100")
    label: str = Field(default="", description="Poor, Weak, Adequate, Strong, Exceptional")
    evidence_notes: str = Field(description="Direct transcript evidence backing score")


class QuestionFeedbackItem(BaseModel):
    question: str
    candidate_answer: str
    assessment: str
    what_was_good: str
    what_could_be_better: str
    ideal_direction: str
    competency: str = ""
    rubric_score: int = 0


class PrepGapItem(BaseModel):
    priority: str = Field(description="HIGH, MEDIUM, LOW")
    topic: str = Field(description="Topic/Skill area requiring study")
    jd_requirement: str = Field(description="Why the JD needs this")
    candidate_evidence: str = Field(description="What resume or interview showed")
    interview_evidence: str = Field(description="Specific gap observed during interview")
    what_to_study: str = Field(description="High level study plan")
    subtopics: List[str] = Field(description="Specific subtopics to review")
    practice_task: str = Field(description="Concrete task or project to practice")


class ReadinessAssessment(BaseModel):
    readiness_status: str = Field(description="NOT_READY, NEEDS_PREPARATION, INTERVIEW_READY, STRONG_CANDIDATE")
    status_icon: str = Field(description="🔴, 🟠, 🟡, 🟢")
    readiness_score: int = Field(ge=0, le=100, description="Final aggregate readiness score out of 100")
    rationale: str = Field(description="Detailed explanation of why candidate received this status")
    blockers: List[str] = Field(description="Critical issues preventing interview readiness")
    recommended_actions: List[str] = Field(description="Immediate next steps before real interview")


class ComprehensiveReport(BaseModel):
    session_id: str
    interview_id: Optional[str] = None
    timestamp: str
    job_title: str
    overall_score: int = Field(ge=0, le=100)
    job_fit_score: int = Field(ge=0, le=100)
    readiness: ReadinessAssessment
    competency_scores: List[CompetencyScore]
    question_level_feedback: List[QuestionFeedbackItem]
    strengths: List[str]
    weaknesses: List[str]
    preparation_gaps: List[PrepGapItem]
    transcript_summary: str
    communication_notes: str
    eye_contact_notes: str = "Good posture and engagement maintained during session."
    posture_notes: str = "Natural stance maintained."
    share_token: Optional[str] = None


# Backward compatibility alias
InterviewReport = ComprehensiveReport


# --- LONGITUDINAL COMPARISON SCHEMAS ---

class HistoricalSessionSummary(BaseModel):
    interview_id: str
    session_id: Optional[str] = None
    date: str
    job_title: str
    overall_score: int
    job_fit_score: int
    readiness_status: str
    competency_scores: Dict[str, int]


class LongitudinalComparison(BaseModel):
    candidate_id: str
    total_interviews: int
    sessions: List[HistoricalSessionSummary]
    score_trends: Dict[str, List[int]]  # metric_name -> list of historical scores
    improved_competencies: List[str]
    regressed_competencies: List[str]
    stagnant_competencies: List[str]
    longitudinal_summary: str


# --- REQUEST / RESPONSE ENDPOINT SCHEMAS ---

class AnalysisRequest(BaseModel):
    job_description: str
    resume_text: str = ""
    candidate_language: str = "English"
    candidate_id: Optional[str] = None
    interview_type: str = "mixed"
    difficulty_level: str = "mid"
    duration_minutes: int = 30


class AnalysisResponse(BaseModel):
    role_analysis: RoleAnalysis
    candidate_analysis: Optional[CandidateAnalysis] = None
    job_fit: Optional[JobFitResult] = None
    interview_plan: InterviewPlan
    system_prompt: str
    interview_db_id: str


class TurnEvaluateRequest(BaseModel):
    interview_id: str
    level: int
    competency: str
    question_text: str
    candidate_answer: str


class ReportRequest(BaseModel):
    session_id: str
    summary_text: Optional[str] = ""
    skills_json: Optional[str] = ""
    interview_id: Optional[str] = None


class ReportResponse(BaseModel):
    report: ComprehensiveReport
    storage_location: str
    skill_scores: List[Dict[str, Any]] = []
    coaching_plan: str = ""
    share_token: Optional[str] = None


class InterviewConfig(BaseModel):
    interview_type: str = "mixed"
    difficulty_level: str = "mid"
    follow_up_depth: int = 2
    duration_minutes: int = 30
    company_style: Optional[str] = None
    is_practice_mode: bool = False


class ParseJDRequest(BaseModel):
    job_description: str
    resume_text: str = ""
    candidate_language: str = "English"
    config: Optional[InterviewConfig] = None
    candidate_id: Optional[str] = None


class ParseJDResponse(BaseModel):
    skills: RoleAnalysis
    resume: Optional[CandidateAnalysis] = None
    skill_gap: Optional[SkillGapAnalysis] = None
    job_fit: Optional[JobFitResult] = None
    interview_plan: Optional[InterviewPlan] = None
    system_prompt: str
    interview_db_id: str


class CandidateProfileSchema(BaseModel):
    id: Optional[str] = None
    display_name: Optional[str] = None
    resume_text: Optional[str] = None
    target_roles: List[str] = []
    preferences: Dict[str, Any] = {}


class QuestionPreview(BaseModel):
    skill_name: str
    questions: List[str]
    interview_type: str
    difficulty_level: str


class ConfidenceSampleSchema(BaseModel):
    timestamp_ms: int
    confidence_score: float
    eye_contact_score: Optional[float] = None
    sentiment_label: Optional[str] = None
    noise_level_db: Optional[float] = None


class AnalyticsSummary(BaseModel):
    total_interviews: int
    completed_interviews: int
    average_score: float
    interviews_by_type: Dict[str, Any]
    score_trend: List[Dict[str, Any]]
    top_skills: List[Dict[str, Any]]
    weakest_skills: List[Dict[str, Any]]


class AnalyticsEventRequest(BaseModel):
    event_type: str
    metadata: Optional[Dict[str, Any]] = None
    candidate_id: Optional[str] = None
    interview_id: Optional[str] = None
