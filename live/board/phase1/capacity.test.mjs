import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {assess,base,setting,scenarios,resources,rainBudget} from './living.mjs';
import {power,sum} from './power.mjs';
import {journey} from './travel.mjs';

const html=readFileSync('Silverville-Capacity.html','utf8');
const payload=id=>JSON.parse(html.match(new RegExp('<script type="application/json" id="'+id+'">([^<]*)</script>'))[1]);
const plan=payload('city'),r=payload('routes');
const close=(a,b,e=1e-6)=>assert(Math.abs(a-b)<e,a+' ≠ '+b);
const start=assess(plan,r,base);

test('river corridor: upstream survey, industrial check, car-free island and downstream contact',()=>{
  const city=JSON.parse(readFileSync('output/Silverville-Plan.json','utf8'));
  const {water,gardens}=city.ecology;
  const [w0,w1,w2]=['W0','W1','W2'].map(id=>water.find(w=>w.id===id));
  assert.equal(w0.status,'off_board');
  assert.equal(w1.status,'proposal');
  assert.equal(w2.status,'proposal');
  for(const id of ['E3','B3']){
    const b=city.blocks.find(b=>b.id===id);
    assert(w0.y<b.y&&b.y<w1.y);
  }
  assert(city.island.every(([,y])=>w1.y<y&&y<w2.y));
  assert.deepEqual(city.bridges.filter(b=>b.access==='walk'&&!b.lanes).map(b=>b.id),['T3W','T3E']);
  assert.deepEqual(gardens.map(g=>g.id),['RG1','RG2']);
});

test('rain gardens: compare event volumes without crediting runoff to daily supplies or sewers',()=>{
  const city=JSON.parse(readFileSync('output/Silverville-Plan.json','utf8'));
  const normal=resources(city,1650,base),storm=resources(city,1650,setting('storm'));
  const footprint=sum(city.ecology.gardens,g=>g.area);
  close(normal.rain.gardenArea,footprint);
  close(normal.rain.effectiveArea,footprint*.7);
  close(normal.rain.storageLimit,footprint*.7*.15);
  close(normal.runoff,city.addedPavement*.03*.65);
  close(normal.rainGarden,normal.runoff/.15);
  close(normal.rain.minimumUnstored,0);
  close(storm.runoff,2*normal.runoff);
  close(storm.rain.minimumUnstored,storm.runoff-normal.rain.storageLimit);
  assert(storm.rain.minimumUnstored>0);
  for(const k of ['domestic','water','waste','waterBackup'])close(storm[k],normal[k]);
  close(rainBudget(city,0).minimumUnstored,0);
  const none=rainBudget({...city,ecology:{...city.ecology,gardens:[]}},30);
  close(none.minimumUnstored,normal.runoff);
  close(rainBudget({...city,ecology:{...city.ecology,effectiveShare:.35}},60).storageLimit,
    normal.rain.storageLimit/2);
});

