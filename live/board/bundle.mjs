import { build } from 'esbuild';
import { readFile, writeFile } from 'node:fs/promises';

// The model pipeline starts with Live's plan.json, study.json and movement.json.
// Rebuild layout.py (Shapely), paper.py (ReportLab and pdftoppm), then run
// Blender in background with -P live/board/model.py before bundling UI changes.
const folder = 'live/board/';
const generated = 'tmp/live/board/';
const pdf = 'output/pdf/';
const read = path => readFile(path, 'utf8');
const binary = async path => (await readFile(path)).toString('base64');
const script = await build({
  entryPoints:[folder+'app.js'], bundle:true, minify:true, format:'iife',
  target:'es2020', legalComments:'none', write:false
});
const assets = {
  '/* STYLE */': await read(folder+'style.css'),
  '@@LAYOUT@@': (await read(generated+'layout.json')).replaceAll('<','\\u003c'),
  '@@MODELS@@': await binary(generated+'models.gz'),
  '@@PLAIN@@': await binary(generated+'build.png'),
  '@@FINISH@@': await binary(generated+'finish.png'),
  '@@TRANSFER@@': await binary(pdf+'Silverville-A2.pdf'),
  '@@KEY@@': await binary(pdf+'Silverville-Key.pdf'),
  '/* APPLICATION */': script.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'),
  '</html>': '<!-- Three.js license\n' + await read('node_modules/three/LICENSE') + '-->\n</html>'
};
let html = await read(folder+'index.html');
for (const [tag, value] of Object.entries(assets)) html = html.replace(tag, () => value);
await writeFile('Silverville-A2.html', html);
console.log('Silverville-A2.html', Buffer.byteLength(html), 'bytes');
