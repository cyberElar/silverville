// node --test live/riverfront/upperflow.test.mjs
// 独立复核可将 SILVERVILLE_FLOW_DIR 指向刚生成 plan.json、movement.json 的目录。
import test from 'node:test';
import assert from 'node:assert/strict';
import {existsSync,readFileSync} from 'node:fs';
import {join} from 'node:path';
import * as T from 'three';
import {position,simulation} from '../webmotion.js';
import {installUpperFlow} from '../studio/upperflow.js';

const read=path=>JSON.parse(readFileSync(path,'utf8'));
const flow=read(new URL('./upperflow.json',import.meta.url));
const layout=read(new URL('./approaches/layout.json',import.meta.url));
const dir=process.env.SILVERVILLE_FLOW_DIR||'tmp/live';
const planFile=join(dir,'plan.json'),motionFile=join(dir,'movement.json');
const close=(a,b,eps)=>assert(Math.abs(a-b)<eps,`${a} 与 ${b} 相差超过 ${eps}`);

function sample(keys,t){
  const i=keys.findIndex(row=>row[0]>t),a=keys[i-1],b=keys[i];
  return a.map((x,j)=>x+(b[j]-x)*(t-a[0])/(b[0]-a[0]));
}

test('四条路线依次从横街转上桥、转回横街、接下层反向过河',()=>{
  assert.equal(flow.period,120);
  assert.deepEqual(flow.clips.map(c=>c.id),['T2Ebound','T2Wbound','T5Ebound','T5Wbound']);
  for(const c of flow.clips){
    const k=c.keys,bridge=c.id.slice(0,2),east=c.id[2]==='E';
    const ends=east?[bridge+'W',bridge+'E']:[bridge+'E',bridge+'W'];
    assert.equal(c.fromRoad,layout.arms[ends[0]].road);
    assert.equal(c.viaRoad,layout.arms[ends[1]].road);
    assert(k[0][0]>0&&k.at(-1)[0]<120);
    for(let i=1;i<k.length;i++){
      const [t,x,y,z,yaw,pitch]=k[i],prev=k[i-1],dt=t-prev[0];
      const dx=x-prev[1],dy=y-prev[2],d=Math.hypot(dx,dy);
      assert(dt>0&&d/dt>2&&d/dt<15&&Math.abs(z-prev[3])<.065*d);
      assert(Math.abs(pitch)<.065&&Math.abs(yaw-prev[4])<.8*dt);
      assert((dx*Math.cos(yaw)+dy*Math.sin(yaw))>.995*d,'车头必须沿行进方向');
      assert(Math.abs(x)<730&&y> -466&&y<559);
    }
    const [enter,exit,lower]=c.turnTimes;
    assert(enter[1]<c.span[0]&&c.span[1]<exit[0]&&exit[1]<lower[0]&&lower[1]<c.lowerSpan[0]);
    assert(c.lowerSpan[1]+flow.fade<k.at(-1)[0]);
    for(const [i,[a,b]] of c.turnTimes.entries()){
      const turn=sample(k,b)[4]-sample(k,a)[4];
      assert(turn*(c.turns[i].toLowerCase().endsWith('left')?1:-1)>.8);
      // 坡脚最后 12.05 m 与横街齐平。线性插值的端点和内部各键都必须贴地。
      for(const row of [sample(k,a),...k.filter(([t])=>a<t&&t<b),sample(k,b)]){
        close(row[3],.07,1e-6);
        close(row[5],0,1e-6);
      }
      if(i===2)continue;
      const ref=layout.turns[ends[i]][c.turns[i]].xy;
      for(const [t,[x,y]] of [[a,ref[0]],[b,ref.at(-1)]]){
        const [,u,v]=sample(k,t);
        assert(Math.hypot(u-x,v-y)<.15);
      }
    }
    for(const upper of [true,false]){
      const stamps=upper?c.span:c.lowerSpan;
      for(const [i,t] of stamps.entries()){
        const [,x,y,z]=sample(k,t);
        const [[,u,v],[,p,q]]=layout.arms[ends[upper?i:1-i]].line;
        const left=((u-x)*(q-v)+(y-v)*(p-u))/Math.hypot(p-u,q-v);
        // 正偏距为进桥，负偏距为出桥。下层内侧信号位于 ±1.5 m。
        close(left,(i?-1:1)*(upper?c.upperLaneM:1.5),.03);
        close(z,upper?7.03:.07,.003);
      }
    }
  }
});

