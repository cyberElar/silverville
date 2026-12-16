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
export function timetable(r,u){
  const closed=u.closed==='T2'?'U1':u.closed==='T5'?'U3':'';
  return busPatterns(r).filter(p=>!p.trips.some(t=>t.line===closed))
    .map(p=>({...p,wait:sum(p.trips,a=>u[a.line]/2)+(p.trips.length-1)*2}));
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
  const auto=car[0]/(20*1000/60)+(car[1]?.75:0)+(last?last[0]/speed+3:5);
  // A transparent illustrative choice rule, not coefficients fitted to observed mode shares.
  const a=Math.exp(-foot/3), b=bus?Math.exp(-bus.time/3):0,
    c=Math.exp(-auto/3)*u.carBias*(school?.65:1),denom=a+b+c;
  return {ped,car,bus,foot,auto,last,walkShare:a/denom,busShare:b/denom,carShare:c/denom};
}
export function travel(r,u){
  const paths=r.paths[u.closed],table=timetable(r,u);
  const busy=u.schoolWave/100;
  const active=new Set(table.flatMap(p=>[p.from,p.to]));
  const legs=r.legs.flatMap((a,i)=>[false,true].map(reverse=>({
    line:a.line,i,reverse,from:reverse?a.end:a.start,to:reverse?a.start:a.end,
    passengers:0,wave:0,cap:u.busSeats*60/u[a.line],crowd:0
  })));
  const direction={};
  for(const id of ['T2','T5'])for(const way of ['E','W'])direction[id+way]={
    id,way,work:0,school:0,chain:0,external:0,bus:id===u.closed?0:60/u[id==='T2'?'U1':'U3'],wave:0
  };
  const bays={K1:{places:4,load:0},K2:{places:3,load:0}};
  const journeys={work:0,pupil:0,foot:0,transit:0,driver:0,paired:0,viaPark:0,
    rail:0,railWave:0,transfers:0,personMin:0};
  const access=[];
  function addCars(i,d,car,kind,n,wave){
    if (!car[1])return;
    const east=r.xy[car[2][0]][0]<380;
    const row=direction[car[1]+(east?'E':'W')];
    if(!row)throw Error('Motor traffic cannot use the island bridge '+i+' '+d);
    row[kind]+=n;row.wave+=n*wave;
  }
  function assign(i,d,n,school){
    const j=journey(r,u,i,d,table);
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
  for(const [i,type,units] of r.homes){
    const people=units*u[type],work=people*u.workers/100*.72,pupils=people*u.pupils/100*.95;
    const toStop=Object.entries(paths.stops[i]).filter(([s])=>active.has(s)).sort((a,b)=>a[1][0]-b[1][0])[0];
    access.push({i,units,m:toStop[1][0],nearest:toStop[0]});
    journeys.work+=work;journeys.pupil+=pupils;
    const escort={K1:0,K2:0};
    for(const [d,prop] of Object.entries(r.schools)){
      escort[r.bay[d]]+=assign(i,d,pupils*prop,true);
    }
    const linked=escort.K1+escort.K2;
    if(linked>work+.0001)throw Error('送学司机超过上班人数，请检查情景');
    journeys.paired+=linked;journeys.driver+=linked;
    // These drivers are taken out of direct home-to-work trips. They continue
    // from the drop-off bay, never making a fictitious second departure at home.
    for(const [d,prop] of Object.entries(r.work)){
      const direct=(work-linked)*prop;
      assign(i,d,direct,false);
      for(const [bay,cars]of Object.entries(escort)){
        addCars(bay,d,paths.car[bay][d],'chain',cars*prop,busy);
      }
      if(d==='T1'){journeys.rail+=work*prop;journeys.railWave+=(direct*.28+linked*prop*busy)}
    }
  }
  for(const o of legs)o.crowd=o.wave/(o.cap/4);
  const hot=legs.slice().sort((a,b)=>b.crowd-a.crowd)[0];
  for(const [k,o] of Object.entries(bays)){
    o.arrivals=o.load*busy;
    o.capacity=o.places*900/u.dwell*.85;
    o.extra=Math.max(0,o.arrivals-o.capacity);
    o.limit=o.capacity/Math.max(.00001,o.load);
  }
  // Background through traffic is outside the 600-household assignment.
  for(const b of ['T2','T5'])for(const way of ['E','W']){
    const link=u.closed===b?(b==='T2'?'T5':'T2'):b;
    direction[link+way].external+=u.traffic*((b==='T2')===(way==='W')?1:.65);
  }
  const bridges=Object.values(direction).filter(b=>b.id!==u.closed);
  for(const b of bridges){
    b.vph=b.external+b.work+b.school+b.chain+b.bus*2;
    b.peak=(b.external*.28+b.wave+b.bus*2/4)*4;
    const sat=1900*.85;
    b.deck=2*sat;
    b.signal=2*sat*u.green/100;
    b.exit=sat*.5/(u.through/100);
    b.cap=Math.min(b.deck,b.signal,b.exit);
    b.before=Math.min(sat,sat*u.green/100,b.exit);
    b.ratio=b.peak/b.cap;
    b.queued=Math.max(0,(b.peak-b.cap)/4);
    b.limit=b.exit<b.signal?'下游单车道直行出口':'桥头信号放行';
  }
  const worst=bridges.slice().sort((a,b)=>b.ratio-a.ratio)[0];
  const avgStop=sum(access,x=>x.units*x.m)/600;
  const far=access.slice().sort((a,b)=>b.m-a.m)[0];
  const coverage=sum(access.filter(x=>x.m<=400),x=>x.units);
  return {journeys,hot,legs,bridges,worst,bays,access,avgStop,far,coverage};
}
