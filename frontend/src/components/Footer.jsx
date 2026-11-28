import React from 'react';
import { Link } from '../router.jsx';

export default function Footer() {
  return (
    <footer className="app-footer">
      <div className="footer-top-row">
        <div className="footer-brand-info">
          <div className="footer-brand-title">
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="footer-icon"
              aria-hidden="true"
            >
              <path d="M12 2L2 7l10 5 10-5-10-5z" />
              <path d="M2 17l10 5 10-5" />
              <path d="M2 12l10 5 10-5" />
            </svg>
            <strong>ResearchFlow AI</strong>
          </div>
          <p className="footer-brand-desc">
            Autonomous Multi-Agent Scholarly Investigation & Fact Verification System
          </p>
        </div>

        <div className="footer-nav-links">
          <Link to="/" className="footer-link">Home</Link>
          <Link to="/workspace" className="footer-link">Research Workspace</Link>
          <Link to="/reports" className="footer-link">Reports</Link>
          <Link to="/about" className="footer-link">About</Link>
        </div>
      </div>

      <div className="footer-divider" />

      <div className="footer-bottom-row">
        <p className="footer-architecture">
          Engineered with React 19 • FastAPI • LangGraph • Groq LLaMA 3.3 • Semantic Scholar & OpenAlex APIs
        </p>
        <p className="footer-copyright">
          © 2026 ResearchFlow AI. Built for academic rigor, transparent provenance, and empirical reproducibility.
        </p>
      </div>
    </footer>
  );
}
