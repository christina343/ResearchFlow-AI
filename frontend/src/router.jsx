import React, { useState, useEffect, useCallback } from 'react';
import { RouterContext, normalizePath, useRouter } from './routerContext.js';

export function RouterProvider({ children }) {
  const getPath = useCallback(() => {
    if (typeof window === 'undefined') return '/';
    const path = window.location.pathname;
    if (path && path !== '' && path !== '/') {
      return normalizePath(path);
    }
    const hash = window.location.hash.replace(/^#\/?/, '/');
    if (hash && hash !== '/') {
      return normalizePath(hash);
    }
    return normalizePath(path);
  }, []);

  const [currentPath, setCurrentPath] = useState(getPath);

  useEffect(() => {
    const handlePopState = () => {
      setCurrentPath(getPath());
    };

    window.addEventListener('popstate', handlePopState);
    window.addEventListener('hashchange', handlePopState);

    return () => {
      window.removeEventListener('popstate', handlePopState);
      window.removeEventListener('hashchange', handlePopState);
    };
  }, [getPath]);

  const navigate = useCallback((to) => {
    const cleanPath = normalizePath(to);
    if (cleanPath !== currentPath) {
      try {
        window.history.pushState({}, '', cleanPath);
      } catch {
        window.location.hash = cleanPath;
      }
      setCurrentPath(cleanPath);
      window.scrollTo(0, 0);
    }
  }, [currentPath]);

  return (
    <RouterContext.Provider value={{ currentPath, navigate }}>
      {children}
    </RouterContext.Provider>
  );
}

export function Link({ to, children, className = '', activeClassName = 'active', onClick, ...props }) {
  const { currentPath, navigate } = useRouter();
  const normalizedTo = normalizePath(to);
  const isActive = currentPath === normalizedTo;
  const combinedClass = `${className} ${isActive ? activeClassName : ''}`.trim();

  const handleClick = (e) => {
    if (onClick) onClick(e);
    if (!e.defaultPrevented && e.button === 0 && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey) {
      e.preventDefault();
      navigate(to);
    }
  };

  return (
    <a
      href={to}
      onClick={handleClick}
      className={combinedClass}
      aria-current={isActive ? 'page' : undefined}
      {...props}
    >
      {children}
    </a>
  );
}
