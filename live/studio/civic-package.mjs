import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {gzipSync,gunzipSync} from 'node:zlib';
import {readFile} from 'node:fs/promises';
import {waterfrontSources,applyWaterfront} from './waterfront-package.mjs';

export const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const close=(a,b,eps=.00001)=>Math.abs(a-b)<eps;

// Reviewed combination of the base city mask and the three C3.npz subranges
// in detail/web.py. A new export requires running the corresponding audit.
const HASHES={
  district:'c11406a253a59a71b4788d1737d845cd738c48ad896bc63294e27abb9595d903',
  detail:'5a5f31b93c32aa639ca69f4671b02d4ad7c8ae1a6f5c7ce3281c21b0758a457e',
  board:'e1fc61dd7c54e12eb1f6d8bcc7a98a68b36ff9f77825bbd7ffc2f6946b321cae'
};

export async function civicSources(){
  const config=JSON.parse(await readFile('live/board/ultraprint/civic-location.json','utf8'));
  const landscape=JSON.parse(gunzipSync(await readFile('assets/closeup/civic-site.json.gz')));
  return {config,landscape,waterfront:await waterfrontSources()};
}

export function civicProject({routes,district,raw,board,atlas,config,landscape,waterfront}){
  for(const [name,bytes] of Object.entries({district,detail:raw,board}))
    assert.equal(sha(bytes),HASHES[name],'Re-audit C3 before changing '+name);
  const model=JSON.parse(routes),lot=model.lots[2],{world,former}=config;
  const {lights,details}=applyWaterfront(model,atlas,waterfront,HASHES);
  const block=atlas.blocks.find(b=>b.id==='C3'),marker=model.study.sites.find(b=>b.id==='C3');
  assert(lot.type==='city'&&lot.a===former.a&&block.a===lot.a);
  assert(close((block.x-420)*.9+380,former.x)&&close((block.y-297)*.9+285,former.y));
  assert(close((config.new.x-380)*2,world.x)&&close((308.4-config.new.y)*2,world.y)&&config.new.a===world.a);
  assert(landscape.objects.length>0&&landscape.plan.length>0);
  for(const o of landscape.objects){
    assert(/^#[0-9a-f]{6}$/i.test(o.color)&&o.vertices.length&&o.faces.length);
    assert(o.vertices.every(v=>v.length===3&&v.every(Number.isFinite)));
    assert(o.faces.every(f=>f.length===3&&f.every(i=>Number.isInteger(i)&&i>=0&&i<o.vertices.length)));
  }
  // Convert local coordinates, using the unrounded landmark centre. Address
  // labels in the old study table were rounded to the nearest centimetre.
  const at=({x,y,a},u,v)=>({x:x+Math.cos(a)*u-Math.sin(a)*v,y:y+Math.sin(a)*u+Math.cos(a)*v,a});
  const k=lot.scale;
  const origin=at(lot,29*k,11*k);
  assert(close(origin.x,marker.x,.005)&&close(origin.y,marker.y,.005)&&marker.tile==='B2');
  const site={origin,world};
  const cn='监狱（短期羁押所）';
  Object.assign(marker,world,{cn,tile:'B3',w:19*k,d:18*k,h:7.25});
  Object.assign(block,{cn,x:420+world.x/1.8,y:323-world.y/1.8,a:world.a});
  const category=atlas.categories.find(b=>b.key==='C3');
  const guidance={
    A:'6 栋公寓，每栋 10 层，每层 5 套。按 A01–A06 定位。',
    D:'独栋 3.6 × 4.5 × 4.5 mm，一栋一户，正面对准底图橙线。',
    R:'25 段联排共 100 户，按 L 编号整段摆放，橙点标记每段起始端。',
    S:'小学和初中在西岸，高中在东岸。初中屋顶设深蓝色光伏。',
    C1:'市政厅以钟塔为标志，南侧接原羁押所改成的小广场。',
    C4:'屋顶有红色十字和停机坪，东侧支路通往羁押所。',
    B1:'B1 为社区商场，M 开头的件号对应沿街商铺。',
    E1:'三台风机连在同一个底座上。拿取时握住底座。',
    E2:'浅灰底座上安装九组深蓝色倾斜光伏板。',
    T1:'车站长边朝东西向，T6C、T6D 分别搭在两端的敞口托面上。',
    park:'河心岛上有一座音乐亭、两座售卖亭。保留两岸绿带。',
    field:'足球场和篮球半场已印在地面图上。',
    bridge:'T2 和 T5 各有两层桥面，每层双向四车道。上下层之间各装四个独立墩。T3 步行桥分两段上岛。',
    trail:'滨河步道连接两岸与岛上步行桥。',
    bus:'两条线路各有 5 对站亭。深蓝色光伏顶朝上，座椅开口朝向车道。',
    rail:'T6 全线高架。30 座独立墩上架设 9 段轨道。跨缝梁在 16 和 17 号墩之间，保留可拆。'
  };
  for(const c of atlas.categories)if(guidance[c.key])c.hint=guidance[c.key];
  category.hint='C3 在医院以东，入口接支路 33。原址扩为市政广场。';
  category.aliases+=' 看守所 羁押所 市政广场 detention centre civic plaza';

  // Preserve every residential index. Split the old blanket collision box
  // into actual civic buildings, leaving the new plaza open to pedestrians.
  model.lots[2]={...lot,...at(lot,0,13*k),w:29*k,d:24*k};
  const add=(base,u,v,w,d,h,type='civic')=>{
    model.lots.push({...at(base,u,v),w,d,h,scale:1,type});
  };
  add(lot,-29*k,6*k,21*k,21*k,14.8*k,'court');
  add(world,0,0,18*k,17*k,7.25,'jail');
  add(world,0,-10.4*k,6.3*k,4.2*k,3.72);
  // Fence openings match the separate visitor path and driveway.
  for(const sign of [-1,1]){
    add(world,18*sign,0,.36,33,2.32);
    add(world,20.12*sign,0,2.08,34.14,.66);
    add(world,11.75*sign,-18.37,10.18,1.46,.68);
    for(const other of [-1,1]){
      add(origin,5.39*sign,4.63*other,2.19,3.83,.91);
      add(origin,3.78*sign,4.63*other,.58,2.14,1.34);
    }
  }
  add(world,0,16.5,36,.36,2.32);
  add(world,0,18.33,36.51,1.65,.84);
  for(const [a,b] of [[-18,-5.42],[-2.91,-2.63],[3.46,18]])
    add(world,(a+b)/2,-16.5,b-a,.36,2.32);
  const previous=model.trees.length;
  model.trees=model.trees.filter(([x,y])=>![[333.5483,-71.2075],[360.5021,-54.3258]]
    .some(([u,v])=>close(u,x)&&close(v,y)));
  assert.equal(previous-model.trees.length,2,'Review trees against the replacement courtyard');
  model.roads.push({name:'C3 access',w:5.75,sw:1.2,points:[-41.20352,-13.88].map(v=>{
    const {x,y}=at(world,.35,v);return [x,y];
  })});
  assert.equal(model.study.homes.reduce((sum,h)=>sum+h.units,0),600);

  // Retain the source hashes alongside a hash of the exact amended routes.
  // Tier buffers are untouched until the runtime split in readDetails().
  const revised=Buffer.from(JSON.stringify(model));
  const oldSize=raw.readUInt32LE(0),doc=JSON.parse(raw.toString('utf8',4,4+oldSize));
  assert.equal(doc.routes,sha(routes));
  const header=Buffer.from(JSON.stringify({...doc,civic:site,waterfront:details,sourceRoutes:doc.routes,routes:sha(revised)}));
  const prefix=Buffer.alloc(4+((header.length+3)&~3),32);
  prefix.writeUInt32LE(prefix.length-4,0);header.copy(prefix,4);
  const detail=gzipSync(Buffer.concat([prefix,raw.subarray(4+oldSize)]),{level:7});
  return {civic:{...site,objects:landscape.objects},routes:revised,detail,lights};
}
