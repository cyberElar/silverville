import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {catalog, csvFor, listOfParts} from './catalog.js';
import {corners, projection} from './scene.js';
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
  assert.deepEqual(data.waterfront,['A02','A03','A05','A06']);
  assert.equal(data.waterfront.reduce((n,i)=>n+byId.get(i).units,0),200);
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

test('two bidirectional four-lane crossings, separate island walks and two school bays', () => {
  for(const id of ['T2','T5']){
    const b=data.bridges.find(x=>x.id===id);
    assert.deepEqual([b.w,b.d,b.lanes],[78,15,4]);
    assert.equal(b.lanes*b.laneWidth+2*(b.walkWidth+b.separator),b.d);
    const links=data.streets.filter(x=>x.link===id);
    assert.equal(links.length,3);
    assert(links.every(x=>x.width===11&&x.lanes===4));
  }
  assert.deepEqual(data.bays.map(b=>b.places),[4,3]);
  assert(data.streets.some(r=>r.access==='walk'&&r.points[0][1]===267));
});

test('the tour and school plates use the current car-free park and matching evidence',()=>{
  const stops=JSON.parse(readFileSync('live/board/tour.json','utf8'));
  assert.equal(stops.length,8);
  const anchors=new Set([...blocks,...zones,...data.bridges,...data.ecology.water].map(b=>b.id));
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
  assert(Buffer.from(content('downloadSchoolData'),'base64').equals(readFileSync('output/Silverville-School.zip')));
  assert(Buffer.from(content('downloadDemoData'),'base64').equals(readFileSync('output/pdf/Silverville-Demo.pdf')));
});
