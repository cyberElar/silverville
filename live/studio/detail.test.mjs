import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import * as T from 'three';
import {readModels} from '../webmotion.js';
import {catalog} from './directory.js';
import {assignBuildingUses} from './uses.js';
import {installDetails,readDetails} from './detail.js';

const read=file=>readFileSync(new URL('../../assets/closeup/'+file,import.meta.url));
const inflate=file=>gunzipSync(read(file));
const unpack=bytes=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');

test('Studio outlines register 348 addresses in 18 distinct colours without editing surface data',()=>{
  const table=JSON.parse(inflate('studio-board.gz').toString().match(/<script id="data"[^>]*>([^<]+)/)[1]);
  const {search}=catalog(table);
  const addresses=new Set(table.blocks.map(b=>b.id));
  assert.equal(addresses.size,348);
  const cats=new Set(table.blocks.map(b=>b.key));
  const colours=new Map(table.categories.filter(c=>cats.has(c.key)).map(c=>[c.key,c.color]));
  assert.equal(cats.size,18);
  assert.equal(new Set(colours.values()).size,18);
  assert.equal(search('Apartments').choices[0].members.length,6);
  assert.equal(search('A06').focus,'A06');

  const district=inflate('district.gz');
  const mask=JSON.parse(inflate('use-faces.json.gz'));
  assert.equal(hash(district),mask.sha256);
  const city=readModels(unpack(district));
  const original=()=>city.map(({geo})=>[geo.index,...Object.values(geo.attributes)]
    .map(a=>hash(a.array)));
  const before=original();
  const homes=table.blocks.filter(b=>b.units).map(b=>({index:b.source,id:b.id}));
  const {geometry,ranges,count}=assignBuildingUses(city,{study:{homes}},table,mask.batches);
  assert.deepEqual(original(),before);
  assert.deepEqual(Object.keys(geometry.attributes).sort(),['position','swatch']);
  const ink=geometry.getAttribute('swatch');
  assert.ok(ink.normalized);
  let sum=0;
  for(const b of table.blocks){
    const [first,n]=ranges.get('id:'+b.id);
    const [start,total]=ranges.get(b.key);
    assert.ok(n>0&&n%3===0&&first>=start&&first+n<=start+total,b.id);
    const rgb=Buffer.from(colours.get(b.key).slice(1),'hex');
    assert.deepEqual([...ink.array.subarray(first*3,first*3+3)],[...rgb]);
    sum+=n;
  }
  assert.equal(count,sum);
  assert.equal(ink.count,count);
});

test('All urban additions decode intact, honor LOD and respond while paused',()=>{
  const raw=unpack(inflate('studio-detail.gz'));
  const data=readDetails(raw);
  const {stats,batches}=data;
  assert.equal(stats.modules,69);
  assert.equal(stats.sites,946);
  assert.equal(stats.triangles,3064264);
  assert.equal(stats.primitives,119016);
  assert.equal(batches.length,599);
  assert.equal(batches.reduce((n,b)=>n+b.geometry.index.count,0),stats.triangles*3);
  assert.throws(()=>readDetails(raw.slice(0,-4)));
  const scene=new T.Scene(),camera=new T.PerspectiveCamera();
  const details=installDetails(scene,data,{value:1});
  camera.position.set(160,15,-74);
  assert.equal(details.update(camera,1),true);
  assert.equal(details.shadowsChanged,true);
  const mid=details.triangles;
  assert.ok(mid>0&&mid<stats.triangles);
  assert.equal(details.update(camera,1),false);
  assert.equal(details.shadowsChanged,false);
  details.setEnabled(false);
  assert.equal(details.update(camera,1),true);
  assert.equal(details.triangles,0);
  assert.equal(scene.children[0].visible,false);
  assert.equal(details.shadowsChanged,true);
  details.setEnabled(true);details.update(camera,2);
  assert.ok(details.triangles>=mid);
  details.update(camera,0);
  assert.ok(details.triangles<mid);
  camera.position.y=5000;details.update(camera,2);
  assert.equal(details.shadowsChanged,true);
  assert.equal(details.triangles,0);
  for(const {geometry:g,faces} of batches){
    assert.equal(g.index.count,faces*3);
    assert.equal(g.attributes.color.count,g.attributes.position.count);
    assert.equal(g.attributes.finish.count,g.attributes.position.count);
    assert.ok(g.boundingSphere.radius>0&&g.boundingSphere.radius<360);
  }
});

test('All 24 live inspection cameras face their Blender targets and stay distinct from the photo set',()=>{
  const views=JSON.parse(read('detail-views.json'));
  const other=new Set(JSON.parse(read('cameras.json')).map(s=>s.id));
  assert.equal(views.length,24);
  assert.equal(new Set(views.map(s=>s.id)).size,24);
  const forward=new T.Vector3();
  for(const s of views){
    assert.ok(!other.has(s.id)&&s.title&&s.en&&s.lens>0);
    const [x,y,z]=s.target;
    const d=new T.Vector3(x-s.x,z-s.z,s.y-y).normalize();
    forward.set(0,0,-1).applyEuler(new T.Euler(s.pitch,s.yaw,0,'YXZ'));
    assert.ok(d.dot(forward)>.999999999,s.id);
  }
});
