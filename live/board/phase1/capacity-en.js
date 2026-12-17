import {scenarios, rainBudget} from './living.mjs';
import {power, sum} from './power.mjs';
import {journey} from './travel.mjs';

const formats = [0,1,2].map(maximumFractionDigits =>
  new Intl.NumberFormat('en-US', {maximumFractionDigits}));
const n = (value, digits=0) => formats[digits].format(value);
const pct = value => n(value*100,1)+'%';
const hour = h => String(h).padStart(2,'0')+':00';
const escape = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const homeType = {D:'Detached', R:'Row house', A:'Apartment'};
const crossings = {T2:'T2 north bridge', T5:'T5 south bridge', T3:'T3 island footpaths'};
const direction = b => b.id+(b.way==='E'?' eastbound':' westbound');
const stop = {
  W1:'Northwest homes', W2:'Station West', T1:'Rail station', A5:'East Bank apartments',
  C4:'Hospital East', C1:'City Hall Street', SE:'Southeast homes', W3:'Southwest junction',
  M:'Main Street West', W4:'West Bank gardens', W5:'West campus', S1:'Elementary & middle schools',
  S3:'High school', EE:'East Bank homes'
};
const scenarioNames = {
  base:'Base case', growth:'More residents', storm:'Storm & closures', exchange:'Mutual aid',
  rush:'Heavy traffic', calm:'Low renewables & E3 outage', storage:'Shared battery',
  hospital:'Hospital backup', shift:'Pre-cooling', trade:'Power exchange', safe:'Split battery & pre-cooling',
  custom:'Custom settings'
};

const patchAttr = patch => `data-en-patch="${escape(JSON.stringify(patch))}"`;
const button = (text,patch,attrs='') =>
  `<button type="button" ${patchAttr(patch)} ${attrs}>${text}</button>`;
const controls = (...items) => `<div class="actions">${items.join('')}</div>`;
const presets = (current,...keys) => controls(...keys.map(preset =>
  button(scenarioNames[preset],{preset},`aria-pressed="${preset===current}"`)));
const edit = (group,title) => button(title,{edit:group});
const go = (tab,label) => button(label,{tab});
const title = (heading,body,...buttons) => `<div class="title"><div><h1>${heading}</h1><p>${body}</p></div>${controls(...buttons)}</div>`;
const panel = (heading,body) => `<div class="panel"><h2>${heading}</h2>${body}</div>`;
const note = text => `<p class="note">${text}</p>`;
const call = (heading,body,warn=false) => `<div class="call${warn?' warn':''}"><h3>${heading}</h3><p>${body}</p></div>`;
const stat = (label,value) => `<div class="stat"><span>${label}</span><strong>${value}</strong></div>`;
const mark = (value,warn) => `<b class="${warn?'bad':'good'}">${value}</b>`;
const figures = rows => `<div class="quarter">${rows.map(([label,value,caption]) =>
  `<div><small>${label}</small><strong class="digit">${value}</strong><span class="note">${caption}</span></div>`).join('')}</div>`;
