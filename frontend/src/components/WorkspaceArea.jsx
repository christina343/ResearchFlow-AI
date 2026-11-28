import React, { useState } from 'react';

// Crisp SVG Icons for Workflow Navigation Tabs
const TabIconPlan = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
    <polyline points="14 2 14 8 20 8" />
    <line x1="16" y1="13" x2="8" y2="13" />
    <line x1="16" y1="17" x2="8" y2="17" />
    <line x1="10" y1="9" x2="8" y2="9" />
  </svg>
);

const TabIconSources = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
    <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
  </svg>
);

const TabIconVerify = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
    <polyline points="9 12 11 14 15 10" />
  </svg>
);

const TabIconSynthesis = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <circle cx="18" cy="5" r="3" />
    <circle cx="6" cy="12" r="3" />
    <circle cx="18" cy="19" r="3" />
    <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
    <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
  </svg>
);

const TabIconReport = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
    <polyline points="14 2 14 8 20 8" />
    <line x1="16" y1="13" x2="8" y2="13" />
    <line x1="16" y1="17" x2="8" y2="17" />
  </svg>
);

const ExternalLinkIcon = () => (
  <svg className="external-icon" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
    <polyline points="15 3 21 3 21 9" />
    <line x1="10" y1="14" x2="21" y2="3" />
  </svg>
);

const CheckIcon = () => (
  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <polyline points="20 6 9 17 4 12" />
  </svg>
);

const AlertIcon = () => (
  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <circle cx="12" cy="12" r="10" />
    <line x1="12" y1="8" x2="12" y2="12" />
    <line x1="12" y1="16" x2="12.01" y2="16" />
  </svg>
);

const QuestionIcon = () => (
  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <circle cx="12" cy="12" r="10" />
    <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3" />
    <line x1="12" y1="17" x2="12.01" y2="17" />
  </svg>
);

const WORKSPACE_TABS = [
  { id: 'plan', label: '1. Research Plan', icon: <TabIconPlan /> },
  { id: 'sources', label: '2. Literature & Web', icon: <TabIconSources /> },
  { id: 'factcheck', label: '3. Fact Verification', icon: <TabIconVerify /> },
  { id: 'analysis', label: '4. Synthesis & Insights', icon: <TabIconSynthesis /> },
  { id: 'report', label: '5. Executive Report', icon: <TabIconReport /> },
];

