import React from 'react';

export default function Header({ backendStatus }) {
  const isHealthy = backendStatus === 'healthy';
  const isChecking = backendStatus === 'checking';

  return (
    <header className="app-header">
      <div className="header-brand">
        <div className="brand-logo" aria-hidden="true">
          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            {/* Academic compass & stacked research layers icon */}
            <path d="M12 2L2 7l10 5 10-5-10-5z" />
            <path d="M2 17l10 5 10-5" />
            <path d="M2 12l10 5 10-5" />
          </svg>
        </div>
        <div className="brand-text-block">
          <div className="brand-title-row">
            <h1 className="brand-title">ResearchFlow AI</h1>
            <span className="badge badge-accent">Autonomous Scholarly System</span>
          </div>
          <p className="brand-subtitle">
            Autonomous Multi-Agent Scholarly Investigation & Verification System
          </p>
        </div>
      </div>

      <div className="header-status-area">
        <div
          className={`status-pill ${
            isHealthy
              ? 'status-online'
              : isChecking
                ? 'status-pending'
                : 'status-failed'
          }`}
          title={
            isHealthy
              ? 'FastAPI LangGraph engine is connected'
              : isChecking
                ? 'Connecting to backend...'
                : 'FastAPI backend connection pending (run uvicorn backend.main:app --reload)'
          }
        >
          <span className="status-dot"></span>
          <span className="status-label">
            Engine:{' '}
            <strong>
              {isHealthy ? 'Connected (FastAPI + Groq)' : isChecking ? 'Connecting...' : 'Offline'}
            </strong>
          </span>
        </div>
      </div>
    </header>
  );
}
