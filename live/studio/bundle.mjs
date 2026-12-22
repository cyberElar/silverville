import {build} from 'esbuild';
import {currentComparison} from '../riverfront/compare/compose.mjs';
import {createHash} from 'node:crypto';
import {readFile,writeFile} from 'node:fs/promises';
import {gunzipSync,gzipSync} from 'node:zlib';
import {civicProject,civicSources} from './civic-package.mjs';
import {revisedPaper} from './civic-paper.mjs';
import {relocateOfficeViews} from './waterfront-package.mjs';

const read = path => readFile(path,'utf8');
const [live,bus,template,css,more,license] = await Promise.all([
  'output/live/Silverville-Live.html','docs/planning/bus.html',
  'live/view.html','live/view.css','live/studio/studio.css','node_modules/three/LICENSE'
].map(read));

// This board contains the matching 348 IDs and original paper tool.
const board=gunzipSync(await readFile('assets/closeup/studio-board.gz')).toString('utf8');
const district=gunzipSync(await readFile('assets/closeup/district.gz'));
const faceData=await readFile('assets/closeup/use-faces.json.gz');
const mapping=JSON.parse(gunzipSync(faceData));
if(createHash('sha256').update(district).digest('hex')!==mapping.sha256){
  throw Error('The building face map must be regenerated for this district.');
}
function payload(html,id) {
  const match = html.match(new RegExp('<script id="'+id+'"[^>]*>([^<]+)</script>'));
  if (!match) throw Error('Missing '+id);
  return match[1];
}
const raw=gunzipSync(await readFile('assets/closeup/studio-detail.gz'));
const header=JSON.parse(raw.toString('utf8',4,4+raw.readUInt32LE(0)));
const routes=gunzipSync(Buffer.from(payload(live,'routes'),'base64'));
if(header.routes!==createHash('sha256').update(routes).digest('hex'))
  throw Error('Detail geometry must use the same route and lot coordinates as Live.');
const spots=JSON.parse(await read('assets/closeup/detail-views.json'));
if(!spots.length||spots.some(s=>!s.title||!s.en||!['x','y','z','pitch','yaw','lens'].every(k=>Number.isFinite(s[k]))))
  throw Error('Incomplete close-up camera');
const traffic = JSON.parse(bus.match(/const d=(\{[^\n]+\});/)[1]);
const cameras=JSON.parse(await read('assets/closeup/cameras.json'));
if(cameras.length!==24)throw Error('Expected twelve city and twelve detail views');
const photos=await Promise.all(cameras.map(async shot=>({
  ...shot,image:await readFile('assets/closeup/plates/'+shot.id+'.jpg','base64')
})));
// Keep the moving actors and rotors from Live. The complete static city
// comes from the photography edition, including the UVs and finish indices.
function remesh(source,district){
  const parts=[];
  let removed=0;
  for(let i=0;i<source.length;){
    const tag=source.readUInt32LE(i);
    const verts=source.readUInt32LE(i+4), tris=source.readUInt32LE(i+8);
    const end=i+12+tag+verts*16+tris*12;
    if(end>source.length)throw Error('Truncated city mesh');
    const {kind}=JSON.parse(source.toString('utf8',i+12,i+12+tag));
    if(kind===0)removed++;
    else parts.push(source.subarray(i,end));
    i=end;
  }
  if(!removed)throw Error('Cannot identify original static meshes');
  parts.push(district);
  const joined=Buffer.concat(parts);
  if(createHash('sha256').update(joined).digest('hex')!==mapping.sha256Mesh)
    throw Error('The building shell mask does not match this assembled city.');
  return gzipSync(joined).toString('base64');
}
const mesh=remesh(gunzipSync(Buffer.from(payload(live,'meshData'),'base64')),
  district);
const atlas=JSON.parse(payload(board,'data'));
const sources=await civicSources();
const {civic,routes:revised,detail,lights}=civicProject({routes,district,raw,board,atlas,...sources});
relocateOfficeViews(spots,sources.waterfront.moves);
const {blocks,categories,zones,strips} = atlas;
if (traffic.homes.reduce((sum,row)=>sum+row[2],0)!==600) throw Error('Unexpected home count');
const compile = entry=>build({entryPoints:[entry],bundle:true,minify:true,write:false,
  target:'es2020',format:'iife',legalComments:'none'});
if(blocks.length!==348)throw Error('The street model needs the matching 348-address atlas.');
const result=await compile('live/main.js');
const paper=await revisedPaper(board,atlas);
const comparison=currentComparison(revised,Buffer.from(paper));
const json = value => JSON.stringify(value).replaceAll('<','\\u003c');
const resources=await Promise.all(['assets/closeup/surfaces.gz','assets/pbr/rooms.jpg','assets/pbr/press.png','assets/closeup/items.gz','assets/closeup/contact.jpg','assets/closeup/wetlands.gz']
  .map(async(path,i)=>'<script type="application/octet-stream" id="'+['surfaceData','roomData','pressData','itemData','contactImage','wetlandData'][i]+
    '">'+await readFile(path,'base64')+'</script>'));
const studio = resources.join('')+
  '<script id="officeLights" type="application/json">'+json(lights)+'</script>'+
  '<script id="detailData" type="application/octet-stream">'+detail.toString('base64')+'</script>'+
  '<script id="detailSpots" type="application/json">'+json(spots)+'</script>'+
  '<script id="useData" type="application/octet-stream">'+faceData.toString('base64')+'</script>'+'<script id="surveyData" type="application/json">'+
  json({blocks,categories,zones,strips,traffic,photos,civic})+'</script>'+
  '<script id="riverfrontData" type="application/json">'+json(comparison)+'</script>'+
  '<script id="paperData" type="application/json">'+json(paper)+'</script>';
const html = template
  .replace('水面倒影','水面与湿路倒影')
  .replace('Silverville Live · 银溪平原','Silverville · 银溪平原城市实验室')
  .replace('data-icon="speed" title="画质设置" aria-label="画质设置"','data-icon="settings" title="设置 / Settings" aria-label="Settings"')
  .replace('/* STYLE */',()=> css+'\n'+more)
  .replace('@@MESH@@',()=>mesh)
  .replace('@@ROUTES@@',()=>gzipSync(revised).toString('base64'))
  .replace('<script>/* APPLICATION */',()=>studio+'<script>'+result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
  .replace('</html>',()=>'<!-- Three.js license\n'+license+'-->\n</html>');
await writeFile(process.argv[2]||'Silverville-3D.html',html);
if(!process.argv[2])await writeFile('output/Silverville-Riverfront.html',comparison);
console.log('Silverville-3D.html',Buffer.byteLength(html),'bytes');
