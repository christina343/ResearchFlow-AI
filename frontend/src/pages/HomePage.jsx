import React from 'react';
import { Link } from '../router.jsx';
import { useRouter } from '../routerContext.js';

export default function HomePage({ onSelectTopic }) {
  const { navigate } = useRouter();

  const handleLaunchTopic = (topic) => {
    if (onSelectTopic) {
      onSelectTopic(topic);
    }
    navigate('/workspace');
  };

  const sampleQueries = [
    'Impact of remote work on employee productivity and mental well-being in tech',
    'Effectiveness of transformer-based attention models in clinical diagnosis',
    'Economic viability and grid stability of utility-scale solid-state battery storage',
    'Microplastic accumulation in marine trophic webs and bio-magnification hazards'
  ];

  return (
    <div className="home-page-container">
      {/* Hero Section */}
      <section className="hero-section">
        <div className="hero-badge">
          <span className="hero-badge-dot" />
          <span>Autonomous Multi-Agent Scholarly Investigation</span>
        </div>

        <h1 className="hero-title">
          Rigorous Academic Research, <br />
          <span className="hero-title-accent">Autonomously Grounded & Verified</span>
        </h1>

        <p className="hero-subtitle">
          ResearchFlow AI orchestrates five specialized autonomous agents to formulate hypotheses,
          retrieve peer-reviewed literature, rigorously verify claims against evidence, synthesize
          cross-domain themes, and generate publication-ready executive reports.
        </p>

        <div className="hero-actions">
          <Link to="/workspace" className="primary-btn hero-cta-btn">
            <span>Start Research Investigation</span>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M5 12h14" />
              <path d="M12 5l7 7-7 7" />
            </svg>
          </Link>
          <Link to="/about" className="secondary-btn hero-sec-btn">
            Explore Architecture
          </Link>
        </div>

        {/* Hero Highlights Bar */}
        <div className="hero-stats-bar">
          <div className="hero-stat-item">
            <span className="hero-stat-number">5</span>
            <span className="hero-stat-label">Specialized Agents</span>
          </div>
          <div className="hero-stat-item">
            <span className="hero-stat-number">Tri-State</span>
            <span className="hero-stat-label">Claim Verification</span>
          </div>
          <div className="hero-stat-item">
            <span className="hero-stat-number">Dual-Index</span>
            <span className="hero-stat-label">Scholarly Retrieval</span>
          </div>
          <div className="hero-stat-item">
            <span className="hero-stat-number">Zero</span>
            <span className="hero-stat-label">Fabricated Citations</span>
          </div>
        </div>
      </section>

      {/* 5-Stage Scientific Pipeline */}
      <section className="pipeline-section">
        <div className="section-header-centered">
          <span className="section-kicker">Five-Stage Pipeline</span>
          <h2 className="section-heading">How ResearchFlow AI Operates</h2>
          <p className="section-subheading">
            Each stage is owned by an autonomous, role-specialized agent orchestrated by a deterministic LangGraph state machine.
          </p>
        </div>

        <div className="pipeline-cards-grid">
          {/* Stage 1 */}
          <div className="pipeline-card">
            <div className="pipeline-card-top">
              <span className="pipeline-step-badge">Stage 01</span>
              <span className="pipeline-agent-name">Planning Agent</span>
            </div>
            <h3 className="pipeline-card-title">Problem Formulation & Strategy</h3>
            <p className="pipeline-card-desc">
              Decomposes user research queries into testable hypotheses, core questions, methodology
              requirements, and multi-query search strings.
            </p>
            <div className="pipeline-deliverable">
              <span className="deliverable-label">Outputs:</span> Objectives, research questions, search queries
            </div>
          </div>

          {/* Stage 2 */}
          <div className="pipeline-card">
            <div className="pipeline-card-top">
              <span className="pipeline-step-badge">Stage 02</span>
              <span className="pipeline-agent-name">Retrieval Agent</span>
            </div>
            <h3 className="pipeline-card-title">Dual-Index Scholarly Retrieval</h3>
            <p className="pipeline-card-desc">
              Searches Semantic Scholar and OpenAlex academic graph databases, deduplicating records
              and prioritizing peer-reviewed venues and authoritative institutions.
            </p>
            <div className="pipeline-deliverable">
              <span className="deliverable-label">Outputs:</span> DOIs, peer-reviewed papers, abstracts, authority scores
            </div>
          </div>

          {/* Stage 3 */}
          <div className="pipeline-card">
            <div className="pipeline-card-top">
              <span className="pipeline-step-badge">Stage 03</span>
              <span className="pipeline-agent-name">Fact Checker Agent</span>
            </div>
            <h3 className="pipeline-card-title">Tri-State Fact Verification</h3>
            <p className="pipeline-card-desc">
              Extracts verifiable factual propositions and matches them against retrieved source texts.
              Classifies each claim as Supported, Contradicted, or Uncertain with exact quotes.
            </p>
            <div className="pipeline-deliverable">
              <span className="deliverable-label">Outputs:</span> Verified claims, verbatim evidence quotes, confidence
            </div>
          </div>

          {/* Stage 4 */}
          <div className="pipeline-card">
            <div className="pipeline-card-top">
              <span className="pipeline-step-badge">Stage 04</span>
              <span className="pipeline-agent-name">Synthesis Agent</span>
            </div>
            <h3 className="pipeline-card-title">Synthesis & Insight Generation</h3>
            <p className="pipeline-card-desc">
              Identifies thematic consensus across papers, articulates conflicting findings with
              opposing evidence, and maps unresolved research gaps.
            </p>
            <div className="pipeline-deliverable">
              <span className="deliverable-label">Outputs:</span> Consensus themes, debate analysis, research gaps
            </div>
          </div>

          {/* Stage 5 */}
          <div className="pipeline-card">
            <div className="pipeline-card-top">
              <span className="pipeline-step-badge">Stage 05</span>
              <span className="pipeline-agent-name">Report Agent</span>
            </div>
            <h3 className="pipeline-card-title">Executive Scholarly Dossier</h3>
            <p className="pipeline-card-desc">
              Compiles all verified evidence, methodology, limitations, and citations into an executive
              academic report ready for supervisor review and Markdown export.
            </p>
            <div className="pipeline-deliverable">
              <span className="deliverable-label">Outputs:</span> Formal dossier, complete bibliography, Markdown file
            </div>
          </div>
        </div>
      </section>

      {/* Core Architectural Pillars */}
      <section className="pillars-section">
        <div className="section-header-centered">
          <span className="section-kicker">Integrity by Design</span>
          <h2 className="section-heading">Designed for Scholarly Rigor</h2>
          <p className="section-subheading">
            Unlike general-purpose conversational LLMs, ResearchFlow AI implements strict empirical controls.
          </p>
        </div>

        <div className="pillars-grid">
          <div className="pillar-item">
            <div className="pillar-icon-box">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              </svg>
            </div>
            <h4 className="pillar-title">Zero-Hallucination Policy</h4>
            <p className="pillar-desc">
              Claims are anchored directly to verbatim text extracted from retrieved papers. If evidence is insufficient,
              claims are marked Uncertain rather than guessed.
            </p>
          </div>

          <div className="pillar-item">
            <div className="pillar-icon-box">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="10" />
                <line x1="2" y1="12" x2="22" y2="12" />
                <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
              </svg>
            </div>
            <h4 className="pillar-title">Dual-Source Academic Grounding</h4>
            <p className="pillar-desc">
              Retrieves data via Semantic Scholar and OpenAlex REST APIs, ensuring access to peer-reviewed
              meta-analyses, citation counts, and authoritative publication venues.
            </p>
          </div>

          <div className="pillar-item">
            <div className="pillar-icon-box">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
              </svg>
            </div>
            <h4 className="pillar-title">Deterministic State Transitions</h4>
            <p className="pillar-desc">
              LangGraph orchestrates agent state handoffs. Downstream agents only run when upstream prerequisites
              succeed, preventing synthesis without verified sources.
            </p>
          </div>
        </div>
      </section>

      {/* Sample Inquiries Explorer */}
      <section className="sample-queries-section">
        <div className="section-header-centered">
          <span className="section-kicker">Quick Launch</span>
          <h2 className="section-heading">Try Sample Research Questions</h2>
          <p className="section-subheading">
            Select an academic inquiry to load it directly into the Research Workspace.
          </p>
        </div>

        <div className="sample-queries-grid">
          {sampleQueries.map((query, index) => (
            <button
              key={index}
              className="sample-query-card"
              onClick={() => handleLaunchTopic(query)}
            >
              <div className="sample-query-header">
                <span className="sample-query-tag">Sample #{index + 1}</span>
                <span className="sample-query-arrow">→</span>
              </div>
              <p className="sample-query-text">{query}</p>
            </button>
          ))}
        </div>
      </section>

      {/* Bottom CTA Banner */}
      <section className="cta-banner-section">
        <div className="cta-banner-card">
          <div className="cta-banner-text">
            <h3 className="cta-banner-title">Ready to Begin Your Investigation?</h3>
            <p className="cta-banner-desc">
              Enter any research question or hypothesis in the Research Workspace to run the complete 5-stage pipeline.
            </p>
          </div>
          <Link to="/workspace" className="primary-btn cta-banner-btn">
            Launch Workspace
          </Link>
        </div>
      </section>
    </div>
  );
}
