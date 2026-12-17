// Read-only audit. Rebuild the published network after editing streets or trails.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {assess, base, setting} from './living.mjs';
import {hours, power, sum} from './power.mjs';
import {journey} from './travel.mjs';

const html=readFileSync('Silverville-Capacity.html','utf8');
function payload(id){
  const match=html.match(new RegExp('<script type="application/json" id="'+id+'">([^<]*)</script>'));
  assert(match,'承载力页缺少 '+id);
  return JSON.parse(match[1]);
}
const plan=payload('city'), r=payload('routes');
const close=(a,b)=>assert(Math.abs(a-b)<1e-6,a+' ≠ '+b);
const digest=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex').slice(0,12);
assert.deepEqual(plan,JSON.parse(readFileSync('output/Silverville-Plan.json','utf8')),
  '总图与承载力页不一致，请先同步发布数据');
assert.equal(plan.scale,1200);
assert.deepEqual(r.homes,plan.blocks.filter(b=>b.units).map(b=>[b.id,b.key,b.units]));
assert.equal(sum(r.homes,a=>a[2]),600);
for(const key of ['D','R','A']){
  const sizes=plan.blocks.filter(b=>b.key===key).map(b=>b.w*b.d/b.units);
  assert.equal(new Set(sizes).size,1,'同型住宅面积不同，请改用逐套计算');
}
assert.deepEqual(r.stations,plan.stations);
assert.deepEqual(r.lines,plan.services);
assert.deepEqual(r.schools,{S1:.5,S2:.25,S3:.25});
close(sum(Object.values(r.work)),1);
for(const [mode,paths] of Object.entries(r.paths)){
  for(const group of [paths.car,{freight:paths.freight}]){
    for(const row of Object.values(group))for(const [,link] of Object.values(row)){
      assert(['','T2','T5'].includes(link)&&link!==mode,'车行路线误上岛或经过封桥');
    }
  }
}
console.log(plan.revision,'总图',digest(plan),'路网',digest(r),'P6 m²',plan.reserveArea);
const main=['base','growth','storm'];
const {D,R,A}=setting('growth');
const storage={battery:800,protect:35,move:100};
const cases={
  ...Object.fromEntries([...main,'rush'].map(k=>[k,setting(k)])),
  occupancy:{...base,D,R,A},
  wave65:{...setting('growth'),schoolWave:65},
  detour850:{...setting('storm'),traffic:850},
  rowStep:{...base,R:3,...storage},
  rowStorm:{...setting('storm'),R:3,...storage}
};
function run(u){
  const result=assess(plan,r,u);
  const {land:l,roads:t,electric:e,goods:g}=result, q=t.journeys;
  close(l.pop,sum(r.homes,([,type,n])=>n*u[type]));
  close(sum(l.seats,s=>s.need),l.pupils);
  close(g.water,l.pop*u.water*1.2/1000);
  close(g.waste,g.water*.8);
  close(q.work+q.pupil,q.foot+q.transit+q.driver);
  close(q.work,l.workers*.72);
  close(q.pupil,l.pupils*.95);
  close(q.paired,sum(Object.values(t.bays),b=>b.load));
  for(const b of plan.bays)close(t.bays[b.id].places,b.places);
  for(const b of t.bridges){
    assert.notEqual(b.id,u.closed);
    const lanes=plan.bridges.find(x=>x.id===b.id).lanes/2;
    close(b.cap,1900*.85*Math.min(lanes,lanes*u.green/100,50/u.through));
    close(b.peak,4*(b.external*.28+(b.school+b.chain)*u.schoolWave/100+b.work*.28)+2*b.bus);
  }
  const suspended={T2:'U1',T5:'U3'}[u.closed];
  assert(!t.legs.some(a=>a.line===suspended&&a.passengers>0));
  assert.equal(e.rows.length,24);
  for(const h of e.rows){
    close(h.need,h.clean+h.gas+h.discharge+h.buy+h.hospital+h.missing);
    assert(h.gridUse<=h.g1+1e-6);
    if(!h.g1)close(h.serving,h.hospital);
    if(!u.deal)close(h.buy+h.sell,0);
  }
  return result;
}
const results=Object.fromEntries(Object.entries(cases).map(([k,u])=>[k,run(u)]));
const n=x=>Number(x.toFixed(3));
const table=fn=>console.table(Object.fromEntries(Object.entries(results).map(([k,x])=>[k,fn(x,cases[k])])));
table(({land:l,goods:g,electric:e})=>({
  人:l.pop,净面积每人:n(l.per),户型:l.homes.map(h=>n(h.per)).join('/'),
  学位需求:l.seats.map(s=>n(s.need)).join('/'),净水:n(g.water),污水:n(g.waste),
  径流:n(g.runoff),应急水天:n(g.waterBackup),鲜食缺kg:n(g.freshGap),未供kWh:n(e.total.missing)
}));
table(({roads:t},u)=>{
  const {worst:b,bays:{K1,K2},journeys:q}=t;
  // External traffic scales by direction and detour. Keep local trips and buses fixed.
  const maxTraffic=Math.min(...t.bridges.map(a=>{
    const share=u.closed!=='open'?1.65:((a.id==='T2')===(a.way==='W')?1:.65);
    close(a.external,u.traffic*share);
    return u.traffic+(a.cap-a.peak)/(1.12*share);
  }));
  return {方向:b.id+b.way,折小时:n(b.peak),负荷百分比:n(b.ratio*100),积车:n(b.queued),
    外来参数临界:n(maxTraffic),K1:n(K1.arrivals),K2:n(K2.arrivals),K1集中度百分比:n(100*K1.limit),
    送学司机:n(q.paired),过岛步行:n(q.viaPark),最忙公交百分比:n(100*t.hot.crowd),最远站距:t.far.m};
});