// 半长、半宽含后视镜，高度含车顶。用两车方向上的分离轴，避免把上下层叠影算成碰撞。
const sizes={road:[2.74,1.17,2.46],bus:[6.05,1.58,3.4],foot:[.72,.52,2.1],bike:[1.1,.52,2.05]};
const demo=[2.51,1.11,1.92];
function clearance(p,q,other){
  const dx=q.x-p.x,dy=q.y-p.y;
  const c=Math.abs(Math.cos(p.a-q.a)),s=Math.abs(Math.sin(p.a-q.a));
  function axis(a,[l,w],[u,v]){
    const x=Math.cos(a),y=Math.sin(a);
    return Math.max(Math.abs(dx*x+dy*y)-l-u*c-v*s,Math.abs(dx*y-dy*x)-w-u*s-v*c);
  }
  return Math.max(axis(p.a,demo,other),axis(q.a,other,demo),p.z-.17-q.z-other[2],q.z-.17-p.z-demo[2]);
}

test('实际交通时钟、行人跨轮次避让、动态层与共享网格',ctx=>{
  if(!process.env.SILVERVILLE_FLOW_DIR&&(!existsSync(planFile)||!existsSync(motionFile)||
      !read(planFile).riverfront?.approaches?.turns))return ctx.skip('请先构建近岸版 plan 和 movement');
  const plan=read(planFile),motion=read(motionFile),original=JSON.stringify(motion);
  assert.deepEqual(plan.riverfront.approaches,layout);
  assert.deepEqual([motion.actors.length,motion.paths.length,motion.stops.length],[1005,57,20]);
  const scene=new T.Scene(),materials={city:new T.MeshLambertMaterial(),walk:new T.MeshLambertMaterial()};
  const update=installUpperFlow(scene,{...plan,motion},materials);
  update(0);
  assert.equal(scene.children.length,0);
  const models=flow.clips.map(c=>({name:c.asset,geo:new T.BoxGeometry()}));
  simulation(scene,models,motion,materials);
  const first=scene.children.length;
  update(54);
  const cars=scene.children.slice(first);
  assert.equal(cars.length,4);
  for(const [i,car] of cars.entries()){
    assert.equal(car.geometry,models[i].geo);
    assert.equal(car.layers.mask,2);
    assert(car.receiveShadow&&!car.castShadow);
  }
  const actors=motion.actors.filter(a=>sizes[a.kind]);
  const walkers=actors.filter(a=>a.kind==='foot'||a.kind==='bike');
  let gap=Infinity;
  for(const round of [0,1,2,3,4,5,6,7,8]){
    const hz=round?12:60;
    for(let f=0;f<hz*120;f++){
      const t=f/hz,elapsed=round*120+t;
      update(elapsed);
      const current=[];
      for(const [i,car] of cars.entries()){
        const c=flow.clips[i];
        if(!round)assert.equal(car.visible,t>c.keys[0][0]&&t<c.keys.at(-1)[0]);
        if(t>=c.span[0]&&t<=c.span[1])assert(car.visible);
        if(!car.visible)continue;
        const p={x:car.position.x,y:-car.position.z,z:car.position.y,a:car.rotation.y};
        for(const q of current)gap=Math.min(gap,clearance(p,q,demo));
        current.push(p);
      }
      if(!current.length)continue;
      for(const a of round?walkers:actors){
        const q=position(a,motion.paths,elapsed,motion.period);
        if(!q)continue;
        for(const p of current)if(Math.abs(p.x-q.x)<12&&Math.abs(p.y-q.y)<12){
          gap=Math.min(gap,clearance(p,q,sizes[a.kind]));
          assert(gap>.2,`第 ${elapsed} 秒，原路线 ${a.route} 与演示车过近`);
        }
      }
    }
  }
  assert(gap>.2);
  update(54);
  assert(cars.every(o=>o.visible));
  assert.equal(JSON.stringify(motion),original);
  assert.equal(materials.city.opacity,1);
  assert.equal(scene.children.length,first+4);
});
