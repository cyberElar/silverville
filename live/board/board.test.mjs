import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {catalog, csvFor, listOfParts} from './catalog.js';
import {corners, projection} from './scene.js';
import {readModels} from '../webmotion.js';

const html = readFileSync('Silverville-A2.html', 'utf8');
const content = id => html.match(new RegExp('<script id="' + id + '"[^>]*>([^<]*)</script>'))[1];
const data = JSON.parse(content('data'));
const {blocks, strips, zones} = data;
const {categories, search, byId} = catalog(data);

test('the distributed viewer contains both print masters and all offline assets', () => {
  assert.doesNotMatch(html, /<script[^>]* src=|(?:src|href)="https?:|@@[A-Z]+@@/);
  for (const [id, name] of [['sheetA2', 'A2'], ['sheetA4','Key']]) {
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
      const x = pos.getX(i) - (b.x - 420), z = pos.getZ(i) - (b.y - 297);
      const coords = [x*c - z*s, z*c + x*s, pos.getY(i)];
      for (const [j,v] of coords.entries()) {
        lo[j] = Math.min(v,lo[j]);
        hi[j] = Math.max(v,hi[j]);
      }
    }
    const expected = [-b.w/2,-b.d/2,0,b.w/2,b.d/2,b.h];
    [...lo,...hi].forEach((value,i) => assert(Math.abs(value - expected[i]) < .002, id + ' at axis ' + i));
  }
  assert.equal(geometry.filter(p => p.name.startsWith('@park ')).length, 5);
  assert.equal(geometry.filter(p => p.name.startsWith('@bridge ')).length, 3);
});

test('the classroom brief, panel seam and dimensions hold for every part', () => {
  assert.equal(blocks.reduce((n,b) => n + (b.units || 0),0),600);
  for (const [key,count] of [['D',200],['R',100],['A',6],['S',3],['C3',1],['park',5]]) {
    assert.equal(categories.get(key).members.length, count);
  }
  for (const id of 'C1 C2 C3 C4 S1 S2 S3 B1 B2 B3 E1 E2 E3 E4 G1 T1 T2 T3 T4 P1 P2 P3'.split(' ')) {
    assert(byId.has(id), id);
  }
  for (const b of blocks) {
    for (const [x,y] of corners(b)) {
      assert(x > 14 && x < 826 && y > 12 && y < 582, b.id);
      assert.equal(x<420, b.x<420, b.id);
    }
  }
  for (const zone of zones) assert(zone.lines.every(path => path.length >= 2));
});

test('row cuts resolve to exactly the original hundred addresses without crossing panels', () => {
  const codes = strips.flatMap(s => s.members);
  assert.deepEqual(codes.sort(), categories.get('R').members.map(b => b.id).sort());
  assert.equal(strips.length,24);
  for (const strip of strips) {
    assert.equal(strip.w, strip.members.length*3);
    for (const id of strip.members) {
      assert.equal(byId.get(id).row, strip.id);
      assert.equal(byId.get(id).x < 420, strip.x < 420);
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
