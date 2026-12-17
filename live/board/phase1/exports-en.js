import {bridgeRows,landRows,layerName,homeWalk} from './capacity-lang.js';

// Keep the CSV column order, units and precision aligned with capacity.js save().
const fields = {
  D:'Occupancy per detached home (people)',
  R:'Occupancy per row house (people)',
  A:'Occupancy per apartment (people)',
  floors:'Floors in detached and row houses',
  net:'Usable share of low-rise floor area (%)',
  flat:'Usable share of apartment floor area (%)',
  goal:'Target usable area (m²/person)',
  workers:'Employed residents (%)',
  pupils:'School-age residents (%)',
  seats1:'S1 elementary school places',
  seats2:'S2 middle school places',
  seats3:'S3 high school places',

  closed:'Road bridge status',
  traffic:'External traffic per bridge in the main direction (vehicles/h)',
  green:'Effective green time at the bridge junction (%)',
  through:'Through share for external traffic and the shared exit (%)',
  walkSpeed:'Walking speed (km/h)',
  carBias:'Car preference multiplier',
  busSeats:'Available places per bus',
  U1:'U1 departure interval (min)',
  U2:'U2 departure interval (min)',
  U3:'U3 departure interval (min)',
  schoolWave:'School arrivals in the busiest 15 minutes (%)',
  dwell:'Time per car in a drop-off bay (s)',

  fixed:'Base household load at 19:00 (kW/home)',
  personLoad:'Additional residential load at 19:00 (kW/person)',
  business:'Non-residential load at 19:00 (kW)',
  nuclear:'E3 nuclear power allocated to the district (kW)',
  gas:'E4 gas dispatch limit (kW)',
  wind:'Average wind output as a share of rated power (%)',
  cover:'Ground area covered by solar panels (%)',
  sun:'Solar output profile multiplier (%)',
  g1:'G1 transfer limit (kW)',
  move:'Requested load shift from each of 18:00 and 19:00 (kW)',
  battery:'Total usable battery energy (kWh)',
  batteryRate:'Total inverter power (kW)',
  protect:'Hospital share of battery energy and inverter power (%)',
  critical:'Hospital critical load (kW)',
  fault:'Disruption from 18:00 until 22:00',

  dry:'Dry food demand (kg/person/day)',
  fresh:'Fresh food demand (kg/person/day)',
  grainStock:'Dry food stock (tonnes)',
  coldStock:'Usable fresh food stock (tonnes)',
  stockFloor:'Target dry food reserve (days)',
  delivery:'Regular deliveries disrupted (%)',
  roadDays:'Duration of road disruption (days)',
  water:'Household water demand (L/person/day)',
  safeWater:'Emergency drinking water stock (m³)',
  waterPlant:'Proposed drinking water treatment capacity (m³/day)',
  sewage:'Proposed wastewater treatment capacity (m³/day)',
  rain:'Rainfall per event (mm)',

  deal:'Simulate an unsigned agreement',
  tie:'Assumed intercity link limit in either direction (kW)',
  neighborTake:'Assumed limit on power neighbours can receive (kW)',
  neighborSupply:'Assumed limit on power neighbours can supply (kW)',
  backupFood:'Assumed replacement delivery limit (tonnes/day)'
};
const values = {
  closed:{open:'Both road bridges open', T2:'North bridge T2 disrupted on both decks', T5:'South bridge T5 disrupted on both decks'},
  fault:{none:'None', grid:'G1 outage', nuclear:'E3 maintenance'},
  deal:{true:'Yes', false:'No'}
};
const scenarios = {
  base:'Base case', growth:'More residents', storm:'Storm and disruption', exchange:'Mutual aid',
  rush:'Heavy traffic', calm:'Low renewables and E3 outage', storage:'Shared battery',
  hospital:'Hospital backup', shift:'Pre-cooling', trade:'Power exchange',
  safe:'Split battery and pre-cooling', custom:'Custom settings'
};
const stops = {
  W1:'Northwest offices', W2:'Station West', T1:'Rail station bus stop', A5:'East Bank apartments',
  C4:'Hospital East', C1:'City Hall Street', SE:'Southeast homes', W3:'Southwest junction',
  M:'Main Street West', W4:'West Bank gardens', W5:'West campus', S1:'Elementary and middle schools',
  S3:'High school', EE:'East Bank homes'
};
const bridges = {T2:'North bridge T2', T5:'South bridge T5'};
const station = id => `${id} - ${stops[id]}`;
const hour = h => String(h).padStart(2,'0')+':00';
const status = u => u.deal?'Simulated agreement (unsigned)':'No agreement simulated';
const csvCell = v => '"'+(typeof v==='number'?Number(v.toFixed(5)):String(v).replaceAll('"','""'))+'"';

