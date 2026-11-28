import React from 'react';

const PLANNED_AGENTS = [
  {
    id: 1,
    name: 'Research Planner Agent',
    badge: 'Stage 1',
    role: 'Decomposes complex research questions into structured investigative sub-topics, formulates research methodologies, and sets execution milestones.',
    tools: 'LangGraph Orchestrator',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <polyline points="14 2 14 8 20 8" />
        <line x1="16" y1="13" x2="8" y2="13" />
        <line x1="16" y1="17" x2="8" y2="17" />
        <line x1="10" y1="9" x2="8" y2="9" />
      </svg>
    ),
  },
  {
    id: 2,
    name: 'Web Research Agent',
    badge: 'Stage 2',
    role: 'Performs multi-source querying across scholarly databases (Semantic Scholar, OpenAlex, Crossref) and authoritative web sources to collect peer-reviewed literature.',
    tools: 'Semantic Scholar & Web Graph',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="12" cy="12" r="10" />
        <line x1="2" y1="12" x2="22" y2="12" />
        <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
      </svg>
    ),
  },
  {
    id: 3,
    name: 'Fact-Checking Agent',
    badge: 'Stage 3',
    role: 'Cross-verifies empirical claims against primary sources, detects inconsistencies, assesses journal veracity, and categorizes findings as Supported, Contradicted, or Uncertain.',
    tools: 'Citation & Verification Core',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
        <polyline points="9 12 11 14 15 10" />
      </svg>
    ),
  },
  {
    id: 4,
    name: 'Analysis Agent',
    badge: 'Stage 4',
    role: 'Synthesizes qualitative evidence and quantitative metrics, surfaces overarching patterns, compares opposing viewpoints, and extracts core insights.',
    tools: 'Synthesis & Evidence Reasoning',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <line x1="18" y1="20" x2="18" y2="10" />
        <line x1="12" y1="20" x2="12" y2="4" />
        <line x1="6" y1="20" x2="6" y2="14" />
      </svg>
    ),
  },
  {
    id: 5,
    name: 'Report Generation Agent',
    badge: 'Stage 5',
    role: 'Compiles final comprehensive academic reports complete with structured section narratives, executive summaries, peer-reviewed citations, and Markdown export formatting.',
    tools: 'Academic Formatter & Markdown Export',
    icon: (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
        <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
      </svg>
    ),
  },
];

