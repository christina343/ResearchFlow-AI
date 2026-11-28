import React from 'react';
import ResearchInput from '../components/ResearchInput.jsx';
import WorkspaceArea from '../components/WorkspaceArea.jsx';
import AgentsOverview from '../components/AgentsOverview.jsx';
import { Link } from '../router.jsx';

export default function WorkspacePage({
  activeQuery,
  researchData,
  isLoading,
  errorMessage,
  onStartResearch,
  onResetQuery,
  onClearError,
  presetQuery = ''
}) {
  const hasCompletedReport = Boolean(researchData?.report_result?.markdown_content);

  return (
    <div className="workspace-page-container">
      {/* Banner if Stage 5 Report is ready */}
      {hasCompletedReport && (
        <div className="report-ready-banner">
          <div className="report-ready-content">
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="report-ready-icon"
              aria-hidden="true"
            >
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="16" y1="13" x2="8" y2="13" />
              <line x1="16" y1="17" x2="8" y2="17" />
              <polyline points="10 9 9 9 8 9" />
            </svg>
            <div>
              <strong>Executive Research Report Compiled:</strong> {researchData.report_result.report_title}
            </div>
          </div>
          <Link to="/reports" className="primary-btn view-report-link">
            Open in Reports View →
          </Link>
        </div>
      )}

      {/* Query Formulation Input */}
      <ResearchInput
        onStartResearch={onStartResearch}
        isLoading={isLoading}
        errorMessage={errorMessage}
        onClearError={onClearError}
        presetQuery={presetQuery}
      />

      {/* Five-Stage Tabbed Workspace */}
      <WorkspaceArea
        activeQuery={activeQuery}
        researchData={researchData}
        isLoading={isLoading}
        onResetQuery={onResetQuery}
      />

      {/* Agent Roster & Live Status Grid */}
      <AgentsOverview agentsStatus={researchData?.agents_status || {}} />
    </div>
  );
}
