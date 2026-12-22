import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {readModels} from '../webmotion.js';
import {readDetails} from './detail.js';
import {landSurvey} from '../firstperson.js';
import {assignBuildingUses} from './uses.js';
import {readProps} from './items.js';
import {turn} from './civic.js';
import {civicProject,civicSources} from './civic-package.mjs';
import {relocateOfficeViews} from './waterfront-package.mjs';
import {relocateEntranceLights} from './waterfront.js';

const read=path=>readFileSync(new URL('../../'+path,import.meta.url));
const inflate=name=>gunzipSync(read('assets/closeup/'+name+'.gz'));
const unpack=bytes=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
const routes=gunzipSync(Buffer.from(read('output/live/Silverville-Live.html').toString()
  .match(/<script id="routes"[^>]*>([^<]+)/)[1],'base64'));
const board=inflate('studio-board').toString();
const atlas=JSON.parse(board.match(/<script id="data"[^>]*>([^<]+)/)[1]);
const district=inflate('district'),raw=inflate('studio-detail');
const sources=await civicSources(),{moves,trees,index}=sources.waterfront;
const project=civicProject({routes,district,raw,board,atlas,...sources});
const model=JSON.parse(project.routes),previous=JSON.parse(routes);
const lots=new Map(moves.map(m=>[m.source,m]));
const office=m=>m.id.startsWith('O');

test('16 offices and contextual swaps keep one source lot per address and a clear doorway',()=>{
  assert.equal(moves.filter(office).length,16);
  assert.deepEqual(model.study.homes,previous.study.homes);
  assert.equal(atlas.blocks.length,348);
  const survey=landSurvey(model);
  for(const move of moves){
    const lot=model.lots[move.source],{x,y,a,road}=move.new;
    assert.deepEqual([lot.x,lot.y,lot.a,lot.road],[x,y,a,road]);
    assert.equal(survey.floor(x,y),null);
    if(!office(move))continue;
    const b=atlas.blocks.find(b=>b.id===move.id);
    assert.equal(b.source,move.source);
    assert(Math.hypot((b.x-420)*1.8-x,(323-b.y)*1.8-y)<.00001);
    assert.equal(b.a,a);
    const d=lot.d/2+1;
    assert.notEqual(survey.floor(x+d*Math.sin(a),y-d*Math.cos(a)),null,move.id);
  }
  assert.equal(model.trees.length,previous.trees.length-2);
  for(const row of trees){
    const near=(t,p)=>Math.hypot(t[0]-p[0],t[1]-p[1])<.002;
    assert(near(previous.trees[row.index],row.old));
    assert(model.trees.some(t=>near(t,row.new)));
  }
  assert.deepEqual(model.rail,previous.rail);
  assert.deepEqual(model.railScreens,previous.railScreens);
  assert.deepEqual(model.motion.stops,previous.motion.stops);
});

// Compare every moved corner in indexed order, including UVs, lighting, colour
// and material slots. No geometric nearest-neighbour assignment is involved.
function relocated(source,target,start,n,offset,m){
  const old=source.attributes.position,p=target.attributes.position;
  const site={origin:m.old,world:m.new};
  const others=Object.keys(source.attributes).filter(key=>key!=='position');
  let worst=0;
  for(let i=0;i<n*3;i++){
    const a=source.index.array[3*start+i],b=target.index.array[3*offset+i];
    const [x,y]=turn(old.getX(a),-old.getZ(a),site);
    worst=Math.max(worst,Math.abs(p.getX(b)-x),Math.abs(p.getZ(b)+y),Math.abs(p.getY(b)-old.getY(a)));
    for(const key of others){
      const attr=source.attributes[key],other=target.attributes[key],size=attr.itemSize;
      for(let j=0;j<size;j++)if(attr.array[size*a+j]!==other.array[size*b+j])
        assert.fail(m.id+' changed '+key);
    }
  }
  assert(worst<.0001,m.id+' transform error '+worst);
}