export default function AgentsOverview({ agentsStatus = {} }) {
  const hasActiveSession = Object.keys(agentsStatus).length > 0;

  const renderStatus = (agentName) => {
    const rawStatus = agentsStatus[agentName];

    if (rawStatus === 'completed') {
      let label = 'Completed';
      if (agentName === 'Research Planner Agent') {
        label = 'Completed (Plan Formulated)';
      } else if (agentName === 'Web Research Agent') {
        label = 'Completed (Literature Retrieved)';
      } else if (agentName === 'Fact-Checking Agent') {
        label = 'Completed (Claims Verified)';
      } else if (agentName === 'Analysis Agent') {
        label = 'Completed (Insights Synthesized)';
      } else if (agentName === 'Report Generation Agent') {
        label = 'Completed (Report Compiled)';
      }

      return {
        label,
        badgeClass: 'status-tag-completed',
        dotClass: 'dot-completed',
      };
    }

    if (rawStatus === 'active') {
      return {
        label: 'Active (Retrieving Literature)',
        badgeClass: 'status-tag-active',
        dotClass: 'dot-active',
      };
    }

    if (rawStatus === 'partial') {
      let label = 'Partial (Partial Coverage)';
      if (agentName === 'Fact-Checking Agent') {
        label = 'Partial (Partial Verification)';
      } else if (agentName === 'Analysis Agent') {
        label = 'Partial (Cautious Synthesis)';
      } else if (agentName === 'Report Generation Agent') {
        label = 'Partial (Preliminary Report)';
      }
      return {
        label,
        badgeClass: 'status-tag-partial',
        dotClass: 'dot-partial',
      };
    }

    if (rawStatus === 'blocked') {
      let label = 'Blocked (Predecessor Stage Failed)';
      if (agentName === 'Analysis Agent') {
        label = 'Blocked (Fact Verification Failed)';
      } else if (agentName === 'Report Generation Agent') {
        label = 'Blocked (Predecessor Blocked)';
      }
      return {
        label,
        badgeClass: 'status-tag-blocked',
        dotClass: 'dot-blocked',
      };
    }

    if (rawStatus === 'failed') {
      let label = 'Failed (Error Encountered)';
      if (agentName === 'Fact-Checking Agent') {
        label = 'Failed (Verification Error)';
      } else if (agentName === 'Analysis Agent') {
        label = 'Failed (Synthesis Error)';
      } else if (agentName === 'Report Generation Agent') {
        label = 'Failed (Report Compilation Error)';
      }
      return {
        label,
        badgeClass: 'status-tag-failed',
        dotClass: 'dot-failed',
      };
    }

    if (rawStatus === 'empty') {
      return {
        label: 'Empty (No Sources/Claims)',
        badgeClass: 'status-tag-pending',
        dotClass: 'dot-pending',
      };
    }

    if (rawStatus === 'pending') {
      return {
        label: 'Pending (Stage Queued)',
        badgeClass: 'status-tag-pending',
        dotClass: 'dot-pending',
      };
    }

    return {
      label: 'Standby',
      badgeClass: 'status-tag-standby',
      dotClass: 'dot-standby',
    };
  };

  return (
    <section className="agents-section" aria-label="Specialized Multi-Agent Architecture">
      <div className="section-header-row">
        <div>
          <div className="section-eyebrow">Multi-Agent System Architecture</div>
          <h2 className="section-title">Collaborative Specialized Agents</h2>
          <p className="section-desc">
            Five autonomous agents collaborate sequentially to formulate, investigate, verify, analyze, and publish research.
          </p>
        </div>
        <div className="placeholder-tag">
          <span className="pill-dot"></span>
          <span>
            {hasActiveSession
              ? (agentsStatus['Report Generation Agent'] === 'completed'
                  ? 'Stages 1–5 Completed • All Agents Finalized'
                  : agentsStatus['Analysis Agent'] === 'completed'
                    ? 'Stages 1–4 Completed • Report Generation Standby'
                    : agentsStatus['Fact-Checking Agent'] === 'completed'
                      ? 'Stages 1–3 Completed • Agents 4 & 5 Pending'
                      : agentsStatus['Web Research Agent'] === 'completed'
                        ? 'Stages 1 & 2 Completed • Agents 3–5 Pending'
                        : agentsStatus['Web Research Agent'] === 'partial'
                          ? 'Stage 1 Formulated • Stage 2 Partial • Agents 3–5 Pending'
                          : 'Stage 1 Formulated • Agents 2–5 Pending')
              : 'Pipeline Standby • Awaiting Research Request'}
          </span>
        </div>
      </div>

      <div className="agents-grid">
        {PLANNED_AGENTS.map((agent) => {
          const statusInfo = renderStatus(agent.name);
          return (
            <div key={agent.id} className="agent-card">
              <div className="agent-card-header">
                <div className="agent-icon-wrapper" aria-hidden="true">{agent.icon}</div>
                <span className="agent-badge">{agent.badge}</span>
              </div>

              <div className="agent-card-body">
                <h3 className="agent-name">{agent.name}</h3>
                <p className="agent-role">{agent.role}</p>
              </div>

              <div className="agent-card-footer">
                <span className={`agent-status-label ${statusInfo.badgeClass}`}>
                  <span className={`status-indicator-dot ${statusInfo.dotClass}`}></span>
                  {statusInfo.label}
                </span>
                <span className="agent-tech-pill">{agent.tools}</span>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
