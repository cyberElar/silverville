export const headings=['Households and schools','Morning peak','Power and outages','Food, water and drainage','Proposed regional agreement'];
export const titles={overview:'Overview',transport:'Daily travel',power:'Hourly power',living:'Homes & essentials',water:'River & water',trade:'Neighbors',cases:'City cases'};

// B2 is both a category and one address. Read the shares actually used by travel().
export function officeAllocation(plan,work) {
  const offices=plan.blocks.filter(b=>b.key==='B2' && Object.hasOwn(work,b.id));
  return {count:offices.length,share:offices.reduce((total,b)=>total+work[b.id],0)};
}

// Both levels stay on the plan, including when testing a whole-bridge disruption.
export function bridgeUse(r,en=false) {
  const {lanesPerDeck,totalLanes}=r.roadBridges[0];
  return en
    ? `T2 and T5 each have ${lanesPerDeck} lanes per deck (${lanesPerDeck/2} each way), ${totalLanes} per bridge. Through traffic and buses use the upper decks (U1 on T2, U3 on T5). Four straight ramps meet city streets on the board. Local traffic on the lower deck turns left or right at each riverside T-junction. Junctions and exits limit throughput.`
    : `T2、T5 每层 ${lanesPerDeck} 车道（每方向 ${lanesPerDeck/2} 条），每桥共 ${totalLanes} 条。上层接四条板内直坡，供直行车辆和跨河公交使用（U1 走 T2，U3 走 T5）。下层服务本地车流，在桥头丁字路口左转或右转接滨河路。实际通行量受路口放行和出口限制。`;
}

export function deckControls(deck,routeLayer,en=false) {
  const labels=en?['Upper · through & buses','Lower · local turns']:['上层 · 直行与公交','下层 · 滨河转向'];
  const hint=deck==='upper'
    ? (en?'Gold dots mark the four street connections at ground level.':'金色圆点标出四条引道的地面接路点。')
    : (en?'Teal marks the lower deck between riverside T-junctions.':'青色标出两端滨河路丁字路口之间的下层通道。');
  const route=routeLayer?(en?`Selected trip uses the ${layerName(routeLayer,true).toLowerCase()} deck.`:`当前路线走${layerName(routeLayer)}。`):'';
  return `<div class="deck-controls"><div class="actions" role="group" aria-label="${en?'Highlight a deck':'高亮桥层'}">${['upper','lower'].map((id,i)=>
    `<button data-deck="${id}" aria-pressed="${id===deck}">${labels[i]}</button>`).join('')}</div>
    <p class="note">${hint} <b>${route}</b></p></div>`;
}

export function tripLayer(r,trip,mode) {
  if(mode==='car')return trip.car[3];
  if(mode==='bus')return trip.bus.trips.flatMap(ride=>ride.parts).map(p=>r.legs[p.i].layer).find(Boolean);
  return ['T2','T5'].includes(trip.ped[1])?'lower':'';
}

// Frontage walks end at a ground connection. Distances are rounded to 0.1 m
// and map coordinates to 0.01 mm, so compare with a small rounding allowance.
export function carSegments(plan,r,trip) {
  const ids=trip.car[2];
  if(!trip.carWalk)return {drive:ids,access:[]};
  let metres=0;
  for(let i=1;i<ids.length;i++){
    const [x,y]=r.xy[ids[i]], [u,v]=r.xy[ids[i-1]];
    metres+=Math.hypot(x-u,y-v)*plan.scale/1000;
    if(Math.abs(metres-trip.carWalk)<.1)return {drive:ids.slice(i),access:ids.slice(0,i+1)};
  }
  throw Error('Missing frontage walk endpoint');
}

export function homeWalk(r,t,id) {
  const paths=Object.values(r.paths[t.closed].car[id]);
  return paths[0][4]??0;
}

export function tripLabel(plan,[x,y],id,below) {
  const margin=8+id.length*8;
  const top=y-18,bottom=y+33;
  const positions=below?[bottom,top]:[top,bottom];
  const inside=positions.filter(v=>v>=24&&v<=plan.height-10);
  const baseline=inside.find(v=>plan.approaches.every(a=>{
    const [foot,level]=a.points.at(-1);
    return Math.abs(v-8-level)>a.width/2+14||Math.abs(x-plan.seam)>Math.abs(foot-plan.seam)+margin;
  }))??inside[0];
  return [Math.min(plan.width-margin,Math.max(margin,x)),baseline,id,22];
}