function transportRows(t,r) {
  const {suspended} = t;
  return [
    ['Bridge and direction','Morning traffic (passenger car equivalents/h)','Peak rate (passenger car equivalents/h)',
      'Two-lane baseline (passenger car equivalents/h)','Combined capacity with junction limits (passenger car equivalents/h)',
      'Peak rate / capacity (ratio)','Estimated queue after 15 min (passenger car equivalents)'],
    ...t.bridges.map(b=>[bridges[b.id]+(b.way==='E'?' eastbound':' westbound'),
      b.vph,b.peak,b.before,b.cap,b.ratio,b.queued]),
    [],
    ['Bus line','From stop','To stop','Passengers in the morning peak hour',
      'Passengers in the busiest 15 min','Available places in 15 min','River crossing','Bus deck'],
    ...t.legs.map(b=>[b.line,station(b.from),station(b.to),b.passengers,b.wave,suspended.includes(b.line)?0:b.cap/4,r.legs[b.i].bridge,layerName(r.legs[b.i].layer,true)]),
    [],
    ['Home address','Households','Nearest active stop','Walk to stop (m)','Walk alongside ramp to car (m)'],
    ...t.access.map(a=>[a.i,a.units,station(a.nearest),a.m,homeWalk(r,t,a.i)]),
    [],
    ['Work destination','Assumed share of morning work trips (%)'],
    ...Object.entries(r.work).map(([id,share])=>[id,100*share])
  ];
}

function powerRows(e) {
  return [
    ['Hour starting','Original demand (kW)','Net load shift (kW)','Demand (kW)','Wind (kW)','Solar (kW)',
      'E3 nuclear allocation, southeast downstream site (kW)','Gas dispatched (kW)','Battery charging (kW)','Shared discharge (kW)',
      'Hospital discharge (kW)','Exports (kW)','Imports (kW)','Unused power (kW)','Power delivered (kW)',
      'Unmet demand (kW)','Shared energy at hour end (kWh)','Hospital energy at hour end (kWh)',
      'G1 throughput (kW)','G1 limit (kW)'],
    ...e.rows.map(a=>[hour(a.h),a.baseline,a.change,a.need,a.wind,a.pv,a.nuclear,a.gas,a.charge,
      a.discharge,a.hospital,a.sell,a.buy,a.spill,a.serving,a.missing,a.soc,a.reserve,a.gridUse,a.g1])
  ];
}

function tradeRows(e,u) {
  return [
    ['Hour starting','Potential export limit (kW)','Requested imports (kW)','Simulated exports (kW)',
      'Simulated imports (kW)','Unmet demand (kW)','Agreement status'],
    ...e.rows.map(a=>[hour(a.h),a.offer,a.inlet,a.sell,a.buy,a.missing,status(u)])
  ];
}

const partners = [
  ['Central lake','Shared monitoring',
    'Share rainfall records and the timing of water withdrawals and releases. Agree when to suspend releases.',
    'Which tributaries and monitoring sites do we share? Can we exchange water level and quality records?'],
  ['Southeast valley','Downstream warnings',
    'Give early notice of storm runoff, wastewater incidents and construction. Discuss staggered releases.',
    'Do we share a tributary? Where are your intakes, when does flooding peak and which roads might close?'],
  ['Northwest hills','Power exchange',
    'Share our midday export estimates and the assumed limit of the intercity link.',
    'Is there a working grid connection? What evening capacity and maintenance schedule can you verify?'],
  ['Southwest district','Food supply',
    'Discuss joint orders, temporary distribution at B1 and sales through shops on both banks.',
    'Can you verify food sources, daily tonnage and delivery times? Local farm output remains unknown.'],
  ['Southern estuary','Alternative deliveries',
    'Share road conditions and available rail places. Discuss off-peak delivery slots.',
    'Which detours, refrigerated transport and unloading times are available? Port access remains unverified.']
];
const number = new Intl.NumberFormat('en-US',{maximumFractionDigits:1}).format;

