import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {test} from 'node:test';
import {readModels} from '../webmotion.js';
import {readProps} from './items.js';
import {extendRiver} from '../sky.js';
import {cameraRig} from '../cameras.js';
import {PerspectiveCamera} from 'three';

const within=path=>readFileSync(new URL('../../'+path,import.meta.url));
const compressed=name=>gunzipSync(within('assets/closeup/'+name+'.gz'));
const surfaces=JSON.parse(compressed('surfaces'));
const names=surfaces.names;

test('all street finishes have a local base colour, GL normal and roughness',()=>{
  for(const entry of Object.values(surfaces.params)){
    const maps=surfaces.tiles[entry.image];
    assert.equal(maps.length,3);
    for(const map of maps)assert.equal(Buffer.from(map,'base64').readUInt16BE(),0xffd8);
    assert(entry.width>0 && entry.average.every(v=>v>0));
  }
  assert(surfaces.lights.length>0 && surfaces.hedges.length>0);
});

test('the viewer decodes street UVs, transparent shop glass and baked lighting',()=>{
  const data=compressed('district');
  const city=readModels(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength));
  const used=new Set();
  const glass=new Set();
  const mapped=new Set(['window','room','ink']);
  for(const item of city){
    const {position,surfaceUV,finish,localLight}=item.geo.attributes;
    assert.equal(finish.count,position.count,item.name);
    assert.equal(surfaceUV.count,position.count,item.name);
    if(item.baked)assert.equal(localLight.count,position.count,item.name);
    if(item.glass)glass.add(item.name.split('.')[0]);
    const ids=finish.array;
    for(let i=0;i<ids.length;i++){
      const kind=names[ids[i]];
      assert.notEqual(kind,undefined);
      assert.equal(kind==='glazing',item.glass);
      if(mapped.has(kind)){
        const [x,y]=[surfaceUV.getX(i),surfaceUV.getY(i)];
        assert(x>=0 && x<=32767 && y>=0 && y<=32767);
      }
      used.add(kind);
    }
    const ix=item.geo.index.array;
    for(let j=0;j<ix.length;j+=3){
      assert(ix[j]<position.count && ix[j+1]<position.count && ix[j+2]<position.count);
      assert(ids[ix[j]]===ids[ix[j+1]] && ids[ix[j]]===ids[ix[j+2]]);
    }
  }
  assert.equal(glass.size,7);
  assert.equal([...glass].filter(name=>name.startsWith('Quay / Quayside /')).length,6);
  const panels=city.filter(item=>item.name==='Trackside | Noise screens');
  assert.equal(panels.filter(item=>item.glass).length,1);
  assert.equal(panels.find(item=>item.glass).geo.index.count,210*6);
  assert.ok(panels.some(item=>!item.glass));
  const civic=city.filter(o=>['office','market','campus','sports','hospital'].includes(o.name));
  assert.equal(civic.length,5);
  for(const item of civic){
    const {surfaceUV,finish}=item.geo.attributes;
    const indices=item.geo.index.array;
    const tile=i=>Math.floor(4*surfaceUV.getX(i)/32767)+4*Math.floor(4*surfaceUV.getY(i)/32767);
    for(let j=0;j<indices.length;j+=3){
      if(names[finish.getX(indices[j])]!=='room')continue;
      const expected=tile(indices[j]);
      for(let k=j+1;k<j+3;k++)assert.equal(tile(indices[k]),expected,item.name);
    }
  }
  for(const key of ['window','room','ink','joinery','road','pavement','roof','brick'])assert(used.has(key),key);
  assert.equal(city.filter(o=>o.surface==='asphalt').length,1);
  assert(city.some(o=>o.name.startsWith('Riverside |')));
});

test('all furniture prototypes have valid transforms, indices and hardware',()=>{
  const data=compressed('items');
  const models=readProps(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength));
  for(const {poses,geo,range} of models){
    assert(poses.length && poses.every(p=>p.length===5 && p.every(Number.isFinite) && p[4]>0));
    assert(range>0 && geo.attributes.position.count>0);
    assert(geo.index.array.every(i=>i<geo.attributes.position.count));
  }
  const qty=name=>models.find(p=>p.name===name)?.poses.length;
  assert.equal(qty('Sorting station'),31);
  assert.equal(qty('Drain'),51);
  assert.equal(qty('Touring bicycle'),23);
  assert.equal(qty('Quay bench'),49);
  assert.equal(qty('Shelter 6A')+qty('Shelter 6B'),20);
});

test('the camera rig preserves all 24 positions, including seated closeups',()=>{
  globalThis.window=new EventTarget();
  globalThis.document=new EventTarget();
  const camera=new PerspectiveCamera(45,16/9,.1,7200);
  const rig=cameraRig(camera,new EventTarget(),{},{redraw(){},onmode(){}});
  const shots=JSON.parse(within('assets/closeup/cameras.json'));
  for(const shot of shots){
    rig.photo(shot);rig.update(0,.1);
    assert.deepEqual(camera.position.toArray(),[shot.x,shot.z,-shot.y],shot.id);
    assert.equal(camera.rotation.x,shot.pitch);
    assert.equal(camera.rotation.y,shot.yaw);
  }
});

test('the offline gallery and the final stills agree for all 24 cameras',()=>{
  const html=within('Silverville-3D.html').toString();
  const payload=JSON.parse(html.match(/<script id="surveyData"[^>]*>([^<]+)<\/script>/)[1]);
  const cameras=JSON.parse(within('assets/closeup/cameras.json'));
  assert.equal(new Set(cameras.map(c=>c.id)).size,24);
  assert.deepEqual(payload.photos.map(({image,...shot})=>shot),cameras);
  for(const shot of payload.photos){
    assert(Buffer.from(shot.image,'base64').equals(within('assets/closeup/plates/'+shot.id+'.jpg')));
    assert([shot.x,shot.y,shot.z,shot.pitch,shot.yaw,shot.lens].every(Number.isFinite));
  }
  assert(!/<script[^>]+src=|<link[^>]*https?:/.test(html));
  for(const name of ['items','surfaces','wetlands'])assert(html.includes(within('assets/closeup/'+name+'.gz').toString('base64')));
  const lowlands=JSON.parse(compressed('wetlands'));
  assert.equal(lowlands.pools.length,24*32);
  assert(lowlands.trees.every(row=>row.length===4 && row.every(Number.isFinite) && row[3]>0));
  const {river}=JSON.parse(gunzipSync(Buffer.from(html.match(/<script id="routes"[^>]*>([^<]+)<\/script>/)[1],'base64')));
  const plain=extendRiver(river);
  assert.deepEqual(plain.filter(p=>Math.abs(p[1])<=1700),river);
  assert(plain.every(([x,y,r],i)=>x<r&&x>-512&&r<512&&(!i||y>plain[i-1][1])));
  const bytes=gunzipSync(Buffer.from(html.match(/<script id="meshData"[^>]*>([^<]+)<\/script>/)[1],'base64'));
  const expected=compressed('district');
  assert(bytes.subarray(-expected.length).equals(expected));
});
