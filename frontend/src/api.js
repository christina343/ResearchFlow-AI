import { API_BASE_URL } from './config';

/**
 * Check backend health status
 */
export async function checkBackendHealth() {
  const response = await fetch(`${API_BASE_URL}/health`, {
    method: 'GET',
    headers: {
      Accept: 'application/json',
    },
  });

  if (!response.ok) {
    throw new Error(`Health check failed: HTTP ${response.status}`);
  }

  return response.json();
}

/**
 * Start a new research investigation by sending topic to the backend
 * @param {string} topic
 */
export async function startResearch(topic) {
  try {
    const response = await fetch(`${API_BASE_URL}/api/research/start`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify({ research_topic: topic }),
    });

    if (!response.ok) {
      let errorMessage = `Server error (HTTP ${response.status})`;
      try {
        const errorData = await response.json();
        if (errorData?.detail) {
          errorMessage = typeof errorData.detail === 'string'
            ? errorData.detail
            : JSON.stringify(errorData.detail);
        }
      } catch {
        // Response wasn't valid JSON, fallback to status text
        if (response.statusText) {
          errorMessage = `Server error: ${response.statusText}`;
        }
      }
      throw new Error(errorMessage);
    }

    return await response.json();
  } catch (err) {
    // If it's a TypeError (e.g., fetch failed / connection refused)
    if (err.name === 'TypeError' && err.message.includes('fetch')) {
      throw new Error(
        `Unable to reach backend at ${API_BASE_URL}. Ensure the FastAPI server is running with 'uvicorn main:app --reload --port 8000'.`
      );
    }
    throw err;
  }
}
