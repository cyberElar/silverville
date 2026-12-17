import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {assess,base,setting,scenarios,resources,rainBudget} from './living.mjs';
import {power,sum} from './power.mjs';
import {journey,timetable,travel} from './travel.mjs';

const html=readFileSync('Silverville-Capacity.html','utf8');
const payload=id=>JSON.parse(html.match(new RegExp('<script type="application/json" id="'+id+'">([^<]*)</script>'))[1]);
const plan=payload('city'),r=payload('routes');
const close=(a,b,e=1e-6)=>assert(Math.abs(a-b)<e,a+' ≠ '+b);
const lineLength=ids=>ids.slice(1).reduce((length,id,i)=>{
  const [x,y]=r.xy[id],[u,v]=r.xy[ids[i]];
  return length+Math.hypot(x-u,y-v)*plan.scale/1000;
},0);
const start=assess(plan,r,base);
const offices=plan.blocks.filter(b=>b.key==='B2');
const officeIds=offices.map(b=>b.id).sort();

test('river corridor: upstream survey, industrial check, car-free island and downstream contact',()=>{
  const city=JSON.parse(readFileSync('output/Silverville-Plan.json','utf8'));
  const {water,gardens}=city.ecology;
  const [w0,w1,w2]=['W0','W1','W2'].map(id=>water.find(w=>w.id===id));
  assert.equal(w0.status,'off_board');
  assert.equal(w1.status,'proposal');
  assert.equal(w2.status,'proposal');
  assert.deepEqual(start.goods.waterPoints,water);
  const industry=city.blocks.find(b=>b.id==='B3'),site=city.blocks.find(b=>b.id==='E3');
  assert(w0.y<industry.y&&industry.y<w1.y);
  assert(w1.y<site.y&&site.y+site.d/2<w2.y);
  assert.deepEqual(start.electric.nuclearSite,site);
  assert.deepEqual([site.x,site.y,site.w,site.d],[430.5,535,25,35.8333]);
  assert(site.x-site.w/2>city.seam);
  const service=city.streets.find(s=>s.kind==='lane'&&s.points.at(-1)[0]===site.x&&s.points.at(-1)[1]>500);
  assert(service);
  const gap=site.y-site.d/2-service.points.at(-1)[1]-service.width/2;
  assert(gap>0&&gap<1);
  assert(city.grid.some(line=>line.some(([x,y])=>x===site.x&&y===site.y)));
  assert(city.nodes.some(([x,y])=>x===site.x&&y===site.y));
  assert(city.island.every(([,y])=>w1.y<y&&y<w2.y));
  assert.deepEqual(city.bridges.filter(b=>b.access==='walk'&&!b.lanes).map(b=>b.id),['T3W','T3E']);
  assert.deepEqual(gardens.map(g=>g.id),['RG1','RG2']);
});

test('upstream farms use mapped land once, with no assumed food, water or electricity credit',()=>{
  const zones=plan.zones.filter(z=>z.key==='farm');
  assert.deepEqual(zones.map(z=>z.id).sort(),['F1','F2']);
  assert.deepEqual(plan.farms.map(f=>f.id).sort(),['F1','F2']);
  const bounds={F1:[211,9,294,49],F2:[440,12,535,52]};
  for(const {id,points,areaM2} of plan.farms){
    const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
    assert.deepEqual([Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)],bounds[id]);
    const [x,y,X,Y]=bounds[id];
    close(areaM2,(X-x)*(Y-y)*(plan.scale/1000)**2);
    assert.deepEqual(zones.find(z=>z.id===id).lines,[points]);
    assert(!plan.blocks.some(b=>b.id===id));
  }
  close(start.land.farmArea,10252.8);
  close(start.land.farmArea,plan.farmAreaM2);
  const without={...plan,farms:[]};
  const other=assess(without,r,base);
  close(other.land.farmArea,0);
  for(const key of ['park','reserve'])close(other.land[key],start.land[key]);
  assert.deepEqual(other.goods,start.goods);
  assert.deepEqual(other.electric.total,start.electric.total);
});

