import {sum} from './power.mjs';

const routesCache=new WeakMap();
function busPatterns(r){
  if(routesCache.has(r))return routesCache.get(r);
  const legs=[];
  for (const [line,stations] of r.lines){
    for (let i=0;i<stations.length;i++)for(let j=0;j<stations.length;j++){
      if (i===j)continue;
      const sign=Math.sign(j-i),parts=[];
      for(let n=i;n!==j;n+=sign){
        const key=stations[Math.min(n,n+sign)];
        const l=r.legs.findIndex(s=>s.line===line&&s.start===key);
        parts.push({i:l,reverse:sign===-1});
      }
      const m=sum(parts,p=>r.legs[p.i].m);
      legs.push({line,from:stations[i],to:stations[j],parts,m,
        run:m/300+Math.max(0,parts.length-1)*.35});
    }
  }
  const groups=legs.map(x=>[x]);
  for(const a of legs)for(const b of legs)if(a.to===b.from&&a.line!==b.line&&a.from!==b.to)groups.push([a,b]);
  const patterns=groups.map(trips=>({trips,from:trips[0].from,to:trips.at(-1).to,
    m:sum(trips,a=>a.m),run:sum(trips,a=>a.run)}));
  routesCache.set(r,patterns);
  return patterns;
}
function suspendedLines(r,u){
  return [...new Set(r.legs.filter(a=>a.bridge===u.closed).map(a=>a.line))];
}
export function timetable(r,u,suspended=suspendedLines(r,u)){
  return busPatterns(r).filter(p=>!p.trips.some(t=>suspended.includes(t.line)))
    .map(p=>({...p,wait:sum(p.trips,a=>u[a.line]/2)+(p.trips.length-1)*2}));
}
// All destinations reached via the same alighting stop share the final walk.
// Find the fastest ride to each such stop once per home, preserving tie order.
function fromHome(table,stops,speed){
  const best=new Map();
  for(const op of table){
    const m=stops[op.from][0];
    if(m>400)continue;
    const time=op.wait+op.run+m/speed;
    if(!best.has(op.to)||time<best.get(op.to).time)best.set(op.to,{op,time});
  }
  return table.filter(op=>best.get(op.to)?.op===op);
}
function selectBus(table,stops,i,j,speed){
  let best=null;
  for(const op of table){
    const first=stops[i][op.from],last=stops[j][op.to];
    const walk=first[0]+last[0];
    if (first[0]>400||last[0]>400)continue;
    const time=op.wait+op.run+walk/speed;
    if (!best||time<best.time)best={...op,time,walk,first,last};
  }
  return best;
}
export function journey(r,u,i,j,table=timetable(r,u)){
  const g=r.paths[u.closed];
  const speed=u.walkSpeed*1000/60;
  const school=!!r.bay[j],last=school?r.last[j]:null;
  const ped=g.ped[i][j],car=g.car[i][j];
  const bus=selectBus(table,g.stops,i,j,speed);
  const foot=ped[0]/speed;
  const delay=car[1]?(r.bridgeDelayMin?.[car[3]]??.75):0;
  const carWalk=car[4]??0;
  const auto=(car[0]-carWalk)/(r.carMetresPerMinute??20000/60)+carWalk/speed+delay+(last?last[0]/speed+3:5);
  // A transparent illustrative choice rule, not coefficients fitted to observed mode shares.
  const a=Math.exp(-foot/3), b=bus?Math.exp(-bus.time/3):0,
    c=Math.exp(-auto/3)*u.carBias*(school?.65:1),denom=a+b+c;
  return {ped,car,bus,foot,auto,carWalk,last,walkShare:a/denom,busShare:b/denom,carShare:c/denom};
}
const sat=1900*.85;
function port(id,way,layer,bus=0){
  return {id,way,layer,work:0,school:0,chain:0,external:0,bus,wave:0};
}
function capacity(b,u){
  // Each entry has its own green time. Each exit is the receiving end
  // of that four-lane corridor, before traffic meets the regional street.
  const from=b.way==='E'?'W':'E',to=b.way;
  const decks=[b.lower,b.upper];
  for(const d of decks){
    const upper=d===b.upper,connected=!upper||b.upperConnected;
    d.entranceLanes=upper?(b.upperLanes?.[from]??b.approachLanes):b.approachLanes;
    d.exitLanes=upper?(b.upperLanes?.[to]??b.approachLanes):b.approachLanes;
    d.deck=b.lanesPerDeck/2*sat;
    d.approach=connected?d.entranceLanes/2*sat:0;
    d.exit=connected?d.exitLanes/2*sat:0;
    d.signal=d.approach*u.green/100;
    d.cap=Math.min(d.deck,d.approach,d.signal,d.exit);
    d.limit=(upper?'上层':'下层')+(d.cap===d.signal?'进口信号':d.cap===d.exit?'接路出口':
      d.cap===d.approach?'接路进口':'桥面');
    d.vph=d.external+d.work+d.school+d.chain+d.bus*2;
    d.peak=4*(d.external*.28+d.wave)+d.bus*2;
    d.ratio=d.cap?d.peak/d.cap:0;
    d.queued=Math.max(0,(d.peak-d.cap)/4);
  }
  for(const k of ['external','work','school','chain','wave','bus','vph','peak'])b[k]=sum(decks,d=>d[k]);
  b.deck=b.lowerDeck=b.lower.deck;
  b.upperDeck=b.upper.deck;
  b.deckTotal=b.lowerDeck+b.upperDeck;
  b.approach=b.lower.approach;
  b.signal=b.lower.signal;
  // One shared downstream lane per direction at 50% effective green.
  // Preserve the observed split: unused capacity at one entry cannot
  // serve the other queue. Do not count regional spare capacity twice.
  b.exit=b.regionalCap=sat*.5/(u.through/100);
  b.before=Math.min(sat,sat*u.green/100,b.regionalCap);
  b.cap=b.regionalCap;
  b.limit='共享区域支路';
  b.bottleneck='regional';
  for(const d of decks){
    d.share=b.peak?d.peak/b.peak:0;
    if(d.share>0&&d.cap/d.share<b.cap){
      b.cap=d.cap/d.share;
      b.limit=d.limit;
      b.bottleneck=d.layer;
    }
  }
  if(!b.peak)b.cap=Math.min(b.cap,b.lower.cap+b.upper.cap);
  b.ratio=b.peak/b.cap;
  b.queued=Math.max(b.lower.queued+b.upper.queued,(b.peak-b.regionalCap)/4);
}
export function travel(r,u){
  const suspended=suspendedLines(r,u);
  const paths=r.paths[u.closed],table=timetable(r,u,suspended);
  const busy=u.schoolWave/100;
  const active=new Set(table.flatMap(p=>[p.from,p.to]));
  const legs=r.legs.flatMap((a,i)=>[false,true].map(reverse=>({
    line:a.line,i,reverse,from:reverse?a.end:a.start,to:reverse?a.start:a.end,
    passengers:0,wave:0,cap:u.busSeats*60/u[a.line],crowd:0
  })));
  const direction={};
  for(const bridge of r.roadBridges){
    if(bridge.id===u.closed)continue;
    const crossings=r.legs.filter(a=>a.bridge===bridge.id&&!suspended.includes(a.line));
    const lines=[...new Set(crossings.map(a=>a.line))];
    const bus=sum(crossings,a=>60/u[a.line]);
    for(const way of ['E','W'])direction[bridge.id+way]={
      ...bridge,way,lines,lower:port(bridge.id,way,'lower',bridge.upperConnected?0:bus),
      upper:port(bridge.id,way,'upper',bridge.upperConnected?bus:0)
    };
  }
  const bays={K1:{places:4,load:0},K2:{places:3,load:0}};
  const journeys={work:0,pupil:0,foot:0,transit:0,driver:0,paired:0,viaPark:0,
    rail:0,railWave:0,transfers:0,personMin:0};
  const access=[];
  function addCars(i,d,car,kind,n,wave){
    if (!car[1])return;
    const east=r.xy[car[2][0]][0]<r.xy[car[2].at(-1)][0];
    const row=direction[car[1]+(east?'E':'W')];
    if(!row)throw Error('Motor traffic cannot use the island bridge '+i+' '+d);
    const layer=car[3]||'lower'; // older path triples used the lower deck
    if(layer==='upper'&&!row.upperConnected)throw Error('Missing ramp connection '+car[1]);
    row[layer][kind]+=n;row[layer].wave+=n*wave;
  }
  function assign(i,d,n,school,rides){
    const j=journey(r,u,i,d,rides);
    const wave=school?busy:.28;
    const walk=n*j.walkShare,bus=n*j.busShare,car=n*j.carShare;
    journeys.foot+=walk;journeys.transit+=bus;journeys.driver+=car;
    journeys.personMin+=walk*j.foot+bus*(j.bus?.time||0)+car*j.auto;
    if(j.ped[1]==='T3')journeys.viaPark+=walk;
    if(j.bus && bus>0){
      journeys.transfers+=bus*(j.bus.trips.length-1);
      for(const trip of j.bus.trips)for(const l of trip.parts){
        const row=legs[2*l.i+(l.reverse?1:0)];
        row.passengers+=bus;row.wave+=bus*wave;
      }
    }
    if(school){
      const cars=car/1.25;
      const stop=r.bay[d];bays[stop].load+=cars;
      addCars(i,d,j.car,'school',cars,wave);
      return cars;
    }
    addCars(i,d,j.car,'work',car/1.15,wave);
    return 0;
  }
  const jobs=Object.entries(r.work);
  for(const [i,type,units] of r.homes){
    const rides=fromHome(table,paths.stops[i],u.walkSpeed*1000/60);
    const people=units*u[type],work=people*u.workers/100*.72,pupils=people*u.pupils/100*.95;
    const toStop=Object.entries(paths.stops[i]).filter(([s])=>active.has(s)).sort((a,b)=>a[1][0]-b[1][0])[0];
    access.push({i,units,m:toStop[1][0],nearest:toStop[0]});
    journeys.work+=work;journeys.pupil+=pupils;
    const escort={K1:0,K2:0};
    for(const [d,prop] of Object.entries(r.schools)){
      escort[r.bay[d]]+=assign(i,d,pupils*prop,true,rides);
    }
    const linked=escort.K1+escort.K2;
    if(linked>work+.0001)throw Error('送学司机超过上班人数，请检查情景');
    journeys.paired+=linked;journeys.driver+=linked;
    // These drivers are taken out of direct home-to-work trips. They continue
    // from the drop-off bay, never making a fictitious second departure at home.
    for(const [d,prop] of jobs){
      const direct=(work-linked)*prop;
      assign(i,d,direct,false,rides);
      for(const [bay,cars]of Object.entries(escort)){
        addCars(bay,d,paths.car[bay][d],'chain',cars*prop,busy);
      }
      if(d==='T1'){journeys.rail+=work*prop;journeys.railWave+=(direct*.28+linked*prop*busy)}
    }
  }
  for(const o of legs)o.crowd=o.wave/(o.cap/4);
  const running=new Set(table.flatMap(p=>p.trips.map(t=>t.line)));
  const hotByLine={};
  for(const leg of legs){
    if(running.has(leg.line)&&(!hotByLine[leg.line]||leg.crowd>hotByLine[leg.line].crowd))
      hotByLine[leg.line]=leg;
  }
  const hot=Object.values(hotByLine).sort((a,b)=>b.crowd-a.crowd)[0];
  for(const [k,o] of Object.entries(bays)){
    o.arrivals=o.load*busy;
    o.capacity=o.places*900/u.dwell*.85;
    o.extra=Math.max(0,o.arrivals-o.capacity);
    o.limit=o.capacity/Math.max(.00001,o.load);
  }
  // Background through traffic is outside the 600-household assignment.
  for(const {id:b} of r.roadBridges)for(const way of ['E','W']){
    const link=u.closed===b?r.roadBridges.find(other=>other.id!==b).id:b;
    const row=direction[link+way];
    const external=u.traffic*((b==='T2')===(way==='W')?1:.65);
    const direct=row.upperConnected?external*u.through/100:0;
    row.upper.external+=direct;
    row.lower.external+=external-direct;
  }
  const bridges=Object.values(direction);
  for(const b of bridges)capacity(b,u);
  const worst=bridges.slice().sort((a,b)=>b.ratio-a.ratio)[0];
  const worstPort=bridges.flatMap(b=>[b.lower,b.upper]).sort((a,b)=>b.ratio-a.ratio)[0];
  const avgStop=sum(access,x=>x.units*x.m)/600;
  const far=access.slice().sort((a,b)=>b.m-a.m)[0];
  const coverage=sum(access.filter(x=>x.m<=400),x=>x.units);
  return {journeys,hot,hotByLine,legs,closed:u.closed,suspended,bridges,worst,worstPort,bays,access,avgStop,far,coverage};
}
