import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {catalog, csvFor, listOfParts} from './catalog.js';
import {partName} from './boardlang.js';
import {officeAllocation} from './phase1/capacity-lang.js';
import {corners, projection} from './scene.js';
import {approachEdges,busOnDeck} from './markers.js';
import {readModels} from '../webmotion.js';
import {workshopLayout,pieces,buildFaces} from './craft.js';

const html = readFileSync('Silverville-A2.html', 'utf8');
const content = id => html.match(new RegExp('<script id="' + id + '"[^>]*>([^<]*)</script>'))[1];
const data = JSON.parse(content('data'));
const {blocks, strips, zones} = data;
const {categories, search, byId} = catalog(data);
const kit = JSON.parse(content('workshop'));
const craft = workshopLayout(data,kit);

test('the physical preview matches the workshop packet, cut pieces, turf and bridges',()=>{
  assert(Buffer.from(content('archive'),'base64').equals(readFileSync('output/Silverville-Workshop.zip')), 'outdated embedded kit');
  assert(gunzipSync(Buffer.from(content('capData'),'base64')).equals(readFileSync('Silverville-Capacity.html')), 'outdated capacity dashboard');
  assert.deepEqual(kit,JSON.parse(readFileSync('live/board/workshop.json','utf8')));
  assert.equal(kit.grass.length,13);
  assert.equal(kit.grass.flatMap(p=>p.trees).length+data.ecology.shade.length,44);
  assert.equal(kit.bank,1);
  assert.deepEqual(kit.bridges.map(b=>[b.id,b.w]),[['T6',134],['T2',78],['T3W',17],['T3E',17],['T5',78]]);
  const parts=pieces(craft);
  assert.equal(parts.length,267);
  assert.equal(parts.filter(b=>b.x<380).length,133);
  assert.equal(parts.filter(b=>b.x>=380).length,134);
  assert.equal(blocks.length,343);
  assert.equal(new Set(parts.map(b=>b.model)).size + kit.bridges.length,43);
  assert.equal(parts.reduce((a,b)=>a+(b.units||0),0),600);
  assert.equal(parts.filter(b=>!['D','R'].includes(b.key)).reduce((a,b)=>a+b.layers,0),156);
  assert.equal(new Set(parts.filter(b=>b.key==='D').map(b=>b.model)).size,2);
  assert.equal(new Set(parts.filter(b=>b.key==='R').map(b=>b.model.split('_')[1])).size,2);
  assert.equal(craft.strips.filter(b=>b.h===7.5).length,24);
  for(const b of parts){
    const points=buildFaces(b,{stamp:()=>null}).flatMap(f=>f.vertices);
    const c=Math.cos(b.a),s=Math.sin(b.a);
    const local=points.map(([x,y,h])=>[(x-b.x)*c-(y-b.y)*s,(y-b.y)*c+(x-b.x)*s,h]);
    for(const [axis,dim] of [b.w,b.d,b.h].entries()){
      const values=local.map(pt=>pt[axis]);
      assert(Math.abs(Math.max(...values)-Math.min(...values)-dim)<.001,b.id);
    }
    assert.equal(Math.min(...local.map(v=>v[2])),0);
    assert.deepEqual(corners(b),corners(byId.get(b.id)));
  }
});

test('hand-cut dimensions, new supply mix and individual row addresses survive lookup and CSV',()=>{
  const view=catalog(craft);
  assert.equal(view.byId.size,byId.size);
  for(const q of ['核能','Nuclear','E3'])assert.equal(view.search(q).choices[0].key,'E3');
  assert.equal(view.search('沼气').choices.length,0);
  assert.equal(view.search('Apartments').choices[0].members.length,6);
  assert.equal(view.byId.get('C4').h,30);
  assert.equal(view.byId.get('R073').row,'L18');
  assert.equal(view.byId.get('R073').h,7.5);
  assert.equal(view.byId.get('G').lines.length,data.grid.length);
  assert.equal(byId.get('R073').h,7.5);
  const csv=csvFor(pieces(craft),view.categories);
  assert.match(csv,/"E3","微型核电","Micro nuclear"/);
  assert.doesNotMatch(csv,/沼气|Biogas/);
  assert.equal(csv.trim().split('\r\n').length,268);
});

