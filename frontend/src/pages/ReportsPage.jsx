import React from 'react';
import { Link } from '../router.jsx';
import { normalizeReport, countOccurrences, generateFallbackMarkdown } from '../reportUtils.js';

export default function ReportsPage({ researchData, activeQuery }) {
  // Check if report is directly available from state or local storage cache
  let rawReport = researchData?.report_result;
  let queryTitle = activeQuery;
  let reportDate = 'Current Session';

  if (!rawReport && typeof window !== 'undefined') {
    try {
      const cached = localStorage.getItem('researchflow_last_report');
      if (cached) {
        const parsed = JSON.parse(cached);
        if (parsed?.report && typeof parsed.report === 'object') {
          rawReport = parsed.report;
          queryTitle = parsed.query || queryTitle;
          reportDate = parsed.timestamp
            ? new Date(parsed.timestamp).toLocaleDateString(undefined, {
                year: 'numeric',
                month: 'long',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
              })
            : reportDate;
        } else if (parsed && typeof parsed === 'object') {
          // If cached directly as the report object
          rawReport = parsed;
        }
      }
    } catch {
      // Ignore localStorage read errors gracefully without deleting user's report
    }
  }

  // Safely normalize all fields at the data-loading boundary
  const normalizedReport = normalizeReport(rawReport, researchData);

  // Check if a report with real content exists
  const hasReportContent = Boolean(
    normalizedReport && (
      normalizedReport.markdown_content ||
      normalizedReport.executive_summary ||
      normalizedReport.literature_review ||
      normalizedReport.verified_findings_text ||
      normalizedReport.verified_findings_array.length > 0
    )
  );

  // Handle Markdown Download
  const handleDownloadMarkdown = () => {
    if (!normalizedReport) return;
    const mdContent = normalizedReport.markdown_content || generateFallbackMarkdown(normalizedReport, queryTitle);
    if (!mdContent) return;

    const blob = new Blob([mdContent], { type: 'text/markdown;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const safeName = (queryTitle || 'research')
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/(^-|-$)/g, '');
    link.href = url;
    link.setAttribute('download', `${safeName}-executive-report.md`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const handlePrint = () => {
    if (typeof window !== 'undefined') {
      window.print();
    }
  };

  // If no report is compiled yet, show clean academic empty state
  if (!hasReportContent) {
    return (
      <div className="reports-page-container">
        <div className="reports-page-header">
          <div>
            <h1 className="page-main-title">Executive Research Reports</h1>
            <p className="page-main-sub">
              Repository of verified scholarly dossiers synthesized from multi-agent investigations.
            </p>
          </div>
        </div>

        <div className="empty-reports-card">
          <div className="empty-reports-icon-box" aria-hidden="true">
            <svg
              width="36"
              height="36"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.75"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="16" y1="13" x2="8" y2="13" />
              <line x1="16" y1="17" x2="8" y2="17" />
              <polyline points="10 9 9 9 8 9" />
            </svg>
          </div>

          <h3 className="empty-reports-title">No Executive Reports Compiled Yet</h3>
          <p className="empty-reports-desc">
            Executive reports are synthesized in Stage 5 of the research pipeline after literature retrieval,
            tri-state fact verification, and cross-source insight generation have completed.
          </p>

          <Link to="/workspace" className="primary-btn empty-reports-cta">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M5 12h14" />
              <path d="M12 5l7 7-7 7" />
            </svg>
            <span>Launch Research Workspace</span>
          </Link>

          <div className="empty-reports-features">
            <span className="features-header">A completed executive report includes:</span>
            <div className="features-list-grid">
              <div className="feature-check-item">
                <span className="feature-check-icon">✓</span>
                <span>Executive Summary & Research Hypotheses</span>
              </div>
              <div className="feature-check-item">
                <span className="feature-check-icon">✓</span>
                <span>Literature Review & Methodological Scope</span>
              </div>
              <div className="feature-check-item">
                <span className="feature-check-icon">✓</span>
                <span>Fact-Verified Claims with Exact Evidence Quotes</span>
              </div>
              <div className="feature-check-item">
                <span className="feature-check-icon">✓</span>
                <span>Thematic Synthesis, Consensus & Conflicting Evidence</span>
              </div>
              <div className="feature-check-item">
                <span className="feature-check-icon">✓</span>
                <span>Identified Research Gaps & Practical Limitations</span>
              </div>
              <div className="feature-check-item">
                <span className="feature-check-icon">✓</span>
                <span>Complete Academic References with DOI / Web Links</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Calculate accurate metric counts regardless of whether data is array or string
  const findingsCount = normalizedReport.verified_findings_array.length > 0
    ? normalizedReport.verified_findings_array.length
    : (researchData?.fact_result?.claims?.length || countOccurrences(normalizedReport.verified_findings_text, /\[(?:SUPPORTED|CONTRADICTED|UNCERTAIN)\]/gi) || (normalizedReport.verified_findings_text ? 1 : 0));

  const insightsCount = normalizedReport.synthesis_insights_array.length > 0
    ? normalizedReport.synthesis_insights_array.length
    : (researchData?.synthesis_result?.key_insights?.length || countOccurrences(normalizedReport.synthesis_insights_text, /Insight \d+/gi) || (normalizedReport.synthesis_insights_text ? 1 : 0));

  const conflictsCount = normalizedReport.conflicting_evidence_array.length > 0
    ? normalizedReport.conflicting_evidence_array.length
    : (researchData?.synthesis_result?.conflicting_findings?.length || countOccurrences(normalizedReport.conflicting_evidence_text, /Tension \d+/gi) || (normalizedReport.conflicting_evidence_text && !normalizedReport.conflicting_evidence_text.toLowerCase().includes('no major conflicting') ? 1 : 0));

  const gapsCount = normalizedReport.research_gaps_array.length > 0
    ? normalizedReport.research_gaps_array.length
    : (researchData?.synthesis_result?.research_gaps?.length || countOccurrences(normalizedReport.research_gaps_text, /Gap \d+/gi) || (normalizedReport.research_gaps_text && !normalizedReport.research_gaps_text.toLowerCase().includes('no open research gaps') ? 1 : 0));

  const referencesCount = normalizedReport.references.length;

  return (
    <div className="reports-page-container">
      {/* Top Header & Actions */}
      <div className="reports-page-header">
        <div>
          <div className="report-doc-kicker">Executive Research Report • Stage 5 Complete</div>
          <h1 className="page-main-title">{normalizedReport.report_title}</h1>
          <p className="page-main-sub">
            Query: &ldquo;{queryTitle || 'Investigation'}&rdquo; • Compiled on {reportDate}
          </p>
        </div>

        <div className="report-actions-bar">
          <button
            type="button"
            className="secondary-btn"
            onClick={handlePrint}
            title="Print or export document as PDF"
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polyline points="6 9 6 2 18 2 18 9" />
              <path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2" />
              <rect x="6" y="14" width="12" height="8" />
            </svg>
            <span>Print / PDF</span>
          </button>

          <button
            type="button"
            className="primary-btn download-btn"
            onClick={handleDownloadMarkdown}
            title="Download full executive report as a formatted Markdown (.md) document"
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="7 10 12 15 17 10" />
              <line x1="12" y1="15" x2="12" y2="3" />
            </svg>
            <span>Download Dossier (.md)</span>
          </button>

          <Link to="/workspace" className="secondary-btn">
            Open in Workspace
          </Link>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="report-metrics-row">
        <div className="report-metric-chip">
          <span className="metric-chip-value">{findingsCount}</span>
          <span className="metric-chip-label">Verified Findings</span>
        </div>
        <div className="report-metric-chip">
          <span className="metric-chip-value">{insightsCount}</span>
          <span className="metric-chip-label">Synthesis Insights</span>
        </div>
        <div className="report-metric-chip">
          <span className="metric-chip-value">{conflictsCount}</span>
          <span className="metric-chip-label">Conflicting Points</span>
        </div>
        <div className="report-metric-chip">
          <span className="metric-chip-value">{gapsCount}</span>
          <span className="metric-chip-label">Research Gaps</span>
        </div>
        <div className="report-metric-chip">
          <span className="metric-chip-value">{referencesCount}</span>
          <span className="metric-chip-label">Academic References</span>
        </div>
      </div>

      {/* Main Document Body */}
      <div className="report-document-card">
        <div className="report-doc-header">
          <div className="report-doc-kicker">Research Dossier • Scholarly Investigation</div>
          <h2 className="report-main-title">{normalizedReport.report_title}</h2>
          <div className="report-doc-meta">
            <span><strong>Target Inquiry:</strong> {queryTitle || 'Academic Investigation'}</span>
            <span><strong>Compilation Date:</strong> {reportDate}</span>
            <span><strong>Authoring Agent:</strong> Stage 5 Report Generation Agent</span>
          </div>
        </div>

        <div className="report-sections-flow">
          {/* 1. Executive Summary */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">1. Executive Summary</h4>
            <p className="report-sec-content">{normalizedReport.executive_summary}</p>
          </section>

          {/* 2. Research Objectives and Questions */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">2. Research Objectives and Questions</h4>
            {normalizedReport.objectives_and_questions ? (
              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                {normalizedReport.objectives_and_questions}
              </div>
            ) : (
              <>
                <div className="report-sub-block">
                  <h5 className="report-sub-heading">Core Objectives:</h5>
                  {normalizedReport.research_objectives.length > 0 ? (
                    <ul className="report-bullets-list">
                      {normalizedReport.research_objectives.map((obj, i) => (
                        <li key={i}>{obj}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="report-empty-inline">No specific research objectives recorded.</p>
                  )}
                </div>
                <div className="report-sub-block">
                  <h5 className="report-sub-heading">Investigative Questions:</h5>
                  {normalizedReport.research_questions.length > 0 ? (
                    <ul className="report-bullets-list">
                      {normalizedReport.research_questions.map((q, i) => (
                        <li key={i}>{q}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="report-empty-inline">No explicit research questions formulated.</p>
                  )}
                </div>
              </>
            )}
          </section>

          {/* 3. Research Methodology */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">3. Research Methodology</h4>
            <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
              {normalizedReport.methodology || 'Methodological review conducted via automated multi-agent scholarly investigation pipeline.'}
            </div>
          </section>

          {/* 4. Literature Review */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">4. Literature Review</h4>
            <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
              {normalizedReport.literature_review || 'Comprehensive cross-source literature synthesized across retrieved peer-reviewed databases.'}
            </div>
          </section>

          {/* 5. Verified Findings */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">5. Verified Findings</h4>
            {normalizedReport.verified_findings_array.length > 0 ? (
              <div className="report-findings-stack">
                {normalizedReport.verified_findings_array.map((finding, idx) => (
                  <div key={idx} className="report-finding-card">
                    <div className="report-finding-header">
                      <span className="finding-id-pill">{finding.claim_id || `C${idx + 1}`}</span>
                      <span className={`status-pill status-${(finding.status || 'uncertain').toLowerCase()}`}>
                        {finding.status}
                      </span>
                      {finding.confidence && (
                        <span className="finding-conf-pill">Confidence: {finding.confidence}</span>
                      )}
                    </div>
                    <p className="report-finding-claim">
                      <strong>Claim:</strong> {finding.claim_text}
                    </p>
                    {finding.verification_summary && (
                      <p className="report-finding-summary">
                        <strong>Verification Analysis:</strong> {finding.verification_summary}
                      </p>
                    )}
                    {finding.evidence_quote && (
                      <blockquote className="report-finding-quote">
                        &ldquo;{finding.evidence_quote}&rdquo;
                      </blockquote>
                    )}
                  </div>
                ))}
              </div>
            ) : normalizedReport.verified_findings_text ? (
              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                {normalizedReport.verified_findings_text}
              </div>
            ) : (
              <p className="report-sec-content">No verified claims recorded in this study.</p>
            )}
          </section>

          {/* 6. Synthesis and Key Insights */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">6. Synthesis and Key Insights</h4>
            {normalizedReport.synthesis_insights_array.length > 0 ? (
              <div className="report-insights-stack">
                {normalizedReport.synthesis_insights_array.map((insight, idx) => (
                  <div key={idx} className="report-insight-card">
                    <div className="report-insight-header">
                      <h5 className="report-insight-title">{insight.theme || `Theme ${idx + 1}`}</h5>
                      {insight.evidence_strength && (
                        <span className={`evidence-strength-badge badge-strength-${insight.evidence_strength.toLowerCase()}`}>
                          Evidence: {insight.evidence_strength}
                        </span>
                      )}
                    </div>
                    <p className="report-insight-body">{insight.synthesis_statement}</p>
                  </div>
                ))}
              </div>
            ) : normalizedReport.synthesis_insights_text ? (
              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                {normalizedReport.synthesis_insights_text}
              </div>
            ) : (
              <p className="report-sec-content">No thematic synthesis recorded in this study.</p>
            )}
          </section>

          {/* 7. Conflicting Evidence */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">7. Conflicting Evidence</h4>
            {normalizedReport.conflicting_evidence_array.length > 0 ? (
              <div className="report-conflicts-stack">
                {normalizedReport.conflicting_evidence_array.map((conf, idx) => (
                  <div key={idx} className="report-conflict-card">
                    <h5 className="report-conflict-topic">{conf.topic || `Debate Point ${idx + 1}`}</h5>
                    <p className="report-conflict-body">{conf.description}</p>
                  </div>
                ))}
              </div>
            ) : normalizedReport.conflicting_evidence_text ? (
              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                {normalizedReport.conflicting_evidence_text}
              </div>
            ) : (
              <p className="report-sec-content">No significant conflicting evidence or academic debate identified across the analyzed corpus.</p>
            )}
          </section>

          {/* 8. Research Gaps */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">8. Research Gaps</h4>
            {normalizedReport.research_gaps_array.length > 0 ? (
              <ul className="report-bullets-list">
                {normalizedReport.research_gaps_array.map((gap, idx) => (
                  <li key={idx} className="report-gap-item">{gap}</li>
                ))}
              </ul>
            ) : normalizedReport.research_gaps_text ? (
              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                {normalizedReport.research_gaps_text}
              </div>
            ) : (
              <p className="report-sec-content">No explicit research gaps identified.</p>
            )}
          </section>

          {/* 9. Limitations */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">9. Limitations</h4>
            <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
              {normalizedReport.limitations}
            </div>
          </section>

          {/* 10. Conclusion */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">10. Conclusion</h4>
            <p className="report-sec-content">{normalizedReport.conclusion}</p>
          </section>

          {/* 11. References */}
          <section className="report-section-block">
            <h4 className="report-sec-heading">11. References</h4>
            {normalizedReport.references.length > 0 ? (
              <div className="report-references-list">
                {normalizedReport.references.map((ref, idx) => {
                  if (!ref) return null;

                  if (typeof ref === 'string') {
                    return (
                      <div key={idx} className="report-ref-entry">
                        <span className="ref-index">[{idx + 1}]</span>
                        <div className="ref-details">
                          <div className="ref-citation-line">{ref}</div>
                        </div>
                      </div>
                    );
                  }

                  const authors = Array.isArray(ref.authors)
                    ? ref.authors.filter(Boolean).join(', ')
                    : (typeof ref.authors === 'string' ? ref.authors : 'Unknown Authors');
                  const year = ref.year ? `(${ref.year}).` : '.';
                  const title = ref.title || 'Untitled Reference';
                  const venue = ref.venue ? `${ref.venue}.` : '';
                  const url = ref.url || ref.doi || '';

                  return (
                    <div key={ref.source_id || idx} className="report-ref-entry">
                      <span className="ref-index">[{idx + 1}]</span>
                      <div className="ref-details">
                        <div className="ref-citation-line">
                          {authors} {year} <strong>{title}</strong> {venue && <em>{venue}</em>}
                        </div>
                        {url && (
                          <div className="ref-url-line">
                            <a
                              href={url.startsWith('http') ? url : `https://doi.org/${url}`}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="ref-external-link"
                            >
                              {url}
                            </a>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="report-sec-content">No explicit academic references cited in this report.</p>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
