import React, { useState } from 'react';

const SUGGESTED_TOPICS = [
  'Impact of Solid-State Batteries on Grid Energy Storage',
  'Post-Quantum Cryptography Migration Roadmaps',
  'CRISPR Gene Editing for Monogenic Inherited Disorders',
  'Multi-Agent System Architectures for Autonomous Discovery',
];

export default function ResearchInput({
  onStartResearch,
  isLoading,
  errorMessage,
  onClearError,
  presetQuery = '',
}) {
  const [topic, setTopic] = useState(presetQuery || '');
  const [prevPreset, setPrevPreset] = useState(presetQuery);
  const [validationError, setValidationError] = useState('');

  if (presetQuery && presetQuery !== prevPreset) {
    setPrevPreset(presetQuery);
    setTopic(presetQuery);
    setValidationError('');
  }

  const handleSubmit = (e) => {
    e.preventDefault();
    if (isLoading) return;

    const trimmed = topic.trim();
    if (!trimmed) {
      setValidationError('Please enter a research topic or question to begin.');
      return;
    }

    setValidationError('');
    if (onClearError) onClearError();
    onStartResearch(trimmed);
  };

  const handleSelectExample = (example) => {
    setTopic(example);
    setValidationError('');
    if (onClearError) onClearError();
  };

  const handleInputChange = (e) => {
    setTopic(e.target.value);
    if (validationError) setValidationError('');
    if (errorMessage && onClearError) onClearError();
  };

  const handleClear = () => {
    setTopic('');
    setValidationError('');
    if (onClearError) onClearError();
  };

  return (
    <section className="research-input-section" aria-label="Research Topic Formulator">
      <div className="section-header">
        <div className="section-eyebrow">Investigation Console</div>
        <h2 className="section-title">Formulate Research Inquiry</h2>
        <p className="section-desc">
          Specify a scholarly research question, empirical hypothesis, or investigative topic to orchestrate the 5-stage multi-agent pipeline.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="search-form" role="search">
        <div className={`search-box-container ${validationError || errorMessage ? 'has-error' : ''}`}>
          <div className="search-icon-wrap" aria-hidden="true">
            <svg
              className="search-icon"
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <circle cx="11" cy="11" r="8" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
          </div>

          <input
            type="text"
            className="search-input"
            placeholder="e.g., Evaluation of retrieval-augmented generation in clinical diagnostics..."
            value={topic}
            onChange={handleInputChange}
            disabled={isLoading}
            aria-label="Research topic input"
          />

          {topic && !isLoading && (
            <button
              type="button"
              className="clear-button"
              onClick={handleClear}
              title="Clear input"
              aria-label="Clear research topic"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          )}

          <button
            type="submit"
            className={`start-research-btn ${isLoading ? 'btn-loading' : ''}`}
            disabled={!topic.trim() || isLoading}
          >
            {isLoading ? (
              <>
                <span className="spinner-icon" aria-hidden="true"></span>
                <span>Orchestrating...</span>
              </>
            ) : (
              <>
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
                  <polygon points="5 3 19 12 5 21 5 3" />
                </svg>
                <span>Start Research</span>
              </>
            )}
          </button>
        </div>
      </form>

      {/* Validation or API Error Banner */}
      {(validationError || errorMessage) && (
        <div className="error-alert" role="alert">
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            className="error-icon"
            aria-hidden="true"
          >
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="8" x2="12" y2="12" />
            <line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
          <span className="error-text">{validationError || errorMessage}</span>
        </div>
      )}

      <div className="examples-row">
        <span className="examples-label">Suggested Inquiries:</span>
        <div className="example-chips">
          {SUGGESTED_TOPICS.map((item, index) => (
            <button
              key={index}
              type="button"
              className="chip-btn"
              disabled={isLoading}
              onClick={() => handleSelectExample(item)}
            >
              {item}
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}
