// Build the offline simulation and an exact snapshot for the printed discussion sheets.
import {build} from 'esbuild';
import {readFile,writeFile} from 'node:fs/promises';
import {assess,scenarios,setting,base} from './living.mjs';
import {power} from './power.mjs';
import {journey} from './travel.mjs';

const read=f=>readFile(f,'utf8');
const folder='live/board/phase1/',tmp='tmp/live/phase1/';
const plan=JSON.parse(await read('output/Silverville-Plan.json'));
const routes=JSON.parse(await read(tmp+'routes.json'));
const sources=JSON.parse(await read(folder+'sources.json'));
const compile=await build({entryPoints:[folder+'capacity.js'],bundle:true,write:false,target:'es2022',minify:true,format:'iife'});
const parts={
  '/* CSS */':await read(folder+'capacity.css'),
  '@@PLAN@@':JSON.stringify(plan),'@@ROUTES@@':JSON.stringify(routes),'@@REFERENCES@@':JSON.stringify(sources),
  '@@BASE@@':await readFile(tmp+'build.png','base64'),'/* APP */':compile.outputFiles[0].text
};
let html=await read(folder+'capacity.html');
for(const [tag,body] of Object.entries(parts))html=html.replace(tag,()=>body);
await writeFile('Silverville-Capacity.html',html);
const snapshots={};
for(const k of Object.keys(scenarios))snapshots[k]=assess(plan,routes,setting(k));
const study={};
for(const [k,options] of Object.entries({
 original:{},shift:{move:100},storage:{battery:600,protect:0},protect:{battery:800,protect:35,move:100},
 import:{deal:true},isolated:{battery:800,protect:35,fault:'grid'},low:{battery:800,protect:35,fault:'nuclear',sun:20,wind:0}
})){
  study[k]=power(plan,snapshots.base.land.pop,{...base,...options});
}
const examples=[['A06','T1'],['A03','C1'],['D112','S1'],['A02','S3'],['A01','B2'],['D125','C4']].map(([a,b])=>{
  const j=journey(routes,base,a,b);
  const poly=k=>j[k][2].map(index=>routes.xy[index]);
  return {...j,a,b,pedPath:poly('ped'),carPath:poly('car')};
});
const snapshot=JSON.stringify({snapshots,study,examples,sources});
await writeFile(tmp+'snapshot.json',snapshot);
console.log('Capacity',Buffer.byteLength(html),'bytes',routes.homes.length,'home addresses');
