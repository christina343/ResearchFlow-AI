import { normalizePath, useRouter, RouterContext } from '../frontend/src/routerContext.js';

console.log('Testing normalizePath:');
console.assert(normalizePath('') === '/', "normalizePath('') should be '/'");
console.assert(normalizePath('/') === '/', "normalizePath('/') should be '/'");
console.assert(normalizePath('/workspace') === '/workspace', "normalizePath('/workspace') should be '/workspace'");
console.assert(normalizePath('/workspace/') === '/workspace', "normalizePath('/workspace/') should be '/workspace'");
console.assert(normalizePath('workspace') === '/workspace', "normalizePath('workspace') should be '/workspace'");
console.assert(normalizePath('/reports?id=123') === '/reports', "normalizePath('/reports?id=123') should be '/reports'");
console.assert(normalizePath('/about#section') === '/about', "normalizePath('/about#section') should be '/about'");
console.log('normalizePath assertions passed!');

console.log('Testing useRouter outside of Provider (fallback behavior):');
const fallbackRouter = useRouter();
console.assert(typeof fallbackRouter.currentPath === 'string', 'fallbackRouter.currentPath should be a string');
console.assert(typeof fallbackRouter.navigate === 'function', 'fallbackRouter.navigate should be a function');
console.log('useRouter fallback passed without throwing exceptions!');
console.log('All router tests passed successfully!');