// Keep both paths legible where the trip and highlighted deck overlap.
export function tripOverlay(plan,r,deck,routeLayer,route) {
  const roads=deckOverlay(plan,r,deck);
  return routeLayer&&deck!==routeLayer?route+`<g opacity=".56">${roads}</g>`:roads+route;
}

// Map and profiles read the same ordered XYZ samples. Do not smooth away the end tangents.
export function deckOverlay(plan,r,deck='upper') {
  const line=(points,color,width,dash='')=>`<polyline points="${points.map(([x,y])=>x+','+y).join(' ')}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linejoin="round" stroke-dasharray="${dash}"/>`;
  const upper=deck==='upper';
  return plan.bridges.filter(b=>b.lanes).map(b=>{
    const segments=plan.approaches.filter(a=>a.bridge===b.id);
    const paint=upper?'#efb751':'#19857e',edge=upper?'#854b13':'#07544f';
    const lanes=(points,width)=>line(points,edge,width)+line(points,paint,width-1.6)+
      line(points,edge,b.laneWidth*2+.4,'4 3')+line(points,paint,b.laneWidth*2-.6)+line(points,edge,.75);
    if(!upper){
      const {lowerEnds}=r.roadBridges.find(bridge=>bridge.id===b.id);
      const turns=lowerEnds.map(([x,y])=>
        `<path data-junction="${b.id}" transform="translate(${x} ${y})" d="M0 -17V17M-5 -12L0 -17L5 -12M-5 12L0 17L5 12" stroke="${edge}" stroke-width="3" fill="none"/>`).join('');
      return `<g data-crossing="${b.id}">${lanes(lowerEnds,b.lanes*b.laneWidth)}${turns}</g>`;
    }
    const body=segments.map(a=>lanes(a.points,a.width)).join('')+
      lanes([[b.x-b.w/2,b.y],[b.x+b.w/2,b.y]],b.d);
    const ends=segments.map(a=>{
      const [x,y]=a.points.at(-1);
      return `<circle data-landing="${a.id}" cx="${x}" cy="${y}" r="7" fill="${paint}" stroke="${edge}" stroke-width="2"><title>${a.id} · ${x}, ${y} mm · z = 0</title></circle>`;
    }).join('');
    return `<g data-crossing="${b.id}">${body}${ends}</g>`;
  }).join('');
}

// The same one-fold strip is used four times. Keep paper length distinct from its footprint.
function rampDimensions({points:[top,fold,foot]}) {
  const flat=Math.abs(top[0]-fold[0]),run=Math.abs(fold[0]-foot[0]);
  const rise=fold[2]-foot[2],slope=Math.hypot(run,rise);
  return {flat,run,grade:100*rise/run,slope,length:flat+slope};
}

