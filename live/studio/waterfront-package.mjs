import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {gunzipSync} from 'node:zlib';
import {turn} from './civic.js';

export async function waterfrontSources(){
  const folder='live/board/ultraprint/';
  const [plan,index,site]=await Promise.all([
    readFile(folder+'waterfront.json','utf8'),
    readFile('live/studio/waterfront-index.json','utf8'),
    readFile('assets/closeup/waterfront-site.json.gz')
  ]);
  const {moves,trees}=JSON.parse(plan);
  return {moves,trees,index:JSON.parse(index),objects:JSON.parse(gunzipSync(site)).objects};
}

const near=(a,b)=>Math.abs(a-b)<.00001;
const point=({x,y,a},d)=>[x+d*Math.sin(a),-y+d*Math.cos(a)];

export function applyWaterfront(model,atlas,inputs,hashes){
  const {moves,trees,index,objects}=inputs;
  assert.equal(index.district,hashes.district);
  assert.equal(index.detail,hashes.detail);
  assert.equal(new Set(moves.map(m=>m.source)).size,moves.length);
  assert.equal(new Set(moves.map(m=>m.id)).size,moves.length);
  assert.equal(moves.filter(m=>m.id.startsWith('O')).length,16);
  assert.equal(Object.keys(index.ids).length,moves.length,'Rebuild waterfront-index.json');
  assert.equal(model.trees.length,3647,'Apply tree moves before the C3 courtyard cut');
  const blocks=new Map(atlas.blocks.map(b=>[b.id,b]));
  const lights=[];
  for(const move of moves){
    const {id,source,old,new:target}=move;
    const lot=model.lots[source],b=blocks.get(id);
    assert.equal(index.ids[id],source,'Unknown site '+id);
    for(const k of ['x','y','a']){
      assert(near(old[k],lot[k])&&Number.isFinite(target[k]),'Original parcel differs for '+id);
    }
    assert.equal(lot.road,old.road);
    assert(model.roads.some(r=>r.name===target.road),'Unknown road for '+id);
    if(id.startsWith('O')){
      assert.equal(b.source,source);
      assert.equal(b.key,'B2');
      assert(near((b.x-420)*1.8,old.x)&&near((323-b.y)*1.8,old.y)&&near(b.a,old.a));
      Object.assign(b,{x:420+target.x/1.8,y:323-target.y/1.8,a:target.a});
    }else{
      assert(!b&&id==='X'+source&&['loft','block'].includes(lot.type));
      assert(!atlas.blocks.some(q=>q.source===source),'Background parcel owns an address');
    }
    // Entrance light placement is the same formula used by live/city.py.
    if(lot.lod<2&&['spire','office','hotel','shop','market'].includes(lot.type)){
      const d=lot.d*.5+1.35;
      lights.push([...point(old,d),...point(target,d)]);
    }
    Object.assign(lot,{x:target.x,y:target.y,a:target.a,road:target.road,waterfrontId:id});
  }
  assert.equal(new Set(trees.map(t=>t.index)).size,trees.length);
  for(const tree of trees){
    const row=model.trees[tree.index];
    assert(row&&near(row[0],tree.old[0])&&near(row[1],tree.old[1]),'Review tree '+tree.index);
    assert(tree.new.length===2&&tree.new.every(Number.isFinite));
    [row[0],row[1]]=tree.new;
  }
  for(const o of objects){
    assert(/^#[0-9a-f]{6}$/i.test(o.color)&&o.vertices.length&&o.faces.length);
    assert(o.vertices.every(v=>v.length===3&&v.every(Number.isFinite)));
    assert(o.faces.every(f=>f.length===3&&f.every(i=>Number.isInteger(i)&&i>=0&&i<o.vertices.length)));
  }
  const category=atlas.categories.find(c=>c.key==='B2');
  category.hint='B2 为办公园区。O01 至 O16 共 16 栋办公楼，布置在滨河住宅后方。';
  category.aliases+=' 商务塔楼 滨河办公 offices waterfront skyline';
  model.waterfront={moves,groups:index.groups,objects};
  return {lights,details:{moves,rows:index.rows}};
}

// Keep the U14 inspection view fixed relative to O01's crown. The archived
// photo album is deliberately left alone, including its original cameras.
export function relocateOfficeViews(spots,moves){
  for(const s of spots){
    const move=moves.find(m=>m.id===s.site);
    if(!move)continue;
    const site={origin:move.old,world:move.new};
    [s.x,s.y]=turn(s.x,s.y,site);
    [s.target[0],s.target[1]]=turn(s.target[0],s.target[1],site);
    s.yaw=Math.atan2(s.x-s.target[0],s.target[1]-s.y);
  }
}
