// Post-publication check with the actual Live address book and the matching paper atlas.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {readModels} from '../../webmotion.js';
import {catalog} from '../../studio/directory.js';
import {assignBuildingUses} from '../../studio/uses.js';

const read = path => readFileSync(new URL('../../../'+path, import.meta.url));
const inflate = name => gunzipSync(read('assets/closeup/'+name));
const live = read('output/live/Silverville-Live.html').toString();
const routes = live.match(/<script id="routes"[^>]*>([^<]+)/)[1];
const model = JSON.parse(gunzipSync(Buffer.from(routes,'base64')));
const table = JSON.parse(inflate('studio-board.gz').toString().match(/<script id="data"[^>]*>([^<]+)/)[1]);
const mask = JSON.parse(inflate('use-faces.json.gz'));
const raw = inflate('district.gz');
assert.equal(createHash('sha256').update(raw).digest('hex'),mask.sha256);
const city = readModels(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength));
const {ranges, geometry} = assignBuildingUses(city,model,table,mask.batches);
const {search,byId} = catalog(table);
assert.equal(new Set(table.blocks.map(b=>b.id)).size,348);
for(const {id} of table.blocks){
  assert.equal(search(id).focus,id);
  assert.ok(ranges.get('id:'+id)?.[1]>0,id);
}
const homes = table.blocks.filter(b=>b.units).map(b=>[b.id,b.source,b.units]);
assert.deepEqual(homes.sort(),model.study.homes.map(h=>[h.id,h.index,h.units]).sort());

const site = model.riverfront.nuclear, block = byId.get('E3');
assert.equal(block.source,undefined);
assert.ok(Math.abs(block.x-(420+site.x/1.8))<.000001 && Math.abs(block.y-(323-site.y/1.8))<.000001);
assert.equal(block.a,site.a);
for(const term of ['微型核电','microreactor']){
  assert.ok(search(term).choices.some(c=>c.members.some(b=>b.id==='E3')),term);
}
for(const term of ['沼气','biogas']){
  assert.ok(!search(term).choices.some(c=>c.members.some(b=>b.id==='E3')),term);
}
const [start,n] = ranges.get('id:E3');
assert.equal(n,1376*3);
const pos = geometry.getAttribute('position');
const c = Math.cos(site.a), s = Math.sin(site.a);
for(let i=start;i<start+n;i++){
  const x=pos.getX(i)-site.x, y=-pos.getZ(i)-site.y;
  assert.ok(Math.abs(x*c+y*s)<=site.w/2 && Math.abs(y*c-x*s)<=site.d/2 &&
            pos.getY(i)>0 && pos.getY(i)<=site.h,'E3 outline outside its site');
}
for(const id of ['T2','T5']){
  const bridge = byId.get(id);
  for(const key of ['road','decks','lanesPerDeck','lanesPerDirection','totalLanes']){
    assert.equal(bridge[key],model.riverfront.bridges[id][key],id+' '+key);
  }
  assert.deepEqual(bridge.arms.map(a=>a.id).sort(),[id+'E',id+'W']);
  for(const arm of bridge.arms){
    const {road,line} = model.riverfront.approaches.arms[arm.id];
    assert.equal(arm.road,road,arm.id);
    const source=model.riverfront.approaches.arms[arm.id];
    const rows=line.map(([s,x,y,z])=>[s,420+x/1.8,323-y/1.8,z/1.8]);
    const kept=[];
    const last=source.supports.at(-1);
    // The 1:1800 atlas picks spaced supports, then interpolates non-integer stations.
    for(const support of source.supports){
      const {s,pads}=support;
      if(support!==last&&kept.length&&(s-kept.at(-1).s<60||last.s-s<36))continue;
      if(pads.some(([x])=>Math.abs(x/1.8)<=1.01))continue;
      const i=rows.findIndex(v=>v[0]>=s);
      assert.ok(i>0&&i<rows.length-1,arm.id+' support station');
      if(rows[i][0]!==s){
        const a=rows[i-1],b=rows[i],t=(s-a[0])/(b[0]-a[0]);
        rows.splice(i,0,[s,...a.slice(1).map((x,j)=>x+t*(b[j+1]-x))]);
      }
      kept.push({s,index:i,pads});
    }
    assert.equal(arm.supports.length,kept.length,arm.id+' support count');
    for(const [j,{s,index,pads}] of kept.entries()){
      const actual=arm.supports[j];
      assert.equal(actual.index,index,arm.id+' support index');
      assert.ok(Math.abs(actual.s-s)<1e-6,arm.id+' support chainage');
      assert.equal(actual.pads.length,pads.length,arm.id+' pad count');
      for(const [k,[x,y]] of pads.entries()){
        const [u,v]=actual.pads[k];
        assert.ok(Math.abs(u-(420+x/1.8))<1e-6&&Math.abs(v-(323-y/1.8))<1e-6,arm.id+' pad '+k);
      }
    }
    assert.equal(arm.sections.length,rows.length,arm.id);
    for(const [i,[,x,y,h]] of rows.entries()){
      const [u,v,z]=arm.sections[i];
      assert.ok(Math.abs(u-x)<1e-6&&Math.abs(v-y)<1e-6&&Math.abs(z-h)<1e-6,arm.id+' section '+i);
    }
  }
  assert.ok(!ranges.has('id:'+id),'Bridge included in building outlines');
}
console.log('348 addresses, 306 residential IDs, downstream E3 and T2/T5 atlas records verified.');

const feet=byId.get('T2').archFeet;
assert.equal(feet.length,4,'North arch feet');
const {d,a}=byId.get('T2').deck;
for(const [j,code] of ['T2W','T2E'].entries()){
  const [,x,y]=model.riverfront.approaches.arms[code].line[0];
  for(const sign of [-1,1]){
    const off=sign*(d/2-.21);
    const [u,v]=feet[2*j+(sign>0?1:0)];
    assert.ok(Math.abs(u-(420+x/1.8+off*Math.sin(a)))<1e-5 &&
              Math.abs(v-(323-y/1.8+off*Math.cos(a)))<1e-5,code+' arch base');
  }
}
const screens=byId.get('T6').railScreens;
assert.equal(screens.length,model.railScreens.length);
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-6,'Rail atlas alignment');
for(const [i,s] of screens.entries()){
  const ref=model.railScreens[i];
  assert.equal(s.mount,ref.mount);
  assert.equal(s.side,ref.side);
  assert.equal(s.tops.length,ref.tops.length);
  assert.equal(s.points.length,ref.points.length);
  near(s.base,ref.base/1.8);
  for(const [j,[u,v]] of s.points.entries()){
    near(u,420+ref.points[j][0]/1.8);
    near(v,323-ref.points[j][1]/1.8);
  }
  s.tops.forEach((h,j)=>near(h,ref.tops[j]/1.8));
}
assert.ok(!ranges.has('id:T6'));
console.log('Fine atlas T2 feet and T6 screen sections verified.');