export function approachProfiles(plan,en=false) {
  const a=plan.approaches[0],{flat,run,grade,length}=rampDimensions(a);
  const profiles=plan.bridges.filter(b=>b.lanes).map(b=>{
    const [west,east]=['W','E'].map(side=>plan.approaches.find(a=>a.id===b.id+side));
    const x=v=>16+(v-west.points[2][0])*408/(east.points[2][0]-west.points[2][0]);
    const y=z=>76-z/b.h*40;
    const top=[...west.points.slice().reverse(),...east.points].map(([v,,z])=>[x(v),y(z)]);
    const left=x(b.x-b.w/2),right=x(b.x+b.w/2);
    return `<svg viewBox="0 0 440 104" role="img" aria-label="${b.id} ${en?'upper deck and two ramps':'上层桥面与两侧引道'}">
      <path d="M16 76H424" stroke="#a1b9b0" stroke-width="2"/>
      <path d="M${left} 36V76H${right}V36" stroke="#a1b9b0" fill="#e5efed"/>
      <polyline points="${top.join(' ')}" fill="none" stroke="#af630a" stroke-width="4" stroke-linejoin="round"/>
      ${[west,east].map(r=>`<circle cx="${x(r.points[1][0])}" cy="36" r="4" fill="#854b13"/>`).join('')}
      <text x="16" y="22">${west.id}</text><text x="424" y="22" text-anchor="end">${east.id}</text>
      <text x="220" y="22" text-anchor="middle">${b.id}</text>
      <text x="16" y="99">0</text><text x="424" y="99" text-anchor="end">0</text>
      <text x="220" y="62" text-anchor="middle">${b.h} mm</text>
    </svg>`;
  }).join('');
  const dims=`${length.toFixed(1)} × ${a.width} mm`;
  return `<div class="approach-profiles">${profiles}</div><p class="note">${en?
    `West to east, height exaggerated. Cut four identical ${dims} strips. Each extends ${flat} mm level over the riverside road. Fold once at the dot. The ${grade.toFixed(0)}% slope runs ${run} mm horizontally to street level. One pad under the last ${a.padSize[0]} mm of each level section keeps the road clear.`:
    `图左为西，纵向放大。四条引道同样裁成 ${dims}，从桥端平挑 ${flat} mm 越过滨河路，在圆点处折一次，按 ${grade.toFixed(0)}% 直坡下降，水平投影 ${run} mm。四个底垫放在各段平挑末端的最后 ${a.padSize[0]} mm 下方，避开滨河路。`}</p>`;
}
export function layerName(layer,en=false) {
  return layer==='upper'?(en?'Upper':'上层'):layer==='lower'?(en?'Lower':'下层'):'';
}
export function busCrossing(r,ride,en=false) {
  const leg=ride.parts.map(p=>r.legs[p.i]).find(l=>l.bridge);
  return leg?' · '+leg.bridge+' '+layerName(leg.layer,en):'';
}
export function bottleneck(b,en=false) {
  if(!en)return b.limit;
  if(b.bottleneck==='regional')return 'Shared street';
  const d=b[b.bottleneck];
  return layerName(d.layer,true)+' · '+(d.cap===d.signal?'entry signal':d.cap===d.exit?'exit':d.cap===d.approach?'entrance':'deck');
}

// A deck's entry limit is directional. Both flows share one regional exit.
export function deckTable(t,table,n,pct,en=false) {
  const headers=en?['Direction','Deck','Peak / h','Share','Buses / h','Entry signal / h','Deck limit / h','Used']:
    ['方向','桥层','高峰折小时','流量占比','公交班次/时','进口信号上限','本层上限','负荷率'];
  return table(headers,t.bridges.flatMap(b=>[b.lower,b.upper].map(d=>[
    b.id+' '+(en?b.way:b.way==='E'?'向东':'向西'),layerName(d.layer,en),n(d.peak),pct(d.share),n(d.bus,1),n(d.signal),n(d.cap),pct(d.ratio)
  ])));
}

