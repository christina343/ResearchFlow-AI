import React, { useState, useEffect } from 'react';
import { RouterProvider } from './router.jsx';
import { useRouter } from './routerContext.js';
import Navbar from './components/Navbar.jsx';
import Footer from './components/Footer.jsx';
import ErrorBoundary from './components/ErrorBoundary.jsx';
import HomePage from './pages/HomePage.jsx';
import WorkspacePage from './pages/WorkspacePage.jsx';
import ReportsPage from './pages/ReportsPage.jsx';
import AboutPage from './pages/AboutPage.jsx';
import { checkBackendHealth, startResearch } from './api.js';
import './App.css';

function MainApp() {
  const { currentPath } = useRouter();
  const [activeQuery, setActiveQuery] = useState('');
  const [researchData, setResearchData] = useState(null);
  const [backendStatus, setBackendStatus] = useState('checking');
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [presetQuery, setPresetQuery] = useState('');

  // Periodically check backend health status (FastAPI)
  useEffect(() => {
    let mounted = true;

    async function checkStatus() {
      try {
        const data = await checkBackendHealth();
        if (mounted && data.status === 'healthy') {
          setBackendStatus('healthy');
        }
      } catch {
        if (mounted) {
          setBackendStatus('offline');
        }
      }
    }

    checkStatus();
    const interval = setInterval(checkStatus, 8000);

    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, []);

  // Cache completed Stage 5 report to localStorage for persistent viewing in Reports page
  useEffect(() => {
    if (researchData?.report_result?.markdown_content) {
      try {
        localStorage.setItem(
          'researchflow_last_report',
          JSON.stringify({
            query: activeQuery,
            report: researchData.report_result,
            timestamp: new Date().toISOString()
          })
        );
      } catch {
        // Ignore localStorage quota/private mode errors
      }
    }
  }, [researchData, activeQuery]);

  const handleStartResearch = async (topic) => {
    if (isLoading) return;

    setIsLoading(true);
    setErrorMessage('');
    setActiveQuery(topic);

    try {
      const response = await startResearch(topic);
      setResearchData(response);
      setBackendStatus('healthy');
    } catch (err) {
      setErrorMessage(
        err.message || 'An unexpected error occurred while communicating with the backend.'
      );
      setResearchData(null);
    } finally {
      setIsLoading(false);
    }
  };

  const handleResetQuery = () => {
    setActiveQuery('');
    setResearchData(null);
    setErrorMessage('');
    setPresetQuery('');
  };

  const handleClearError = () => {
    setErrorMessage('');
  };

  // Route selector
  const renderCurrentPage = () => {
    switch (currentPath) {
      case '/':
        return (
          <HomePage
            onSelectTopic={(topic) => {
              setPresetQuery(topic);
            }}
          />
        );
      case '/workspace':
        return (
          <WorkspacePage
            activeQuery={activeQuery}
            researchData={researchData}
            isLoading={isLoading}
            errorMessage={errorMessage}
            onStartResearch={handleStartResearch}
            onResetQuery={handleResetQuery}
            onClearError={handleClearError}
            presetQuery={presetQuery}
          />
        );
      case '/reports':
        return (
          <ReportsPage
            researchData={researchData}
            activeQuery={activeQuery}
          />
        );
      case '/about':
        return <AboutPage />;
      default:
        // Default to Home if unrecognized route
        return (
          <HomePage
            onSelectTopic={(topic) => {
              setPresetQuery(topic);
            }}
          />
        );
    }
  };

  return (
    <div className="app-container">
      <Navbar backendStatus={backendStatus} />
      <main className="main-content" id="main-content">
        <ErrorBoundary>
          {renderCurrentPage()}
        </ErrorBoundary>
      </main>
      <Footer />
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <RouterProvider>
        <MainApp />
      </RouterProvider>
    </ErrorBoundary>
  );
}