const table = (heads,rows) => `<div class="table"><table><thead><tr>${heads.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead>
  <tbody>${rows.map(row=>`<tr>${row.map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const source = (s,label) => `<a href="${escape(s.url)}" target="_blank" rel="noopener noreferrer">${label}</a>`;
const meter = (text,used,limit,unit) => `<div class="bar">
  <div class="rain-controls">${text}${mark(`${n(used,1)} / ${n(limit,1)} ${unit}`,used>limit)}</div>
  <div class="meter"><i style="width:${Math.min(100,100*used/Math.max(.001,limit))}%;background:${used>limit?'var(--red)':'var(--teal)'}"></i></div></div>`;

// Both the board and the route network use the same north-up plan coordinates.
const line = (points,color,width,dash='') => `<polyline points="${points.join(' ')}" fill="none"
  stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="${dash}"/>`;
const polygon = (points,fill) => `<polygon points="${points.join(' ')}" fill="${fill}"/>`;
const dot = ([x,y],color,radius=9) => `<circle cx="${x}" cy="${y}" r="${radius}" fill="${color}" stroke="white" stroke-width="3"/>`;
const label = (x,y,text,size=19) => `<text x="${x}" y="${y}" text-anchor="middle" font-size="${size}" font-weight="700"
  fill="#123f40" stroke="#fbfffb" stroke-width="5" paint-order="stroke">${escape(text)}</text>`;
function geography(plan) {
  const colors = {river:'#9fd4e4',park:'#a2cfa5',field:'#b9d7a0',reserve:'#cde3bc'};
  return plan.zones.filter(z=>colors[z.key]).map(z=>z.lines.map(pts=>polygon(pts,colors[z.key])).join('')).join('')+
    plan.zones.filter(z=>z.key==='trail').map(z=>z.lines.map(pts=>line(pts,'#fffdf1',z.width)).join('')).join('')+
    plan.streets.map(s=>line(s.points,s.kind==='path'?'#ad7941':s.kind==='track'?'#879998':'#b3c4c3',s.width)).join('')+
    plan.zones.filter(z=>z.key==='bridge').map(z=>z.lines.map(pts=>polygon(pts,z.id==='T3'?'#b5793b':'#829b9d')).join('')).join('')+
    plan.blocks.map(b=>{
      const fill = b.key==='A'?'#28796e':b.units?'#fffdf3':b.key==='E2'?'#7099b2':'#f2c675';
      return `<rect transform="translate(${b.x} ${b.y}) rotate(${-b.a*180/Math.PI})" x="${-b.w/2}" y="${-b.d/2}"
        width="${b.w}" height="${b.d}" fill="${fill}" stroke="#547674" stroke-width=".7"/>`;
    }).join('');
}
function map(plan,u,overlay,alt) {
  const closed = plan.bridges.find(b=>b.id===u.closed);
  const cross = closed ? `<path transform="translate(${closed.x} ${closed.y})" d="M-10 -10L10 10M-10 10L10 -10" stroke="#b83b22" stroke-width="6"/>` : '';
  return `<div class="map"><svg role="img" aria-label="${escape(alt)}" viewBox="0 0 ${plan.width} ${plan.height}">
    ${geography(plan)}${overlay}${cross}${label(728,38,'N ↑')}</svg></div>`;
}

function overview({plan,u,stats,scenario}) {
  const {land:l,electric:e,goods:g,roads:t} = stats;
  const count = sum(l.homes,h=>h.count);
  const worst = t.worst;
  const smallest = l.homes.reduce((a,b)=>a.per<b.per?a:b);
  const mapLabels = [[132,140,'West Bank'],[623,140,'East Bank'],[380,163,'T2'],[380,346,'T5'],
    [380,253,'Car-free island'],[247,411,'Schools'],[507,78,'Energy'],[590,526,'Solar arrays']];
  const row = (tab,name,value,body) => `<div class="row"><div class="lead"><h3>${value}</h3><p>${body}</p></div>${go(tab,name)}</div>`;
  return title(`Can ${n(count)} homes support ${n(l.pop,1)} residents?`,
    'Two students shared the work. We use three professional perspectives to explain one plan, from the paper map to the 3D model.',
    edit(0,'Change occupancy'),go('cases','Real projects'))+
    `<div class="layout"><figure>${map(plan,u,mapLabels.map(p=>label(...p)).join(''),'Silverville with two road bridges and a pedestrian island')}
      <figcaption>North is up. T3W and T3E link the public island to both banks on foot. Cars and buses cross at T2 or T5.</figcaption>
      ${controls(button('Walk from A03 to City Hall',{tab:'transport',origin:'A03',dest:'C1',vehicle:'walk'}),go('water','Follow the river'))}
    </figure><div>${panel('Where does the plan come under pressure?',
      row('power','Power',e.worst.missing>.001?`${n(e.worst.missing,1)} kW short at ${hour(e.worst.h)}`:'All hourly loads served',
        `${n(e.total.spill/1000,2)} MWh goes unused today. Can we shift cooling to midday?`)+
      row('transport','Travel',`${direction(worst)} at ${pct(worst.ratio)} of capacity`,
        `K1 expects ${n(t.bays.K1.arrivals)} cars in 15 minutes and can handle about ${n(t.bays.K1.capacity)}. Which queue grows first?`)+
      row('living','Housing',`${homeType[smallest.key]} &middot; ${n(smallest.per,1)} m² per person`,
        `This is the smallest average. Our target is ${n(u.goal,1)} m². Are there enough school places?`)+
      row('trade','Trade',`${n(g.need/1000,2)} tonnes of food per day`,
        `Fresh supplies cover ${n(g.freshDays,1)} days without deliveries. Who could keep the cold chain running?`))}
      ${call('Try a different day','Each preset starts from the base assumptions. A storm closes T2, cuts deliveries and interrupts G1 in the evening.')}
      ${presets(scenario,'base','growth','storm','exchange')}</div></div>`+
    `<section>${figures(l.homes.map(h=>[homeType[h.key],n(h.count)+' homes',`${n(u[h.key],2)} people per home`])
      .concat([['Estimated population',n(l.pop,1),`${n(l.pupils,1)} school-age residents`]]))}</section>`;
}

function tripMap({plan,r,u,origin,dest},trip,mode) {
  const draw = (ids,color,dash='') => {
    const points = ids.map(i=>r.xy[i]);
    return line(points,'#fff',10)+line(points,color,5.5,dash);
  };
  const walk = ids => draw(ids,'#086752','6 7');
  let overlay;
  if(mode==='bus') {
    const b = trip.bus;
    overlay = b.trips.flatMap(ride=>ride.parts.map(p=>draw(r.legs[p.i].pts,'#1f539e'))).join('')+
      walk(b.first[2])+walk(b.last[2])+
      b.trips.flatMap(ride=>[ride.from,ride.to]).map(k=>dot(r.stations[k].slice(1),'#1f539e',6)).join('');
  } else if(mode==='car') {
    overlay = draw(trip.car[2],'#aa4727')+(trip.last?walk(trip.last[2]):'');
  } else overlay = draw(trip.ped[2],'#00664e');
  const start = r.xy[trip.ped[2][0]], end = r.xy[trip.ped[2].at(-1)];
  const pin = ([x,y],id,below) => label(Math.min(plan.width-38,Math.max(38,x)),
    Math.min(plan.height-8,Math.max(22,y+(below?33:-17))),id,22);
  overlay += dot(start,'#005345')+dot(end,'#c74320')+
    pin(start,origin,start[1]>end[1])+pin(end,dest,start[1]<=end[1]);
  return map(plan,u,overlay,`${mode} route from ${origin} to ${dest}`);
}

function transport(state) {
  const {plan,r,u,stats,origin,dest,vehicle,scenario,sources} = state;
  const t = stats.roads, trip = journey(r,u,origin,dest), b = trip.bus;
  const mode = vehicle==='bus'&&!b?'walk':vehicle;
  const routes = [
    ['walk','Walk',trip.foot,`${n(trip.ped[0])} m via ${crossings[trip.ped[1]]||'local streets'}`],
    ['bus','Bus',b?.time,b?`${n(b.walk)} m on foot, ${n(b.wait,1)} min waiting and transferring, ${n(b.run,1)} min riding`:
      'No active connection with a walk of 400 m or less at each end.'],
    ['car','Car',trip.auto,`${n(trip.car[0])} m via ${crossings[trip.car[1]]||'local streets'}${trip.last?`, then walk ${n(trip.last[0])} m from ${r.bay[dest]}`:', including parking time'}`]
  ];
  const fastest = Math.min(...routes.map(row=>row[2]??Infinity));
  const select = (key,name,value,options) => `<label>${name}<select data-en-select="${key}">
    ${options.map(([id,text])=>`<option value="${escape(id)}" ${id===value?'selected':''}>${escape(id)} · ${escape(text)}</option>`).join('')}</select></label>`;
  const homes = r.homes.map(([id,type])=>[id,homeType[type]]).sort(([a],[b])=>a.localeCompare(b));
  const destinations = Object.keys(r.facilities).filter(id=>!id.startsWith('K'))
    .map(id=>[id,plan.blocks.find(b=>b.id===id)?.en||'Destination']);
  const caption = {walk:'Follow the green walking route.',bus:'Blue shows the bus ride. Dashed green lines show walking.',
    car:'Brown shows the drive. School trips end with a walk from the drop-off bay.'};
  const w = t.worst, hot = t.hot;
  return title('Which route gets you there first?',
    `${n(t.journeys.work)} workers and ${n(t.journeys.pupil)} pupils travel in the morning peak. About ${n(t.journeys.paired)} drivers continue to work after school drop-off.`,
    edit(1,'Traffic & schedules'),button('Export traffic',{file:'transport'}))+
    `<div class="splitControls">${select('origin','Home',origin,homes)}${select('dest','To',dest,destinations)}
      ${routes.map(([vehicle,name,time])=>button(name,{vehicle},`aria-pressed="${mode===vehicle}" ${time==null?'disabled':''}`)).join('')}
    </div><div class="layout"><figure>${tripMap(state,trip,mode)}
      <figcaption>${caption[mode]} Green marks the start and orange the destination. Only pedestrians can cross the island via T3W and T3E.</figcaption></figure>
      <div>${panel('Door-to-door estimates',routes.map(([id,name,time,desc])=>
        `<div class="row"><div class="lead"><h3>${name}${time===fastest?' · fastest':''}</h3><p>${desc}</p></div>
          <b>${time==null?'—':n(time,1)+' min'}</b></div>`).join(''))}
      ${b?call('Bus itinerary',b.trips.map(x=>`${x.line} · ${stop[x.from]} → ${stop[x.to]}`).join('<br>Transfer to ')):''}
      ${u.closed==='open'?'':call(`${crossings[u.closed]} closed`,`${u.closed==='T2'?'U1':'U3'} is suspended. Through traffic shifts to the remaining road bridge.`,true)}
      ${note(`${n(t.coverage)} of ${n(sum(stats.land.homes,h=>h.count))} homes have an active stop within a 400 m walk. Average distance is ${n(t.avgStop)} m.`)}
      ${presets(scenario,'base','rush','storm')}</div></div>
    <section>${panel('Can the junction clear the peak queue?',table(
      ['Direction','Peak rate / h','Two lanes / h','Four lanes / h','Capacity used','Queue in 15 min'],
      t.bridges.map(x=>[direction(x),n(x.peak),n(x.before),n(x.cap),mark(pct(x.ratio),x.ratio>1),n(x.queued,1)])))}
      ${note(`Rates use passenger-car equivalents. For ${direction(w)}, the deck allows ${n(w.deck)} per hour, the signal ${n(w.signal)} and the exit ${n(w.exit)}. The lowest limit applies. We scale the busiest 15 minutes to an hourly rate. See the ${source(sources[5],'FHWA method')}.`)}
    </section><div class="pair river-checks">
      ${panel('School drop-off in 15 minutes',Object.entries(t.bays).map(([id,bay])=>meter(`${id} · ${bay.places} bays`,bay.arrivals,bay.capacity,'cars')).join('')+
        note(`If arrivals exceed capacity, could grades start at different times? Each car stays for ${n(u.dwell,1)} seconds.`))}
      ${panel('Busiest bus segment',stat(`${hot.line} · ${stop[hot.from]} → ${stop[hot.to]}`,pct(hot.crowd))+
        note(`${n(hot.wave,1)} riders for ${n(hot.cap/4,1)} places in 15 minutes. This assumes evenly spaced departures. Journey times exclude extra delays from queues.`))}
    </div>`;
}

const bands = [
  ['nuclear','Nuclear','#4075a6'],['wind','Wind','#358b7b'],['pv','Solar','#e1a339'],['gas','Gas','#956647']
];
function chart(e,h) {
  const step = Math.max(100,Math.ceil(Math.max(...e.rows.map(a=>Math.max(a.available+a.gas,a.need)))/400)*100);
  const x = i=>65+i*27, y = v=>277-60*v/step;
  let art = `<rect x="${x(h)-13}" y="15" width="26" height="267" fill="#dbeee7"/>`;
  for(let i=0;i<=4;i++) {
    const height = y(step*i);
    art += line([[50,height],[700,height]],'#c8d9d4',1)+
      `<text x="45" y="${height+5}" text-anchor="end">${n(step*i)}</text>`;
  }
  for(const a of e.rows) {
    const px = x(a.h);
    let top = 0;
    for(const [key,,color] of bands) {
      art += `<rect x="${px-9}" y="${y(top+a[key])}" width="18" height="${y(top)-y(top+a[key])}" fill="${color}"/>`;
      top += a[key];
    }
    if(a.missing>.001) art += `<rect x="${px-10}" y="${y(a.need)}" width="20" height="${Math.max(2,y(a.serving)-y(a.need))}" fill="#cc5137"/>`;
    if(a.h%3===0||a.h===23) art += `<text x="${px}" y="301" text-anchor="middle">${hour(a.h)}</text>`;
  }
  const curve = key => e.rows.map(a=>[x(a.h),y(a[key])]);
  art += line(curve('need'),'white',6)+line(curve('need'),'#123f40',3.4)+
    line(curve('serving'),'#8a2038',2,'5 5')+dot([x(h),y(e.rows[h].need)],'#123f40',6);
  return `<svg viewBox="0 0 720 312" fill="#456561" font-size="14" role="img" aria-label="Hourly power supply and demand in kilowatts">
    <text x="12" y="18">kW</text>${art}${e.rows.map(a=>
      `<rect ${patchAttr({selected:a.h})} x="${x(a.h)-13.5}" y="10" width="27" height="280" fill="transparent">
        <title>${hour(a.h)} · ${n(a.need,1)} kW needed · ${n(a.missing,1)} kW short</title></rect>`).join('')}</svg>`;
}

function ledger(a,u) {
  const pair = (v,w) => `${n(v,1)} / ${n(w,1)} kW`;
  const outage = a.h>=18 && a.h<22 && u.fault!=='none';
  return panel(hour(a.h)+' · one-hour balance',
    stat('Demand / served',pair(a.need,a.serving))+
    stat('Wind, solar & nuclear',n(a.available,1)+' kW')+
    stat('Gas dispatched',n(a.gas,1)+' kW')+
    stat('Charge / discharge',pair(a.charge,a.discharge+a.hospital))+
    stat('Export / import',pair(a.sell,a.buy))+
    stat('Unused power',n(a.spill,1)+' kW')+
    stat('Unmet demand',mark(n(a.missing,1)+' kW',a.missing>.001))+
    note(`The hospital draws ${n(a.hospital,1)} kW from its battery. At the end of this hour, the city has ${n(a.soc,1)} kWh stored and the hospital has ${n(a.reserve,1)} kWh.`)+
    (outage||a.feederGap>.001?call(outage?(u.fault==='grid'?'G1 outage':'E3 offline'):'G1 at its limit',
      a.feederGap>.001?`The network cannot deliver ${n(a.feederGap,1)} kW of demand even with more generation.`:'Check how much backup is available.',true):''));
}

function electricity({plan,stats,u,scenario}) {
  const e = stats.electric;
  const legend = [...bands,['need','Demand (solid)','#123f40'],['serving','Served (dashed)','#8a2038'],['missing','Shortfall','#cc5137']];
  const trials = [
    ['No measures',{battery:0,move:0,deal:false}],
    ['Pre-cool only',{battery:0,move:100,deal:false}],
    ['Shared battery only',{battery:600,batteryRate:300,protect:0,move:0,deal:false}],
    ['Exchange only',{battery:0,move:0,deal:true}],
    ['Split battery & pre-cooling',{battery:800,batteryRate:300,protect:35,move:100,deal:false}],
    ['Current settings',null]
  ].map(([name,mods])=>{
    const p = mods?power(plan,stats.land.pop,{...u,...mods}):e;
    return [name,n(p.at19.missing,1),n(p.total.missing,1),n(p.total.spill,1),n(p.total.buy,1),n(p.backupHours,1)];
  });
  return title(e.worst.missing>.001?`Largest shortfall of ${n(e.worst.missing,1)} kW at ${hour(e.worst.h)}`:'Demand is met in all 24 hours',
    'Can midday solar power cover the evening peak? Select a column or drag the slider to inspect one hour.',
    edit(2,'Generation & batteries'),button('Export hourly data',{file:'power'}))+
    `<div class="layout wide"><figure><div class="chart">
      <div data-en-plot></div><div class="legend">${legend.map(([,name,color])=>`<span><i style="background:${color}"></i>${name}</span>`).join('')}</div>
      <div class="timeline"><label>Hour</label><input data-en-hour type="range" min="0" max="23" step="1" aria-label="Hour of day"><output class="time" data-en-time></output></div>
    </div><figcaption>Bars show available wind, solar and nuclear power plus gas dispatched. Delivered power includes battery discharge and imports.</figcaption>
    ${presets(scenario,'base','shift','storage','safe','hospital','trade','calm')}</figure>
    <div data-en-ledger></div></div>
    <section>${figures([
      ['Daily demand',n(e.total.need/1000,2)+' MWh',`Peak of ${n(e.peak.need)} kW at ${hour(e.peak.h)}`],
      ['Unused energy',n(e.total.spill/1000,2)+' MWh','After charging and exports'],
      ['Shortfall from 18:00 to 22:00',n(e.evening,1)+' kWh',`${n(e.total.missing,1)} kWh over the full day`],
      ['Hospital backup',n(e.backupHours,1)+' h',e.unsupported>0?`${n(e.unsupported,1)} kW below the required power`:`At a critical load of ${n(u.critical,1)} kW`]
    ])}</section>
    <section>${panel('Which change helps under the same weather and occupancy?',
      table(['Measure','19:00 gap (kW)','Daily gap (kWh)','Unused (kWh)','Imported (kWh)','Hospital (h)'],trials))}
      ${note('Pre-cooling moves up to 100 kW from each of two evening hours to midday. The shared battery holds 600 kWh. The split option reserves 35% of 800 kWh for the hospital. Both use a 300 kW inverter. Preset buttons above reset other assumptions to the base case.')}
    </section><div class="pair river-checks">
      ${panel('Can the battery deliver enough power?',
        stat('Shared',`${n(e.spare,1)} kWh / ${n(e.sharedKW,1)} kW`)+
        stat('Hospital only',`${n(e.ring,1)} kWh / ${n(e.protectedKW,1)} kW`)+
        note('The shared battery starts empty. The hospital reserve starts full and can switch to an isolated circuit during a G1 outage. Round-trip efficiency is 90%.'))}
      ${panel('What limits supply?',
        stat('Ground / rooftop solar',`${n(e.ground,1)} / ${n(e.roof,1)} kWp`)+
        stat('G1 / intercity link',`${n(u.g1)} / ${n(u.tie)} kW`)+
        note(`We shifted ${n(e.shift,1)} kW from each of the hours starting at 18:00 and 19:00 to noon and 13:00. This one-day test cannot establish year-round reliability.`)+
        controls(go('cases','Compare real projects'),go('trade','Test an exchange')))}
    </div>`;
}

function living({stats,u,scenario,sources}) {
  const {land:l,goods:g} = stats;
  return title(`${n(l.per,1)} m² per person on average. Who has less?`,
    `The team chose a target of ${n(u.goal,1)} m² per person. Floor area comes from building footprints, floor counts and the assumed usable share.`,
    edit(0,'Homes & schools'),edit(3,'Food & water'))+
    figures(l.homes.map(h=>[homeType[h.key]+' · '+n(h.count)+' homes',mark(n(h.per,1)+' m²',!h.pass),
      `Per person at ${n(u[h.key],2)} people per home`]).concat([['Public island park',n(l.park,1)+' m²','Per person, excluding sports fields']]))+
    `<div class="pair">
      ${panel('How many people fit in one home?',table(['Type','Floors','Usable share','Area / home','People at target'],
        l.homes.map(h=>[homeType[h.key],h.floor,n(h.key==='A'?u.flat:u.net,1)+'%',n(h.perHome,1)+' m²',h.limit]))+
        note('These averages can hide crowded households. Try higher occupancy and check school demand.')+presets(scenario,'base','growth'))}
      ${panel('Will every pupil have a place?',l.seats.map((s,i)=>meter(
        s.id+' · '+['Elementary','Middle','High school'][i],s.need,s.capacity,'places')).join('')+
        note(`P6 remains open grassland. Before expanding a school, check actual enrolment and unused classrooms. The reserve provides ${n(l.reserve,1)} m² per person.`))}
    </div><div class="pair">
      ${panel('How long would food last?',stat('Dry / fresh food per day',`${n(g.dry,1)} / ${n(g.fresh,1)} kg`)+
        stat('Dry / fresh stock',`${n(g.grainDays,1)} / ${n(g.freshDays,1)} days`)+
        meter('Proposed storage at B1',g.storage,g.room,'m²')+
        note(`We assume ${n(g.loads)} deliveries of up to two tonnes each per day from outside the district. Refrigeration and storage space still need checks.`)+
        controls(go('trade','Check backup deliveries')))}
      ${panel('What if the normal water supply stops?',
        stat('Emergency water stored',n(u.safeWater,1)+' m³')+stat('Emergency demand',n(g.emergency,2)+' m³/day')+
        call(`${n(g.waterBackup,1)} days of emergency water`,`We use ${source(sources[4],'WHO guidance')} of 15 L per person per day for emergencies. Daily household use normally assumes ${n(u.water,1)} L per person.`)+
        controls(go('water','Check treatment capacity'),button('Try a storm',{preset:'storm'})))}
    </div>`;
}

function riverMap(plan) {
  const {water,gardens,shade,fittings} = plan.ecology;
  const points = water.map(({id,x,y})=>{
    const yText = id==='W0'?17:y;
    const right = id==='W1';
    return line([[x,y],[right?465:296,yText]],'#175e80',2)+dot([x,y],'#175e80',7)+
      label(right?524:244,yText+5,{W0:'W0 · upstream',W1:'W1 · test',W2:'W2 · south'}[id]);
  }).join('');
  const rain = gardens.map(g=>polygon(g.points,'#00735d')+
    label(g.x+(g.x<plan.seam?-42:42),g.y+5,g.id)).join('');
  const names = plan.blocks.filter(b=>['B3','E3'].includes(b.id)).map(b=>label(b.x,b.y+5,b.id)).join('');
  const bridges = plan.bridges.filter(b=>b.access==='walk').map(b=>
    label(b.x+(b.x<plan.seam?-44:44),b.y+4,b.id)).join('');
  return `<figure class="river-map"><svg role="img" viewBox="175 -14 410 600" aria-label="River flowing south from W0 past W1, the pedestrian island and both rain gardens to W2">
    ${geography(plan)}
    ${shade.map(([x,y,r])=>`<circle cx="${x}" cy="${y}" r="${r}" fill="#48865a"/>`).join('')}
    ${fittings.map(f=>polygon(f.points,f.kind==='seat'?'#974718':'#536875')).join('')}
    ${points}${rain}${names}${bridges}${label(380,240,'Foot traffic only')}
    ${label(380,483,'Flow ↓')}${label(380,88,'↓')}
    </svg><figcaption>North is up. Blue dots mark proposed checks. W0 points beyond the board. RG1 and RG2 are proposed rain gardens near the south bridge.</figcaption></figure>`;
}
function water({plan,stats,u,scenario,sources}) {
  const g = stats.goods, rain = g.rain;
  const storm = rainBudget(plan,scenarios.storm.mods.rain);
  const scale = Math.max(1,rain.storageLimit,g.runoff,storm.runoff);
  const bar = (name,v,kind) => `<div class="rain-bar ${kind}"><div>${name}<strong>${n(v,1)} m³</strong></div>
    <div class="meter"><i style="width:${100*v/scale}%"></i></div></div>`;
  const steps = [
    ['W0','Could we draw water upstream?','Investigate a source north of our industrial area. Check upstream pollution, dry-season flow, downstream needs and permits before taking water.'],
    ['W1','What changes after rain?','Sample below the industrial site and compare turbidity and conductivity with upstream readings. If readings change sharply, contain suspect runoff and alert downstream users.'],
    ['T3','How do people reach the island?','Both banks have public paths. T3W and T3E carry pedestrians only. Vegetation and local stone protection help limit bank erosion.'],
    ['W2','Who needs warning downstream?','Confirm that the southern city shares this tributary. Agree on release times, water tests and emergency notices before discharging.']
  ];
  const overflow = rain.minimumUnstored;
  return title('How much water can we safely take and release?',
    'The river flows south. We still need field surveys for the intake, treatment works and drainage routes.',
    edit(3,'Water use & rainfall'),go('trade','Downstream talks'))+
    `<div class="river-layout">${riverMap(plan)}
      <ol class="river-steps">${steps.map(([id,q,a])=>`<li><span>${id}</span><div><h3>${q}</h3><p>${a}</p></div></li>`).join('')}</ol>
      ${panel('Could two rain gardens hold the extra runoff?',
        '<div class="rain-controls"><b>Rainfall only</b>'+controls(...[30,60].map(rain=>button(rain+' mm',{rain},'aria-pressed="'+(u.rain===rain)+'"')))+'</div>'+
        bar(`Extra runoff from ${n(u.rain,2)} mm of rain`,g.runoff,'rain-in')+
        bar('RG1 + RG2 maximum storage',rain.storageLimit,'rain-limit')+
        call(overflow>0?`At least ${n(overflow,1)} m³ needs another route`:g.runoff?'The volume fits if both gardens start empty':'No extra runoff in this event',
          'We assume no drainage or infiltration during the storm. Verify slopes and inlets first. Collect polluted road runoff and industrial drainage separately.',overflow>0)+
        note(`Bridge widening adds ${n(plan.addedPavement,1)} m² of paving on land. Runoff coefficients rise from 0.25 to 0.90. We still need to measure the actual flow at W2.`)+
        note(`The gardens cover ${n(rain.gardenArea,1)} m². At ${pct(rain.effectiveShare)} usable area and ${n(rain.runoffDepth,2)} m depth, they hold up to ${n(rain.storageLimit,1)} m³. The ${scenarios.storm.mods.rain} mm storm adds ${n(storm.runoff,1)} m³.`)+
        presets(scenario,'base','storm'))}
    </div>
    <div class="pair river-checks">
      ${panel('Daily demand and proposed treatment capacity',
        meter('Treated water',g.water,u.waterPlant,'m³/day')+
        meter('Wastewater',g.waste,u.sewage,'m³/day')+
        note(`Households use ${n(g.domestic,1)} m³/day. Public buildings add 20%. We assume 80% returns as wastewater. Raw water availability, treatment losses and leakage remain unknown.`))}
      ${panel('Does E3 need a riverfront site?',
        `<p>The ${source(sources[6],'eVinci microreactor concept')} uses no river water for cooling. We still need to check flood risk and construction drainage. Could an inland site protect the riverbank?</p>`+
        call('Keep the water budgets separate','A rain garden can slow suitable runoff. Drinking water requires treatment and testing. Wastewater needs a separate treatment system.'))}
    </div>`;
}

const partners = [
  ['Central lake','Shared monitoring','Share rainfall and release times. Which monitoring stations cover our tributary?'],
  ['Southeast valley','Downstream warning','Report unusual runoff before a release. Where are your intakes, and when does the flood peak arrive?'],
  ['Northwest hills','Power exchange','Offer midday surplus. Is there a working connection, and how much power could you send in the evening?'],
  ['Southwest district','Food supply','Offer B1 as a distribution point. What food, daily tonnage and delivery times could you confirm?'],
  ['Southern estuary','Alternative deliveries','Share road closures. Which detours, unloading slots and refrigerated vehicles are available?']
];
function trade({stats,r,u,partner,scenario}) {
  const {electric:e,goods:g,roads:t} = stats;
  const [place,topic,question] = partners[partner];
  const {west,east,backup} = r.paths[u.closed].freight;
  const gap = g.dryGap+g.freshGap;
  return title('What could Silverville offer a neighbour?',
    'All quantities are citywide limits shared across partners. No city has signed a supply agreement.',
    edit(4,'Set exchange limits'),button('Save draft',{file:'proposal'}))+
    `<div class="pair">
      ${panel('Choose a partner for discussion',
        controls(...partners.map(([name],i)=>button(name,{partner:i},`aria-pressed="${i===partner}"`)))+
        call(`${place} · ${topic}`,question)+
        note('We use map positions as working names. Selecting a partner changes the questions. We still need to verify transport links, grid connections and shared waterways.')+
        controls(button(u.deal?'Remove trial agreement':'Test an agreement',{deal:!u.deal},'class="primary"'),button('Export exchange',{file:'trade'})))}
      ${panel(u.deal?'Trial agreement enabled':'No exchange in this run',
        stat('Peak export potential',`${n(e.best.offer,1)} kW at ${hour(e.best.h)}`)+
        stat('Peak import request',n(Math.max(...e.rows.map(a=>a.inlet)),1)+' kW')+
        stat('Energy sent / received',`${n(e.total.sell,1)} / ${n(e.total.buy,1)} kWh`)+
        stat('Replacement deliveries',n(g.accepted,1)+' kg/day')+
        note(`The proposed link allows ${n(u.tie)} kW. We could export from 09:00 until 16:00 and import from 18:00 until 22:00. Local critical services take priority.`))}
    </div><div class="pair">
      ${panel('What if deliveries stop?',
        stat('Daily loss / still needed',`${n(g.lost,1)} / ${n(g.residual,1)} kg`)+
        call(gap>0?`${n(gap,1)} kg short after ${u.roadDays} days`:g.lost?'Supplies cover the disruption':'Regular deliveries continue',
          (gap>0?`We lack ${n(g.dryGap,1)} kg of dry food and ${n(g.freshGap,1)} kg of fresh food. `:'')+
          `After covering local needs and setting aside ${u.stockFloor} days of dry food, we could offer up to ${n(g.aid,1)} kg of dry stock.`,gap>0)+
        presets(scenario,'base','storm','exchange')+controls(edit(3,'Change delivery losses')))}
      ${panel('Can each bank receive its own supplies?',
        table(['On-board route','Distance','Purpose'],[
          ['North gate → B1',n(west[0])+' m','West Bank'],
          ['East gate → M03',n(east[0])+' m','East Bank'],
          ['East gate → B1',n(backup[0])+' m','Backup via '+backup[1]]
        ])+note(`A detour adds no food. Confirm the cold chain and unloading space. Rail commuters also need about ${n(Math.ceil(t.journeys.railWave))} seats in the busiest 15 minutes. Ask the operator about spare capacity.`)+
        controls(go('transport','Check the bridges'),go('water','Review downstream risks')))}
    </div>`;
}

const projects = {
  storage:['Kapolei, Hawaii','How long can a battery run?','185 MW / 565 MWh',
    'Hawaiian Electric lists the Kapolei battery on Oʻahu. Its energy rating divided by its power rating gives about 3.05 hours at full output. Operating limits affect actual duration.',
    'Compare the evening power gap in kW with the full-day energy gap in kWh. Can the battery charge before the peak?'],
  shift:['Austin, Texas','Can cooling wait?','Ice and chilled water',
    'Austin Energy makes ice or chills water at night. Stored cooling reduces the need to run large chillers during the hot afternoon.',
    'Try cooling the shopping district at midday when solar output is high. Does moving demand create a new peak?'],
  hospital:['Fremont, California','Which services stay on?','3 fire stations · about 4–6 hours',
    'The California Energy Commission reports that solar carports, batteries and controls supplied backup power at three fire stations. The duration depends on the equipment in use.',
    'Reserve both energy and inverter capacity for C4 hospital. How long can its critical equipment run if G1 fails?'],
  trade:['Burlington, Vermont','What does a contract guarantee?','10 years · about 10,600 MWh/year',
    'Burlington Electric announced a hydropower agreement with Relevate Power. It specifies expected annual energy, renewable energy credits and capacity.',
    'An annual total leaves evening delivery uncertain. Agree on hourly limits, delivery points and notice if either city must cut supply.']
};
function cases({sources}) {
  return title('Four real projects, four questions for Silverville',
    'Each trial restores the base population and weather, then applies one local proposal. The real projects provide ideas. We choose the trial settings.')+
    `<div class="pair">${sources.filter(s=>projects[s.preset]).map(s=>{
      const [place,q,spec,story,apply] = projects[s.preset];
      return `<article class="case"><h3>${place}</h3><h2>${q}</h2><div class="digit">${spec}</div><p>${story}</p>
        ${call('Try it in Silverville',apply)}
        ${controls(source(s,'Original source'),button('Test '+scenarioNames[s.preset].toLowerCase(),
          {tab:'power',selected:19,preset:s.preset},'class="primary"'))}</article>`;
    }).join('')}</div>
    <section>${panel('Sources and scope',sources.map((s,i)=>
      `<p class="source">${i+1}. ${source(s,escape(s.cite))}</p>`).join(''))}
      ${note('The model runs offline. Opening the original sources requires an internet connection. Local assumptions still need measurements and confirmation from neighbouring cities.')}
    </section>`;
}

const views = {overview,transport,power:electricity,living,water,trade,cases};
const style = `<style>
  .capacity-en .layout>div,.capacity-en .panel,.capacity-en .pair>div{min-width:0}
  .capacity-en .pair>.panel+.panel{margin-top:0}
  .capacity-en .layout.wide{grid-template-columns:minmax(0,1.95fr) minmax(370px,1fr)}
  .capacity-en .map{background:#e5efe6}
  .capacity-en .chart [data-en-patch]{cursor:pointer}
  .capacity-en .stat strong{font-size:18px;flex-shrink:0}
  .capacity-en .stat{padding:8px 0}
  .capacity-en .stat+.note,.capacity-en figcaption+.actions,.capacity-en .actions+.actions{margin-top:12px}
  .capacity-en .river-map svg{max-height:725px}
  .capacity-en .river-map text{font-size:15px}
  .capacity-en .case .digit{font-size:24px}
  .capacity-en .title>div:first-child{flex:1 1 580px}
  .capacity-en .title p{max-width:88ch}
  .capacity-en .timeline input{min-width:0}
  .capacity-en .splitControls label{display:flex;align-items:center}
  .capacity-en .splitControls select{margin-left:10px}
  @media(min-width:1200px) and (max-height:820px){
    .capacity-en .layout{grid-template-columns:minmax(0,1.16fr) minmax(0,1fr)}
    .capacity-en .layout.wide{grid-template-columns:minmax(0,1.8fr) minmax(360px,1fr)}
    .capacity-en .title{margin-bottom:14px}
    .capacity-en .row{padding:9px 0}
    .capacity-en .call{padding:11px 15px;margin:12px 0}
    .capacity-en .river-map svg{max-height:610px}
  }
</style>`;

// Keep the range element in place while the host re-renders on every input.
// The detached view and its handlers become collectible when the host switches language.
const powerViews = new WeakMap();
export function renderEnglish({plan,r,sources,u,stats,tab,origin,dest,vehicle,selected,partner,scenario,actions}) {
  const main = document.querySelector('main');
  let root = main.querySelector('.capacity-en');
  const previous = powerViews.get(root);
  const powerKey = tab==='power'?JSON.stringify([u,scenario]):null;
  if(!previous || previous.plan!==plan || previous.key!==powerKey) {
    const focusKey = main.contains(document.activeElement)?document.activeElement.dataset.enSelect:null;
    const state = {plan,r,sources,u,stats,tab,origin,dest,vehicle,selected,partner,scenario};
    main.innerHTML = `<div class="capacity-en" lang="en">${style}${views[tab](state)}</div>`;
    root = main.firstElementChild;
    if(tab==='power') powerViews.set(root,{plan,key:powerKey});
    if(focusKey) root.querySelector(`[data-en-select="${focusKey}"]`)?.focus({preventScroll:true});
  }
  if(tab==='power') {
    const range = root.querySelector('[data-en-hour]');
    range.value = selected;
    range.setAttribute('aria-valuetext',hour(selected));
    root.querySelector('[data-en-time]').textContent = hour(selected);
    root.querySelector('[data-en-plot]').innerHTML = chart(stats.electric,selected);
    root.querySelector('[data-en-ledger]').innerHTML = ledger(stats.electric.rows[selected],u);
    range.oninput = () => actions({selected:range.valueAsNumber});
  }
  root.onclick = event => {
    const target = event.target.closest('[data-en-patch]');
    if(target) actions(JSON.parse(target.dataset.enPatch));
  };
  root.onchange = event => {
    const key = event.target.dataset.enSelect;
    if(key) actions({[key]:event.target.value});
  };
}