const {land,goods,electric}=results.base;
const floor=x=>Math.floor(x+1e-8);
console.table(land.homes.map(h=>({户型:h.key,套数:h.count,每套净面积:h.perHome.toFixed(4),
  逐套整数:h.limit,分型均摊:floor(h.net/base.goal)})));
console.log('人口筛查', {全城均摊:floor(land.net/base.goal),
  逐套整数:sum(land.homes,h=>h.count*h.limit),
  学位:land.seats.map(s=>floor(s.capacity*land.pop/s.need)),
  净水:floor(base.waterPlant*land.pop/goods.water),污水:floor(base.sewage*land.pop/goods.waste)});
// In the unbuffered base case each hourly load is affine in population.
assert(!base.battery&&!base.move&&!base.deal&&base.fault==='none');
const limits=electric.rows.map(h=>{
  const slope=hours.home[h.h]*base.personLoad;
  const fixed=h.need-land.pop*slope;
  return {h:h.h,people:floor((Math.min(h.g1,h.available+base.gas)-fixed)/slope)};
}).sort((a,b)=>a.people-b.people);
console.log('基准日最紧两小时',limits.slice(0,2));
const cap=limits[0].people;
close(power(plan,cap,base).total.missing,0);
assert(power(plan,cap+1,base).total.missing>1e-6);

for(const key of main){
  const u=cases[key], {electric:e,goods:g,roads:t}=results[key];
  console.table(t.bridges.map(b=>({情景:key,方向:b.id+b.way,外来:b.external,本地15分:n(b.wave),
    公交每时:b.bus,折小时:n(b.peak),桥面:b.deck,信号:n(b.signal),出口:n(b.exit)})));
  console.log('K1、K2 早峰落客',Object.values(t.bays).map(b=>n(b.load)),
    '公交最忙段',t.hot.line,t.hot.from,t.hot.to,n(t.hot.wave),'/',t.hot.cap/4);
  console.log(key,'未供时段 [时,需求kW,未供kW]',e.rows.filter(h=>h.missing>1e-6)
    .map(h=>[h.h,n(h.need),n(h.missing)]),'三天应急水缺 m³',n(Math.max(0,3*g.emergency-u.safeWater)));
  const variants={协议:{deal:true},预冷储能:storage,两者:{...storage,deal:true}};
  console.table(Object.entries(variants).map(([方案,mods])=>{
    const {electric:{total:t},goods:a}=run({...u,...mods});
    return {方案,买kWh:n(t.buy),卖kWh:n(t.sell),医院kWh:n(t.hospital),未供kWh:n(t.missing),
      到货kg每天:n(a.accepted),鲜食缺kg:n(a.freshGap),可撑天:a.postDays===null?'正常':n(a.postDays)};
  }));
}
for(const closed of Object.keys(r.paths)){
  const u={...base,closed}, paths=r.paths[closed];
  const j=journey(r,u,'D112','S1'), bay=r.bay.S1;
  const leg=a=>a.slice(0,2);
  console.log(closed,'[米,桥]',{到落客点:leg(j.car),步行到校:leg(j.last),续程B3:leg(paths.car[bay].B3),
    直接去B3:leg(paths.car.D112.B3),学生分钟:[j.foot,j.bus?.time,j.auto].map(x=>x==null?null:n(x)),
    过岛对照A03到C1:leg(paths.ped.A03.C1),备用货运:leg(paths.freight.backup)});
}
