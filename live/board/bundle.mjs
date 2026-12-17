import { gzipSync } from 'node:zlib';
import { build } from 'esbuild';
import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';

// Run live/board/phase1/build.py first when changing the plan.
const folder = 'live/board/';
const generated = 'tmp/live/phase1/';
const pdf = 'output/pdf/';
const read = path => readFile(path, 'utf8');
const binary = async path => (await readFile(path)).toString('base64');
// On a fresh clone, the published file already contains a matched set of meshes
// and textures. Never mix a partial new build with those archival assets.
async function sceneSources() {
  try {
    const layout=(await read('output/Silverville-Plan.json')).trim();
    const [models,plain,finish]=await Promise.all(['models.gz','build.png','finish.png'].map(file=>binary(generated+file)));
    return {layout,models,plain,finish};
  } catch(error) {
    if(error.code!=='ENOENT')throw error;
    const page=await read('Silverville-A2.html');
    const script=id=>page.match(new RegExp('<script id="'+id+'"[^>]*>([^<]+)</script>'))[1];
    const image=id=>page.match(new RegExp('<img id="'+id+'"[^>]*base64,([^"]+)"'))[1];
    const layout=script('data').replaceAll('\\u003c','<').trim();
    if(layout!==(await read('output/Silverville-Plan.json')).trim()) throw Error('Rebuild the phase 1 meshes before bundling.');
    return {layout,models:script('models'),
      plain:image('drawing'),finish:image('landscape')};
  }
}
const {layout,models,plain,finish}=await sceneSources();
const workshop = await read(folder+'workshop.json');
if (createHash('sha256').update(layout.trim()).digest('hex') !== JSON.parse(workshop).layout) {
  throw Error('The physical templates do not match the layout. Regenerate the workshop geometry first.');
}
const script = await build({
  entryPoints:[folder+'app.js'], bundle:true, minify:true, format:'iife',
  target:'es2020', legalComments:'none', write:false
});
const study=await read('Silverville-Capacity.html');
const scenario=study.match(/<script [^>]*id="city"[^>]*>([^<]+)<\/script>/)[1];
if (JSON.stringify(JSON.parse(layout))!==JSON.stringify(JSON.parse(scenario))) {
  throw Error('Regenerate the capacity study with the current streets and stops');
}
const assets = {
  '@@CAPACITY@@': gzipSync(study).toString('base64'),
  '/* STYLE */': (await read(folder+'style.css'))+'\n'+(await read(folder+'tour.css')),
  '@@GUIDE@@': await binary(pdf+'Silverville-Demo.pdf'),
  '@@SCHOOL@@': await binary('output/Silverville-School.zip'),
  '@@BRIDGEPACK@@': await binary('output/Silverville-Bridges-3D.zip'),
  '@@QUICKBRIDGE@@': await binary(pdf+'Silverville-Bridges.pdf'),
  '@@NOISESCREEN@@': await binary(pdf+'Silverville-NoiseScreen.pdf'),
  '@@LAYOUT@@': layout.replaceAll('<','\\u003c'),
  '@@WORKSHOP@@': workshop,
  '@@ARCHIVE@@': await binary('output/Silverville-Workshop.zip'),
  '@@MODELS@@': models,
  '@@PLAIN@@': plain,
  '@@FINISH@@': finish,
  '@@TRANSFER@@': await binary(pdf+'Silverville-A2.pdf'),
  '@@TILES@@': await binary(pdf+'Silverville-Tiles.pdf'),
  '@@KEY@@': await binary(pdf+'Silverville-Key.pdf'),
  '/* APPLICATION */': script.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'),
  '</html>': '<!-- Three.js license\n' + await read('node_modules/three/LICENSE') + '-->\n</html>'
};
let html = (await read(folder+'index.html')).replace('<script id="capData"',
  '<script id="downloadDemoData" type="application/octet-stream">@@GUIDE@@</script>\n'+
  '<script id="downloadSchoolData" type="application/octet-stream">@@SCHOOL@@</script>\n<script id="capData"');
for (const [tag, value] of Object.entries(assets)) html = html.replace(tag, () => value);
await writeFile('Silverville-A2.html', html);
console.log('Silverville-A2.html', Buffer.byteLength(html), 'bytes');
