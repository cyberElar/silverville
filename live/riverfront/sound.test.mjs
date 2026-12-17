import test from 'node:test';
import assert from 'node:assert/strict';
import {behindScreen,railOcclusion,soundscape} from '../sound.js';

test('Rail sound follows panel edges, top transitions and station openings',()=>{
  const screen={points:[[1,3],[4,3],[7,3]],tops:[19,20],base:16.94};
  const train={x:4,y:0,z:16.5};
  const blocked=(x,y,z)=>behindScreen([screen],train,x,y,z);
  assert.equal(blocked(4,50,17),true);
  assert.equal(blocked(4,-50,17),false);
  assert.equal(blocked(4,1,17),false);
  assert.equal(blocked(20,10,17),false);
  assert.equal(blocked(0,6,21.5),false);
  assert.equal(blocked(8,6,21.5),true);
  assert.equal(blocked(4,6,32),false);
  assert.equal(blocked(4,6,1.7),false);
  assert.equal(blocked(4,0,17),false);
  assert.equal(behindScreen([],train,4,50,17),false);
  const cross={points:[[5,-2],[5,2]],tops:[19],base:16.94};
  assert.equal(behindScreen([cross],train,12,0,17),true);
  assert.equal(behindScreen([cross],{...train,x:6},12,0,17),false);
});

// Small cross sections in world metres, independent of the built city.
function span(mount,side,a,b,y,top=20.04){
  return {mount,side,points:[[a,y],[b,y]],tops:[top],base:mount==='platform'?17.64:16.94};
}
const train=(x,y)=>({x,y,z:16.5,kind:'rail',speed:16});

test('A distant bend cuts across a ray that clears the local carriage tangent',()=>{
  const curve=[[280,0],[348,0],[380,24],[410,60]];
  const bent=railOcclusion([],curve);
  const straight=railOcclusion([],[[280,0],[410,0]]);
  const car=train(300,-2.1);
  // The low wall only reaches this sightline about 50 m beyond the car.
  assert.equal(straight(car,420,-2.1,16.5),false);
  for(const a of [0,Math.PI,undefined]){
    assert.equal(bent({...car,a},420,-2.1,16.5),true);
    assert.equal(bent({...car,a},420,-2.1,17.05),false);
    assert.equal(bent({...car,a},335,-2.1,16.5),false,'bend behind listener');
  }
  assert.equal(railOcclusion([],curve.toReversed())(car,420,-2.1,16.5),true);
});

test('The swept deck preserves the tapered underside and the gap in the T1 parapets',()=>{
  const blocked=railOcclusion([],[[-340,0],[-240,0],[-240,0],[-110,0],[80,0]]);
  for(const x of [-288,16]){
    assert.equal(blocked(train(x,-2.1),x,-7,16.45),true,'wall above deck');
    assert.equal(blocked({x,y:-10,z:13.45},x,10,14.1),true,'lower girder');
    assert.equal(blocked({x,y:-10,z:13.45},x,-3.5,14.1),false,'outside tapered edge');
    assert.equal(blocked({x,y:-10,z:13},x,10,13.65),false,'under girder');
  }
  assert.equal(blocked(train(-160,-2.1),-160,-7,16.45),false,'no continuous wall at station');
  assert.equal(blocked(train(-160,-2.1),-160,-7,2),true,'deck is continuous');
  assert.equal(railOcclusion([],[[0,0],[0,0]])(train(0,0),0,4,2),false);
});

test('Vertical track and reverse rays cross the same finite wall on a bin boundary',()=>{
  const hit=railOcclusion([],[[32,-80],[32,80]]);
  assert.equal(hit(train(32,0),12,0,15),true);
  assert.equal(hit(train(32,0),52,0,15),true);
  assert.equal(hit(train(32,0),52,0,18),false);
  assert.equal(hit(train(32,90),52,90,15),false);
});

test('The end post foot extends past the shaft only in its bottom 80 mm',()=>{
  const screen=span('parapet',1,0,3,4.475);
  const hit=railOcclusion([screen],[[-20,0],[30,0]]);
  assert.equal(hit(train(-.12,2.1),-.12,6.85,16.85),true);
  assert.equal(hit(train(-.12,2.1),-.12,6.85,17.05),false);
  assert.equal(hit(train(-.18,2.1),-.18,6.85,16.85),false);
});

test('Finite supports intercept low rays without filling the air below or beyond the deck',()=>{
  for(const side of [-1,1]){
    const wall=span('parapet',side,-5,5,side*4.475);
    const source=train(0,side*2.1);
    const blocked=(x,y,z)=>behindScreen([wall],source,x,side*y,z);
    assert.equal(blocked(0,72,1.8),true,'existing parapet below new panels');
    assert.equal(blocked(0,9,1.8),true,'steep ray crosses deck before reaching the wall');
    assert.equal(blocked(0,2.8,17),false,'same side of wall');
    assert.equal(blocked(0,10,32),false,'above top');
    assert.equal(blocked(80,10,1.8),false,'past the finite deck end');
    assert.equal(behindScreen([wall],{...source,z:7},0,side*20,1.8),false,'below deck');
    assert.equal(behindScreen([wall],train(0,-side*2.1),0,side*22,1.8),true,'far track');
  }
  const turned={...span('deck',1,-5,5,0),points:[[-4.475,-5],[-4.475,5]]};
  assert.equal(behindScreen([turned],train(-2.1,0),-60,0,1.8),true);
  assert.equal(behindScreen([turned],train(-2.1,0),-4,0,17),false);
});

