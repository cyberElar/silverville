// Build the offline simulation and an exact snapshot for the printed discussion sheets.
import {build} from 'esbuild';
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {assess,scenarios,setting,base} from './living.mjs';
import {power} from './power.mjs';
import {journey} from './travel.mjs';
import {carSegments} from './capacity-lang.js';

const read=f=>readFile(f,'utf8');
const folder='live/board/phase1/',tmp='tmp/live/phase1/';
const plan=JSON.parse(await read('output/Silverville-Plan.json'));
const routes=JSON.parse(await read(tmp+'routes.json'));
// The plan and route network are built separately. Reject stale inputs before publishing.
assert.deepEqual(routes.stations,plan.stations,'Bus stop coordinates differ from the plan');
for(const {id,x,y} of plan.bays)assert.deepEqual(routes.facilities[id].slice(0,2),[x,y],id+' drop-off');
for(const {car} of Object.values(routes.paths)){
  for(const [id] of routes.homes){
    const trips=Object.values(car[id]);
    const carWalk=trips[0][4]??0;
    for(const route of trips){
      assert.equal(route[4]??0,carWalk,id+' frontage distance varies by destination');
      if(carWalk)carSegments(plan,routes,{car:route,carWalk});
    }
  }
}
assert.deepEqual(routes.roadBridges?.map(b=>b.id).sort(),['T2','T5'],'Rebuild phase 1 routes for both road bridges');
assert.deepEqual(plan.approaches?.map(a=>a.id).sort(),['T2E','T2W','T5E','T5W'],'Rebuild all four upper approaches');
for(const b of routes.roadBridges){
  const deck=plan.bridges.find(d=>d.id===b.id);
  assert.deepEqual([deck.levels,deck.lanesPerDeck,deck.totalLanes,deck.lanes],[2,4,8,4],b.id);
  assert.deepEqual([b.levels,b.lanesPerDeck,b.totalLanes,b.approachLanes,b.upperConnected],
    [deck.levels,deck.lanesPerDeck,deck.totalLanes,4,true],b.id);
  const links=plan.streets.filter(s=>s.link===b.id);
  assert(links.length>=3&&links.every(s=>s.lanes===b.approachLanes),b.id+' street links');
  const crossingLegs=routes.legs.filter(l=>l.bridge===b.id);
  assert.deepEqual(crossingLegs.map(l=>[l.line,l.layer]),[[b.id==='T2'?'U1':'U3','upper']],b.id+' upper buses');
  let length=deck.w;
  for(const [index,side] of ['W','E'].entries()){
    const a=plan.approaches.find(a=>a.id===b.id+side);
    const sign=index?1:-1;
    const x=deck.x+sign*deck.w/2;
    assert.deepEqual([a.bridge,a.width,a.lanes,a.laneWidth,b.upperLanes[side]],[b.id,15,4,deck.laneWidth,4],a.id);
    assert.deepEqual(a.points,[[x,deck.y,6.6],[x+sign*15,deck.y,6.6],[x+sign*125,deck.y,0]],a.id+' single fold');
    assert.equal(a.points[0][2],deck.h);
    const [jx,jy]=b.lowerEnds[index];
    assert(Math.abs(jy-deck.y)<.001&&(jx-x)*sign>0&&(jx-x)*sign<15,a.id+' riverside junction');
    assert(a.points.every(([x,y,z])=>x>0&&x<plan.width&&y>0&&y<plan.height&&z>=0&&z<=deck.h),a.id);
    assert.deepEqual(a.points.at(-1),[...b.upperEnds[index],0],a.id+' street connection');
    for(let i=1;i<a.points.length;i++){
      const prev=a.points[i-1];
      length+=Math.hypot(...a.points[i].map((v,j)=>v-prev[j]));
    }
  }
  assert(Math.abs(length*plan.scale/1000-b.upperLengthM)<.01,b.id+' upper route length');
}
assert.deepEqual(plan.farms?.map(f=>f.id).sort(),['F1','F2'],'Rebuild the upstream farm plots');
for(const f of plan.farms){
  const zone=plan.zones.find(z=>z.key==='farm'&&z.id===f.id);
  assert.deepEqual(zone?.lines,[f.points],f.id);
  const twiceArea=f.points.reduce((a,[x,y],i)=>{
    const [u,v]=f.points.at(i-1);
    return a+u*y-v*x;
  },0);
  assert(Math.abs(Math.abs(twiceArea)/2*(plan.scale/1000)**2-f.areaM2)<.01,f.id);
}
const site=plan.blocks.find(b=>b.id==='E3');
const industry=plan.blocks.find(b=>b.id==='B3');
const [w0,w1,w2]=['W0','W1','W2'].map(id=>plan.ecology.water.find(w=>w.id===id));
assert(w0.y<industry.y&&industry.y<w1.y,'Check W0 and W1 around the industrial site');
assert(plan.farms.every(f=>f.points.every(([,y])=>y<w1.y)),'Check upstream farms');
assert(site.x>plan.seam&&w1.y<site.y&&site.y+site.d/2<w2.y,'Check E3 and W2 downstream');
const sources=JSON.parse(await read(folder+'sources.json'));
const compile=await build({entryPoints:[folder+'capacity.js'],bundle:true,write:false,target:'es2022',minify:true,format:'iife'});
const parts={
  '/* CSS */':await read(folder+'capacity.css'),
  '@@PLAN@@':JSON.stringify(plan),'@@ROUTES@@':JSON.stringify(routes),'@@REFERENCES@@':JSON.stringify(sources),
  '@@BASE@@':await readFile(tmp+'build.png','base64'),'/* APP */':compile.outputFiles[0].text
};
let html=await read(folder+'capacity.html');
for(const [tag,body] of Object.entries(parts))html=html.replace(tag,()=>body);
const snapshots={};
for(const k of Object.keys(scenarios)){
  const state=assess(plan,routes,setting(k));
  assert(Math.abs(state.land.farmArea-plan.farmAreaM2)<.01,'Farm area differs from the plan');
  for(const b of state.roads.bridges){
    const decks=[b.lower,b.upper];
    for(const d of decks){
      assert(d.cap>0&&d.cap===Math.min(d.deck,d.approach,d.signal,d.exit),k+' '+b.id+' '+d.layer);
    }
    assert.equal(b.lower.bus,0);
    assert(b.upper.bus>0&&b.upper.bus===b.bus,k+' '+b.id+' upper buses');
    assert.equal(b.peak,b.lower.peak+b.upper.peak);
    const limits=b.peak?decks.filter(d=>d.share>0).map(d=>d.cap/d.share):[b.lower.cap+b.upper.cap];
    assert.equal(b.cap,Math.min(b.regionalCap,...limits),k+' '+b.id);
  }
  snapshots[k]=state;
}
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
await writeFile('Silverville-Capacity.html',html);
await writeFile(tmp+'snapshot.json',snapshot);
console.log('Capacity',Buffer.byteLength(html),'bytes',routes.homes.length,'home addresses');
