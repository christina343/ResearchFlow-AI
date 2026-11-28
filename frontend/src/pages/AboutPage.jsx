import React from 'react';
import { Link } from '../router.jsx';

export default function AboutPage() {
  return (
    <div className="about-page-container">
      {/* Page Header */}
      <div className="about-header-section">
        <span className="hero-badge">Architecture & Methodology</span>
        <h1 className="about-main-title">About ResearchFlow AI</h1>
        <p className="about-main-subtitle">
          An autonomous multi-agent scholarly investigation platform engineered to overcome large language
          model hallucinations through deterministic workflow state machines and sentence-level fact verification.
        </p>
      </div>

      {/* Purpose & Motivation */}
      <section className="about-card-section">
        <h2 className="about-sec-heading">1. Project Purpose & Academic Motivation</h2>
        <div className="about-text-content">
          <p>
            General-purpose conversational AI models frequently hallucinate scholarly citations, invent
            statistical findings, and conflate speculative assertions with peer-reviewed consensus.
            In academic research, scientific inquiry, and supervisor-level literature review, such ungrounded
            generations are inadmissible.
          </p>
          <p>
            <strong>ResearchFlow AI</strong> resolves this limitation by decoupling research formulation,
            literature acquisition, fact verification, thematic synthesis, and document compilation into five
            distinct, specialized agents. Rather than asking a single LLM prompt to perform the entire task,
            each agent executes under strict deterministic constraints enforced by a LangGraph state machine.
          </p>
        </div>
      </section>

      {/* The 5-Agent Architecture */}
      <section className="about-card-section">
        <h2 className="about-sec-heading">2. The Five Specialized Agents</h2>
        <div className="about-agents-grid">
          {/* Agent 1 */}
          <div className="about-agent-card">
            <div className="about-agent-badge">Stage 1</div>
            <h3 className="about-agent-title">Research Planning Agent</h3>
            <p className="about-agent-role">Problem Formulation & Search Strategy</p>
            <p className="about-agent-body">
              Deconstructs broad inquiries into focused research questions, explicit investigative objectives,
              and optimized academic search queries with Boolean operators and terminology expansion.
            </p>
            <div className="about-agent-footer">
              <strong>Key Tech:</strong> LangGraph state node, Pydantic schema validation, Groq LLaMA 3.3.
            </div>
          </div>

          {/* Agent 2 */}
          <div className="about-agent-card">
            <div className="about-agent-badge">Stage 2</div>
            <h3 className="about-agent-title">Literature Retrieval Agent</h3>
            <p className="about-agent-role">Dual-Index Scholarly Discovery</p>
            <p className="about-agent-body">
              Executes concurrent API queries against Semantic Scholar and OpenAlex databases. Normalizes metadata,
              extracts abstracts, deduplicates papers via DOI and title hashing, and computes venue authority scores.
            </p>
            <div className="about-agent-footer">
              <strong>Key Tech:</strong> Semantic Scholar Graph API, OpenAlex REST API, concurrent fetchers.
            </div>
          </div>

          {/* Agent 3 */}
          <div className="about-agent-card">
            <div className="about-agent-badge">Stage 3</div>
            <h3 className="about-agent-title">Fact Verification Agent</h3>
            <p className="about-agent-role">Tri-State Evidence Evaluation</p>
            <p className="about-agent-body">
              Extracts atomic empirical claims and verifies them against verbatim sentences from retrieved literature.
              Assigns Supported, Contradicted, or Uncertain classifications with exact supporting quotes.
            </p>
            <div className="about-agent-footer">
              <strong>Key Tech:</strong> Sentence-level evidence extraction, token-safe JSON parsing, zero-fabrication guard.
            </div>
          </div>

          {/* Agent 4 */}
          <div className="about-agent-card">
            <div className="about-agent-badge">Stage 4</div>
            <h3 className="about-agent-title">Synthesis & Insights Agent</h3>
            <p className="about-agent-role">Cross-Source Thematic Analysis</p>
            <p className="about-agent-body">
              Aggregates verified findings into high-level themes, highlights genuine scientific controversies,
              maps unresolved research gaps, and ensures evidence ratings directly reflect Stage 3 verification states.
            </p>
            <div className="about-agent-footer">
              <strong>Key Tech:</strong> Cross-claim thematic grouping, conflict detection, evidence strength bounds.
            </div>
          </div>

          {/* Agent 5 */}
          <div className="about-agent-card">
            <div className="about-agent-badge">Stage 5</div>
            <h3 className="about-agent-title">Report Generation Agent</h3>
            <p className="about-agent-role">Executive Scholarly Dossier</p>
            <p className="about-agent-body">
              Compiles a formal, 11-section academic report incorporating methodology, verified evidence,
              thematic synthesis, limitations, and standard academic references with clickable DOI links.
            </p>
            <div className="about-agent-footer">
              <strong>Key Tech:</strong> Structured academic markdown generation, citation indexing, export engine.
            </div>
          </div>
        </div>
      </section>

      {/* Fact Verification Methodology */}
      <section className="about-card-section">
        <h2 className="about-sec-heading">3. Tri-State Verification & Evidence Consistency</h2>
        <div className="about-text-content">
          <p>
            A cornerstone of ResearchFlow AI is its <strong>tri-state fact verification taxonomy</strong>:
          </p>
          <div className="verification-taxonomy-grid">
            <div className="taxonomy-card taxonomy-supported">
              <span className="taxonomy-status">SUPPORTED</span>
              <p>The claim is explicitly affirmed by direct verbatim statements in peer-reviewed or authoritative literature.</p>
            </div>
            <div className="taxonomy-card taxonomy-contradicted">
              <span className="taxonomy-status">CONTRADICTED</span>
              <p>The claim is refuted by empirical findings in the literature, documenting an active academic disagreement.</p>
            </div>
            <div className="taxonomy-card taxonomy-uncertain">
              <span className="taxonomy-status">UNCERTAIN</span>
              <p>The retrieved sources do not provide sufficient evidence to confirm or refute the claim. Never guessed.</p>
            </div>
          </div>
          <p style={{ marginTop: '1.25rem' }}>
            <strong>Evidence Consistency Rule:</strong> Stage 4 and Stage 5 are strictly bound by the outputs of Stage 3.
            If all claims linked to an insight are classified as <em>Uncertain</em>, the system is programmatically forbidden
            from marking that insight as <em>High Evidence</em>. It must be downgraded to <em>Low</em> or <em>Insufficient</em>,
            with explicit limitation notes.
          </p>
        </div>
      </section>

      {/* Technical Stack */}
      <section className="about-card-section">
        <h2 className="about-sec-heading">4. Technical Architecture & Stack</h2>
        <div className="tech-stack-table-wrapper">
          <table className="tech-stack-table">
            <thead>
              <tr>
                <th>Component</th>
                <th>Technology</th>
                <th>Role in ResearchFlow AI</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Backend Framework</strong></td>
                <td>FastAPI (Python 3.12)</td>
                <td>Asynchronous REST API endpoints for research execution and health probes.</td>
              </tr>
              <tr>
                <td><strong>Workflow Orchestration</strong></td>
                <td>LangGraph StateGraph</td>
                <td>State machine governing deterministic sequential transitions between the 5 stages.</td>
              </tr>
              <tr>
                <td><strong>Inference Engine</strong></td>
                <td>Groq Cloud API</td>
                <td>Sub-second low-latency reasoning using LLaMA-3.3-70B-Versatile.</td>
              </tr>
              <tr>
                <td><strong>Academic Indices</strong></td>
                <td>Semantic Scholar & OpenAlex</td>
                <td>Authoritative REST APIs for scholarly citations, DOIs, and peer-reviewed abstracts.</td>
              </tr>
              <tr>
                <td><strong>Data Validation</strong></td>
                <td>Pydantic v2</td>
                <td>Strict schema enforcement for research plans, verification states, and reports.</td>
              </tr>
              <tr>
                <td><strong>Frontend Architecture</strong></td>
                <td>React 19 + Vite</td>
                <td>High-performance UI with zero-dependency HTML5 history routing and responsive layout.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* Bottom CTA */}
      <div className="about-cta-bar">
        <div>
          <h3>Experience ResearchFlow AI in Action</h3>
          <p>Run a live multi-agent scholarly investigation across any academic domain.</p>
        </div>
        <Link to="/workspace" className="primary-btn">
          Go to Research Workspace →
        </Link>
      </div>
    </div>
  );
}
