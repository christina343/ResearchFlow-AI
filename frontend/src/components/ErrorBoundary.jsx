import React from 'react';

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    this.setState({ errorInfo });
    console.error('ResearchFlow AI — React Error Boundary caught:', error, errorInfo);
  }

  handleReload = () => {
    window.location.reload();
  };

  handleGoHome = () => {
    window.location.href = '/';
  };

  handleGoWorkspace = () => {
    window.location.href = '/workspace';
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="error-boundary-card" role="alert">
          <div className="error-boundary-icon-box" aria-hidden="true">
            <svg
              width="36"
              height="36"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
          </div>

          <div className="error-boundary-content">
            <span className="error-boundary-badge">Application Recovery Mode</span>
            <h2 className="error-boundary-title">Interface Encountered an Unexpected Error</h2>
            <p className="error-boundary-desc">
              ResearchFlow AI encountered an unexpected client runtime issue while rendering this view.
              The application state was protected to prevent data corruption.
            </p>

            {this.state.error?.message && (
              <div className="error-boundary-details">
                <strong>Error diagnostic:</strong>
                <code>{this.state.error.message}</code>
              </div>
            )}

            <div className="error-boundary-actions">
              <button
                type="button"
                className="primary-btn"
                onClick={this.handleGoWorkspace}
              >
                Go to Research Workspace
              </button>
              <button
                type="button"
                className="secondary-btn"
                onClick={this.handleGoHome}
              >
                Return to Home
              </button>
              <button
                type="button"
                className="secondary-btn"
                onClick={this.handleReload}
              >
                Reload Page
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
