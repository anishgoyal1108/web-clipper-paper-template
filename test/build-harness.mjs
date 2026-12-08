import * as esbuild from 'esbuild';
import path from 'path';
const root = process.cwd(), dd = path.join(root, 'node_modules/defuddle/dist');
await esbuild.build({
  entryPoints: ['src/harness.ts'], bundle: true, platform: 'node', target: 'node18', format: 'cjs', outfile: 'dist/harness.cjs',
  banner: { js: `;(function(){var l=require("linkedom");var LP=function(){};LP.prototype.parseFromString=function(h){return l.parseHTML(h).document};if(typeof globalThis.window==="undefined")globalThis.window=globalThis;if(!globalThis.DOMParser)globalThis.DOMParser=LP;if(!globalThis.window.DOMParser)globalThis.window.DOMParser=LP;if(typeof globalThis.document==="undefined"){globalThis.document=l.parseHTML("<!DOCTYPE html><html><head></head><body></body></html>").document}})();` },
  external: ['linkedom', 'jsdom'], define: { DEBUG_MODE: 'false' },
  alias: { 'webextension-polyfill': path.join(root, 'src/utils/cli-stubs.ts'), 'defuddle/full': path.join(dd, 'index.full.js'), 'defuddle': path.join(dd, 'index.js') },
  logLevel: 'warning',
});
console.log('built');
