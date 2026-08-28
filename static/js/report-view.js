async function fetchAndDisplayReport(sessionId, summaryText, skillsJson) {
    showSection('report');
    const container = document.getElementById('report-content');
    container.innerHTML = `
        <div class="report-loading">
            <div class="report-spinner"></div>
            <h3>Interview Performance Report</h3>
            <p>Aggregating 3-Level turn evaluations, computing readiness scores, and building your personalized preparation plan...</p>
        </div>
    `;

    try {
        const interviewDbId = appState.interviewDbId || null;
        const response = await fetch('/api/report', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: sessionId,
                summary_text: summaryText,
                skills_json: skillsJson,
                interview_db_id: interviewDbId
            }),
        });

        if (!response.ok) {
            let errorText = `HTTP ${response.status}`;
            try {
                const err = await response.json();
                errorText = err.detail || errorText;
            } catch (e) {
                const rawText = await response.text();
                if (rawText) errorText = rawText;
            }
            throw new Error(errorText);
        }

        const data = await response.json();
        const r = data.report;

        if (data.share_token) {
            appState.shareToken = data.share_token;
        }

        const readiness = r.readiness || {
            readiness_status: "INTERVIEW_READY",
            status_icon: "🟡",
            readiness_score: r.overall_score || 75,
            rationale: "Candidate meets core requirements.",
            blockers: ["No critical blockers."],
            recommended_actions: ["Practice mock interviews."]
        };

        const scoreClass = readiness.readiness_score >= 85 ? 'score-high' : readiness.readiness_score >= 70 ? 'score-mid' : 'score-low';

        let html = `
            <div class="report-card" id="printable-report">
                <div class="report-header-banner">
                    <div>
                        <h2>${escapeHtml(r.job_title)} — Comprehensive Performance Report</h2>
                        <p class="report-meta">Session ID: ${escapeHtml(sessionId)} &bull; ${new Date().toLocaleDateString()}</p>
                    </div>
                    <div class="readiness-badge-card ${scoreClass}">
                        <span class="readiness-icon">${readiness.status_icon}</span>
                        <div class="readiness-info">
                            <span class="readiness-score">${r.overall_score}%</span>
                            <span class="readiness-status">${readiness.readiness_status.replace('_', ' ')}</span>
                        </div>
                    </div>
                </div>

                <!-- Readiness Rationale -->
                <div class="report-section-box">
                    <h3>Readiness Assessment</h3>
                    <p class="rationale-text"><strong>Assessment Rationale:</strong> ${escapeHtml(readiness.rationale)}</p>
                    <div class="readiness-grid">
                        <div class="readiness-col blockers-col">
                            <h4>Key Blockers / Risk Gaps</h4>
                            <ul>${(readiness.blockers || []).map(b => '<li>' + escapeHtml(b) + '</li>').join('')}</ul>
                        </div>
                        <div class="readiness-col actions-col">
                            <h4>Recommended Actions</h4>
                            <ul>${(readiness.recommended_actions || []).map(a => '<li>' + escapeHtml(a) + '</li>').join('')}</ul>
                        </div>
                    </div>
                </div>

                <!-- Transcript Summary -->
                <div class="report-section-box">
                    <h3>Interview Summary</h3>
                    <p>${escapeHtml(r.transcript_summary)}</p>
                </div>

                <!-- Competency Scorecard -->
                <div class="report-section-box">
                    <h3>Competency Scorecard</h3>
                    <div class="scorecard-grid">
                        ${(r.competency_scores || []).map(cs => {
                            const pct = cs.score;
                            const barClass = pct >= 80 ? 'bar-green' : pct >= 60 ? 'bar-yellow' : 'bar-red';
                            return `
                                <div class="scorecard-item">
                                    <div class="scorecard-top">
                                        <span class="cs-name">${escapeHtml(cs.name)}</span>
                                        <span class="cs-score">${cs.score}% (${escapeHtml(cs.label)})</span>
                                    </div>
                                    <div class="cs-bar-track">
                                        <div class="cs-bar-fill ${barClass}" style="width: ${pct}%"></div>
                                    </div>
                                    <p class="cs-notes">${escapeHtml(cs.evidence_notes)}</p>
                                </div>
                            `;
                        }).join('')}
                    </div>
                </div>

                <!-- Question-by-Question Feedback -->
                ${r.question_level_feedback && r.question_level_feedback.length > 0 ? `
                <div class="report-section-box">
                    <h3>Question-Level Turn Evaluations</h3>
                    <div class="questions-feedback-list">
                        ${r.question_level_feedback.map((q, idx) => `
                            <div class="question-eval-card">
                                <div class="q-eval-header">
                                    <span class="q-num">Q${idx + 1} (${escapeHtml(q.competency)})</span>
                                    <span class="q-score">Rubric Score: ${q.rubric_score}%</span>
                                </div>
                                <p class="q-text"><strong>Question:</strong> ${escapeHtml(q.question)}</p>
                                <p class="q-ans"><strong>Your Answer:</strong> "${escapeHtml(q.candidate_answer)}"</p>
                                <div class="q-feedback-grid">
                                    <div class="q-box q-good">
                                        <strong>What Went Well:</strong>
                                        <p>${escapeHtml(q.what_was_good)}</p>
                                    </div>
                                    <div class="q-box q-better">
                                        <strong>What Could Be Better:</strong>
                                        <p>${escapeHtml(q.what_could_be_better)}</p>
                                    </div>
                                </div>
                                ${q.ideal_direction ? `<p class="q-ideal"><strong>Ideal Direction:</strong> ${escapeHtml(q.ideal_direction)}</p>` : ''}
                            </div>
                        `).join('')}
                    </div>
                </div>
                ` : ''}

                <!-- Actionable Preparation Plan / Gap Breakdown -->
                ${r.preparation_gaps && r.preparation_gaps.length > 0 ? `
                <div class="report-section-box">
                    <h3>Actionable Preparation Gaps</h3>
                    <div class="prep-gaps-list">
                        ${r.preparation_gaps.map(gap => {
                            const pClass = gap.priority === 'HIGH' ? 'prio-high' : gap.priority === 'MEDIUM' ? 'prio-med' : 'prio-low';
                            return `
                                <div class="prep-gap-card">
                                    <div class="gap-header">
                                        <span class="gap-topic">${escapeHtml(gap.topic)}</span>
                                        <span class="gap-priority ${pClass}">${gap.priority} PRIORITY</span>
                                    </div>
                                    <div class="gap-details-grid">
                                        <p><strong>JD Requirement:</strong> ${escapeHtml(gap.jd_requirement)}</p>
                                        <p><strong>Interview Evidence:</strong> ${escapeHtml(gap.interview_evidence)}</p>
                                        <p><strong>What to Study:</strong> ${escapeHtml(gap.what_to_study)}</p>
                                        <p><strong>Practice Task:</strong> ${escapeHtml(gap.practice_task)}</p>
                                    </div>
                                    ${gap.subtopics && gap.subtopics.length ? `
                                        <div class="gap-subtopics">
                                            <strong>Subtopics:</strong>
                                            ${gap.subtopics.map(st => `<span class="subtopic-tag">${escapeHtml(st)}</span>`).join(' ')}
                                        </div>
                                    ` : ''}
                                </div>
                            `;
                        }).join('')}
                    </div>
                </div>
                ` : ''}

                <!-- Report Action Buttons -->
                <div class="report-actions">
                    <button class="btn-primary" onclick="printReport()">Print / Save PDF</button>
                    <button class="btn-secondary" onclick="copyShareLink()">Copy Share Link</button>
                    <button class="btn-secondary" onclick="showSection('history')">View History</button>
                    <button class="btn-primary" onclick="location.reload()">Start New Interview</button>
                </div>

                <p class="storage-info">Report persisted: ${escapeHtml(data.storage_location)}</p>
            </div>
        `;

        container.innerHTML = html;

    } catch (err) {
        container.innerHTML = `<div class="error-box"><p class="error">Error generating report: ${escapeHtml(err.message)}</p></div>`;
    }
}

function printReport() {
    window.print();
}

function copyShareLink() {
    if (appState.shareToken) {
        const url = `${window.location.origin}/share/${appState.shareToken}`;
        navigator.clipboard.writeText(url);
        showToast('Share link copied to clipboard!', 'success');
    } else {
        showToast('Share token not generated.', 'warning');
    }
}