test('the distributed viewer contains both print masters and all offline assets', () => {
  assert.doesNotMatch(html, /<script[^>]* src=|(?:src|href)="https?:|@@[A-Z]+@@/);
  for (const [id, name] of [['sheetA2', 'A2'], ['sheetA4','Key'],['sheetTiles','Tiles']]) {
    assert.deepEqual(Buffer.from(content(id), 'base64'), readFileSync('output/pdf/Silverville-' + name + '.pdf'));
  }
  assert.equal((html.match(/src="data:image\/png;base64,/g) || []).length, 2);
});

test('each full-detail mesh fits precisely one counted block, including rotation and dimensions', () => {
  const raw = gunzipSync(Buffer.from(content('models'), 'base64'));
  const geometry = readModels(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength));
  const addresses = geometry.filter(piece => !piece.name.startsWith('@'));
  const keys = addresses.map(piece => piece.name.split(' ')[0]);
  assert.deepEqual(keys.sort(), blocks.map(b => b.id).sort());
  assert.equal(new Set(keys).size, blocks.length);
  for (const piece of addresses) {
    const id = piece.name.split(' ')[0], b = byId.get(id);
    const c = Math.cos(b.a), s = Math.sin(b.a);
    const lo = [Infinity,Infinity,Infinity], hi = [-Infinity,-Infinity,-Infinity];
    const pos = piece.geo.getAttribute('position');
    for (let i=0; i<pos.count; i++) {
      const x = pos.getX(i) - (b.x - 380), z = pos.getZ(i) - (b.y - 285);
      const coords = [x*c - z*s, z*c + x*s, pos.getY(i)];
      for (const [j,v] of coords.entries()) {
        lo[j] = Math.min(v,lo[j]);
        hi[j] = Math.max(v,hi[j]);
      }
    }
    const expected = [-b.w/2,-b.d/2,0,b.w/2,b.d/2,b.h];
    [...lo,...hi].forEach((value,i) => assert(Math.abs(value - expected[i]) < .002, id + ' at axis ' + i));
  }
  assert.equal(geometry.length,343);
  assert.deepEqual(data.bridges,kit.bridges);
  assert.deepEqual(data.grass,kit.grass);
});

test('the classroom brief, panel seam and dimensions hold for every part', () => {
  assert.equal(blocks.reduce((n,b) => n + (b.units || 0),0),600);
  for (const [key,count] of [['D',200],['R',100],['A',6],['S',3],['C3',1],['park',4],['B2',9],['H',2],['E1',3],['E2',5],['reserve',1]]) {
    assert.equal(categories.get(key).members.length, count);
  }
  for (const id of 'C1 C2 C3 C4 S1 S2 S3 B1 B2 B3 E1 E2 E3 E4 G1 T1 T2 T3 T4 P1 P2 P3'.split(' ')) {
    assert(byId.has(id), id);
  }
  for (const b of blocks) {
    for (const [x,y] of corners(b)) {
      assert(x > 0 && x < data.width && y > 0 && y < data.height, b.id);
      assert.equal(x<380, b.x<380, b.id);
    }
  }
  for (const zone of zones) assert(zone.lines.every(path => path.length >= 2));
});

test('row cuts resolve to exactly the original hundred addresses without crossing panels', () => {
  const codes = strips.flatMap(s => s.members);
  assert.deepEqual(codes.sort(), categories.get('R').members.map(b => b.id).sort());
  assert.equal(strips.length,24);
  for (const strip of strips) {
    assert.equal(strip.w, strip.members.length*4.5);
    for (const id of strip.members) {
      assert.equal(byId.get(id).row, strip.id);
      assert.equal(byId.get(id).x < 380, strip.x < 380);
    }
  }
});

test('English, Chinese, exact IDs and panel-specific CSV identify the same pieces', () => {
  for (const [text,key] of [[' apartments ','A'],['公寓','A'],['JAIL','C3'],['Prison','C3'],['监狱','C3'],
    ['school','S'],['学校','S'],['High School','S'],['townhomes','R'],['single family homes','D']]) {
    assert.deepEqual(search(text).choices.map(c => c.key), [key]);
  }
  for (const b of [...blocks, ...strips]) assert.equal(search(b.id.toLowerCase()).focus,b.id);
  assert.equal(search('no-such-building').choices.length,0);
  for (const side of ['east','west']) {
    const result = listOfParts(blocks, 'A', side);
    assert.equal(result.length, 3);
    const csv = csvFor(result, categories);
    assert.equal(csv.trim().split('\r\n').length, 4);
    assert(result.every(b => csv.includes(b.id)));
  }
});

test('screen projection for pinning and inverse pan offsets agree after rotation and zoom', () => {
  for (const tilt of [0,.59,1.25]) for (const yaw of [0,1.25,-2.3,Math.PI]) {
    const p = projection({x:396,y:254,tilt,yaw,zoom:2.5},1200,800);
    for (const b of blocks) {
      const [x,y] = p.project(b.x,b.y);
      const [dx,dy] = p.delta(x-600,y-400);
      assert(Math.hypot(dx+396-b.x,dy+254-b.y)<1e-8);
    }
  }
});

test('phase 1 plan keeps the public banks, reserve and both solar fields', () => {
  assert.deepEqual(data,JSON.parse(readFileSync('output/Silverville-Plan.json','utf8')));
  assert.deepEqual([data.scale,data.width,data.height,data.seam],[1200,760,570,380]);
  for(const [west,area] of [[true,13000],[false,24500]]){
    const arrays=blocks.filter(b=>b.key==='E2'&&(b.x<data.seam)===west);
    assert.equal(arrays.reduce((s,b)=>s+b.w*b.d,0),area);
    assert(arrays.every(b=>b.y>460));
  }
  for(const b of blocks.filter(b=>b.key.startsWith('E'))){
    assert(data.grid.flat().some(([x,y])=>x===b.x&&y===b.y),b.id);
    if(b.key==='E1')assert(b.x<data.seam && b.y>530);
  }
  assert.equal(data.parkArea,9617);
  for(const b of pieces(craft))assert.equal(kit.stack[b.id][3],b.model);
});

test('all six apartments face the creek, four have dedicated paths, and the O offices lie farther out',()=>{
  const flats=categories.get('A').members;
  assert.deepEqual(flats.map(b=>b.id).sort(),['A01','A02','A03','A04','A05','A06']);
  assert.equal(categories.get('A').units,300);
  for(const b of flats){
    assert.equal(partName(b),'临河公寓');
    assert.equal(b.units,50);
  }
  // The original waterfront list identifies the four dedicated path connections.
  assert.deepEqual(data.waterfront,['A02','A03','A05','A06']);
  assert.equal(data.waterfront.reduce((n,i)=>n+byId.get(i).units,0),200);
  const homes=blocks.filter(b=>b.key==='A'||b.key==='R').map(b=>b.x);
  const offices=categories.get('B2').members.filter(b=>b.id.startsWith('O'));
  assert.equal(offices.length,8);
  for(const b of offices)assert(b.x<Math.min(...homes)||b.x>Math.max(...homes),b.id);
  assert(byId.get('B2').x<byId.get('T1').x);
});

test('upstream farm plots use plan areas, leaving the downstream microreactor on the east board', () => {
  const bounds = points => {
    const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
    return [Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)];
  };
  assert.equal(data.farms.length,2);
  assert.equal(categories.get('farm').members.length,2);
  for(const [id,limits] of [['F1',[211,9,294,49]],['F2',[440,12,535,52]]]){
    const farm=data.farms.find(f=>f.id===id),zone=byId.get(id);
    assert.deepEqual(bounds(farm.points),limits);
    assert.equal(zone.key,'farm');
    assert.deepEqual(bounds(zone.lines[0]),limits);
    assert.equal(zone.areaM2,farm.areaM2);
    const [x1,y1,x2,y2]=limits;
    assert(Math.abs(farm.areaM2-(x2-x1)*(y2-y1)*(data.scale/1000)**2)<.01);
    assert(zone.x>x1&&zone.x<x2&&zone.y>y1&&zone.y<y2);
    assert.equal(search(id.toLowerCase()).focus,id);
    assert(!pieces(craft).some(b=>b.id===id));
  }
  assert.equal(data.farmAreaM2,10252.8);
  assert(Math.abs(data.farms.reduce((a,b)=>a+b.areaM2,0)-data.farmAreaM2)<.01);
  for(const q of ['农地','农田','farms','farmland','agriculture','cropland']){
    assert.deepEqual(search(q).choices.map(c=>c.key),['farm'],q);
  }
  const e=byId.get('E3');
  assert.deepEqual([e.x,e.y,e.w],[430.5,535,25]);
  assert(Math.abs(e.d-35.8333)<.001);
  assert.deepEqual(bounds(data.micro),[415,513.5,446,557.5]);
  assert(corners(e).every(([x,y])=>x>415&&x<446&&y>513.5&&y<557.5));
  const water=Object.fromEntries(data.ecology.water.map(p=>[p.id,p.y]));
  assert(water.W0<byId.get('F1').y && water.W0<byId.get('F2').y);
  assert(byId.get('B3').y<water.W1 && water.W1<e.y && e.y<water.W2);
});

test('two four-lane decks per road bridge, four-lane approaches, separate island walks and two school bays', () => {
  const groups=categories.get('bridge').members;
  assert.equal(data.upperConnected,true);
  assert.deepEqual(groups.map(b=>b.id).sort(),['T2','T3E','T3W','T5','T6']);
  assert.equal(data.bridges.reduce((sum,b)=>sum+(b.levels||1),0),7);
  assert.equal(data.bridges.flatMap(b=>b.pads||[]).length,8);
  assert.equal(byId.get('T6').deck.w,134);
  assert.equal(search('T3').focus,'T3');
  for(const b of groups){
    assert.equal(search(b.id).focus,b.id);
    assert.equal(byId.get(b.id).deck,data.bridges.find(q=>q.id===b.id));
    assert(!b.h);
  }
  for(const q of ['双层桥','double decker','double-decker','8 lanes']){
    assert.deepEqual(search(q).choices.map(c=>c.key),['bridge'],q);
  }
  for(const id of ['T2','T5']){
    const b=data.bridges.find(x=>x.id===id);
    assert.deepEqual([b.w,b.d,b.lanes],[78,15,4]);
    assert.deepEqual([b.levels,b.lanesPerDeck,b.totalLanes],[2,4,8]);
    assert.deepEqual([b.upperConnected,b.upperBus,b.upperAccess,b.lowerAccess],[true,true,'through','bank']);
    assert.deepEqual([b.lanesPerDirection,b.approachLanes],[2,4]);
    assert.deepEqual(b.padSize,[4,1.5,5]);
    assert.deepEqual(b.pads.slice().sort(),[[-36.5,-6.75],[-36.5,6.75],[36.5,-6.75],[36.5,6.75]]);
    assert.deepEqual([b.laneWidth,b.walkWidth,b.separator],[2.75,1.5,.5]);
    assert.deepEqual([b.deckThickness,b.clearHeight,b.deckRise,b.h],[.8,5,5.8,6.6]);
    assert.equal(b.lanesPerDeck*b.levels,b.totalLanes);
    assert.equal(b.deckRise+b.deckThickness,b.h);
    assert.equal(b.lanes*b.laneWidth+2*(b.walkWidth+b.separator),b.d);
    const links=data.streets.filter(x=>x.link===id);
    assert(links.length>=3);
    assert(links.every(x=>x.width===11&&x.lanes===4));
  }
  assert.deepEqual(data.bays.map(b=>b.places),[4,3]);
  assert(data.streets.some(r=>r.access==='walk'&&r.points[0][1]===267));
});

function distanceToRoad([x,y], road) {
  let distance=Infinity;
  for(let i=1;i<road.points.length;i++){
    const [u,v]=road.points[i-1], [a,b]=road.points[i];
    const dx=a-u, dy=b-v;
    const t=Math.max(0,Math.min(1,((x-u)*dx+(y-v)*dy)/(dx*dx+dy*dy||1)));
    distance=Math.min(distance,Math.hypot(u+t*dx-x,v+t*dy-y));
  }
  return distance;
}

test('upper decks join real city roads via four selectable on-board approaches',()=>{
  assert.deepEqual(data.approaches.map(a=>a.id).sort(),['T2E','T2W','T5E','T5W']);
  assert.equal(data.approaches.flatMap(a=>a.supports).length,4);
  const roads=data.streets.filter(s=>s.kind==='road'&&s.access!=='walk');
  for(const q of ['引道','坡道','approaches','ramps'])assert.deepEqual(search(q).choices.map(c=>c.key),['bridge']);
  for(const ramp of data.approaches){
    const {id,bridge,points,width}=ramp;
    const b=byId.get(bridge).deck, side=id.endsWith('W')?-1:1;
    const item=byId.get(id);
    assert.equal(search(id.toLowerCase()).focus,id);
    assert.equal(item.ramp,ramp);
    assert.equal(item.key,'bridge');
    assert(byId.get(bridge).approaches.includes(item));
    assert.equal(id.slice(0,-1),bridge);
    assert.deepEqual([ramp.lanes,ramp.laneWidth,width],[b.lanesPerDeck,b.laneWidth,b.d]);
    assert.equal(points.length,3);
    const [x0,y0,z0]=points[0], [x1,y1]=points[1], end=points.at(-1);
    assert(Math.hypot(x0-b.x-side*b.w/2,y0-b.y,z0-b.h)<.001,id);
    assert.deepEqual(points[1],[x0+side*15,y0,z0]);
    assert.deepEqual(end,[x0+side*125,y0,0]);
    assert.deepEqual(item.distances,[0,15,125]);
    assert.deepEqual([ramp.flat,ramp.run,ramp.grade],[15,110,.06]);
    assert.deepEqual([b.approachLength,b.rampLength],[ramp.flat+ramp.run,ramp.run]);
    assert.equal(z0/Math.abs(end[0]-x1),ramp.grade);
    assert(Math.abs(ramp.sheetLength-ramp.flat-Math.hypot(end[0]-x1,z0))<.001);
    assert.equal(ramp.sheetLength.toFixed(1),'125.2');
    assert.deepEqual(ramp.padSize,[2,13,b.deckRise]);
    assert.equal(ramp.supports.length,1);
    const [pad]=ramp.supports;
    assert.deepEqual([pad.x,pad.y,pad.z,pad.width],[x0+14*side,y0,z0,13]);
    assert(Math.abs(Math.sin(pad.a))<.001);
    assert.deepEqual(end,[item.x,item.y,0]);
    assert(roads.some(r=>distanceToRoad(end,r)<.02),id+' must meet a street centreline');
    for(const [x,y] of data.stops) {
      assert(Math.abs(y-y1)>width/2 || (x-x1)*(x-end[0])>=0,id+' bus stop on slope');
    }
    for(const [i,[x,y,z]] of points.entries()){
      assert([x,y,z].every(Number.isFinite),id);
      assert((x-data.seam)*side>0&&z>=0&&z<=b.h+.001,id);
      if(i<points.length-1)assert(z>0,id);
      if(i)assert(item.distances[i]>item.distances[i-1] && z<=points[i-1][2]+.001,id);
    }
    const [left,right]=approachEdges(ramp);
    for(const [i,[x,y,z]] of left.entries()){
      const [u,v,h]=right[i];
      assert.equal(h,z);
      assert(Math.abs(Math.hypot(x-u,y-v)-width)<.001,id);
      for(const [a,b] of [left[i],right[i]])assert(a>0&&a<data.width&&b>0&&b<data.height,id);
    }
  }
});

test('U1 and U3 follow both upper folds, including in oblique views',()=>{
  for(const [line,stops] of data.services){
    const points=byId.get(line).lines[0];
    for(const id of stops){
      const [,x,y]=data.stations[id];
      assert(data.stops.some(([u,v])=>u===x&&v===y),id);
      assert(distanceToRoad([x,y],{points})<.05,line+' stop '+id);
    }
  }
  for(const [line,bridge] of [['U1','T2'],['U3','T5']]){
    const ramps=data.approaches.filter(r=>r.bridge===bridge);
    const path=busOnDeck(byId.get(line).lines[0],ramps);
    const p=projection({x:data.seam,y:data.height/2,tilt:1.1,yaw:.25,zoom:3},1100,600);
    const projected=path.map(pt=>p.project(...pt));
    for(const r of ramps)for(const pt of r.points){
      const [x,y]=p.project(...pt);
      assert(projected.some(([u,v])=>Math.hypot(x-u,y-v)<.01),r.id+' bus overlay');
    }
  }
});

test('the tour and school plates use the current car-free park and matching evidence',()=>{
  const stops=JSON.parse(readFileSync('live/board/tour.json','utf8'));
  assert.equal(stops.length,8);
  const livingPins=stops[1].pins.map(([id])=>id);
  for(const id of ['A02','A06','P1','O01','O10'])assert(livingPins.includes(id),id);
  assert.deepEqual([stops[3].page,stops[3].home,stops[3].dest],['transport','A03','C1']);
  const [cx,cy,span,depth]=stops[3].camera;
  for(const id of ['T1','T2','T5',...data.approaches.map(a=>a.id)]){
    assert(stops[3].pins.some(p=>p[0]===id),id);
    const b=byId.get(id);
    assert(Math.abs(b.x-cx)<=span/2&&Math.abs(b.y-cy)<=depth/2,id);
  }
  const water=stops[4], [x,y,w,d]=water.camera;
  assert.equal(water.page,'water');
  for(const id of ['F1','F2','W0','W1','W2','E3']){
    assert(water.pins.some(p=>p[0]===id),id);
    const p=byId.get(id)||data.ecology.water.find(q=>q.id===id);
    assert(Math.abs(x-p.x)<=w/2&&Math.abs(y-p.y)<=d/2,id);
  }
  const study=gunzipSync(Buffer.from(content('capData'),'base64')).toString('utf8');
  const routes=JSON.parse(study.match(/<script type="application\/json" id="routes">([^<]*)<\/script>/)[1]);
  assert.deepEqual(routes.stations,data.stations);
  assert.deepEqual(routes.lines,data.services);
  for(const bay of data.bays)assert.deepEqual(routes.facilities[bay.id].slice(0,2),[bay.x,bay.y]);
  assert.deepEqual(routes.roadBridges.map(b=>b.id).sort(),['T2','T5']);
  assert.deepEqual(routes.legs.filter(l=>l.bridge).map(l=>[l.line,l.bridge,l.layer]).sort(),
    [['U1','T2','upper'],['U3','T5','upper']]);
  for(const b of routes.roadBridges){
    assert.deepEqual([b.levels,b.lanesPerDeck,b.totalLanes,b.approachLanes,b.upperConnected],[2,4,8,4,true]);
    const [west,east]=['W','E'].map(side=>byId.get(b.id+side).ramp.points);
    assert.deepEqual(b.upperEnds,[west.at(-1).slice(0,2),east.at(-1).slice(0,2)]);
    assert.deepEqual(b.upperLanes,{W:4,E:4});
    for(const [side,points] of [west,east].entries()){
      const [x,y]=b.lowerEnds[side];
      assert(Math.abs(y-points[0][1])<.01 && (x-points[0][0])*(x-points[1][0])<0,b.id);
      assert(data.streets.some(s=>s.kind==='road'&&!s.link&&distanceToRoad([x,y],s)<.02),b.id+' river road');
    }
    const xyz=[...west].reverse().concat(east);
    let length=0;
    for(let i=1;i<xyz.length;i++){
      const [x,y,z]=xyz[i-1], [u,v,h]=xyz[i];
      length+=Math.hypot(x-u,y-v,z-h);
    }
    assert(Math.abs(length*data.scale/1000-b.upperLengthM)<.001,b.id);
  }
  const trip=routes.paths.open;
  assert.equal(trip.ped.A03.C1[1],'T3');
  assert.deepEqual([trip.car.A03.C1[1],trip.car.A03.C1[3]],['T5','lower']);
  const {home,dest,body}=stops[3];
  const distances=['ped','car'].map(k=>Math.round(trip[k][home][dest][0]));
  for(const text of body){
    const quoted=[...text.matchAll(/(\d+)\s*(?:米|m\b)/g)].map(match=>Number(match[1]));
    assert.deepEqual(quoted,distances,'Tour distances must match the embedded network');
  }
  for (const mode of ['ped','car']) {
    const [length,,indices]=trip[mode].A03.C1;
    const xy=indices.map(i=>routes.xy[i]);
    const drawn=xy.slice(1).reduce((sum,[x,y],i)=>sum+Math.hypot(x-xy[i][0],y-xy[i][1]),0);
    assert(Math.abs(length-drawn*data.scale/1000)<2,mode+' A03–C1 length vs drawn path');
  }
  const allocation=officeAllocation(data,routes.work);
  assert.equal(allocation.count,9);
  assert(Math.abs(allocation.share-.21)<1e-10);
  for(const id of ['C1','O01','O10'])assert(routes.paths.open.ped.A03[id],id);
  const anchors=new Set([...blocks,...zones,...data.bridges,...data.approaches,...data.ecology.water].map(b=>b.id));
  for(const step of stops){
    for(const [id,zh,en]of step.pins)assert(anchors.has(id)&&zh&&en,id);
    for(const pair of [step.title,step.key,step.ask,step.body,step.link])assert(pair[0]&&pair[1]);
  }
  assert.equal(data.ecology.fittings.length,10);
  assert.equal(Object.keys(kit.details).length,12);
  for(const b of [...data.ecology.fittings,...data.bridges.filter(x=>x.access==='walk')]){
    const detail=kit.details[b.id], [v,t]=detail.mesh;
    assert(t.length>10);
    assert(Math.abs(detail.left+b.w/2-b.x)<.001);
    assert(Math.abs(detail.north+b.d/2-b.y)<.001);
    for(const [j,span]of [b.w,b.d,b.h].entries()){
      assert(Math.abs(Math.min(...v.map(a=>a[j])))<.001);
      assert(Math.abs(Math.max(...v.map(a=>a[j]))-span)<.001);
    }
    if(b.id.startsWith('T3')){
      assert.equal(b.lanes,0);assert.equal(b.clear,3.2);
      assert(Math.abs(b.d-b.clear-2*b.rail)<.001);
      assert(Math.abs(b.x-data.seam)>b.w/2);
    }
  }
  assert(Buffer.from(content('bridgePackData'),'base64').equals(readFileSync('output/Silverville-Bridges-3D.zip')));
  assert(Buffer.from(content('bridgeSheets'),'base64').equals(readFileSync('output/pdf/Silverville-Bridges.pdf')));
  assert(Buffer.from(content('downloadSchoolData'),'base64').equals(readFileSync('output/Silverville-School.zip')));
  assert(Buffer.from(content('downloadDemoData'),'base64').equals(readFileSync('output/pdf/Silverville-Demo.pdf')));
});