function proposal(r,u,stats,partner,scenarioName) {
  const {electric:e,goods:g,roads:t,land:l} = stats;
  const [place,topic,offer,question] = partners[partner];
  const [metres,bridge] = r.paths[u.closed].freight.backup;
  const request = Math.max(...e.rows.map(a=>a.inlet));
  return [
    `Silverville and the ${place} area | Unsigned discussion draft`,
    topic,offer,question,'',
    `${scenarioName} | Estimated population of ${number(l.pop)} | ${status(u)}`,
    'All figures are planning estimates. Share citywide limits across all partners and deduct existing commitments.',
    'No party has promised supply, transport or backup capacity in this draft.','',
    'Power',
    `The highest potential export over the day is ${number(e.best.offer)} kW at ${hour(e.best.h)}. The peak import request is ${number(request)} kW.`,
    `The proposed link limit is ${number(u.tie)} kW in either direction. Discuss exports from 09:00 until 16:00 and imports from 18:00 until 22:00.`,
    `The model counts ${number(e.total.sell)} kWh exported and ${number(e.total.buy)} kWh imported for this day. Attach the hourly exchange table and verify each delivery window.`,'',
    'Food and transport',
    `F1 and F2 cover ${number(l.farmArea)} m² upstream. We count no harvest. We propose joint testing at W2 downstream of E3 and a review of public water intakes.`,
    `Daily purchases would cover ${number(g.dry)} kg of dry food and ${number(g.fresh)} kg of fresh food.`,
    `If ${u.delivery}% of regular deliveries stop for ${u.roadDays} days, we would need ${number(g.lost)} kg/day in replacement deliveries. The model counts ${number(g.accepted)} kg/day from partners.`,
    'We propose unloading between 10:00 and 15:00, using the north gate for B1 and the east gate for M03.',
    `If the north gate closes, the route from the east gate to B1 via ${bridges[bridge]} (${layerName(r.paths[u.closed].freight.backup[3],true)} deck) covers about ${number(metres)} m inside the plan. Confirm off-site access and cold storage.`,
    `Rail passengers may need ${number(Math.ceil(t.journeys.railWave))} places in the busiest 15 minutes of the morning peak. Check spare capacity with the operator.`,'',
    'Conditions for discussion',
    'Confirm road connections, shared waterways, wind direction and downstream drainage impacts together.',
    'Protect local critical services first during disruptions. Agree on notice before reducing supply.',
    'Verified spare capacity ______    Existing commitments ______',
    'Delivery point and method ______    Available times ______',
    'Pricing and cost sharing ______    Notice period ______',
    'Alternative arrangements to verify ______',
    'Contacts for both groups ______    Review date ______'
  ].join('\r\n');
}

// The host owns the filename prefix, UTF-8 BOM and download.
export function exportEnglish(kind,{plan,r,u,stats,partner,scenario,file}) {
  const name = scenarios[scenario] ?? scenarios.custom;
  let rows;
  switch(kind) {
    case 'proposal': return file('Proposal.txt',proposal(r,u,stats,partner,name));
    case 'transport': rows = [...transportRows(stats.roads,r),[],...bridgeRows(plan,r,stats.roads,true)]; break;
    case 'land': rows = landRows(plan,stats,true); break;
    case 'trade': rows = tradeRows(stats.electric,u); break;
    case 'power': rows = powerRows(stats.electric); break;
    default: throw new RangeError('Unknown capacity export kind');
  }
  rows.push([], [`Scenario population (people) - ${name}`,stats.land.pop],
    ['Model assumption (unverified)','Value']);
  for(const [key,label] of Object.entries(fields)) {
    rows.push([label,values[key]?.[u[key]] ?? u[key]]);
  }
  return file(kind+'.csv',rows.map(row=>row.map(csvCell).join(',')).join('\r\n'));
}