export function bridgeRows(plan,r,t,en=false) {
  return [
    en ? ['Bridge','Decks','Lanes per deck','Lanes per direction per deck','Total lanes per bridge','Lower approach lanes','Scenario status','Upper west ramp','Upper east ramp','Upper route between ground connections (m)','Upper bus route','Lower access']
       : ['车桥','层数','每层车道','每层每方向车道','每桥总车道','下层接路双向车道','情景状态','上层西引道','上层东引道','上层两接地点间路程（m）','上层公交线路','下层接路'],
    ...r.roadBridges.map(b=>[b.id,b.levels,b.lanesPerDeck,b.lanesPerDeck/2,b.totalLanes,b.approachLanes,
      b.id===t.closed?(en?'Disrupted':'情景中断'):(en?'Open':'通行'),b.id+'W',b.id+'E',b.upperLengthM,
      r.lines.filter(([id])=>r.legs.some(l=>l.line===id&&l.bridge===b.id)).map(([id])=>id).join(' / '),
      en?'Left or right at riverside T-junctions':'两侧丁字路口转入滨河路']),
    [en?'Deck use and access limits':'分层与接路限制',bridgeUse(r,en)],
    [],
    en ? ['Lower deck','West T-junction X (mm)','West Y (mm)','East T-junction X (mm)','East Y (mm)']
       : ['下层桥面','西岸丁字路口 X（mm）','西岸 Y（mm）','东岸丁字路口 X（mm）','东岸 Y（mm）'],
    ...r.roadBridges.map(b=>[b.id,...b.lowerEnds.flat()]),
    [],
    en ? ['Upper ramp','Bridge','Lanes','Width (mm)','Bridge X (mm)','Bridge Y (mm)','Bridge Z (mm)','Street X (mm)','Street Y (mm)','Street Z (mm)','Plan length (m)','Fold X (mm)','Fold Y (mm)','Fold Z (mm)','Flat length (mm)','Slope run (mm)','Grade (%)','Slope paper (mm)','Total paper length (mm)']
       : ['上层引道','车桥','双向车道','宽度（mm）','桥端 X（mm）','桥端 Y（mm）','桥端 Z（mm）','接路 X（mm）','接路 Y（mm）','接路 Z（mm）','平面长度（m）','折线 X（mm）','折线 Y（mm）','折线 Z（mm）','平挑（mm）','坡段投影（mm）','坡度（%）','斜坡纸长（mm）','展开总长（mm）'],
    ...plan.approaches.map(a=>{
      const {flat,run,grade,slope,length}=rampDimensions(a);
      return [a.id,a.bridge,a.lanes,a.width,...a.points[0],...a.points[2],(flat+run)*plan.scale/1000,
        ...a.points[1],flat,run,grade,slope,length];
    }),
    [],
    en ? ['Bridge','Direction','Deck','Entrance lanes','Exit lanes','Buses/h','Peak (PCE/h)','Peak share','Deck (PCE/h)','Entrance (PCE/h)','Signal (PCE/h)','Exit (PCE/h)','Deck limit (PCE/h)','Utilization','Queue after 15 min (PCE)']
       : ['车桥','方向','桥层','进口双向车道','出口双向车道','公交班次/时','高峰折小时（当量小客车/时）','流量占比','桥面（当量小客车/时）','进口（当量小客车/时）','信号（当量小客车/时）','出口（当量小客车/时）','本层上限（当量小客车/时）','负荷率','15 分钟积车（当量小客车）'],
    ...t.bridges.flatMap(b=>[b.lower,b.upper].map(d=>[b.id,b.way,layerName(d.layer,en),d.entranceLanes,d.exitLanes,d.bus,d.peak,d.share,d.deck,d.approach,d.signal,d.exit,d.cap,d.ratio,d.queued])),
    [],
    en ? ['Bridge','Direction','Shared street (PCE/h)','Combined limit at current split (PCE/h)','Bottleneck']
       : ['车桥','方向','共享区域支路（当量小客车/时）','当前分流下的合计上限（当量小客车/时）','瓶颈'],
    ...t.bridges.map(b=>[b.id,b.way,b.regionalCap,b.cap,bottleneck(b,en)]),
    [],
    en?['Bus stop ID','Lines','X (mm)','Y (mm)']:['公交站点编号','线路','X（mm）','Y（mm）'],
    ...Object.entries(r.stations).map(([id,[,x,y]])=>[id,r.lines.filter(([,stops])=>stops.includes(id)).map(([line])=>line).join(' / '),x,y]),
    [],
    en?['School drop-off','Spaces','X (mm)','Y (mm)']:['校外落客点','车位数','X（mm）','Y（mm）'],
    ...plan.bays.map(b=>[b.id,b.places,b.x,b.y])
  ];
}

export function farmLabels(plan) {
  return plan.farms.map(({id,points})=>{
    const center=axis=>{
      const a=points.map(p=>p[axis]);
      return (Math.min(...a)+Math.max(...a))/2;
    };
    return [center(0),center(1)+6,id];
  });
}