test('Every moved facade including its glazing and roof stays inside the new parcel frame',()=>{
  const meshes=readModels(unpack(district));
  const original=new Map(meshes.map(o=>[o.name,o.geo]));
  const before=meshes.reduce((n,item)=>n+item.geo.index.count,0);
  const mask=JSON.parse(inflate('use-faces.json'));
  const {geometry,ranges}=assignBuildingUses(meshes,model,{...atlas,civic:project.civic},mask.batches);
  const finished=new Map(meshes.filter(q=>q.parcel).map(q=>[q.parcel,q.geo]));
  assert.equal(finished.size,moves.length);
  const seen=new Map();
  for(const [name,triangles,runs] of index.groups){
    let left=triangles;
    for(const [start,n,source]of runs){
      const move=lots.get(source),offset=seen.get(source)||0;
      relocated(original.get(name),finished.get(move.id),start,n,offset,move);
      seen.set(source,offset+n);left-=n;
    }
    assert.equal((meshes.find(q=>q.name===name)?.geo.index.count||0)/3,left);
  }
  for(const m of moves){
    assert.equal(finished.get(m.id).index.count/3,seen.get(m.source));
    if(!office(m))continue;
    const [first,n]=ranges.get('id:'+m.id),p=geometry.attributes.position;
    const {x,y,w,d}=model.lots[m.source];
    assert(n>0);
    for(let i=first;i<first+n;i++)assert(Math.hypot(p.getX(i)-x,-p.getZ(i)-y)<Math.hypot(w,d)/2+1);
  }
  const after=meshes.filter(o=>o.street).reduce((n,item)=>n+item.geo.index.count,0);
  assert.equal(after,before);
  assert.equal(moves.filter(office).reduce((n,m)=>n+seen.get(m.source),0),67314);
});

test('Office tiers are independently culled after moving the exact source cells',()=>{
  const original=readDetails(unpack(raw)),revised=readDetails(unpack(gunzipSync(project.detail)));
  const seen=new Map();
  for(const {level,gx,gy,geometry} of original.batches){
    const rows=index.rows.filter(([k,x,y])=>level===k&&gx===x&&gy===y);
    if(!rows.length)continue;
    let remaining=geometry.index.count/3;
    for(const [,,,first,n,start,count,source]of rows){
      const m=lots.get(source);
      const dest=revised.batches.find(b=>b.site===m.id&&b.level===level);
      const offset=seen.get(dest)||0;
      relocated(geometry,dest.geometry,start,count,offset,m);
      seen.set(dest,offset+count);remaining-=count;
    }
    const local=revised.batches.find(b=>!b.site&&b.level===level&&b.gx===gx&&b.gy===gy);
    assert.equal(local?.faces||0,remaining);
  }
  assert.equal(seen.size,moves.length*3);
  let offices=0;
  for(const [b,n]of seen){
    assert.equal(n,b.faces);
    if(b.site.startsWith('O'))offices+=b.faces;
  }
  assert.equal(offices,256444);
  assert.deepEqual(revised.stats,original.stats);
  assert.equal(revised.batches.reduce((n,b)=>n+b.faces,0),original.stats.triangles);
  assert.equal(revised.batches.reduce((n,b)=>n+b.geometry.attributes.position.count,0),original.stats.vertices);
});

test('Tree trunks, transit props, and railway centreline stay clear of relocated buildings',()=>{
  const objects=readProps(unpack(inflate('items')));
  const peopleAndProps=objects.flatMap(b=>b.poses.map(([x,,z])=>[x,-z]));
  const {hedges}=JSON.parse(inflate('surfaces'));
  const shrubs=hedges.map(([x,,z])=>[x,-z]);
  for(const move of moves){
    const {x,y,w,d,a}=model.lots[move.source],c=Math.cos(a),s=Math.sin(a);
    const gap=([u,v])=>Math.hypot(Math.max(0,Math.abs((u-x)*c+(v-y)*s)-w/2),
                                  Math.max(0,Math.abs((v-y)*c-(u-x)*s)-d/2));
    for(const [points,min]of [[model.trees,1],[peopleAndProps,1],[shrubs,1],[model.rail,6]]){
      assert(points.every(p=>gap(p)>=min),move.id);
    }
  }
});

test('The tower camera and eight entrance lamps follow their own buildings',()=>{
  const shots=JSON.parse(read('assets/closeup/detail-views.json'));
  relocateOfficeViews(shots,moves);
  const shot=shots.find(s=>s.site==='O01'),tower=model.lots[14];
  assert(Math.hypot(shot.target[0]-tower.x,shot.target[1]-tower.y)<.0001);
  assert.equal(shot.yaw,Math.atan2(shot.x-shot.target[0],shot.target[1]-shot.y));
  const {lights}=JSON.parse(inflate('surfaces'));
  assert.equal(project.lights.length,8);
  relocateEntranceLights(lights,project.lights);
  for(const [,,x,z]of project.lights)assert(lights.some(([a,b])=>x===a&&z===b));
});
