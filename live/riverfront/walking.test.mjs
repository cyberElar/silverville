import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {PerspectiveCamera,Vector3} from 'three';
import {landSurvey,movement} from '../firstperson.js';
import {cameraRig} from '../cameras.js';

const sites=JSON.parse(readFileSync(new URL('./sites.json',import.meta.url)));
const close=(a,b)=>assert(Math.abs(a-b)<.001,`${a} != ${b}`);
const point=([x,y],height)=>new Vector3(x,height,-y);

test('E3 按朝向区分接路、台基、门廊和主厅，保留侧面通道',()=>{
  const plan={riverfront:sites},map=landSurvey(plan);
  const {x,y,a,entrance}=sites.nuclear,c=Math.cos(a),s=Math.sin(a);
  const at=(u,v)=>[x+c*u-s*v,y+s*u+c*v];
  const [X,Y]=entrance;
  for(let i=0;i<=600;i++){
    const t=i/600,free=map.floor(X+(x-X)*t,Y+(y-Y)*t)!==null;
    if(t<.66)assert(free);
    if(t>.69)assert(!free);
  }
  for(const p of [[0,0],[11,17],[-11,-11],[8,-16],[-4.5,-18.82]])
    assert.equal(map.floor(...at(...p)),null);
  for(const p of [[0,-20],[11,-16],[-14,5],[0,20]])close(map.floor(...at(...p)),.325);
  const pos=point(entrance,3),pilot=movement(plan,pos);
  pilot.walk(true);pilot.press('KeyW',false,0);pilot.step(a,16);
  assert(Math.hypot(pos.x-x,-pos.z-y)>18);
  pilot.step(a+Math.PI,2);
  assert(Math.hypot(pos.x-x,-pos.z-y)>25);
});

test('两块上游农田可观察，中心定位落在南缘，田地本身不封闭',()=>{
  const map=landSurvey({riverfront:sites});
  for(const {points} of sites.farms){
    const mean=i=>points.reduce((n,p)=>n+p[i],0)/points.length;
    const [x,y,z]=map.landing(mean(0),mean(1));
    assert(y<mean(1)&&Math.abs(x-mean(0))<15);
    assert.equal(map.floor(x,y),z);
    assert.notEqual(map.floor(mean(0),mean(1)),null);
  }
});

// An oblique crossing makes independent X and Z steps hit both guardrails.
const xy=(s,v=0)=>[(s-v)*Math.SQRT1_2,(s+v)*Math.SQRT1_2];
const arm=sign=>({
  line:[[0,7.03],[40,7.03],[180,.07],[205,.07]].map(([s,z])=>[s,...xy(sign*(60+s)),z]),
  supports:[{s:20,pads:[xy(sign*80,6.86),xy(sign*80,-9)]},{s:60,pads:[xy(sign*120)]}]
});
const plan={
  riverfront:{...sites,approaches:{arms:{T2W:arm(-1),T2E:arm(1)}}},
  roads:[{name:'arch',w:11.8,sw:3.6,points:[xy(-300),xy(0),xy(300)]}]
};
const map=landSurvey(plan);
test('支墩只挡地面，桥下和横梁间可走，低净空和挡墙不可穿越',()=>{
  for(const sign of [-1,1]){
    for(const v of [6.86,-9])assert.equal(map.floor(...xy(sign*80,v)),null);
    close(map.floor(...xy(sign*80,6.86),7.08),7.08);
    close(map.floor(...xy(sign*80)),.11);
    assert.equal(map.floor(...xy(sign*120)),null);
    close(map.floor(...xy(sign*122)),.11);
    assert.equal(map.floor(...xy(sign*190)),null);
    assert.equal(map.floor(...xy(sign*220)),null);
    close(map.floor(...xy(sign*220,8)),.11);
    close(map.floor(...xy(sign*257)),.11);
    close(map.floor(...xy(sign*270)),.11);
  }
  const p=point(xy(170),1.77),pilot=movement(plan,p);
  pilot.walk(true);pilot.press('Space',false,0);
  for(let i=0;i<30;i++){pilot.step(0,.04);assert(p.y<3.55-.96)}
  close(p.y,1.77);
});

test('从平交口沿两侧上坡、过桥、下坡，不能横穿护栏或跌到下层',()=>{
  for(const side of [-1,1]){
    const p=point(xy(-265,side*6.86),3),pilot=movement(plan,p);
    pilot.walk(true);pilot.press('KeyW',false,0);pilot.press('KeyR',false,0);
    const yaw=-Math.PI/4;
    pilot.step(yaw,265/6.28);
    close(p.y,8.74);
    for(const turn of [-1,1]){
      pilot.step(yaw+turn*Math.PI/2,1);
      const v=(-p.z-p.x)*Math.SQRT1_2*side;
      assert(v>=6.76&&v<9);
      close(p.y,8.74);
    }
    pilot.step(yaw,265/6.28);
    close(p.y,1.77);
    close((p.x-p.z)*Math.SQRT1_2,265);
  }
});

test('到这里避开下层车道，特写转上层步行后可退出并自由移动',t=>{
  globalThis.document=new EventTarget();
  globalThis.window=new EventTarget();
  t.after(()=>{delete globalThis.document;delete globalThis.window});
  const cam=new PerspectiveCamera(),p=cam.position;
  const rig=cameraRig(cam,new EventTarget(),{},{redraw(){},onmode(){}},plan);
  rig.visit(0,0,'T2');
  close(Math.hypot(p.x,p.z),6.86);close(p.y,1.77);
  rig.photo({title:'T2',x:0,y:0,z:16,yaw:-Math.PI/4,pitch:0,lens:28});
  assert(!rig.walking);
  rig.switchMode();close(p.y,8.74);
  const before=p.clone();
  rig.go('KeyW');rig.update(0,.1);assert(p.distanceTo(before)>.4);
  rig.switchMode();assert(!rig.walking);
  const after=p.clone();
  rig.go('KeyW');rig.update(0,.1);assert(p.distanceTo(after)>4);
});