test('rain gardens: compare event volumes without crediting runoff to daily supplies or sewers',()=>{
  const city=JSON.parse(readFileSync('output/Silverville-Plan.json','utf8'));
  const normal=resources(city,1650,base),storm=resources(city,1650,setting('storm'));
  const footprint=sum(city.ecology.gardens,g=>g.area);
  close(normal.rain.gardenArea,footprint);
  close(normal.rain.effectiveArea,footprint*.7);
  close(normal.rain.storageLimit,footprint*.7*.15);
  close(normal.runoff,city.addedPavement*.03*.65);
  close(normal.rain.upperDeckArea,2*78*15*1.44);
  close(normal.rain.upperDeckRunoff,normal.rain.upperDeckArea*.03*.9);
  close(storm.rain.upperDeckRunoff,2*normal.rain.upperDeckRunoff);
  let rampArea=0;
  for(const a of city.approaches){
    for(let i=1;i<a.points.length;i++){
      const [x,y]=a.points[i-1],[u,v]=a.points[i];
      rampArea+=Math.hypot(x-u,y-v)*a.width*1.44;
    }
  }
  assert(rampArea>0);
  close(normal.rain.rampArea,rampArea);
  close(normal.rain.rampRunoff,rampArea*.03*.9);
  close(storm.rain.rampRunoff,2*normal.rain.rampRunoff);
  close(rainBudget(city,0).rampRunoff,0);
  const withoutRamps=rainBudget({...city,approaches:[]},30);
  close(withoutRamps.rampRunoff,0);
  close(withoutRamps.runoff,normal.runoff);
  close(withoutRamps.storageLimit,normal.rain.storageLimit);
  close(rainBudget(city,0).upperDeckRunoff,0);
  const single=rainBudget({...city,bridges:city.bridges.map(b=>({...b,levels:1}))},30);
  close(single.upperDeckArea,0);
  close(single.upperDeckRunoff,0);
  close(single.runoff,normal.runoff);
  close(single.minimumUnstored,normal.rain.minimumUnstored);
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
  assert.equal(plan.blocks.length,343);
  const parts=[...plan.blocks.filter(b=>!b.row),...plan.strips];
  assert.equal(parts.length,267);
  assert.equal(parts.filter(b=>b.x<plan.seam).length,133);
  assert.equal(parts.filter(b=>b.x>=plan.seam).length,134);
  assert.deepEqual([...new Set(plan.blocks.map(b=>b.key).filter(k=>/^E\d$/.test(k)))].sort(),['E1','E2','E3','E4']);
  assert.equal(r.homes.length,306);
  const expected=[];
  for(const [key,count,units] of [['D',200,1],['R',100,1],['A',6,50]]){
    for(let i=1;i<=count;i++)expected.push([key+String(i).padStart(key==='A'?2:3,'0'),key,units]);
  }
  assert.deepEqual(r.homes.slice().sort(),expected.sort());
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
test('six river-facing apartments, four dedicated spurs and local station and school walks',()=>{
  const apartments=plan.blocks.filter(b=>b.key==='A');
  const spurs=apartments.filter(b=>{
    const edge=b.x+Math.sign(plan.seam-b.x)*(b.w/2+.2);
    return plan.trails.some(t=>t.length===2&&Math.abs(t[0][0]-edge)<1e-5&&t[0][1]===b.y
      &&t[1][1]===b.y&&Math.abs(t[1][0]-plan.seam)<Math.abs(edge-plan.seam));
  });
  assert.deepEqual(spurs.map(b=>b.id).sort(),['A02','A03','A05','A06']);
  for(const [i,d] of [['A01','T1'],['A04','S3']]){
    const [m,bridge]=r.paths.open.ped[i][d];
    assert(m>0&&m<=400);
    assert.equal(bridge,'');
  }
});
test('office scenario splits only 21% by floor-area proxy and routes every address and drop-off',()=>{
  // Site numbering has gaps. O10–O12 are the three eastern buildings.
  assert.deepEqual(officeIds,['B2','O01','O03','O04','O07','O08','O10','O11','O12']);
  const fixed={T1:.34,B1:.10,C4:.11,C1:.09,B3:.15};
  assert.deepEqual(Object.keys(r.work).sort(),[...officeIds,...Object.keys(fixed)].sort());
  for(const [id,p] of Object.entries(fixed))assert.equal(r.work[id],p);
  assert.deepEqual(r.schools,{S1:.5,S2:.25,S3:.25});
  close(sum(officeIds,id=>r.work[id]),.21);
  const volume=b=>b.w*b.d*b.h,total=sum(offices,volume);
  const homes=r.homes.map(([id])=>id),bays=plan.bays.map(b=>b.id);
  const dests=[...Object.keys(r.work),...Object.keys(r.schools),'M03'];
  assert.deepEqual(Object.keys(r.facilities).sort(),[...dests,...bays].sort());
  assert.deepEqual(Object.keys(r.paths).sort(),['T2','T5','open']);
  const points=new Map([...plan.blocks,...plan.bays].map(b=>[b.id,[b.x,b.y]]));
  function check([m,link,path],from,to){
    assert(m>0&&Number.isFinite(m)&&path.length>=2);
    for(const [idx,xy] of [[path[0],from],[path.at(-1),to]]){
      for(const k of [0,1])close(r.xy[idx][k],xy[k],.00501); // coordinates rounded to 0.01 mm
    }
    assert.equal(!!link,(from[0]<plan.seam)!==(to[0]<plan.seam));
  }
  for(const b of offices){
    const id=b.id;
    assert(r.work[id]>0);
    close(r.work[id],.21*volume(b)/total,1e-12);
    assert.deepEqual(r.facilities[id],[b.x,b.y,b.cn]);
    for(const [mode,g] of Object.entries(r.paths)){
      for(const i of homes)check(g.ped[i][id],points.get(i),points.get(id));
      for(const i of [...homes,...bays])check(g.car[i][id],points.get(i),points.get(id));
      assert.deepEqual(Object.keys(g.stops[id]).sort(),Object.keys(r.stations).sort());
      for(const [s,[,x,y]] of Object.entries(r.stations)){
        check(g.stops[id][s],points.get(id),[x,y]);
        assert.notEqual(g.stops[id][s][1],mode);
      }
    }
  }
});
test('no road route uses the island or crosses a closed bridge, including escorted trips',()=>{
  for(const [mode,d]of Object.entries(r.paths)){
    for(const [i,b]of Object.entries(d.car))for(const [j,[m,link,ids]]of Object.entries(b)){
      assert.notEqual(link,'T3');assert.notEqual(link,mode);
      assert(m>=0&&ids.length>=2,i+' '+j);
      const xs=ids.map(n=>r.xy[n][0]);
      if((xs[0]<plan.seam)!==(xs.at(-1)<plan.seam))assert(link==='T2'||link==='T5');
    }
    for(const b of Object.values(d.ped))for(const [,link]of Object.values(b))assert.notEqual(link,mode);
  }
  for(const [k,s] of Object.entries(r.paths)){
    assert(!s.freight.west[1]&&!s.freight.east[1]);
    assert.equal(s.freight.backup[1],k==='T2'?'T5':'T2');
  }
  const t=journey(r,base,'A03','C1');
  // Verify displayed distances independently against the simplified,
  // map path rounded to 0.01 mm. The bank junction can move with the road.
  for(const path of [t.ped,t.car])close(path[0],lineLength(path[2]),.15);
  assert(t.ped[0]<t.car[0]);
  assert.equal(t.car[3],'lower');
  assert.equal(t.ped[1],'T3');assert.equal(t.car[1],'T5');
  const detour=journey(r,{...base,closed:'T5'},'A03','C1').car;
  assert.equal(detour[1],'T2');
  assert(detour[0]>t.car[0]);
  assert.deepEqual(plan.bridges.filter(b=>b.lanes).map(b=>[b.id,b.x,b.d]),[['T2',382,15],['T5',374,15]]);
});
test('upper crossings use both ramps in full, with no access at projected intersections',()=>{
  assert.deepEqual(plan.approaches.map(a=>a.id).sort(),['T2E','T2W','T5E','T5W']);
  const profiles={};
  for(const b of r.roadBridges){
    const deck=plan.bridges.find(x=>x.id===b.id);
    const ramps=['W','E'].map(s=>plan.approaches.find(a=>a.id===b.id+s));
    for(const [i,a] of ramps.entries()){
      assert.equal(a.bridge,b.id);
      assert.equal(a.lanes,4);
      close(a.laneWidth,2.75);
      assert(a.width>=a.lanes*a.laneWidth);
      const pts=a.points;
      assert.equal(pts.length,3);
      assert.equal(a.width,15);
      assert.deepEqual(pts[1],[pts[0][0]+(i?15:-15),deck.y,6.6]);
      assert.deepEqual(pts[2],[pts[0][0]+(i?125:-125),deck.y,0]);
      close((pts[1][2]-pts[2][2])/Math.abs(pts[2][0]-pts[1][0]),.06);
      close(pts[0][0],deck.x+(i-.5)*deck.w,.001);
      close(pts[0][1],deck.y,.001);
      close(pts[0][2],deck.h,.001);
      assert.equal(pts.at(-1)[2],0);
      assert(pts.every(([x,y,z])=>x>0&&x<plan.width&&y>0&&y<plan.height&&z>=0&&z<=deck.h+.001));
      const [x,y]=pts.at(-1);
      // Compare against an actual ground centreline, never an island walk or T6.
      assert(plan.streets.some(s=>s.kind!=='track'&&s.access!=='walk'&&s.points.slice(1).some(([u,v],k)=>{
        const [a,b]=s.points[k],dx=u-a,dy=v-b;
        const t=Math.max(0,Math.min(1,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy)));
        return Math.hypot(x-a-dx*t,y-b-dy*t)<.02;
      })),a.id);
    }
    const xyz=[...ramps[0].points.slice().reverse(),...ramps[1].points];
    let metres=0;
    for(let i=1;i<xyz.length;i++)metres+=Math.hypot(...xyz[i].map((v,j)=>v-xyz[i-1][j]))*1.2;
    close(b.upperLengthM,metres,.001);
    close(b.upperLengthM,394.075,.001);
    // Interpolate from real street segments, independently of Python's
    // geometry library. A junction must fall under the flat overhang.
    assert.equal(b.lowerEnds.length,2);
    b.lowerEnds.forEach(([x,y],i)=>{
      const [[start],[end]]=ramps[i].points,intersections=[];
      for(const s of plan.streets){
        if(s.link||s.kind==='track'||s.access==='walk')continue;
        for(let j=1;j<s.points.length;j++){
          const [u,v]=s.points[j-1],[a,c]=s.points[j];
          if((v<deck.y)===(c<deck.y))continue;
          const cross=u+(a-u)*(deck.y-v)/(c-v);
          if((cross-start)*(cross-end)<0)intersections.push(cross);
        }
      }
      assert.equal(intersections.length,1,b.id+' bank '+i);
      close(x,intersections[0],.001);
      close(y,deck.y);
    });
    assert.deepEqual(b.upperEnds,[xyz[0].slice(0,2),xyz.at(-1).slice(0,2)]);
    profiles[b.id]={E:xyz,W:xyz.slice().reverse(),metres};
  }
  for(const [closed,g] of Object.entries(r.paths)){
    const used=new Set();
    for(const row of [...Object.values(g.car),g.freight])for(const [m,id,path,layer] of Object.values(row)){
      assert.notEqual(id,closed);
      if(!id){assert.equal(layer,'');continue}
      assert(layer==='upper'||layer==='lower');
      used.add(id+layer);
      const points=path.map(k=>r.xy[k]);
      if(layer==='lower'){
        const b=r.roadBridges.find(b=>b.id===id);
        for(const [x,y] of b.lowerEnds)assert(points.some(([u,v])=>Math.hypot(x-u,y-v)<.02),id);
        continue;
      }
      const profile=profiles[id][points[0][0]<plan.seam?'E':'W'];
      const same=(p,q)=>p&&Math.hypot(p[0]-q[0],p[1]-q[1])<.021;
      assert(points.some((p,k)=>same(p,profile[0])&&profile.every((q,i)=>same(points[k+i],q))),id);
      assert(m>=profiles[id].metres-.06);
    }
    for(const b of r.roadBridges)for(const layer of ['upper','lower']){
      assert.equal(used.has(b.id+layer),b.id!==closed,b.id+layer+' when '+closed);
    }
    for(const row of [...Object.values(g.ped),...Object.values(g.stops)]){
      for(const route of Object.values(row)){
        assert.notEqual(route[1],closed);
        assert.notEqual(route[3],'upper');
      }
    }
  }
});
test('independent four-lane entries and one shared regional exit constrain the assigned split',()=>{
  assert.equal(plan.bridges.length,5);
  assert.equal(sum(plan.bridges,b=>b.levels??1),7);
  assert.deepEqual(r.roadBridges.map(b=>b.id),['T2','T5']);
  for(const bridge of r.roadBridges){
    const b=plan.bridges.find(x=>x.id===bridge.id);
    assert.deepEqual([b.w,b.d,b.lanes,b.levels,b.lanesPerDeck,b.totalLanes],[78,15,4,2,4,8]);
    close(b.d,b.lanesPerDeck*b.laneWidth+2*(b.walkWidth+b.separator));
    close(b.h,b.deckRise+b.deckThickness);
    close(b.deckRise,b.clearHeight+b.deckThickness);
    const links=plan.streets.filter(s=>s.link===b.id);
    assert(links.length>=3&&links.every(s=>s.lanes===4));
    assert.equal(bridge.approachLanes,Math.min(...links.map(s=>s.lanes)));
    assert.equal(bridge.upperConnected,true);
    assert.deepEqual(bridge.upperLanes,{W:4,E:4});
  }
  const bottlenecks=new Set();
  for(const u of [base,{...base,green:80,through:85},{...base,traffic:2200,closed:'T5'},
    {...base,traffic:2200,green:15,through:100},{...base,traffic:2200,green:15,through:25}]){
    const t=travel(r,u);
    close(sum(t.bridges,b=>b.external),u.traffic*2*1.65);
    assert.equal(t.bridges.length,u.closed==='open'?4:2);
    for(const b of t.bridges){
      close(b.deck,3230);close(b.lowerDeck,3230);close(b.upperDeck,3230);
      close(b.deckTotal,6460);close(b.approach,3230);
      close(b.signal,3230*u.green/100);close(b.exit,1615*50/u.through);
      close(b.regionalCap,b.exit);
      close(b.upper.external,b.external*u.through/100);
      close(b.upper.bus,b.bus);close(b.lower.bus,0);
      for(const d of [b.lower,b.upper]){
        assert.equal(d.entranceLanes,4);assert.equal(d.exitLanes,4);
        close(d.deck,3230);close(d.approach,3230);close(d.exit,3230);
        close(d.signal,3230*u.green/100);
        close(d.cap,Math.min(d.deck,d.approach,d.signal,d.exit));
        close(d.peak,1.12*(d.external+d.work)+4*u.schoolWave/100*(d.school+d.chain)+2*d.bus);
        close(d.share,d.peak/b.peak);
        close(d.ratio,d.peak/d.cap);
        close(d.queued,Math.max(0,(d.peak-d.cap)/4));
      }
      for(const k of ['external','work','school','chain','vph','wave','peak'])close(b[k],b.lower[k]+b.upper[k]);
      close(b.ratio,Math.max(b.lower.ratio,b.upper.ratio,b.peak/b.regionalCap));
      close(b.cap,b.peak/b.ratio);
      close(b.before,Math.min(1615,1615*u.green/100,b.exit));
      close(b.vph,b.external+b.work+b.school+b.chain+2*b.bus);
      close(b.peak,1.12*(b.external+b.work)+4*u.schoolWave/100*(b.school+b.chain)+2*b.bus);
      close(b.queued,Math.max(b.upper.queued+b.lower.queued,(b.peak-b.regionalCap)/4));
      bottlenecks.add(b.bottleneck);
      assert.equal(b.limit,b.bottleneck==='regional'?'共享区域支路':b[b.bottleneck].limit);
    }
    close(t.worstPort.ratio,Math.max(...t.bridges.flatMap(b=>[b.lower.ratio,b.upper.ratio])));
  }
  assert.deepEqual(bottlenecks,new Set(['regional','lower','upper']));
});

test('U1 and U3 traverse complete upper profiles, with no stop or transfer on the slopes',()=>{
  const building=plan.blocks.find(b=>b.id==='T1');
  const [,sx,sy]=r.stations.T1;
  assert.notDeepEqual([sx,sy],[building.x,building.y]);
  const transfer=r.paths.open.stops.T1.T1;
  assert(transfer[0]>=Math.hypot(sx-building.x,sy-building.y)*plan.scale/1000-.05);
  assert.equal(transfer[1],'');
  for(const [school,bay] of Object.entries(r.bay)){
    const [metres,bridge,path]=r.last[school];
    assert.equal(bridge,'');
    assert(metres>0);
    for(const [idx,id] of [[path[0],bay],[path.at(-1),school]]){
      const [x,y]=r.facilities[id];
      close(r.xy[idx][0],x,.0051);close(r.xy[idx][1],y,.0051);
    }
  }
  assert.deepEqual(r.legs.filter(l=>l.bridge).map(l=>[l.line,l.start,l.end,l.bridge]),
    [['U1','T1','A5','T2'],['U3','S1','S3','T5']]);
  for(const leg of r.legs.filter(l=>l.bridge)){
    assert.equal(leg.layer,'upper');
    const b=r.roadBridges.find(b=>b.id===leg.bridge);
    const pts=leg.pts.map(k=>r.xy[k]);
    for(const [x,y] of b.upperEnds)assert(pts.some(([u,v])=>Math.hypot(x-u,y-v)<.02));
    close(leg.m,lineLength(leg.pts)+2*(Math.hypot(110,6.6)-110)*plan.scale/1000,.09);
  }
  for(const closed of ['open','T2','T5']){
    const u={...base,U1:12,U3:6,closed};
    const t=travel(r,u);
    assert.equal(t.closed,closed);
    assert.deepEqual(t.suspended,{open:[],T2:['U1'],T5:['U3']}[closed]);
    for(const b of t.bridges){
      assert.deepEqual(b.lines,[b.id==='T2'?'U1':'U3']);
      close(b.bus,b.id==='T2'?5:10);
      close(b.upper.bus,b.bus);
      close(b.lower.bus,0);
    }
    assert(timetable(r,u).every(p=>p.trips.every(t=>t.parts.every(l=>r.legs[l.i].bridge!==closed))));
  }
  // A line reassignment should require no change to the closure logic.
  const swapped={...r,legs:r.legs.map(l=>({...l,bridge:({T2:'T5',T5:'T2'})[l.bridge]??''}))};
  const t=travel(swapped,{...base,closed:'T2',U1:12});
  assert.deepEqual(t.suspended,['U3']);
  assert(t.bridges.every(b=>b.bus===5));
  assert(!t.hotByLine.U3);
});

test('the busiest crossing follows the assignment and detours, not the example journey',()=>{
  const busiest=t=>t.worst.id+t.worst.way;
  assert.equal(busiest(start.roads),'T2W');
  assert.equal(busiest(travel(r,{...base,closed:'T2'})),'T5W');
  assert.equal(busiest(travel(r,{...base,closed:'T5'})),'T2W');
  const work=Object.fromEntries(Object.entries(r.work).filter(([id])=>!officeIds.includes(id)));
  assert.equal(busiest(travel({...r,work:{...work,B2:.21}},base)),'T2W');
});

test('frontage access is walked to a real ground connection, without a mid-slope turn',()=>{
  assert.equal(r.frontageWalks.length,8);
  for(const [foot,left,right,bank] of r.frontageWalks){
    assert.equal(foot[0],left[0]);assert.equal(bank[0],right[0]);
    close(Math.abs(left[1]-foot[1]),8);close(left[1],right[1]);
    assert(r.roadBridges.some(b=>b.upperEnds.some((p,i)=>p[0]===foot[0]&&p[1]===foot[1]
      &&b.lowerEnds[i][0]===bank[0]&&b.lowerEnds[i][1]===bank[1])));
  }
  const sample=r.homes.find(([id])=>r.paths.open.car[id].B2[4]>0);
  assert(sample);
  const a=journey(r,base,sample[0],'B2');
  const slow=journey(r,{...base,walkSpeed:3},sample[0],'B2');
  close(a.carWalk,a.car[4]);
  close(slow.auto-a.auto,a.carWalk*60/1000*(1/3-1/base.walkSpeed));
  const main=journey(r,base,'A03','C1');
  assert.equal(main.carWalk,0);
  close(main.auto,main.car[0]/r.carMetresPerMinute+r.bridgeDelayMin.lower+5);
});

test('full timetable reproduces every directed bus load and direct and escorted work crossing',()=>{
  for(const closed of ['open','T2','T5']){
    const u={...base,closed},t=travel(r,u),table=timetable(r,u);
    const flow=Object.fromEntries(t.bridges.flatMap(b=>['upper','lower'].map(layer=>
      [b.id+b.way+layer,{work:0,chain:0,school:0}])));
    const loads=t.legs.map(()=>({passengers:0,wave:0}));
    function cross([,link,ids,layer],kind,n){
      if(link)flow[link+(r.xy[ids[0]][0]<plan.seam?'E':'W')+layer][kind]+=n;
    }
    function ride(j,people,wave){
      for(const trip of j.bus?.trips??[])for(const part of trip.parts){
        const row=loads[2*part.i+Number(part.reverse)];
        row.passengers+=people*j.busShare;
        row.wave+=people*j.busShare*wave;
      }
    }
    const busy=u.schoolWave/100;
    for(const [i,key,n] of r.homes){
      const pop=n*u[key],escorts={K1:0,K2:0};
      for(const [d,p] of Object.entries(r.schools)){
        const j=journey(r,u,i,d,table),pupils=pop*u.pupils/100*.95*p;
        escorts[r.bay[d]]+=pupils*j.carShare/1.25;
        cross(j.car,'school',pupils*j.carShare/1.25);
        ride(j,pupils,busy);
      }
      const workers=pop*u.workers/100*.72-escorts.K1-escorts.K2;
      for(const [d,p] of Object.entries(r.work)){
        const j=journey(r,u,i,d,table);
        ride(j,workers*p,.28);
        cross(j.car,'work',workers*p*j.carShare/1.15);
        for(const [bay,cars] of Object.entries(escorts))cross(r.paths[closed].car[bay][d],'chain',cars*p);
      }
    }
    for(const b of t.bridges){
      for(const layer of ['upper','lower']){
        const f=flow[b.id+b.way+layer];
        for(const k of ['work','chain','school'])close(b[layer][k],f[k]);
      }
      close(b.work,b.lower.work+b.upper.work);close(b.chain,b.lower.chain+b.upper.chain);
      assert(b.ratio<=t.worst.ratio);
    }
    assert(t.bridges.includes(t.worst));
    const active=new Set(table.flatMap(p=>p.trips.map(x=>x.line)));
    assert.deepEqual(Object.keys(t.hotByLine).sort(),[...active].sort());
    assert(Object.values(t.hotByLine).includes(t.hot));
    t.legs.forEach((leg,i)=>{
      close(leg.passengers,loads[i].passengers);close(leg.wave,loads[i].wave);
      close(leg.crowd,loads[i].wave*4/leg.cap);
      if(!active.has(leg.line))return assert.equal(leg.passengers,0);
      const peak=t.hotByLine[leg.line];
      assert.equal(peak.line,leg.line);
      assert(t.legs.includes(peak)&&leg.crowd<=peak.crowd&&peak.crowd<=t.hot.crowd);
    });
  }
});
test('walk, bus and car shares conserve people. Service limits respond to headways and queue conditions',()=>{
  for(const name of Object.keys(scenarios)){
    const u=setting(name),{roads:t,land:l}=assess(plan,r,u),q=t.journeys;
    close(q.foot+q.transit+q.driver,q.work+q.pupil);
    close(q.work,l.workers*.72);
    close(q.pupil,l.pupils*.95);
    close(q.paired,sum(Object.values(t.bays),o=>o.load));
    for(const a of t.bridges){
      assert(a.cap<=a.deckTotal&&a.cap<=a.regionalCap&&a.cap<=a.lower.cap+a.upper.cap+1e-6);
      for(const d of [a.lower,a.upper])assert(d.cap<=d.deck&&d.cap<=d.exit&&d.cap<=d.signal);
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
