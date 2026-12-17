import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {position,readModels,simulation} from './webmotion.js';
import {cameraRig} from './cameras.js';
import * as T from 'three';
const html=readFileSync('output/live/Silverville-Live.html','utf8');
const gzip=id=>gunzipSync(Buffer.from(html.match(new RegExp('<script id="'+id+'"[^>]*>([^<]+)</script>'))[1],'base64'));
const payload=JSON.parse(gzip('routes'));
const {study,lots,motion,river,island}=payload;
const bytes=gzip('meshData');
const geometry=readModels(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength));
const models=geometry.filter(m=>m.kind===1);
const mats={walk:new T.MeshBasicMaterial(),city:new T.MeshBasicMaterial()};
const scene=new T.Scene(),camera=new T.PerspectiveCamera(42,16/9,.2,6200);
const sim=simulation(scene,models,motion,mats);
test('standalone program has all assets',()=>{
  assert(!html.includes('@@MESH@@')&&!html.includes('/* APPLICATION */'));
  assert(!/<script[^>]*\ssrc=|<link[^>]*https?:/.test(html));
  assert.equal(geometry.filter(q=>q.kind===2).length,3);
  assert(geometry.some(o=>o.name.startsWith('East bank')));
  for(const mesh of geometry){
    const p=mesh.geo.attributes.position;
    assert(Array.from(p.array).every(Number.isFinite));
    for(const index of mesh.geo.index.array)assert(index<p.count,mesh.name)
  }
});
test('600 households and required classroom locations agree with the school map',()=>{
  assert.equal(study.homes.length,306);
  for(const [id,n] of [['detached',200],['row',100],['apartment',6]])assert.equal(study.homes.filter(h=>lots[h.index].type===id).length,n);
  assert.equal(study.homes.reduce((n,h)=>n+h.units,0),600);
  assert.equal(study.homes.filter(h=>h.access<=400).reduce((n,h)=>n+h.units,0),study.stats.access400);
  for(const marker of study.sites){
    const id='ABC'[Math.floor((615-marker.y)/375)]+String(1+Math.floor((marker.x+750)/500));
    assert.equal(id,marker.tile)
  }
  assert.equal(study.grid.sources.length,4);assert.equal(study.sites.length,22);
  assert.equal(new Set(study.sites.map(a=>a.id)).size,22);
  assert([...new Set(lots.map(l=>Math.round(l.a*180/Math.PI)%90))].length>60);
});
test('downstream E3 joins the east bank grid independently of industrial gas',()=>{
  const {sources,nodes,lines}=study.grid;
  const plant=payload.riverfront.nuclear;
  assert.equal(lots.length,926);
  assert.equal(plant.id,'E3');
  assert.equal(plant.road,'east bank');
  assert.deepEqual(sources.map(s=>[s.id,s.name]),[
    ['E1','Wind'],['E2','Solar PV'],['E3','Nuclear microreactor'],['E4','Natural gas CHP']
  ]);
  const points=[...sources,...nodes];
  for(const s of sources){
    const pin=study.sites.find(p=>p.id===s.id);
    assert.equal(pin.kind,'energy');
    assert.equal(pin.en,s.name);
    assert(Math.hypot(pin.x-s.x,pin.y-s.y)<.008,s.id);
  }
  assert.equal(study.sites.find(p=>p.id==='E3').cn,'微型核电');
  const {x,y}=sources.find(p=>p.id==='E3');
  assert(Math.hypot(x-plant.x,y-plant.y)<.001);
  assert(y<0&&nodes.find(p=>p.id==='G1').y>0);
  const codeAt=([x,y])=>points.find(p=>p.x===x&&p.y===y).id;
  const endpoints=lines.map(({pts})=>[codeAt(pts[0]),codeAt(pts.at(-1))]);
  assert.equal(endpoints.filter(pair=>pair.includes('E3')).length,1);
  for(const [a,b] of [['E3','G5'],['G5','G3'],['G3','G1'],['E4','G2'],['G2','G1']]){
    assert(endpoints.some(pair=>pair.includes(a)&&pair.includes(b)),a+'–'+b);
  }
});
test('directions, rail stopping, bus dwell and both small boats work',()=>{
  assert.equal(motion.stops.length,20);
  const train=motion.actors.find(a=>a.asset==='railLead');
  const sleeper=motion.paths[train.route];
  assert(sleeper.some((p,i)=>i&&p[0]-sleeper[i-1][0]>8&&p[5]===sleeper[i-1][5]));
  const bus=motion.actors.find(a=>a.asset==='bus');
  assert.equal(motion.paths[bus.route].filter((p,i,ar)=>i>0&&p[5]===ar[i-1][5]).length,5);
  for(const a of motion.actors){
    const b=motion.paths[a.route];for(let i=1;i<b.length;i++)assert(b[i][0]>b[i-1][0])
  }
  for(const t of [0,2,7,15,21,42,59,82,119.9,120,850]){
    sim.update(t,camera,1);assert.equal(sim.wakes.length,3);
    assert(scene.children.every(o=>o.count<=o.instanceMatrix.count));
    assert(sim.inMotion.some(o=>o.kind==='bus'));
    assert(sim.inMotion.some(o=>o.kind==='foot'));
  }
});
test('the light frame keeps only close-up motion detailed',()=>{
  camera.position.set(115,105,311);camera.lookAt(-45,31,-92);camera.updateMatrixWorld();
  sim.update(6,camera,0);
  const n=scene.children.filter(o=>o.visible).reduce((acc,o)=>acc+o.count*o.geometry.index.count/3,0);
  assert(n>0&&n<30000,n+' triangles');
});
test('camera selection, including 120-second boundary',()=>{
  global.window={addEventListener(){}};
  global.document={addEventListener(){}};
  let mode;
  const ctl=cameraRig(camera,{addEventListener(){}},sim,{onmode:n=>mode=n,redraw:()=>true});
  for(const n of [0,1,2,3,4,5]){
    ctl.view(n, [6,8,16.2,16,5,0][n]);
    for(let t=0;t<375;t+=.45){
      ctl.update(t,.016);
      assert(camera.position.toArray().every(Number.isFinite));assert.equal(mode,n)
    }
  }
})
