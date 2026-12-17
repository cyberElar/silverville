// Read-only audit. Rebuild the published network after editing streets or trails.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {assess, base, setting} from './living.mjs';
import {hours, power, sum} from './power.mjs';
import {journey,travel} from './travel.mjs';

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
const motor=plan.bridges.filter(b=>b.lanes);
assert.deepEqual(motor.map(b=>b.id),['T2','T5']);
assert.deepEqual(r.roadBridges.map(b=>b.id),motor.map(b=>b.id));
assert.deepEqual(plan.approaches.map(a=>a.id).sort(),['T2E','T2W','T5E','T5W']);
for(const b of motor){
  const link=plan.streets.filter(s=>s.link===b.id);
  assert(link.length>=3&&link.every(s=>s.lanes===4));
  assert.deepEqual([b.lanes,b.lanesPerDeck,b.levels,b.totalLanes],[4,4,2,8]);
  const road=r.roadBridges.find(x=>x.id===b.id);
  for(const k of ['levels','lanesPerDeck','totalLanes'])assert.equal(road[k],b[k]);
  assert.equal(road.approachLanes,Math.min(...link.map(s=>s.lanes)));
  assert.equal(road.upperConnected,true);
  const ramps=['W','E'].map(side=>plan.approaches.find(a=>a.id===b.id+side));
  assert.deepEqual(road.upperEnds,ramps.map(a=>a.points.at(-1).slice(0,2)));
  let length=b.w;
  for(const a of ramps){
    assert.equal(a.bridge,b.id);
    assert.equal(a.lanes,4);
    assert.equal(a.points.at(-1)[2],0);
    const pts=a.points;
    for(let i=1;i<pts.length;i++)length+=Math.hypot(...pts[i].map((v,j)=>v-pts[i-1][j]));
  }
  assert(Math.abs(road.upperLengthM-length*plan.scale/1000)<.002);
}
const water=Object.fromEntries(plan.ecology.water.map(w=>[w.id,w]));
const site=plan.blocks.find(b=>b.id==='E3'),industry=plan.blocks.find(b=>b.id==='B3');
assert(water.W0.y<industry.y&&industry.y<water.W1.y&&water.W1.y<site.y&&site.y<water.W2.y);
assert.deepEqual(plan.farms.map(f=>f.id).sort(),['F1','F2']);
for(const f of plan.farms){
  assert(f.points.every(([,y])=>y>water.W0.y&&y<water.W1.y));
  assert.deepEqual(plan.zones.find(z=>z.key==='farm'&&z.id===f.id).lines,[f.points]);
}
assert.deepEqual(r.homes,plan.blocks.filter(b=>b.units).map(b=>[b.id,b.key,b.units]));
assert.equal(r.homes.length,306);
assert.equal(new Set(r.homes.map(([id])=>id)).size,306);
assert.equal(sum(r.homes,a=>a[2]),600);
for(const key of ['D','R','A']){
  const sizes=plan.blocks.filter(b=>b.key===key).map(b=>b.w*b.d/b.units);
  assert.equal(new Set(sizes).size,1,'同型住宅面积不同，请改用逐套计算');
}
assert.deepEqual(r.stations,plan.stations);
assert.deepEqual(r.lines,plan.services);
assert.deepEqual(r.schools,{S1:.5,S2:.25,S3:.25});
close(sum(Object.values(r.work)),1);
const offices=plan.blocks.filter(b=>b.key==='B2');
const fixed={T1:.34,B1:.10,C4:.11,C1:.09,B3:.15};
assert.equal(offices.length,9);
assert.deepEqual(Object.keys(r.work).sort(),[...Object.keys(fixed),...offices.map(b=>b.id)].sort(),
  '工作地应覆盖总图九栋办公楼，请重建路网和承载力页');
