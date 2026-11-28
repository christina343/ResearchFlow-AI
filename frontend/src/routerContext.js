import { createContext, useContext } from 'react';

export const RouterContext = createContext(null);

export function normalizePath(rawPath) {
  if (!rawPath || typeof rawPath !== 'string' || rawPath === '') return '/';
  let clean = rawPath.split('?')[0].split('#')[0];
  if (!clean.startsWith('/')) clean = '/' + clean;
  if (clean.length > 1 && clean.endsWith('/')) {
    clean = clean.slice(0, -1);
  }
  return clean || '/';
}

export function useRouter() {
  const context = useContext(RouterContext);
  if (!context) {
    // Provide a resilient fallback instead of throwing a fatal crashing exception
    const current = typeof window !== 'undefined' ? normalizePath(window.location.pathname) : '/';
    return {
      currentPath: current,
      navigate: (to) => {
        if (typeof window !== 'undefined') {
          const target = normalizePath(to);
          try {
            window.history.pushState({}, '', target);
            window.dispatchEvent(new PopStateEvent('popstate'));
          } catch {
            window.location.href = target;
          }
        }
      }
    };
  }
  return context;
}
