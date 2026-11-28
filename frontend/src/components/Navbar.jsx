import React, { useState } from 'react';
import { Link } from '../router.jsx';
import { useRouter } from '../routerContext.js';

export default function Navbar({ backendStatus }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { currentPath } = useRouter();

  const isHealthy = backendStatus === 'healthy';
  const isChecking = backendStatus === 'checking';

  const closeMobileMenu = () => setMobileMenuOpen(false);

  return (
    <nav className="site-navbar" aria-label="Main Navigation">
      <div className="navbar-container">
        {/* Brand / Logo */}
        <Link to="/" className="navbar-brand" onClick={closeMobileMenu}>
          <div className="brand-logo" aria-hidden="true">
            <svg
              width="22"
              height="22"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M12 2L2 7l10 5 10-5-10-5z" />
              <path d="M2 17l10 5 10-5" />
              <path d="M2 12l10 5 10-5" />
            </svg>
          </div>
          <div className="navbar-brand-text">
            <span className="navbar-title">ResearchFlow AI</span>
            <span className="navbar-tag">Academic System</span>
          </div>
        </Link>

        {/* Desktop Nav Links */}
        <div className="navbar-links-desktop">
          <Link
            to="/"
            className="nav-link"
            activeClassName="nav-link-active"
          >
            Home
          </Link>
          <Link
            to="/workspace"
            className="nav-link"
            activeClassName="nav-link-active"
          >
            Research Workspace
          </Link>
          <Link
            to="/reports"
            className="nav-link"
            activeClassName="nav-link-active"
          >
            Reports
          </Link>
          <Link
            to="/about"
            className="nav-link"
            activeClassName="nav-link-active"
          >
            About
          </Link>
        </div>

        {/* Right Status Indicator */}
        <div className="navbar-right">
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
                ? 'FastAPI LangGraph engine is operational'
                : isChecking
                  ? 'Verifying connection to backend engine...'
                  : 'Backend engine offline. Ensure backend is running.'
            }
          >
            <span
              className={`status-dot ${
                isHealthy
                  ? 'status-dot-healthy'
                  : isChecking
                    ? 'status-dot-checking'
                    : 'status-dot-offline'
              }`}
            />
            <span className="status-label">
              {isHealthy
                ? 'FastAPI Engine Online'
                : isChecking
                  ? 'Connecting...'
                  : 'Engine Offline'}
            </span>
          </div>

          {/* Mobile Hamburger Button */}
          <button
            className="mobile-menu-toggle"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Toggle navigation menu"
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? (
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            ) : (
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="3" y1="12" x2="21" y2="12" />
                <line x1="3" y1="6" x2="21" y2="6" />
                <line x1="3" y1="18" x2="21" y2="18" />
              </svg>
            )}
          </button>
        </div>
      </div>

      {/* Mobile Drawer Menu */}
      {mobileMenuOpen && (
        <div className="mobile-nav-drawer">
          <Link
            to="/"
            className={`mobile-nav-link ${currentPath === '/' ? 'mobile-nav-link-active' : ''}`}
            onClick={closeMobileMenu}
          >
            Home
          </Link>
          <Link
            to="/workspace"
            className={`mobile-nav-link ${currentPath === '/workspace' ? 'mobile-nav-link-active' : ''}`}
            onClick={closeMobileMenu}
          >
            Research Workspace
          </Link>
          <Link
            to="/reports"
            className={`mobile-nav-link ${currentPath === '/reports' ? 'mobile-nav-link-active' : ''}`}
            onClick={closeMobileMenu}
          >
            Reports
          </Link>
          <Link
            to="/about"
            className={`mobile-nav-link ${currentPath === '/about' ? 'mobile-nav-link-active' : ''}`}
            onClick={closeMobileMenu}
          >
            About
          </Link>
        </div>
      )}
    </nav>
  );
}