test('the same 600 households drive space, electricity, trips and deliveries',()=>{
  assert.deepEqual(plan,JSON.parse(readFileSync('output/Silverville-Plan.json','utf8')));
  assert.equal(r.homes.length,306);
  assert.deepEqual(r.homes,plan.blocks.filter(b=>b.units).map(b=>[b.id,b.key,b.units]));
  assert.deepEqual(r.stations,plan.stations);
  assert.equal(start.land.pop,1650);
  assert.equal(start.land.west+start.land.east,1650);
  close(start.land.homes[0].per,26.568);
  close(start.land.homes[1].per,31.8816);
  close(start.land.homes[2].per,32.0112);
  close(start.goods.need,2145);
  close(start.goods.water,297);
  close(start.electric.at19.missing,150);
  close(start.electric.total.missing,298.1);
  const fuller=assess(plan,r,setting('growth'));
  assert.equal(fuller.land.pop,2050);
  assert(fuller.land.per<start.land.per);
  assert(fuller.roads.journeys.work>start.roads.journeys.work);
  assert(fuller.goods.waterShort>0&&fuller.goods.sewageShort>0);
  assert(fuller.land.seats[0].remaining<0);
});
test('no road route uses the island or crosses a closed bridge, including escorted trips',()=>{
  for(const [mode,d]of Object.entries(r.paths)){
    for(const [i,b]of Object.entries(d.car))for(const [j,[m,link,ids]]of Object.entries(b)){
      assert.notEqual(link,'T3');assert.notEqual(link,mode);
      assert(m>=0&&ids.length>=2,i+' '+j);
      const xs=ids.map(n=>r.xy[n][0]);
      if((xs[0]<380)!==(xs.at(-1)<380))assert(link==='T2'||link==='T5');
    }
    for(const b of Object.values(d.ped))for(const [,link]of Object.values(b))assert.notEqual(link,mode);
  }
  for(const [k,s] of Object.entries(r.paths)){
    assert(!s.freight.west[1]&&!s.freight.east[1]);
    assert.equal(s.freight.backup[1],k==='T2'?'T5':'T2');
  }
  const t=journey(r,base,'A03','C1');
  assert.equal(t.ped[1],'T3');assert.equal(t.car[1],'T5');
  assert.equal(journey(r,{...base,closed:'T5'},'A03','C1').car[1],'T2');
  assert.deepEqual(plan.bridges.filter(b=>b.lanes).map(b=>[b.id,b.x,b.d]),[['T2',382,15],['T5',374,15]]);
});
test('walk, bus and car shares conserve people. Service limits respond to headways and queue conditions',()=>{
  for(const name of Object.keys(scenarios)){
    const u=setting(name),{roads:t,land:l}=assess(plan,r,u),q=t.journeys;
    close(q.foot+q.transit+q.driver,q.work+q.pupil);
    close(q.work,l.workers*.72);
    close(q.pupil,l.pupils*.95);
    close(q.paired,sum(Object.values(t.bays),o=>o.load));
    for(const a of t.bridges){
      assert(a.cap<=a.deck&&a.cap<=a.exit&&a.cap<=a.signal);
      assert.notEqual(a.id,u.closed);
    }
    if(name==='rush')assert(t.bays.K1.extra>0&&t.worst.ratio<1);
    if(name==='storm')assert(!t.legs.some(x=>x.line==='U1'&&x.passengers>0));
  }
  const faster=assess(plan,r,{...base,U3:5});
  assert(faster.roads.journeys.transit>start.roads.journeys.transit);
  assert.equal(faster.roads.legs.find(x=>x.line==='U3').cap,432);
});
test('all hourly AC flows, feeder ceilings, storage and blackout reserve balance under stress',()=>{
  for(const stress of [{},{deal:true},{deal:true,fault:'grid'},{fault:'nuclear',sun:0,wind:0},
      {g1:1500,move:120},{batteryRate:0},{protect:100},{protect:0},{move:450,sun:120,wind:100}]){
    const u={...base,battery:800,protect:35,...stress},p=power(plan,1650,u);
    let soc=0,reserve=p.ring;
    for(const h of p.rows){
      close(h.available+h.gas+h.discharge+h.hospital+h.buy,h.serving+h.sell+h.charge+h.spill);
      close(h.need,h.serving+h.missing);
      close(soc+h.charge*Math.sqrt(.9)-h.discharge/Math.sqrt(.9),h.soc);
      close(reserve-h.hospital/Math.sqrt(.9),h.reserve);
      assert(h.soc<=p.spare+1e-6&&h.soc>=0&&h.reserve>=0);
      assert(h.gridUse<=h.g1+1e-6);
      assert(h.charge*h.discharge<1e-5&&h.buy*h.sell===0);
      assert(h.discharge+h.hospital<=u.batteryRate+1e-5);
      assert(h.sell<=u.tie&&h.buy<=u.tie);
      if(h.h>=16||h.h<9)assert.equal(h.sell,0);
      if(h.h<18||h.h>=22)assert.equal(h.buy,0);
      if(!u.deal)assert.equal(h.buy+h.sell,0);
      if(h.g1===0)assert.equal(h.serving,h.hospital);
      if(h.h>=18||h.h<6)assert.equal(h.pv,0);
      soc=h.soc;reserve=h.reserve;
    }
    close(p.total.baseline,p.total.need);
  }
});
test('agreements cannot exceed available energy, logistics losses or unreserved stock',()=>{
  const outage={...base,delivery:100,roadDays:3};
  const q=assess(plan,r,outage);
  assert.equal(q.goods.freshGap,1255);
  assert.equal(q.goods.accepted,0);
  const deal=assess(plan,r,{...outage,deal:true});
  close(deal.electric.total.sell,2450);
  close(deal.electric.total.buy,298.1);
  close(deal.goods.accepted,800);
  assert(deal.goods.freshGap<q.goods.freshGap);
  const isolated=assess(plan,r,{...outage,tie:0,deal:true,backupFood:10});
  close(isolated.electric.total.buy+isolated.electric.total.sell,0);
  close(isolated.goods.accepted,isolated.goods.need);
});