const station=[
  span('platform',-1,-166.5,-143.5,237.92),
  span('platform',-1,-121.5,-109.4,237.92),
  ...[-1,1].map(side=>span('deck',side,-110.8,-105.0678,247+side*4.475)),
];
test('T1 slabs and both short wall seats screen low sources, but the exit remains open above the slab',()=>{
  for(const x of [-155.78,-114.65]){
    assert.equal(behindScreen(station,train(x,244.9),x,172,1.8),true);
    assert.equal(behindScreen(station,train(x,249.1),x,172,4.8),true);
  }
  for(const side of [-1,1]){
    assert.equal(behindScreen(station,train(-108,247+side*2.1),-108,247+side*67,1.8),true);
  }
  assert.equal(behindScreen(station,train(-133,244.9),-133,225,28),false);
  assert.equal(behindScreen(station,train(-117,244.9),-117,225,23),true);
  assert.equal(behindScreen(station,train(-117,244.9),-117,225,31),false);
  assert.equal(behindScreen(station,train(-110,244.9),-110,252,17.15),true);
  assert.equal(behindScreen(station,train(-110,244.9),-110,250,17.15),false);
});

test('Only the original low parapet continues between panels on the T1 straight',()=>{
  const screens=[...station,span('parapet',-1,0,10,242.525),span('parapet',-1,130,160,242.525)];
  assert.equal(behindScreen(screens,train(80,244.9),80,185,1.8),true);
  assert.equal(behindScreen(screens,train(80,244.9),80,185,18),false);
  assert.equal(behindScreen(screens,train(170,244.9),170,185,1.8),false);
  const far=train(148.539,249.1);
  const window=[157.539,182.431,30.162];
  assert.equal(behindScreen([span('parapet',-1,146,150,242.525,18.2725)],far,...window),false);
  assert.equal(behindScreen(screens,far,...window),true,'full height east bank');
});

test('A grazing line can clip a cap or end post while a higher line stays clear',()=>{
  const wall=span('parapet',1,0,3,4.475,19);
  const hit=(x,z)=>behindScreen([wall],train(x,2.1),x,6.85,z);
  assert.equal(hit(1.5,20.95),true,'centre plane at 19.05 m, inner cap edge below 19 m');
  assert.equal(hit(1.5,21.2),false);
  assert.equal(hit(3.05,18),true);
  assert.equal(hit(3.10,18),false);
});

test('Both approaches follow the carriage heading without extending the tall panels',()=>{
  for(const [x,y] of [[330,250],[-330,240]])for(const a of [.2,.2+Math.PI]){
    const car={...train(x,y),a};
    const hit=(along,across,z)=>behindScreen(station,car,
      car.x+along*Math.cos(a)-across*Math.sin(a),
      car.y+along*Math.sin(a)+across*Math.cos(a),z);
    assert.equal(hit(0,-60,2),true);
    assert.equal(hit(0,60,2),true);
    assert.equal(hit(0,60,18),false);
    assert.equal(hit(100,0,14),false,'ray crosses deck height 32 m away, beyond the local section');
    assert.equal(behindScreen([],car,x,y-60,2),false);
  }
});

test('Two moving carriages can be heard on different, smoothly panned bands',async t=>{
  const bands=new Map();
  const param=()=>({value:0,setTargetAtTime(value,time,tau){Object.assign(this,{value,time,tau})}});
  const node=()=>({connect(next){return next},start(){},frequency:param(),Q:param(),
    gain:param(),pan:param(),playbackRate:param()});
  let context;
  class Audio {
    constructor(){context=this;this.currentTime=1;this.state='running';this.sampleRate=100}
    resume(){}
    createBuffer(n,size){return {getChannelData:()=>new Float32Array(size)}}
    createGain(){return node()}
    createStereoPanner(){return node()}
    createOscillator(){return node()}
    createBufferSource(){return node()}
    createBiquadFilter(){
      const filter=node();
      filter.connect=gain=>{
        gain.connect=panner=>{
          bands.set(filter.frequency.value,{gain:gain.gain,pan:panner.pan});
          return panner;
        };
        return gain;
      };
      return filter;
    }
  }
  const original=Object.getOwnPropertyDescriptor(globalThis,'AudioContext');
  t.after(()=>{
    if(original)Object.defineProperty(globalThis,'AudioContext',original);
    else delete globalThis.AudioContext;
  });
  globalThis.AudioContext=Audio;
  const mix=soundscape([span('parapet',1,-14,-4,4.475)]);
  await mix.toggle(true);
  const camera={position:{toArray:()=>[0,1.8,-60]},matrixWorld:{elements:[1,0,0]}};
  const update=(cars,paused=false)=>{
    context.currentTime+=.2;
    mix.update(camera,cars,[[-1,0,1]],paused);
  };
  const clear=bands.get(655),soft=bands.get(325);
  const left=train(-9.6,2.1),right=train(9.6,2.1);
  update([left,right]);
  assert.ok(clear.gain.value>soft.gain.value&&soft.gain.value>0);
  assert.ok(clear.pan.value>0&&soft.pan.value<0);
  assert.ok(soft.gain.tau>0&&clear.pan.tau>0);
  update([left]);
  assert.equal(clear.gain.value,0);
  assert.ok(soft.gain.value>0);
  update([right]);
  assert.ok(clear.gain.value>0);
  assert.equal(soft.gain.value,0);
  update([left,right],true);
  assert.equal(clear.gain.value+soft.gain.value,0);

  // Exercise the two-argument runtime entry as well as the geometry helper.
  const curve=soundscape([],[[280,0],[348,0],[380,24],[410,60]]);
  await curve.toggle(true);
  camera.position.toArray=()=>[420,16.5,2.1];
  curve.update(camera,[train(300,-2.1)],[[-1,0,1]],false);
  assert.equal(bands.get(655).gain.value,0);
  assert.ok(bands.get(325).gain.value>0);
});