export default function WorkspaceArea({
  activeQuery,
  researchData,
  isLoading,
  onResetQuery,
}) {
  const [activeTab, setActiveTab] = useState('plan');
  const [sourceFilter, setSourceFilter] = useState('all'); // 'all' | 'academic' | 'web'
  const [claimFilter, setClaimFilter] = useState('all'); // 'all' | 'Supported' | 'Contradicted' | 'Uncertain'
  const [synthesisView, setSynthesisView] = useState('insights'); // 'insights' | 'findings' | 'patterns' | 'conflicts' | 'gaps'
  const [expandedAbstracts, setExpandedAbstracts] = useState({});

  const currentTopic = researchData?.research_topic || activeQuery;
  const objective = researchData?.research_objective || '';
  const questions = researchData?.research_questions || [];
  const keywords = researchData?.search_keywords || [];
  const searchQueries = researchData?.search_queries || [];
  const subtopics = researchData?.research_subtopics || [];
  const scope = researchData?.research_scope || '';

  // Stage 2 Sources Data
  const academicPapers = researchData?.academic_papers || [];
  const webSources = researchData?.web_sources || [];
  const totalSources = researchData?.total_sources ?? (academicPapers.length + webSources.length);
  const uniqueSources = researchData?.unique_sources ?? (academicPapers.length + webSources.length);
  const academicStatus = researchData?.academic_retrieval_status || (academicPapers.length > 0 ? 'completed' : 'pending');
  const webStatus = researchData?.web_search_status || (webSources.length > 0 ? 'completed' : 'pending');
  const retrievalWarnings = researchData?.retrieval_warnings || [];
  const webAgentStatus = researchData?.agents_status?.['Web Research Agent'] || (uniqueSources > 0 ? 'completed' : 'pending');

  // Stage 3 Fact-Checking Data
  const factCheckResult = researchData?.fact_check_result;
  const claims = factCheckResult?.claims || [];
  const factSummary = factCheckResult?.summary || {};
  const factAgentStatus =
    researchData?.fact_check_status ||
    researchData?.agents_status?.['Fact-Checking Agent'] ||
    factCheckResult?.verification_status ||
    (claims.length > 0 ? 'completed' : 'pending');

  const displayedClaims = claimFilter === 'all'
    ? claims
    : claims.filter((c) => c.status === claimFilter);

  const supportedCount = factSummary.supported_claims ?? claims.filter((c) => c.status === 'Supported').length;
  const contradictedCount = factSummary.contradicted_claims ?? claims.filter((c) => c.status === 'Contradicted').length;
  const uncertainCount = factSummary.uncertain_claims ?? claims.filter((c) => c.status === 'Uncertain').length;
  const totalClaimsCount = factSummary.total_claims ?? claims.length;

  // Stage 4 Synthesis & Insights Data
  const synthesisResult = researchData?.synthesis_result;
  const execSummary = synthesisResult?.executive_summary || '';
  const mainFindings = synthesisResult?.main_findings || [];
  const commonPatterns = synthesisResult?.common_patterns || [];
  const conflictingFindings = synthesisResult?.conflicting_findings || [];
  const researchGaps = synthesisResult?.research_gaps || [];
  const keyInsights = synthesisResult?.key_insights || [];
  const analysisAgentStatus =
    researchData?.synthesis_status ||
    researchData?.agents_status?.['Analysis Agent'] ||
    synthesisResult?.synthesis_status ||
    ((mainFindings.length > 0 || keyInsights.length > 0) ? 'completed' : 'pending');

  // Stage 5 Report Data
  const reportResult = researchData?.report_result;
  const reportAgentStatus =
    researchData?.report_status ||
    researchData?.agents_status?.['Report Generation Agent'] ||
    reportResult?.report_status ||
    (reportResult?.markdown_content ? 'completed' : 'pending');

  const handleDownloadMarkdown = () => {
    if (!reportResult?.markdown_content) return;
    const blob = new Blob([reportResult.markdown_content], { type: 'text/markdown;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const safeName = (currentTopic || 'research-report')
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

  const allSources = [...academicPapers, ...webSources];
  const displayedSources = sourceFilter === 'all'
    ? allSources
    : sourceFilter === 'academic'
      ? academicPapers
      : webSources;

  const toggleAbstract = (sourceId) => {
    setExpandedAbstracts((prev) => ({
      ...prev,
      [sourceId]: !prev[sourceId],
    }));
  };

  // Helper to format source provider name cleanly
  const formatProviderName = (provider) => {
    if (!provider) return null;
    switch (provider.toLowerCase()) {
      case 'openalex':
        return 'OpenAlex';
      case 'crossref':
        return 'Crossref';
      case 'semantic_scholar':
        return 'Semantic Scholar';
      case 'tavily':
        return 'Tavily Academic';
      case 'serper':
        return 'Google Scholar';
      case 'duckduckgo':
        return 'Web Index';
      default:
        return provider;
    }
  };

  return (
    <section className="workspace-section" aria-label="Research Workspace">
      <div className="workspace-header">
        <div>
          <div className="workspace-title-row">
            <h2 className="section-title">Research Workspace</h2>
            <span className="badge badge-accent">
              {researchData ? 'Active Investigation Session' : 'Workspace Ready'}
            </span>
          </div>
          <p className="section-desc">
            Autonomous multi-agent orchestration streaming hypotheses, peer-reviewed literature discoveries, empirical verification, and synthesis.
          </p>
        </div>

        {(activeQuery || researchData) && (
          <button
            type="button"
            className="secondary-btn"
            onClick={onResetQuery}
            disabled={isLoading}
            title="Reset active research query"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" />
              <path d="M21 3v5h-5" />
              <path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" />
              <path d="M8 16H3v5" />
            </svg>
            <span>Reset Workspace</span>
          </button>
        )}
      </div>

      {!activeQuery && !researchData && !isLoading ? (
        <div className="workspace-empty-state">
          <div className="empty-icon-circle" aria-hidden="true">
            <svg
              width="32"
              height="32"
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
              <line x1="10" y1="9" x2="8" y2="9" />
            </svg>
          </div>
          <h3 className="empty-title">Investigation Workspace Awaiting Inquiry</h3>
          <p className="empty-desc">
            Enter a research inquiry or academic hypothesis in the console above and select <strong>&quot;Start Research&quot;</strong> to deploy the five-stage agent pipeline.
          </p>
          <div className="pipeline-preview-pills" aria-label="Pipeline sequence preview">
            <span className="preview-step">Stage 1: Plan</span>
            <span className="preview-arrow">→</span>
            <span className="preview-step">Stage 2: Literature</span>
            <span className="preview-arrow">→</span>
            <span className="preview-step">Stage 3: Verification</span>
            <span className="preview-arrow">→</span>
            <span className="preview-step">Stage 4: Synthesis</span>
            <span className="preview-arrow">→</span>
            <span className="preview-step">Stage 5: Report</span>
          </div>
        </div>
      ) : (
        <div className="workspace-active-card">
          {/* Active Query Banner */}
          <div className="active-query-banner">
            <div className="query-meta">
              <span className="meta-label">Active Research Inquiry</span>
              <h3 className="active-topic-text">&ldquo;{currentTopic}&rdquo;</h3>
            </div>
            <div className="query-status-badge">
              <span className={`status-badge-dot ${isLoading ? 'pulsing-dot' : 'solid-dot-success'}`}></span>
              <span>
                {isLoading
                  ? 'Orchestrating via LangGraph & Scholarly APIs...'
                  : reportAgentStatus === 'completed'
                    ? `Stages 1–5 Completed: Full Report Generated (${uniqueSources} Sources • ${claims.length} Claims)`
                    : analysisAgentStatus === 'completed'
                      ? `Stages 1–4 Completed: Insights Synthesized (${uniqueSources} Sources • ${claims.length} Claims)`
                      : factAgentStatus === 'completed'
                        ? `Stages 1–3 Completed: Facts Verified (${uniqueSources} Sources • ${claims.length} Claims)`
                        : webAgentStatus === 'completed'
                          ? `Stage 1 Plan & Stage 2 Literature Formulated (${uniqueSources} Sources)`
                          : webAgentStatus === 'partial'
                            ? `Stage 2 Partial Retrieval (${uniqueSources} Sources • Review Diagnostics)`
                            : uniqueSources > 0
                              ? `Stage 1 Plan & Stage 2 Literature Formulated (${uniqueSources} Sources)`
                              : 'Stage 1 Plan Formulated • Groq + LangGraph'}
              </span>
            </div>
          </div>

          {/* Five-Stage Workflow Navigation Bar */}
          <div className="workspace-tabs-bar" role="tablist">
            {WORKSPACE_TABS.map((tab) => {
              let statusPill = null;
              if (researchData) {
                if (tab.id === 'plan') {
                  statusPill = <span className="tab-status-pill status-ready">Ready</span>;
                } else if (tab.id === 'sources') {
                  const sClass = webAgentStatus === 'completed'
                    ? 'status-ready'
                    : webAgentStatus === 'partial'
                      ? 'status-partial'
                      : (webAgentStatus === 'failed' || webAgentStatus === 'blocked')
                        ? 'status-failed'
                        : 'status-ready';
                  const sText = uniqueSources > 0
                    ? `${uniqueSources} Sources`
                    : webAgentStatus === 'completed'
                      ? 'Completed'
                      : webAgentStatus === 'partial'
                        ? 'Partial'
                        : webAgentStatus === 'blocked'
                          ? 'Blocked'
                          : webAgentStatus === 'failed'
                            ? 'Failed'
                            : webAgentStatus === 'empty'
                              ? 'Empty'
                              : 'Pending';
                  statusPill = (
                    <span className={`tab-status-pill ${sClass}`}>
                      {sText}
                    </span>
                  );
                } else if (tab.id === 'factcheck') {
                  const fClass = factAgentStatus === 'completed'
                    ? 'status-ready'
                    : factAgentStatus === 'partial'
                      ? 'status-partial'
                      : (factAgentStatus === 'failed' || factAgentStatus === 'blocked')
                        ? 'status-failed'
                        : 'status-pending';
                  const fText = claims.length > 0
                    ? `${claims.length} Claims`
                    : factAgentStatus === 'completed'
                      ? 'Completed'
                      : factAgentStatus === 'partial'
                        ? 'Partial'
                        : factAgentStatus === 'blocked'
                          ? 'Blocked'
                          : factAgentStatus === 'failed'
                            ? 'Failed'
                            : factAgentStatus === 'empty'
                              ? 'Empty'
                              : 'Pending';
                  statusPill = (
                    <span className={`tab-status-pill ${fClass}`}>
                      {fText}
                    </span>
                  );
                } else if (tab.id === 'analysis') {
                  const aClass = analysisAgentStatus === 'completed'
                    ? 'status-ready'
                    : analysisAgentStatus === 'partial'
                      ? 'status-partial'
                      : (analysisAgentStatus === 'failed' || analysisAgentStatus === 'blocked')
                        ? 'status-failed'
                        : 'status-pending';
                  const aText = analysisAgentStatus === 'completed'
                    ? 'Completed'
                    : analysisAgentStatus === 'partial'
                      ? 'Partial'
                      : analysisAgentStatus === 'blocked'
                        ? 'Blocked'
                        : analysisAgentStatus === 'failed'
                          ? 'Failed'
                          : analysisAgentStatus === 'empty'
                            ? 'Empty'
                            : 'Pending';
                  statusPill = (
                    <span className={`tab-status-pill ${aClass}`}>
                      {aText}
                    </span>
                  );
                } else if (tab.id === 'report') {
                  const rClass = reportAgentStatus === 'completed'
                    ? 'status-ready'
                    : reportAgentStatus === 'partial'
                      ? 'status-partial'
                      : (reportAgentStatus === 'failed' || reportAgentStatus === 'blocked')
                        ? 'status-failed'
                        : 'status-pending';
                  const rText = reportAgentStatus === 'completed'
                    ? 'Completed'
                    : reportAgentStatus === 'partial'
                      ? 'Partial'
                      : reportAgentStatus === 'blocked'
                        ? 'Blocked'
                        : reportAgentStatus === 'failed'
                          ? 'Failed'
                          : reportAgentStatus === 'empty'
                            ? 'Empty'
                            : 'Pending';
                  statusPill = (
                    <span className={`tab-status-pill ${rClass}`}>
                      {rText}
                    </span>
                  );
                } else {
                  statusPill = <span className="tab-status-pill status-pending">Pending</span>;
                }
              }

              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === tab.id}
                  className={`tab-btn ${activeTab === tab.id ? 'active' : ''}`}
                  onClick={() => setActiveTab(tab.id)}
                >
                  <span className="tab-icon">{tab.icon}</span>
                  <span className="tab-label-text">{tab.label}</span>
                  {statusPill}
                </button>
              );
            })}
          </div>

          <div className="tab-content-area">
            {isLoading ? (
              <div className="workspace-loading-state">
                <span className="spinner-large" aria-hidden="true"></span>
                <p className="loading-title">Orchestrating Multi-Agent Research Workflow</p>
                <p className="loading-desc">
                  Executing LangGraph state machine: Formulating topic-specific plan with Groq LLM, querying Semantic Scholar Academic Graph for peer-reviewed literature, executing general web searches, deduplicating records, and calculating relevance rankings...
                </p>
              </div>
            ) : (
              <>
                {/* ----------------- TAB 1: RESEARCH PLAN ----------------- */}
                {activeTab === 'plan' && (
                  <div className="tab-pane" role="tabpanel">
                    <div className="pane-header">
                      <div>
                        <h4>Research Plan & Sub-Question Breakdown</h4>
                        <p className="pane-sub">
                          Formulated by the Research Planner Agent with Groq LLM reasoning and LangGraph schema validation.
                        </p>
                      </div>
                      <div className="agent-status-tag tag-completed">
                        <span className="tag-dot"></span>
                        <span>Research Planner: Completed</span>
                      </div>
                    </div>

                    {researchData?.message && (
                      <div className="backend-message-box">
                        <svg
                          width="16"
                          height="16"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          aria-hidden="true"
                        >
                          <circle cx="12" cy="12" r="10" />
                          <line x1="12" y1="16" x2="12" y2="12" />
                          <line x1="12" y1="8" x2="12.01" y2="8" />
                        </svg>
                        <span>{researchData.message}</span>
                      </div>
                    )}

                    {/* 1. Research Objective */}
                    {objective && (
                      <div className="plan-block">
                        <div className="plan-block-title-row">
                          <h5 className="plan-block-title">Primary Research Objective</h5>
                          <span className="pill-small">Formulated Aim</span>
                        </div>
                        <div className="objective-card">
                          <svg
                            className="objective-icon"
                            width="18"
                            height="18"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="2"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            aria-hidden="true"
                          >
                            <circle cx="12" cy="12" r="10" />
                            <circle cx="12" cy="12" r="6" />
                            <circle cx="12" cy="12" r="2" />
                          </svg>
                          <p className="objective-text">{objective}</p>
                        </div>
                      </div>
                    )}

                    {/* 2. Research Questions */}
                    <div className="plan-block">
                      <div className="plan-block-title-row">
                        <h5 className="plan-block-title">
                          Formulated Research Questions ({questions.length})
                        </h5>
                        <span className="pill-small">Planner Output</span>
                      </div>

                      {questions.length > 0 ? (
                        <div className="questions-list">
                          {questions.map((question, index) => (
                            <div key={index} className="question-card">
                              <span className="question-index">Q{index + 1}</span>
                              <p className="question-text">{question}</p>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="placeholder-info">
                          No research questions generated yet. Submit an inquiry above to generate questions.
                        </p>
                      )}
                    </div>

                    {/* 3. Research Subtopics */}
                    {subtopics.length > 0 && (
                      <div className="plan-block">
                        <div className="plan-block-title-row">
                          <h5 className="plan-block-title">
                            Key Thematic Subtopics ({subtopics.length})
                          </h5>
                          <span className="pill-small">Modular Focus Areas</span>
                        </div>
                        <div className="subtopics-grid">
                          {subtopics.map((subtopic, index) => (
                            <div key={index} className="subtopic-card">
                              <span className="subtopic-num">{index + 1}</span>
                              <span className="subtopic-title">{subtopic}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* 4. Search Keywords */}
                    <div className="plan-block">
                      <div className="plan-block-title-row">
                        <h5 className="plan-block-title">
                          Derived Search Keywords ({keywords.length})
                        </h5>
                        <span className="pill-small">Academic Indexing Terms</span>
                      </div>

                      {keywords.length > 0 ? (
                        <div className="keywords-wrap">
                          {keywords.map((kw, index) => (
                            <span key={index} className="keyword-tag">
                              <span className="kw-hash">#</span>
                              <span>{kw}</span>
                            </span>
                          ))}
                        </div>
                      ) : (
                        <p className="placeholder-info">No keywords derived yet.</p>
                      )}
                    </div>

                    {/* 5. Recommended Web Search Queries */}
                    {searchQueries.length > 0 && (
                      <div className="plan-block">
                        <div className="plan-block-title-row">
                          <h5 className="plan-block-title">
                            Executed Academic & Web Search Queries ({searchQueries.length})
                          </h5>
                          <span className="pill-small">Dispatched to Web Research Agent</span>
                        </div>
                        <div className="queries-list">
                          {searchQueries.map((query, index) => (
                            <div key={index} className="query-item">
                              <span className="query-code-icon" aria-hidden="true">
                                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                  <circle cx="11" cy="11" r="8" />
                                  <line x1="21" y1="21" x2="16.65" y2="16.65" />
                                </svg>
                              </span>
                              <code className="query-text">{query}</code>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* 6. Research Scope */}
                    {scope && (
                      <div className="plan-block">
                        <div className="plan-block-title-row">
                          <h5 className="plan-block-title">Investigation Scope & Methodological Boundaries</h5>
                          <span className="pill-small">Scope Boundary</span>
                        </div>
                        <div className="scope-box">
                          <p className="scope-text">{scope}</p>
                        </div>
                      </div>
                    )}

                    <div className="next-step-hint">
                      <span className="hint-label">Pipeline Transition:</span>
                      <span>
                        Stage 1 is complete. These search queries and keywords feed directly into the Web Research Agent in Stage 2 to retrieve academic papers and authoritative web sources.
                      </span>
                    </div>
                  </div>
                )}

                {/* ----------------- TAB 2: STAGE 2 LITERATURE & WEB ----------------- */}
                {activeTab === 'sources' && (
                  <div className="tab-pane" role="tabpanel">
                    <div className="pane-header">
                      <div>
                        <h4>Academic Literature & Authoritative Web Sources</h4>
                        <p className="pane-sub">
                          Peer-reviewed publications from Semantic Scholar, OpenAlex, and Crossref alongside verified web research sources.
                        </p>
                      </div>
                      <div className={`agent-status-tag tag-${webAgentStatus}`}>
                        <span className="tag-dot"></span>
                        <span>Web Research Agent: {webAgentStatus.toUpperCase()}</span>
                      </div>
                    </div>

                    {/* Stats & Retrieval Indicators Bar */}
                    <div className="sources-metrics-grid">
                      <div className="metric-box">
                        <div className="metric-val">{totalSources}</div>
                        <div className="metric-label">Total Raw Retrieved</div>
                      </div>
                      <div className="metric-box">
                        <div className="metric-val metric-val-highlight">{uniqueSources}</div>
                        <div className="metric-label">Unique Deduplicated</div>
                      </div>
                      <div className="metric-box">
                        <div className="metric-val">{academicPapers.length}</div>
                        <div className="metric-label">Peer-Reviewed Papers</div>
                      </div>
                      <div className="metric-box">
                        <div className="metric-val">{webSources.length}</div>
                        <div className="metric-label">Authoritative Web Sources</div>
                      </div>
                    </div>

                    {/* Service Status Badges */}
                    <div className="services-status-bar">
                      <div className="service-status-item">
                        <span className="service-name">Academic Literature APIs:</span>
                        <span className={`service-pill status-${academicStatus}`}>
                          ● {academicStatus.toUpperCase()}
                        </span>
                      </div>
                      <div className="service-status-item">
                        <span className="service-name">Web Search Index:</span>
                        <span className={`service-pill status-${webStatus}`}>
                          ● {webStatus.toUpperCase()}
                        </span>
                      </div>
                    </div>

                    {/* Informational Warnings/Diagnostics */}
                    {retrievalWarnings.length > 0 && (
                      <div className="retrieval-warning-box">
                        <span className="warning-icon" aria-hidden="true"><AlertIcon /></span>
                        <div>
                          <strong>Retrieval Diagnostics:</strong>
                          <ul className="warning-list">
                            {retrievalWarnings.map((warn, i) => (
                              <li key={i}>{warn}</li>
                            ))}
                          </ul>
                        </div>
                      </div>
                    )}

                    {/* Filter Pills */}
                    <div className="source-filter-bar">
                      <button
                        type="button"
                        className={`filter-btn ${sourceFilter === 'all' ? 'active' : ''}`}
                        onClick={() => setSourceFilter('all')}
                      >
                        All Sources ({uniqueSources})
                      </button>
                      <button
                        type="button"
                        className={`filter-btn ${sourceFilter === 'academic' ? 'active' : ''}`}
                        onClick={() => setSourceFilter('academic')}
                      >
                        Academic Papers ({academicPapers.length})
                      </button>
                      <button
                        type="button"
                        className={`filter-btn ${sourceFilter === 'web' ? 'active' : ''}`}
                        onClick={() => setSourceFilter('web')}
                      >
                        Web Sources ({webSources.length})
                      </button>
                    </div>

                    {/* Sources Cards List */}
                    {displayedSources.length > 0 ? (
                      <div className="sources-list">
                        {displayedSources.map((source, index) => {
                          const isAcademic = source.source_type === 'academic_paper';
                          const isExpanded = expandedAbstracts[source.source_id];
                          const hasLongAbstract = source.abstract && source.abstract.length > 250;
                          const relevancePct = source.relevance_score != null
                            ? Math.round(source.relevance_score * 100)
                            : null;
                          const providerFormatted = formatProviderName(source.source_provider);

                          return (
                            <div key={source.source_id || index} className="source-card">
                              <div className="source-card-header">
                                <div className="source-badges-left">
                                  <span className={`source-type-badge ${isAcademic ? 'badge-academic' : 'badge-web'}`}>
                                    {isAcademic ? 'Peer-Reviewed Paper' : 'Web Resource'}
                                  </span>
                                  {providerFormatted && (
                                    <span className="source-provider-badge">
                                      {providerFormatted}
                                    </span>
                                  )}
                                  {source.year && (
                                    <span className="source-year-badge">{source.year}</span>
                                  )}
                                  {source.citation_count != null && (
                                    <span className="source-citation-badge">
                                      {source.citation_count} Citations
                                    </span>
                                  )}
                                </div>

                                {relevancePct != null && (
                                  <div className="relevance-score-badge" title="Algorithmic relevance to topic, research questions, and keywords">
                                    <span>Relevance:</span>
                                    <strong>{relevancePct}%</strong>
                                  </div>
                                )}
                              </div>

                              {/* Title with live link */}
                              <h5 className="source-title">
                                {source.url ? (
                                  <a
                                    href={source.url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="source-link"
                                  >
                                    <span>{source.title}</span>
                                    <ExternalLinkIcon />
                                  </a>
                                ) : (
                                  <span>{source.title}</span>
                                )}
                              </h5>

                              {/* Authors & Venue */}
                              <div className="source-meta-row">
                                {source.authors && (
                                  <div className="source-authors">
                                    <span className="meta-label">Authors:</span>
                                    <span>{Array.isArray(source.authors) ? source.authors.join(', ') : source.authors}</span>
                                  </div>
                                )}
                                {source.venue && (
                                  <div className="source-venue">
                                    <span className="meta-label">Journal / Venue:</span>
                                    <span>{source.venue}</span>
                                  </div>
                                )}
                                {source.publication_date && !source.venue && (
                                  <div className="source-date">
                                    <span className="meta-label">Published:</span>
                                    <span>{source.publication_date}</span>
                                  </div>
                                )}
                              </div>

                              {/* Abstract / Synopsis */}
                              {source.abstract && (
                                <div className="source-abstract-box">
                                  <p className="abstract-text">
                                    {hasLongAbstract && !isExpanded
                                      ? `${source.abstract.slice(0, 250)}...`
                                      : source.abstract}
                                  </p>
                                  {hasLongAbstract && (
                                    <button
                                      type="button"
                                      className="abstract-toggle-btn"
                                      onClick={() => toggleAbstract(source.source_id)}
                                    >
                                      {isExpanded ? 'Collapse Abstract ↑' : 'Read Full Abstract ↓'}
                                    </button>
                                  )}
                                </div>
                              )}

                              {/* Relevant Passages */}
                              {source.relevant_passages && source.relevant_passages.length > 0 && !source.abstract && (
                                <div className="source-passages-box">
                                  <span className="passages-label">Extracted Literature Excerpt:</span>
                                  <blockquote className="passage-quote">
                                    &ldquo;{source.relevant_passages[0]}&rdquo;
                                  </blockquote>
                                </div>
                              )}

                              {/* Card Footer: DOI, Open Access PDF, Query tag */}
                              <div className="source-card-footer">
                                <div className="source-links-group">
                                  {source.doi && (
                                    <a
                                      href={`https://doi.org/${source.doi}`}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className="meta-link-pill doi-pill"
                                      title="Open canonical Digital Object Identifier"
                                    >
                                      DOI: {source.doi}
                                    </a>
                                  )}
                                  {source.open_access_pdf_url && (
                                    <a
                                      href={source.open_access_pdf_url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className="meta-link-pill pdf-pill"
                                      title="Open free Open-Access PDF document"
                                    >
                                      Open-Access PDF
                                      <ExternalLinkIcon />
                                    </a>
                                  )}
                                  {source.url && !source.doi && (
                                    <a
                                      href={source.url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className="meta-link-pill web-pill"
                                    >
                                      Canonical Link
                                      <ExternalLinkIcon />
                                    </a>
                                  )}
                                </div>

                                {source.retrieved_from_query && (
                                  <span className="query-origin-tag" title="Query that retrieved this source">
                                    Query: <code>{source.retrieved_from_query}</code>
                                  </span>
                                )}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="empty-sources-box">
                        <p className="placeholder-info">
                          No {sourceFilter === 'all' ? '' : sourceFilter} sources match the current filter selection.
                        </p>
                      </div>
                    )}
                  </div>
                )}

                {/* ----------------- TAB 3: FACT CHECKING (STAGE 3) ----------------- */}
                {activeTab === 'factcheck' && (
                  <div className="tab-pane" role="tabpanel">
                    <div className="pane-header">
                      <div>
                        <h4>Fact Verification & Source Credibility Matrix</h4>
                        <p className="pane-sub">
                          Cross-examination of extracted claims, detection of conflicting empirical findings, and evidence verification.
                        </p>
                      </div>
                      <div className={`agent-status-tag tag-${factAgentStatus}`}>
                        <span className="tag-dot"></span>
                        <span>Fact-Checking Agent: {factAgentStatus.toUpperCase()}</span>
                      </div>
                    </div>

                    {claims.length > 0 ? (
                      <>
                        {/* Summary Metrics Grid */}
                        <div className="sources-metrics-grid">
                          <div className="metric-box">
                            <div className="metric-val">{totalClaimsCount}</div>
                            <div className="metric-label">Total Claims Evaluated</div>
                          </div>
                          <div className="metric-box">
                            <div className="metric-val" style={{ color: '#166534' }}>{supportedCount}</div>
                            <div className="metric-label">Supported Claims</div>
                          </div>
                          <div className="metric-box">
                            <div className="metric-val" style={{ color: '#991b1b' }}>{contradictedCount}</div>
                            <div className="metric-label">Contradicted Claims</div>
                          </div>
                          <div className="metric-box">
                            <div className="metric-val" style={{ color: '#92400e' }}>{uncertainCount}</div>
                            <div className="metric-label">Uncertain Claims</div>
                          </div>
                        </div>

                        {/* Consensus Callout Box */}
                        {factSummary.consensus_summary && (
                          <div className="consensus-summary-box">
                            <span className="consensus-icon" aria-hidden="true"><TabIconVerify /></span>
                            <div>
                              <strong>Literature Consensus & Scholarly Debates:</strong>
                              <p className="consensus-text">{factSummary.consensus_summary}</p>
                            </div>
                          </div>
                        )}

                        {/* Claim Filters */}
                        <div className="source-filter-bar">
                          <button
                            type="button"
                            className={`filter-btn ${claimFilter === 'all' ? 'active' : ''}`}
                            onClick={() => setClaimFilter('all')}
                          >
                            All Claims ({totalClaimsCount})
                          </button>
                          <button
                            type="button"
                            className={`filter-btn ${claimFilter === 'Supported' ? 'active' : ''}`}
                            onClick={() => setClaimFilter('Supported')}
                          >
                            Supported ({supportedCount})
                          </button>
                          <button
                            type="button"
                            className={`filter-btn ${claimFilter === 'Contradicted' ? 'active' : ''}`}
                            onClick={() => setClaimFilter('Contradicted')}
                          >
                            Contradicted ({contradictedCount})
                          </button>
                          <button
                            type="button"
                            className={`filter-btn ${claimFilter === 'Uncertain' ? 'active' : ''}`}
                            onClick={() => setClaimFilter('Uncertain')}
                          >
                            Uncertain ({uncertainCount})
                          </button>
                        </div>

                        {/* Claims Cards List */}
                        {displayedClaims.length > 0 ? (
                          <div className="claims-list">
                            {displayedClaims.map((claim, idx) => {
                              const statusClass =
                                claim.status === 'Supported'
                                  ? 'status-supported'
                                  : claim.status === 'Contradicted'
                                    ? 'status-contradicted'
                                    : 'status-uncertain';
                              const statusIcon =
                                claim.status === 'Supported'
                                  ? <CheckIcon />
                                  : claim.status === 'Contradicted'
                                    ? <AlertIcon />
                                    : <QuestionIcon />;
                              const confidencePct = Math.round((claim.confidence ?? 0.8) * 100);

                              return (
                                <div key={claim.claim_id || idx} className="claim-card">
                                  <div className="claim-card-header">
                                    <div className="claim-badges-left">
                                      <span className={`claim-status-badge ${statusClass}`}>
                                        <span className="claim-status-icon">{statusIcon}</span>
                                        <span>{claim.status}</span>
                                      </span>
                                      <span className="claim-confidence-pill">
                                        Confidence: {confidencePct}%
                                      </span>
                                    </div>

                                    {claim.primary_source_title && (
                                      <div title={claim.primary_source_title}>
                                        {claim.primary_source_url ? (
                                          <a
                                            href={claim.primary_source_url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="claim-source-link"
                                          >
                                            <span>Primary: {claim.primary_source_title}</span>
                                            <ExternalLinkIcon />
                                          </a>
                                        ) : (
                                          <span className="claim-source-link" style={{ color: '#475569' }}>
                                            Primary: {claim.primary_source_title}
                                          </span>
                                        )}
                                      </div>
                                    )}
                                  </div>

                                  {/* Claim Statement */}
                                  <h5 className="claim-statement-text">
                                    &ldquo;{claim.claim_text}&rdquo;
                                  </h5>

                                  {/* Explanation / Synthesis */}
                                  {claim.explanation && (
                                    <div className="claim-explanation-box">
                                      <strong>Verification Analysis:</strong> {claim.explanation}
                                    </div>
                                  )}

                                  {/* Grounded Evidence Citations */}
                                  {claim.evidence && claim.evidence.length > 0 && (
                                    <div className="claim-evidence-section">
                                      <div className="evidence-section-title">
                                        Corroborating Evidence & Source Citations ({claim.evidence.length})
                                      </div>
                                      <div className="evidence-items-list">
                                        {claim.evidence.map((ev, evIdx) => {
                                          const stanceClass =
                                            ev.stance === 'CONTRADICTS'
                                              ? 'stance-contradicts'
                                              : ev.stance === 'MENTIONS'
                                                ? 'stance-mentions'
                                                : 'stance-supports';

                                          return (
                                            <div key={evIdx} className="evidence-item-card">
                                              <div className="evidence-item-header">
                                                <span className={`evidence-stance-badge ${stanceClass}`}>
                                                  {ev.stance}
                                                </span>
                                                {ev.source_url ? (
                                                  <a
                                                    href={ev.source_url}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="evidence-source-link"
                                                  >
                                                    <span>{ev.source_title}</span>
                                                    <ExternalLinkIcon />
                                                  </a>
                                                ) : (
                                                  <span className="evidence-source-link" style={{ color: '#334155' }}>
                                                    {ev.source_title}
                                                  </span>
                                                )}
                                              </div>
                                              {ev.snippet && (
                                                <p className="evidence-snippet-quote">
                                                  &ldquo;{ev.snippet}&rdquo;
                                                </p>
                                              )}
                                            </div>
                                          );
                                        })}
                                      </div>
                                    </div>
                                  )}
                                </div>
                              );
                            })}
                          </div>
                        ) : (
                          <div className="empty-sources-box">
                            <p className="placeholder-info">
                              No claims match the &ldquo;{claimFilter}&rdquo; filter.
                            </p>
                          </div>
                        )}
                      </>
                    ) : factAgentStatus === 'pending' ? (
                      <div className="placeholder-box">
                        <p className="placeholder-info">
                          <strong>Agent Status: Pending (Stage 3 Standby)</strong> • The Fact-Checking Agent will ingest the {uniqueSources} collected literature sources to cross-examine empirical findings and detect conflicts.
                        </p>
                        <ul className="placeholder-checklist">
                          <li>Ingestion of {uniqueSources} collected literature sources queued</li>
                          <li>Claim cross-verification standby</li>
                          <li>Contradiction detection standby</li>
                          <li>Citation veracity engine standby</li>
                        </ul>
                      </div>
                    ) : factAgentStatus === 'failed' ? (
                      <div className="placeholder-box" style={{ borderColor: 'rgba(239, 68, 68, 0.4)' }}>
                        <p className="placeholder-info" style={{ color: '#dc2626' }}>
                          <strong>Fact Verification Failed</strong> • The Fact-Checking Agent encountered an error during cross-examination.
                        </p>
                        {factSummary.consensus_summary && (
                          <p style={{ marginTop: '0.5rem', fontSize: '0.85rem', color: '#6b7280' }}>
                            {factSummary.consensus_summary}
                          </p>
                        )}
                      </div>
                    ) : uniqueSources === 0 ? (
                      <div className="placeholder-box">
                        <p className="placeholder-info">
                          <strong>No factual claims evaluated.</strong> • Fact verification requires at least one qualifying literature source from Stage 2.
                        </p>
                      </div>
                    ) : (
                      <div className="placeholder-box">
                        <p className="placeholder-info">
                          <strong>No factual claims evaluated.</strong> • No empirical claims met verification criteria across the {uniqueSources} retrieved literature sources.
                        </p>
                      </div>
                    )}
                  </div>
                )}

                {/* ----------------- TAB 4: ANALYSIS (STAGE 4) ----------------- */}
                {activeTab === 'analysis' && (
                  <div className="tab-pane" role="tabpanel">
                    <div className="pane-header">
                      <div>
                        <h4>Synthesis, Evidence Modeling & Deep Insights</h4>
                        <p className="pane-sub">
                          Cross-study thematic patterns, conflicting empirical conclusions, open research gaps, and question-answering synthesis.
                        </p>
                      </div>
                      <div className={`agent-status-tag tag-${analysisAgentStatus}`}>
                        <span className="tag-dot"></span>
                        <span>Analysis Agent: {analysisAgentStatus.toUpperCase()}</span>
                      </div>
                    </div>

                    {(keyInsights.length > 0 || mainFindings.length > 0) ? (
                      <>
                        {/* Cautious Synthesis Banner for Partial Verification */}
                        {analysisAgentStatus === 'partial' && (
                          <div className="retrieval-warning-box" style={{ marginBottom: '1rem' }}>
                            <span className="warning-icon" aria-hidden="true"><AlertIcon /></span>
                            <div>
                              <strong>Cautious Synthesis Notice:</strong> Prior Stage 3 fact verification was partial. Cross-source conclusions should be interpreted cautiously pending complete corroboration.
                            </div>
                          </div>
                        )}

                        {/* Executive Summary Callout */}
                        {execSummary && (
                          <div className="consensus-summary-box">
                            <span className="consensus-icon" aria-hidden="true"><TabIconSynthesis /></span>
                            <div>
                              <strong>Executive Synthesis Overview:</strong>
                              <p className="consensus-text">{execSummary}</p>
                            </div>
                          </div>
                        )}

                        {/* Synthesis Metrics Grid */}
                        <div className="sources-metrics-grid">
                          <div className="metric-box">
                            <div className="metric-val" style={{ color: '#0369a1' }}>{keyInsights.length}</div>
                            <div className="metric-label">Key Insights</div>
                          </div>
                          <div className="metric-box">
                            <div className="metric-val" style={{ color: '#166534' }}>{mainFindings.length}</div>
                            <div className="metric-label">Main Findings</div>
                          </div>
                          <div className="metric-box">
                            <div className="metric-val" style={{ color: '#0f766e' }}>{commonPatterns.length}</div>
                            <div className="metric-label">Common Patterns</div>
                          </div>
                          <div className="metric-box">
                            <div className="metric-val" style={{ color: '#991b1b' }}>{conflictingFindings.length}</div>
                            <div className="metric-label">Conflicting Findings</div>
                          </div>
                          <div className="metric-box">
                            <div className="metric-val" style={{ color: '#92400e' }}>{researchGaps.length}</div>
                            <div className="metric-label">Research Gaps</div>
                          </div>
                        </div>

                        {/* Synthesis Sub-Navigation */}
                        <div className="source-filter-bar">
                          <button
                            type="button"
                            className={`filter-btn ${synthesisView === 'insights' ? 'active' : ''}`}
                            onClick={() => setSynthesisView('insights')}
                          >
                            Key Insights ({keyInsights.length})
                          </button>
                          <button
                            type="button"
                            className={`filter-btn ${synthesisView === 'findings' ? 'active' : ''}`}
                            onClick={() => setSynthesisView('findings')}
                          >
                            Main Findings ({mainFindings.length})
                          </button>
                          <button
                            type="button"
                            className={`filter-btn ${synthesisView === 'patterns' ? 'active' : ''}`}
                            onClick={() => setSynthesisView('patterns')}
                          >
                            Common Patterns ({commonPatterns.length})
                          </button>
                          <button
                            type="button"
                            className={`filter-btn ${synthesisView === 'conflicts' ? 'active' : ''}`}
                            onClick={() => setSynthesisView('conflicts')}
                          >
                            Conflicting Findings ({conflictingFindings.length})
                          </button>
                          <button
                            type="button"
                            className={`filter-btn ${synthesisView === 'gaps' ? 'active' : ''}`}
                            onClick={() => setSynthesisView('gaps')}
                          >
                            Research Gaps ({researchGaps.length})
                          </button>
                        </div>

                        {/* Sub-view: Key Insights */}
                        {synthesisView === 'insights' && (
                          <div className="claims-list">
                            {keyInsights.length > 0 ? (
                              keyInsights.map((insight, idx) => (
                                <div key={insight.id || idx} className="claim-card">
                                  <div className="claim-card-header">
                                    <div className="claim-badges-left">
                                      <span className="source-type-pill pill-academic">
                                        Target Question: {insight.target_research_question}
                                      </span>
                                      <span
                                        className={`claim-confidence-pill ${
                                          ['Low', 'Insufficient'].includes(insight.evidence_strength)
                                            ? 'pill-evidence-low'
                                            : insight.evidence_strength === 'High'
                                              ? 'pill-evidence-high'
                                              : ''
                                        }`}
                                      >
                                        Evidence: {insight.evidence_strength}
                                      </span>
                                      {insight.related_claim_ids && insight.related_claim_ids.map((cid, cIdx) => (
                                        <span key={cIdx} className="source-provider-tag" title="Stage 3 Claim Link">
                                          {cid}
                                        </span>
                                      ))}
                                    </div>
                                  </div>
                                  <div className="claim-body">
                                    <p className="claim-text" style={{ fontSize: '1.05rem', fontWeight: 600 }}>
                                      {insight.insight}
                                    </p>
                                    <p className="claim-explanation">
                                      <strong>Synthesis Rationale:</strong> {insight.synthesis_rationale}
                                    </p>
                                    {insight.citations && insight.citations.length > 0 && (
                                      <div className="claim-evidence-section">
                                        <div className="evidence-header-label">Grounding Citations:</div>
                                        <div className="evidence-items-list">
                                          {insight.citations.map((c, cIdx) => (
                                            <div key={c.source_id || cIdx} className="evidence-item-card">
                                              <div className="evidence-item-top">
                                                <span className="evidence-source-id">[{c.source_id}]</span>
                                                {c.url ? (
                                                  <a href={c.url} target="_blank" rel="noopener noreferrer" className="evidence-source-link">
                                                    <span>{c.title} {c.year ? `(${c.year})` : ''}</span>
                                                    <ExternalLinkIcon />
                                                  </a>
                                                ) : (
                                                  <span className="evidence-source-text">{c.title}</span>
                                                )}
                                              </div>
                                            </div>
                                          ))}
                                        </div>
                                      </div>
                                    )}
                                  </div>
                                </div>
                              ))
                            ) : (
                              <div className="empty-sources-box">
                                <p className="placeholder-info">No key insights formulated.</p>
                              </div>
                            )}
                          </div>
                        )}

                        {/* Sub-view: Main Findings */}
                        {synthesisView === 'findings' && (
                          <div className="claims-list">
                            {mainFindings.length > 0 ? (
                              mainFindings.map((f, idx) => (
                                <div key={f.id || idx} className="claim-card">
                                  <div className="claim-card-header">
                                    <div className="claim-badges-left">
                                      <span className={`claim-status-badge ${f.confidence < 0.6 ? 'status-uncertain' : 'status-supported'}`}>
                                        Finding: {f.title}
                                      </span>
                                      <span className="claim-confidence-pill">
                                        Confidence: {Math.round((f.confidence ?? 0.85) * 100)}%
                                      </span>
                                      {f.related_claim_ids && f.related_claim_ids.map((cid, cIdx) => (
                                        <span key={cIdx} className="source-provider-tag">
                                          {cid}
                                        </span>
                                      ))}
                                    </div>
                                  </div>
                                  <div className="claim-body">
                                    <p className="claim-text">{f.finding}</p>
                                    {f.supporting_sources && f.supporting_sources.length > 0 && (
                                      <div className="claim-evidence-section">
                                        <div className="evidence-header-label">Supporting Evidence Sources:</div>
                                        <div className="evidence-items-list">
                                          {f.supporting_sources.map((s, sIdx) => (
                                            <div key={s.source_id || sIdx} className="evidence-item-card">
                                              <div className="evidence-item-top">
                                                <span className="evidence-source-id">[{s.source_id}]</span>
                                                {s.url ? (
                                                  <a href={s.url} target="_blank" rel="noopener noreferrer" className="evidence-source-link">
                                                    <span>{s.title} {s.year ? `(${s.year})` : ''}</span>
                                                    <ExternalLinkIcon />
                                                  </a>
                                                ) : (
                                                  <span className="evidence-source-text">{s.title}</span>
                                                )}
                                              </div>
                                            </div>
                                          ))}
                                        </div>
                                      </div>
                                    )}
                                  </div>
                                </div>
                              ))
                            ) : (
                              <div className="empty-sources-box">
                                <p className="placeholder-info">No empirical findings synthesized.</p>
                              </div>
                            )}
                          </div>
                        )}

                        {/* Sub-view: Common Patterns */}
                        {synthesisView === 'patterns' && (
                          <div className="claims-list">
                            {commonPatterns.length > 0 ? (
                              commonPatterns.map((p, idx) => (
                                <div key={p.id || idx} className="claim-card">
                                  <div className="claim-card-header">
                                    <div className="claim-badges-left">
                                      <span className="source-type-pill pill-web">
                                        Theme: {p.theme}
                                      </span>
                                    </div>
                                  </div>
                                  <div className="claim-body">
                                    <p className="claim-text">{p.description}</p>
                                    {p.affected_sectors_or_domains && p.affected_sectors_or_domains.length > 0 && (
                                      <div style={{ margin: '0.75rem 0', display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                                        <strong style={{ fontSize: '0.85rem', color: '#475569' }}>Prominent Sectors:</strong>
                                        {p.affected_sectors_or_domains.map((sec, secIdx) => (
                                          <span key={secIdx} className="source-provider-tag">{sec}</span>
                                        ))}
                                      </div>
                                    )}
                                    {p.sources && p.sources.length > 0 && (
                                      <div className="claim-evidence-section">
                                        <div className="evidence-header-label">Corroborating Literature:</div>
                                        <div className="evidence-items-list">
                                          {p.sources.map((s, sIdx) => (
                                            <div key={s.source_id || sIdx} className="evidence-item-card">
                                              <div className="evidence-item-top">
                                                <span className="evidence-source-id">[{s.source_id}]</span>
                                                {s.url ? (
                                                  <a href={s.url} target="_blank" rel="noopener noreferrer" className="evidence-source-link">
                                                    <span>{s.title}</span>
                                                    <ExternalLinkIcon />
                                                  </a>
                                                ) : (
                                                  <span className="evidence-source-text">{s.title}</span>
                                                )}
                                              </div>
                                            </div>
                                          ))}
                                        </div>
                                      </div>
                                    )}
                                  </div>
                                </div>
                              ))
                            ) : (
                              <div className="empty-sources-box">
                                <p className="placeholder-info">No cross-cutting patterns identified.</p>
                              </div>
                            )}
                          </div>
                        )}

                        {/* Sub-view: Conflicting Findings */}
                        {synthesisView === 'conflicts' && (
                          <div className="claims-list">
                            {conflictingFindings.length > 0 ? (
                              conflictingFindings.map((c, idx) => (
                                <div key={c.id || idx} className="claim-card" style={{ borderLeft: '4px solid #dc2626' }}>
                                  <div className="claim-card-header">
                                    <div className="claim-badges-left">
                                      <span className="claim-status-badge status-contradicted">
                                        Divergence: {c.topic_or_metric}
                                      </span>
                                    </div>
                                  </div>
                                  <div className="claim-body">
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1rem', margin: '0.75rem 0' }}>
                                      <div style={{ background: '#fef2f2', border: '1px solid #fecaca', borderRadius: '6px', padding: '0.85rem' }}>
                                        <strong style={{ color: '#991b1b', fontSize: '0.85rem' }}>Perspective A:</strong>
                                        <p style={{ margin: '0.4rem 0 0.6rem 0', fontSize: '0.9rem', color: '#1f2937' }}>{c.perspective_a}</p>
                                        {c.perspective_a_sources && c.perspective_a_sources.length > 0 && (
                                          <div style={{ fontSize: '0.8rem', color: '#6b7280' }}>
                                            Sources: {c.perspective_a_sources.map(s => s.source_id).join(', ')}
                                          </div>
                                        )}
                                      </div>
                                      <div style={{ background: '#f0f9ff', border: '1px solid #bae6fd', borderRadius: '6px', padding: '0.85rem' }}>
                                        <strong style={{ color: '#0369a1', fontSize: '0.85rem' }}>Perspective B:</strong>
                                        <p style={{ margin: '0.4rem 0 0.6rem 0', fontSize: '0.9rem', color: '#1f2937' }}>{c.perspective_b}</p>
                                        {c.perspective_b_sources && c.perspective_b_sources.length > 0 && (
                                          <div style={{ fontSize: '0.8rem', color: '#6b7280' }}>
                                            Sources: {c.perspective_b_sources.map(s => s.source_id).join(', ')}
                                          </div>
                                        )}
                                      </div>
                                    </div>
                                    <p className="claim-explanation">
                                      <strong>Methodological / Contextual Tradeoff:</strong> {c.explanation_or_tradeoff}
                                    </p>
                                    {c.resolution_or_consensus && (
                                      <p style={{ margin: '0.5rem 0 0 0', fontSize: '0.85rem', color: '#166534' }}>
                                        <strong>Consensus Status:</strong> {c.resolution_or_consensus}
                                      </p>
                                    )}
                                  </div>
                                </div>
                              ))
                            ) : (
                              <div className="empty-sources-box">
                                <p className="placeholder-info">No conflicting empirical conclusions detected across retrieved sources.</p>
                              </div>
                            )}
                          </div>
                        )}

                        {/* Sub-view: Research Gaps */}
                        {synthesisView === 'gaps' && (
                          <div className="claims-list">
                            {researchGaps.length > 0 ? (
                              researchGaps.map((g, idx) => (
                                <div key={g.id || idx} className="claim-card" style={{ borderLeft: '4px solid #d97706' }}>
                                  <div className="claim-card-header">
                                    <div className="claim-badges-left">
                                      <span className="claim-status-badge status-uncertain">
                                        Gap: {g.gap_title}
                                      </span>
                                      <span className="claim-confidence-pill">
                                        Priority: {g.severity_or_importance}
                                      </span>
                                    </div>
                                  </div>
                                  <div className="claim-body">
                                    <p className="claim-text">{g.description}</p>
                                    {g.suggested_methodology_or_data && (
                                      <p className="claim-explanation" style={{ background: '#fffbeb', borderColor: '#fde68a' }}>
                                        <strong>Suggested Empirical Approach:</strong> {g.suggested_methodology_or_data}
                                      </p>
                                    )}
                                    {g.associated_sources && g.associated_sources.length > 0 && (
                                      <div className="claim-evidence-section">
                                        <div className="evidence-header-label">Related Incomplete Records:</div>
                                        <div className="evidence-items-list">
                                          {g.associated_sources.map((s, sIdx) => (
                                            <div key={s.source_id || sIdx} className="evidence-item-card">
                                              <div className="evidence-item-top">
                                                <span className="evidence-source-id">[{s.source_id}]</span>
                                                {s.url ? (
                                                  <a href={s.url} target="_blank" rel="noopener noreferrer" className="evidence-source-link">
                                                    <span>{s.title}</span>
                                                    <ExternalLinkIcon />
                                                  </a>
                                                ) : (
                                                  <span className="evidence-source-text">{s.title}</span>
                                                )}
                                              </div>
                                            </div>
                                          ))}
                                        </div>
                                      </div>
                                    )}
                                  </div>
                                </div>
                              ))
                            ) : (
                              <div className="empty-sources-box">
                                <p className="placeholder-info">No open research gaps identified.</p>
                              </div>
                            )}
                          </div>
                        )}
                      </>
                    ) : analysisAgentStatus === 'pending' ? (
                      <div className="placeholder-box">
                        <p className="placeholder-info">
                          <strong>Agent Status: Pending (Stage 4 Standby)</strong> • The Synthesis & Insights Agent will synthesize validated claims across multi-source literature after verification is finalized.
                        </p>
                        <ul className="placeholder-checklist">
                          <li>Cross-study comparative synthesis standby</li>
                          <li>Thematic pattern identification standby</li>
                          <li>Empirical divergence & conflict resolution standby</li>
                          <li>Research gap & methodological limitation detection standby</li>
                          <li>Research question answering & evidence modeling standby</li>
                        </ul>
                      </div>
                    ) : analysisAgentStatus === 'blocked' ? (
                      <div className="placeholder-box" style={{ borderColor: 'rgba(239, 68, 68, 0.4)' }}>
                        <p className="placeholder-info" style={{ color: '#dc2626' }}>
                          <strong>Stage 4 Synthesis Blocked</strong> • Synthesis & Insights is blocked because Stage 3 Fact Verification encountered a failure. Scholarly synthesis requires verified empirical claims to ensure reliability.
                        </p>
                        {execSummary && (
                          <p style={{ marginTop: '0.5rem', fontSize: '0.85rem', color: '#6b7280' }}>
                            {execSummary}
                          </p>
                        )}
                      </div>
                    ) : analysisAgentStatus === 'failed' ? (
                      <div className="placeholder-box" style={{ borderColor: 'rgba(239, 68, 68, 0.4)' }}>
                        <p className="placeholder-info" style={{ color: '#dc2626' }}>
                          <strong>Synthesis & Insights Generation Failed</strong> • The Analysis Agent encountered an error during synthesis.
                        </p>
                        {execSummary && (
                          <p style={{ marginTop: '0.5rem', fontSize: '0.85rem', color: '#6b7280' }}>
                            {execSummary}
                          </p>
                        )}
                      </div>
                    ) : (
                      <div className="placeholder-box">
                        <p className="placeholder-info">
                          <strong>No synthesis generated.</strong> • Synthesis requires qualifying literature sources from Stage 2.
                        </p>
                      </div>
                    )}
                  </div>
                )}

                {/* ----------------- TAB 5: REPORT GENERATION (STAGE 5) ----------------- */}
                {activeTab === 'report' && (
                  <div className="tab-pane" role="tabpanel">
                    <div className="pane-header">
                      <div>
                        <h4>Executive Academic Research Report</h4>
                        <p className="pane-sub">
                          Comprehensive supervisor review dossier compiling objectives, literature, verified claims, and synthesis.
                        </p>
                      </div>
                      <div className={`agent-status-tag tag-${reportAgentStatus}`}>
                        <span className="tag-dot"></span>
                        <span>Report Generation Agent: {reportAgentStatus.toUpperCase()}</span>
                      </div>
                    </div>

                    {reportResult && reportResult.markdown_content && reportAgentStatus !== 'blocked' ? (
                      <div className="report-container">
                        {/* Download & Actions Toolbar */}
                        <div className="report-toolbar">
                          <div className="report-status-badge-wrap">
                            <span className={`service-pill status-${reportAgentStatus}`}>
                              ● {reportAgentStatus.toUpperCase()}
                            </span>
                            {reportResult.report_status === 'partial' && (
                              <span className="source-provider-tag" style={{ background: '#fffbeb', color: '#b45309', borderColor: '#fde68a' }}>
                                Preliminary Evidence Disclosed
                              </span>
                            )}
                          </div>
                          <button
                            type="button"
                            className="primary-btn download-btn"
                            onClick={handleDownloadMarkdown}
                            title="Download full executive report as a formatted Markdown (.md) document"
                          >
                            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                              <polyline points="7 10 12 15 17 10" />
                              <line x1="12" y1="15" x2="12" y2="3" />
                            </svg>
                            <span>Download Markdown Report</span>
                          </button>
                        </div>

                        {/* Partial Alert Notice if applicable */}
                        {reportResult.report_status === 'partial' && (
                          <div className="retrieval-warning-box" style={{ marginBottom: '1.25rem' }}>
                            <span className="warning-icon" aria-hidden="true"><AlertIcon /></span>
                            <div>
                              <strong>Academic Review Notice:</strong> This report incorporates preliminary or uncorroborated Stage 3 findings. Claims and insights have been qualified with limitations.
                            </div>
                          </div>
                        )}

                        {/* Executive Document Dossier Card */}
                        <div className="report-document-card">
                          <div className="report-doc-header">
                            <div className="report-doc-kicker">Research Dossier • University Demonstration</div>
                            <h3 className="report-main-title">{reportResult.report_title}</h3>
                            <div className="report-doc-meta">
                              <span><strong>Inquiry:</strong> {reportResult.research_topic}</span>
                              <span><strong>Grounded Records:</strong> {reportResult.references?.length || 0} Sources</span>
                              <span><strong>Pipeline:</strong> Stages 1–5 Finalized</span>
                            </div>
                          </div>

                          <div className="report-sections-flow">
                            {/* 1. Executive Summary */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">1. Executive Summary</h4>
                              <p className="report-sec-content">{reportResult.executive_summary}</p>
                            </section>

                            {/* 2. Research Objectives & Questions */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">2. Research Objectives and Questions</h4>
                              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                                {reportResult.objectives_and_questions}
                              </div>
                            </section>

                            {/* 3. Research Methodology */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">3. Research Methodology</h4>
                              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                                {reportResult.methodology}
                              </div>
                            </section>

                            {/* 4. Literature Review */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">4. Literature Review</h4>
                              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                                {reportResult.literature_review}
                              </div>
                            </section>

                            {/* 5. Verified Findings */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">5. Verified Findings</h4>
                              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                                {reportResult.verified_findings}
                              </div>
                            </section>

                            {/* 6. Synthesis and Key Insights */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">6. Synthesis and Key Insights</h4>
                              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                                {reportResult.synthesis_and_key_insights}
                              </div>
                            </section>

                            {/* 7. Conflicting Evidence */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">7. Conflicting Evidence</h4>
                              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                                {reportResult.conflicting_evidence}
                              </div>
                            </section>

                            {/* 8. Research Gaps */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">8. Research Gaps</h4>
                              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                                {reportResult.research_gaps}
                              </div>
                            </section>

                            {/* 9. Limitations */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">9. Limitations</h4>
                              <div className="report-sec-content markdown-prose" style={{ whiteSpace: 'pre-line' }}>
                                {reportResult.limitations}
                              </div>
                            </section>

                            {/* 10. Conclusion */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">10. Conclusion</h4>
                              <p className="report-sec-content">{reportResult.conclusion}</p>
                            </section>

                            {/* 11. References */}
                            <section className="report-section-block">
                              <h4 className="report-sec-heading">11. References</h4>
                              {Array.isArray(reportResult.references) && reportResult.references.length > 0 ? (
                                <ol className="report-references-list">
                                  {reportResult.references.map((ref, rIdx) => (
                                    <li key={ref.source_id || rIdx} className="report-ref-item">
                                      <div className="ref-citation-entry">
                                        {ref.url ? (
                                          <a href={ref.url} target="_blank" rel="noopener noreferrer" className="source-link">
                                            <span>{ref.title}</span>
                                            <ExternalLinkIcon />
                                          </a>
                                        ) : (
                                          <strong>{ref.title}</strong>
                                        )}
                                        <div className="ref-sub-details">
                                          <span>{Array.isArray(ref.authors) ? ref.authors.filter(Boolean).join(', ') : (ref.authors || 'Authors unlisted')}</span>
                                          {ref.year && <span> ({ref.year})</span>}
                                          {ref.venue && <span> • <em>{ref.venue}</em></span>}
                                          {ref.doi && <span> • DOI: {ref.doi}</span>}
                                        </div>
                                      </div>
                                    </li>
                                  ))}
                                </ol>
                              ) : (
                                <p className="report-sec-content">No bibliographic citations recorded.</p>
                              )}
                            </section>
                          </div>
                        </div>
                      </div>
                    ) : reportAgentStatus === 'blocked' ? (
                      <div className="placeholder-box" style={{ borderColor: 'rgba(239, 68, 68, 0.4)' }}>
                        <p className="placeholder-info" style={{ color: '#dc2626' }}>
                          <strong>Stage 5 Report Generation Blocked</strong> • Report compilation is halted because predecessor stages (Stage 3 Fact Verification or Stage 4 Synthesis) encountered an error. Scholarly reports cannot be compiled without verified findings.
                        </p>
                      </div>
                    ) : reportAgentStatus === 'pending' ? (
                      <div className="placeholder-box">
                        <p className="placeholder-info">
                          <strong>Agent Status: Pending (Stage 5 Standby)</strong> • The Report Generation Agent will produce structured section narratives and compile APA/IEEE citations into exportable Markdown once Stages 1 through 4 finalize.
                        </p>
                        <ul className="placeholder-checklist">
                          <li>Supervisor executive summary compilation standby</li>
                          <li>Literature review narrative synthesis standby</li>
                          <li>APA / IEEE reference index assembly standby</li>
                          <li>Full Markdown document compilation standby</li>
                        </ul>
                      </div>
                    ) : (
                      <div className="placeholder-box">
                        <p className="placeholder-info">
                          <strong>No report compiled.</strong> • Report generation requires qualifying literature sources from Stage 2.
                        </p>
                      </div>
                    )}
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
