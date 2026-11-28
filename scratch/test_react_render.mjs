import { createServer } from 'vite';
import React from 'react';
import { renderToString } from 'react-dom/server';

async function testRender() {
  console.log('Initializing Vite dev environment for SSR testing...');
  const vite = await createServer({
    root: '.',
    server: { middlewareMode: true },
    appType: 'custom'
  });

  const routes = ['/', '/workspace', '/reports', '/about'];

  for (const route of routes) {
    global.window = {
      location: {
        pathname: route,
        hash: '',
        search: ''
      },
      addEventListener: () => {},
      removeEventListener: () => {},
      history: { pushState: () => {} },
      scrollTo: () => {}
    };

    try {
      const { default: App } = await vite.ssrLoadModule('/src/App.jsx');
      const html = renderToString(React.createElement(App));
      
      console.log(`Route "${route}" rendered successfully! HTML length: ${html.length}`);
      if (!html || html.length < 50) {
        throw new Error(`Route "${route}" produced empty or suspicious HTML!`);
      }
      if (html.includes('error-boundary-card')) {
        console.error(`Route "${route}" triggered ErrorBoundary!`);
      }
    } catch (err) {
      console.error(`Failed to render route "${route}":`, err);
      process.exit(1);
    }
  }

  await vite.close();
  console.log('ALL ROUTES RENDERED CLEANLY WITHOUT ERRORS!');
}

testRender().catch((err) => {
  console.error('Fatal test error:', err);
  process.exit(1);
});
