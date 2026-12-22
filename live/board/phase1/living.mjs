import {sum,power} from './power.mjs';
import {travel} from './travel.mjs';

// Every value not measured from the plan is an editable classroom assumption.
// In particular, a trade limit is a proposal, never a claim about another group.
export const base={
  D:4,R:2.5,A:2,net:82,flat:76,goal:25,floors:2,
  workers:48,pupils:17,schoolWave:60,carBias:1,walkSpeed:4.5,busSeats:36,U1:10,U2:12,U3:10,
  traffic:180,green:42,through:55,dwell:75,closed:'open',
  fixed:.85,personLoad:.4,business:830,nuclear:800,gas:950,cover:28,sun:100,wind:100/3,g1:2500,
  battery:0,batteryRate:300,protect:25,critical:60,move:0,fault:'none',
  tie:500,deal:false,neighborTake:350,neighborSupply:220,
  dry:.4,fresh:.9,grainStock:5,coldStock:3.2,water:150,safeWater:60,
  waterPlant:330,sewage:255,rain:30,delivery:0,backupFood:.8,roadDays:3,
  seats1:150,seats2:90,seats3:90,stockFloor:3
};
export const scenarios={
  base:{label:'首期试算',mods:{}},
  growth:{label:'入住增加',mods:{D:5,R:3,A:2.5,traffic:350}},
  storm:{label:'暴雨断路',mods:{closed:'T2',fault:'grid',rain:60,delivery:100,sun:30,wind:8}},
  exchange:{label:'互助试案',mods:{deal:true,battery:600,move:100}},
  rush:{label:'邻城车流增加',mods:{traffic:850,schoolWave:75,carBias:1.5}},
  calm:{label:'无风少光',mods:{wind:0,sun:20,fault:'nuclear'}}
};
export const setting=k=>({...base,...scenarios[k].mods});
export function homes(plan,u){
  const homes=['D','R','A'].map(key=>{
    const blocks=plan.blocks.filter(b=>b.key===key);
    const count=sum(blocks,b=>b.units),pop=count*u[key];
    const floor=key==='A'?10:u.floors;
    const gross=sum(blocks,b=>b.w*b.d*(plan.scale/1000)**2*floor);
    const net=gross*(key==='A'?u.flat:u.net)/100;
    const west=sum(blocks.filter(b=>b.x<plan.seam),b=>b.units)*u[key];
    return {key,count,pop,west,floor,gross,net,perHome:net/count,per:net/pop,
      pass:net/pop>=u.goal,limit:Math.floor(net/count/u.goal+1e-7)};
  });
  const pop=sum(homes,h=>h.pop),net=sum(homes,h=>h.net),west=sum(homes,h=>h.west);
  const seats=['S1','S2','S3'].map((id,i)=>{
    const need=pop*(u.pupils/100)*[.50,.25,.25][i];
    const capacity=u['seats'+(i+1)];
    return {id,need,capacity,remaining:capacity-need};
  });
  // Printed farmland has no assumed yield. It does not enlarge P6 or the park.
  const farmArea=sum(plan.farms,f=>f.areaM2);
  return {homes,pop,net,west,east:pop-west,per:net/pop,seats,farmArea,
    park:plan.parkArea/pop,reserve:plan.reserveArea/pop,workers:pop*u.workers/100,pupils:pop*u.pupils/100};
}
// Compare volumes only. The plan does not establish a drainage connection
// or the fraction of pavement runoff that is clean enough for the gardens.
export function rainBudget(plan,rain){
  const {gardens=[],effectiveShare=.7,runoffDepth=.15}=plan.ecology??{};
  const gardenArea=sum(gardens,g=>g.area);
  const effectiveArea=gardenArea*effectiveShare;
  const storageLimit=effectiveArea*runoffDepth;
  const runoff=plan.addedPavement*rain/1000*(.9-.25);
  // One exposed surface per stacked crossing. This is gross runoff to
  // manage separately, not a second land take or a net increase over a
  // previously exposed lower deck. No credit for diversion to RG1/RG2.
  const upperDeckArea=sum(plan.bridges.filter(b=>b.lanes&&b.levels>1),
    b=>b.w*b.d*(plan.scale/1000)**2);
  const upperDeckRunoff=upperDeckArea*rain/1000*.9;
  // Rain falls on the horizontal projection. This screening estimate
  // includes ramp surfaces over existing streets, not new land take.
  const rampArea=sum(plan.approaches??[],a=>a.width*a.points.slice(1).reduce((length,[x,y],i)=>
    length+Math.hypot(x-a.points[i][0],y-a.points[i][1]),0))*(plan.scale/1000)**2;
  const rampRunoff=rampArea*rain/1000*.9;
  return {runoff,upperDeckArea,upperDeckRunoff,rampArea,rampRunoff,
    gardenArea,effectiveArea,storageLimit,effectiveShare,runoffDepth,
    minimumUnstored:Math.max(0,runoff-storageLimit)};
}
export function resources(plan,pop,u){
  // Everyday grocery basket in kg. Stocks are entered in tonnes.
  const dry=pop*u.dry, fresh=pop*u.fresh, need=dry+fresh;
  const grainDays=u.grainStock*1000/dry,freshDays=u.coldStock*1000/fresh;
  const lost=need*u.delivery/100;
  const offer=Math.min(lost,u.backupFood*1000),accepted=u.deal?offer:0;
  const residual=lost-accepted;
  const remain=residual/need;
  const dryGap=Math.max(0,dry*remain*u.roadDays-u.grainStock*1000);
  const freshGap=Math.max(0,fresh*remain*u.roadDays-u.coldStock*1000);
  const aid=Math.max(0,u.grainStock*1000-dry*(u.stockFloor+remain*u.roadDays));
  // This is a deliberately assigned store room in B1, not local food production.
  const room=100, storage=(u.grainStock*1000/250+u.coldStock*1000/125)*1.5;
  const domestic=pop*u.water/1000;
  const potable=domestic*1.2, waste=potable*.8;
  const rain=rainBudget(plan,u.rain);
  const {runoff}=rain;
  // Existing API: effective ponding area required, not the land footprint.
  const rainGarden=runoff/rain.runoffDepth;
  // Survey and sampling markers do not establish a public water supply.
  const waterPoints=plan.ecology.water;
  return {dry,fresh,need,loads:Math.ceil(need/2000),grainDays,freshDays,lost,offer,accepted,residual,waterPoints,
    dryGap,freshGap,aid,room,storage,water:potable,domestic,waste,waterBackup:u.safeWater*1000/(15*pop),
    emergency:pop*.015,runoff,rainGarden,rain,waterShort:Math.max(0,potable-u.waterPlant),
    sewageShort:Math.max(0,waste-u.sewage),postDays:remain>0?Math.min(freshDays,grainDays)/remain:null};
}
export function assess(plan,routes,u){
  const land=homes(plan,u);
  return {land,electric:power(plan,land.pop,u),goods:resources(plan,land.pop,u),roads:travel(routes,u)};
}
