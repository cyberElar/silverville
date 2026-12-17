import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {makeModel} from './src/blocks.js';
import {initial,slots,valid,plots,banks,island,bounds} from './src/data.js';
import {travel} from './src/fly.js';
import {printPlan} from './src/print.js';
import {webTreeFactory} from './src/webtrees.js';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';

const {groups,count}=makeModel({treeFactory:webTreeFactory});
test('600 homes, 16 movable plots',()=>{
  assert.deepEqual(count,{detached:200,town:100,flats:300});
  assert.equal(initial.length,16);assert(valid(initial));assert(!valid(initial.slice(1)));
  for(const name of initial){
    const b=new T.Box3().setFromObject(groups[name],true);
    assert(b.min.x>=-43.1&&b.max.x<=43.1&&b.min.z>=-34.6&&b.max.z<=34.6,name);
  }
});
test('two channels remain continuous and both footbridges reach the island',()=>{
  for(const [a,z,b] of island){
    const [left,,right]=bounds(z);assert(left<a&&b<right);
  }
  const near=island.filter(t=>Math.abs(t[1]-83.5)<1.6);
  assert(near.length>=1 && near.every(([x,,y])=>x<=-31&&y>=-5))
});
test('WASD follows camera and vertical keys are independent',()=>{
  const p={x:0,y:20,z:0};
  for(const [k,dir] of [['KeyW',-1],['KeyS',1]]){
    travel(p,new Set([k]),Math.PI*.5,.1);assert(Math.abs(p.x-(dir<0?-5.9:0))<.0001)
  }
  travel(p,new Set(['Space']),0,.2);assert(p.y>20);
  travel(p,new Set(['ShiftLeft']),0,20);assert.equal(p.y,1.7);
});
test('no world-coordinate emission mask, lit window geometry is present',()=>{
  assert(!readFileSync('src/materials.js','utf8').includes('step(.81,shade)'));
  assert(!readFileSync('blender/lighting.py','utf8').includes('ShaderNodeTexWhiteNoise'));
  for(const id of ['office','flats1','market','houses1']){
    let lit=0;const color=new T.Color();
    groups[id].traverse(o=>{if(o.isInstancedMesh)for(let i=0;i<o.count;i++){o.getColorAt(i,color);if(['ffce83','ffdbad'].includes(color.getHexString()))lit++}});
    assert(lit>0,id);
  }
});
test('print plan and nine adjacent tiles use current order',()=>{
  let html='';
  globalThis.window={open:()=>({document:{open(){},write(s){html+=s},close(){},querySelector(){return {addEventListener(){}}}}})};
  const ids=initial.slice().reverse();assert(printPlan({slots,plots,banks,island,ids}));
  for(const id of ids)assert(html.includes(plots[id].title));
  assert.equal(html.match(/<article>/g).length,11);
});
test('embedded city includes indexed, compressed geometry',()=>{
  const file=readFileSync('output/legacy/Silverville.html','utf8');
  const b=gunzipSync(Buffer.from(file.match(/id="metro">([^<]+)</)[1],'base64'));
  let p=0,total=0;
  while(p<b.length){const n=b.readUInt32LE(p),t=b.readUInt32LE(p+4);total+=t;p+=8+10*n+12*t}
  assert.equal(p,b.length);assert(total>500000);
});