export function landRows(plan,{land,goods,electric},en=false) {
  const {rain}=goods;
  const {x,y}=electric.nuclearSite;
  const checks=en ? {W0:'Investigate an upstream public water source beyond the north boundary',W1:'Proposed water check below the northern industrial zone',W2:'Joint water quality checks proposed at the southern boundary downstream of E3'}
                  : {W0:'北界外上游公共供水调查方向',W1:'北部工业区下游拟监测点',W2:'南界拟与邻城联测水质，含 E3 下游'};
  return [
    en ? ['Land use','Location','Area (m²)','Area (ha)'] : ['土地用途','位置','面积（m²）','面积（公顷）'],
    ...plan.farms.map(f=>[f.id,f.id==='F1'?(en?'Northwest, upstream':'西北上游'):(en?'Northeast, upstream':'东北上游'),f.areaM2,f.areaM2/10000]),
    ['F1 + F2',en?'Upstream farmland including field work areas':'上游农地，含田间作业面',land.farmArea,land.farmArea/10000],
    [en?'Food budget':'食物预算',en?'Yield unverified. All food is budgeted as external purchases.':'产量待核实，食物仍按全部区外采购估算。'],
    [],
    en ? ['Site','Role','Board X (mm)','Board Y (mm)'] : ['点位','用途','图上 X（mm）','图上 Y（mm）'],
    ['E3',en?'Southeast, downstream. Conceptual microreactor site':'东南下游微型核电概念选址',x,y],
    ...plan.ecology.water.map(w=>[w.id,checks[w.id],w.x,w.y]),
    [],
    en ? ['Runoff accounting','Area (m²)','Runoff (m³)'] : ['雨洪口径','面积（m²）','径流（m³）'],
    [en?'Additional land paving, net increase':'陆上新增硬化，径流增量',plan.addedPavement,goods.runoff],
    [en?'Upper decks, gross runoff managed separately':'两桥上层，单列径流总量，不计入陆上增量',rain.upperDeckArea,rain.upperDeckRunoff],
    [en?'Four ramps, horizontal projection and gross runoff':'四条引道，水平投影及单列径流总量',rain.rampArea,rain.rampRunoff]
  ];
}
export const scenariosEN={base:'Phase one',growth:'More residents',storm:'Storm & disruption',exchange:'Mutual aid',rush:'More through traffic',calm:'Low wind & sun',storage:'Shared battery',hospital:'Hospital reserve',shift:'Pre-cooling',trade:'Trial agreement',safe:'Split storage',custom:'Custom'};
export const phaseFields={
  D:'Residents per detached home',R:'Residents per townhouse',A:'Residents per apartment',floors:'Low-rise floors',
  net:'Usable low-rise area (%)',flat:'Usable apartment area (%)',goal:'Area goal (m² per person)',
  workers:'Workers (%)',pupils:'Students (%)',seats1:'S1 primary places',seats2:'S2 middle school places',seats3:'S3 high school places',
  closed:'Bridge disruption scenario',traffic:'Peak direction through traffic (cars/h per bridge)',green:'Effective green time (%)',through:'Through share of external cars and shared exit (%)',
  walkSpeed:'Walking speed (km/h)',carBias:'Car preference factor',busSeats:'Places per bus',U1:'U1 headway (min)',U2:'U2 headway (min)',U3:'U3 headway (min)',
  schoolWave:'Arrivals in busiest 15 min (%)',dwell:'Drop-off time (s)',fixed:'Base kW per home at 19:00',personLoad:'Extra kW per resident at 19:00',
  business:'Non-residential kW at 19:00',nuclear:'E3 local share (kW)',gas:'E4 maximum output (kW)',wind:'Average turbine output (%)',
  cover:'Solar panel land coverage (%)',sun:'Sunlight multiplier (%)',g1:'G1 throughput (kW)',move:'Shift from each of 18:00 and 19:00 (kW)',
  battery:'Usable storage (kWh)',batteryRate:'Inverter power (kW)',protect:'Hospital share (%)',critical:'Critical hospital load (kW)',fault:'Outage from 18:00 to 22:00',
  dry:'Dry food (kg/person/day)',fresh:'Fresh food (kg/person/day)',grainStock:'Dry food stock (t)',coldStock:'Fresh food stock (t)',stockFloor:'Dry food reserve (days)',
  delivery:'Regular deliveries disrupted (%)',roadDays:'Days of disruption',water:'Water (L/person/day)',safeWater:'Emergency clean water (m³)',
  waterPlant:'Water supply (m³/day)',sewage:'Sewage treatment (m³/day)',rain:'Rain per storm (mm)',deal:'Test a trial agreement',
  tie:'Two-way line limit (kW)',neighborTake:'Neighbors can accept (kW)',neighborSupply:'Neighbors can supply (kW)',backupFood:'Alternative deliveries (t/day)'
};
export const options={open:'Both open',T2:'North bridge disrupted',T5:'South bridge disrupted',none:'Normal',grid:'G1 offline',nuclear:'E3 offline'};
