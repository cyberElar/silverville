// Internal helper for rebuild.py. WARNING: these selectors are source line numbers.
// The caller checks source hashes before running this file. Never use its stdout as a finished table.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as T from 'three';
import {initial, slots} from '../../../src/data.js';
import {buildCivic} from '../../../src/civic.js';
import {buildEnergy} from '../../../src/energy.js';

// Inclusive ranges of calls in the plot callback, not the definition of each shape.
// For example, two calls to court() represent different buildings.
const plots = {
  office: {B2:[[443,537],[544,544]]},
  market: {B1:[[253,260],[263,263],[268,284],[288,288],[291,293]]},
  city: {C1:[[118,118],[120,132]], C2:[[119,119]], C3:[[133,139]]},
  hospital: {C4:[[307,325],[328,334]]},
  campus: {S1:[[367,369]], S2:[[370,372]]},
  sports: {S3:[[401,403]]},
  utility: {E1:[[69,69]], E2:[[75,75]], G1:[[78,90]]},
  industry: {B3:[[155,160],[164,164]], E4:[[139,139],[142,150]]},
};

// Remove the old yard, BOTH complete tanks (including their footings),
// three branches, three supports and the shared main. Keep the CHP yard at 137.
const retired = new Map([[127,12],[128,680],[129,680],[133,96],[134,96],[136,32]]);
const originalIndustry = process.argv[2] === '--industry';

Error.stackTraceLimit = 40;
function trace() {
  const frames = [...new Error().stack.matchAll(/[\\/](civic|energy)\.js:(\d+):/g)];
  // The outermost frame is api.plot(...), immediately inside it is the callback.
  assert(frames.length >= 2, 'Cannot resolve plot callback. Check Node stack format.');
  return [frames[0][1], Number(frames.at(-2)[2]), Number(frames[0][2])];
}

function siteFor(name, [file, line, primitive]) {
  const energy = name === 'utility' || name === 'industry';
  assert.equal(file, energy ? 'energy' : 'civic');
  if (name === 'industry' && retired.has(line)) return 'retired';
  // Omit concrete footings inside the turbine, PV and transformer helpers.
  if (energy && [10,41,51].includes(primitive)) return null;
  const sites = Object.entries(plots[name]).filter(([,ranges]) =>
    ranges.some(([lo,hi]) => lo <= line && line <= hi));
  assert(sites.length <= 1, 'Conflicting site rules for '+name+' at '+line);
  return sites[0]?.[0] ?? null;
}

function replay() {
  // Tag instances at deposit(), before flush() groups them by geometry.
  // Run the checked blocks.js factory in memory. No GLB or geometry.json export.
  let source = readFileSync(new URL('../../../src/blocks.js', import.meta.url),'utf8');
  source = source.slice(source.indexOf('function roofShape'));
  for (const [before, after] of [
    ['export function makeModel', 'function makeModel'],
    ['tmp.matrix.clone(),c', 'tmp.matrix.clone(),c,trace()'],
    ['parent.add(mesh);', 'mesh.tags=items.map(x=>x[2]);parent.add(mesh);'],
    ['buildTerrain(api);', ''],
    ['const count=buildHomes(api);', 'const count=0;'],
    ['buildRoads(api);', ''],
  ]) {
    assert.equal(source.split(before).length, 2, 'Unexpected blocks.js hook: '+before);
    source = source.replace(before, after);
  }
  const factory = new Function('T','buildCivic','buildEnergy','trace',
    '"use strict";\n'+source+'\nreturn makeModel({collect:[]}).groups;');
  return factory(T, buildCivic, buildEnergy, trace);
}

function rotor(points) {
  // Same local-space cut as live/city.py. Rotors travel in the dynamic mesh.
  return [-26.5,0,26.5].some(x => points.every(([u,v,h]) =>
    Math.abs(u-x)<12.9 && Math.abs(h-(x===0?42:38))<12.9 && v>17.58 && v<20.025));
}

const result = {};
for (const [name,group] of Object.entries(replay())) {
  if (originalIndustry && name !== 'industry') continue;
  const {x,z} = slots[initial.indexOf(name)];
  group.position.set(x,0,z);
  group.updateMatrixWorld(true);
  const points = [], sites = [];
  const removed = new Map();
  const v = new T.Vector3(), matrix = new T.Matrix4();
  group.traverse(m => {
    if (!m.isMesh) return;
    const p = m.geometry.attributes.position, ix = m.geometry.index;
    for (let i=0; i<m.count; i++) {
      const site = siteFor(name,m.tags[i]);
      m.getMatrixAt(i,matrix);
      matrix.premultiply(m.matrixWorld);
      for (let j=0; j<(ix?.count ?? p.count); j+=3) {
        const tri = [];
        for (let k=0; k<3; k++) {
          v.fromBufferAttribute(p,ix ? ix.getX(j+k) : j+k).applyMatrix4(matrix);
          tri.push([+v.x.toFixed(5)-x,-v.z.toFixed(5)+z,+v.y.toFixed(5)]);
        }
        if (new Set(tri.map(q=>q.join(','))).size<3) continue;
        if (name==='utility' && rotor(tri)) continue;
        if (site === 'retired') {
          const line = m.tags[i][1];
          removed.set(line, (removed.get(line) ?? 0) + 1);
          if (!originalIndustry) continue;
        }
        points.push(tri);
        sites.push(site);
      }
    }
  });
  if (name === 'industry') {
    assert.deepEqual(removed, retired, 'Unexpected geometry from the former biogas yard');
  }
  result[name] = {points,sites};
}
process.stdout.write(JSON.stringify(result));