for(const [id,share] of Object.entries(fixed))assert.equal(r.work[id],share);
const volume=b=>b.w*b.d*b.h,total=sum(offices,volume);
for(const b of offices){
  assert(r.work[b.id]>0);
  close(r.work[b.id],.21*volume(b)/total);
  assert.deepEqual(r.facilities[b.id],[b.x,b.y,b.cn]);
}
assert.deepEqual(Object.keys(r.paths).sort(),['T2','T5','open']);
for(const [mode,paths] of Object.entries(r.paths)){
  for(const group of [paths.car,{freight:paths.freight}]){
    for(const row of Object.values(group))for(const [,link,,layer] of Object.values(row)){
      assert(['','T2','T5'].includes(link)&&link!==mode,'车行路线误上岛或经过封桥');
      assert(link?['upper','lower'].includes(layer):layer==='');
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
  southClosed:{...base,closed:'T5'},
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
  close(l.farmArea,sum(plan.farms,f=>f.areaM2));
  close(g.rain.upperDeckArea,sum(motor,b=>b.w*b.d)*(plan.scale/1000)**2);
  close(g.rain.upperDeckRunoff,g.rain.upperDeckArea*u.rain*.9/1000);
  assert(g.rain.rampArea>0);
  close(g.rain.rampRunoff,g.rain.rampArea*u.rain*.9/1000);
  close(g.runoff,plan.addedPavement*u.rain*.65/1000);
  assert.deepEqual(e.nuclearSite,site);
  assert.deepEqual(g.waterPoints,plan.ecology.water);
  close(q.work+q.pupil,q.foot+q.transit+q.driver);
  close(q.work,l.workers*.72);
  close(q.pupil,l.pupils*.95);
  close(q.paired,sum(Object.values(t.bays),b=>b.load));
  close(q.rail,q.work*.34);
  close(t.worst.ratio,Math.max(...t.bridges.map(b=>b.ratio)));
  close(t.worstPort.ratio,Math.max(...t.bridges.flatMap(b=>[b.upper.ratio,b.lower.ratio])));
  close(t.hot.crowd,Math.max(...t.legs.map(l=>l.crowd)));
  for(const b of plan.bays)close(t.bays[b.id].places,b.places);
  const suspended={T2:['U1'],T5:['U3'],open:[]}[u.closed];
  assert.deepEqual(t.suspended,suspended);
  assert.equal(t.bridges.length,2*motor.filter(b=>b.id!==u.closed).length);
  close(sum(t.bridges,b=>b.external),3.3*u.traffic);
  for(const b of t.bridges){
    assert.notEqual(b.id,u.closed);
    const lanes=plan.bridges.find(x=>x.id===b.id).lanes/2;
    close(b.bus,60/u[b.id==='T2'?'U1':'U3']);
    close(b.lowerDeck,lanes*1900*.85);
    close(b.upperDeck,b.lowerDeck);
    close(b.deckTotal,b.upperDeck+b.lowerDeck);
    close(b.approach,b.approachLanes/2*1900*.85);
    assert(b.upperConnected);
    close(b.lower.bus,0);close(b.upper.bus,b.bus);
    close(b.upper.external,b.external*u.through/100);
    for(const key of ['bus','external','work','school','chain','vph','peak','wave'])close(b[key],b.lower[key]+b.upper[key]);
    for(const p of [b.lower,b.upper]){
      close(p.approach,lanes*1900*.85);
      close(p.exit,lanes*1900*.85);
      close(p.signal,p.approach*u.green/100);
      close(p.cap,Math.min(p.deck,p.approach,p.signal,p.exit));
      close(p.ratio,p.peak/p.cap);
    }
    close(b.regionalCap,1900*.85*50/u.through);
    close(b.ratio,Math.max(b.lower.ratio,b.upper.ratio,b.peak/b.regionalCap));
    close(b.cap,b.peak/b.ratio);
    close(b.queued,Math.max(b.lower.queued+b.upper.queued,(b.peak-b.regionalCap)/4));
    close(b.peak,4*(b.external*.28+(b.school+b.chain)*u.schoolWave/100+b.work*.28)+2*b.bus);
  }
  assert(!t.legs.some(a=>suspended.includes(a.line)&&a.passengers>0));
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
console.log('北部上游农地 m²',results.base.land.farmArea,'不抵扣采购。东南下游 E3 场址 mm',site.x,site.y,
  'W0 调查上游供水，W1 核查工业区下游，W2 与邻城联测 E3 下游水质。');
console.log('陆上新增硬化 m²',plan.addedPavement,'另列上层桥面与四段引道受雨面 m²',
  n(results.base.goods.rain.upperDeckArea),n(results.base.goods.rain.rampArea),'总径流与陆上增量不相加。');
console.table(r.roadBridges.map(b=>({车桥:b.id,上层接通:b.upperConnected,坡脚间三维路程米:b.upperLengthM,
  西坡脚:b.upperEnds[0].join(','),东坡脚:b.upperEnds[1].join(',')})));
console.log('汽车按 20 km/h 及过桥延时选路，附加分钟',r.bridgeDelayMin,
  'U1、U3 及外来直行车走上层，下层转接滨河路。各层独立信号，共享区域支路按一条直行车道、50% 绿灯估算。');
console.log('坡旁住户沿地面步行到接车点，步行米数计入行程。上下层只在各自地面路口接入。');
console.log('办公情景假设九栋层高和单位面积岗位数相同，按底面积乘楼高分配合计 21% 的通勤。');
console.table(offices.map(b=>({地址:b.id,占全部通勤百分比:n(100*r.work[b.id]),
  首期人数含送学续程:n(results.base.roads.journeys.work*r.work[b.id])})));
// Hold the street network, home locations and services fixed to isolate the split.
const single=travel({...r,work:{...fixed,B2:.21}},base);
console.table([single,results.base.roads].map(t=>({
  同图首期对照:t===single?'办公全部去 B2':'办公分到九栋',
  最忙方向:t.worst.id+t.worst.way,折小时:n(t.worst.peak),步行:n(t.journeys.foot),
  公交:n(t.journeys.transit),汽车:n(t.journeys.driver),过岛步行:n(t.journeys.viaPark)
})));
const table=fn=>console.table(Object.fromEntries(Object.entries(results).map(([k,x])=>[k,fn(x,cases[k])])));
table(({land:l,goods:g,electric:e})=>({
  人:l.pop,净面积每人:n(l.per),户型:l.homes.map(h=>n(h.per)).join('/'),
  学位需求:l.seats.map(s=>n(s.need)).join('/'),净水:n(g.water),污水:n(g.waste),
  '陆上新增 m³':n(g.runoff),'上层径流 m³':n(g.rain.upperDeckRunoff),'引道径流 m³':n(g.rain.rampRunoff),
  应急水天:n(g.waterBackup),鲜食缺kg:n(g.freshGap),未供kWh:n(e.total.missing)
}));
table(({roads:t},u)=>{
  const {worst:b,bays:{K1,K2},journeys:q}=t;
  // External traffic scales by direction and detour. Keep local trips and buses fixed.
  const maxTraffic=Math.min(...t.bridges.map(a=>{
    const share=u.closed!=='open'?1.65:((a.id==='T2')===(a.way==='W')?1:.65);
    close(a.external,u.traffic*share);
    // A different external volume changes the split. Solve each independent
    // constraint, holding resident journeys and bus frequency fixed.
    const through=u.through/100;
    const threshold=(p,f)=>f?u.traffic+(p.cap-p.peak)/(1.12*share*f):Infinity;
    return Math.min(threshold(a.upper,through),threshold(a.lower,1-through),
      u.traffic+(a.regionalCap-a.peak)/(1.12*share));
  }));
  return {方向:b.id+b.way,折小时:n(b.peak),负荷百分比:n(b.ratio*100),积车:n(b.queued),
    外来参数临界:n(maxTraffic),K1:n(K1.arrivals),K2:n(K2.arrivals),K1集中度百分比:n(100*K1.limit),
    送学司机:n(q.paired),过岛步行:n(q.viaPark),最忙公交百分比:n(100*t.hot.crowd),
    站距均值:n(t.avgStop),最远站距:t.far.m,列车席位:Math.ceil(q.railWave)};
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
  console.log('停运线路',t.suspended,'最忙进口',t.worstPort.id,t.worstPort.way,t.worstPort.layer,
    '当量小客车/时',n(t.worstPort.peak),'/',n(t.worstPort.cap));
  console.table(t.bridges.map(b=>({情景:key,方向:b.id+b.way,外来:b.external,本地15分:n(b.wave),
    公交每时:b.bus,折小时:n(b.peak),下层:b.lowerDeck,上层:b.upperDeck,双层合计:b.deckTotal,
    下层流量:n(b.lower.peak),上层流量:n(b.upper.peak),共享支路:n(b.regionalCap),按分流上限:n(b.cap),瓶颈:b.limit})));
  console.table(t.bridges.flatMap(b=>[b.lower,b.upper].map(p=>({方向:b.id+b.way,层:p.layer,
    进口:p.approach,信号:n(p.signal),出口:p.exit,上限:n(p.cap),流量:n(p.peak),负荷百分比:n(100*p.ratio)}))));
  console.log('K1、K2 早峰落客',Object.values(t.bays).map(b=>n(b.load)),
    '公交最忙段',t.hot.line,t.hot.from,t.hot.to,n(t.hot.wave),'/',t.hot.cap/4);
  console.table(Object.values(t.hotByLine).map(a=>({线路:a.line,起站:r.stations[a.from][0],
    到站:r.stations[a.to][0],高峰乘客:n(a.wave),可用位:n(a.cap/4),负荷百分比:n(a.crowd*100)})));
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
  const leg=a=>[a[0],a[1],a[3]??''];
  console.log(closed,'[米,桥,层]',{到落客点:leg(j.car),步行到校:leg(j.last),续程B3:leg(paths.car[bay].B3),
    直接去B3:leg(paths.car.D112.B3),学生分钟:[j.foot,j.bus?.time,j.auto].map(x=>x==null?null:n(x)),
    公寓到车站A01:leg(paths.ped.A01.T1),公寓到高中A04:leg(paths.ped.A04.S3),
    过岛对照A03到C1:leg(paths.ped.A03.C1),备用货运:leg(paths.freight.backup)});
}
