// Hourly AC bus balance. All kW values are one-hour average powers. Generation
// inputs are net of station use. This is a stress scenario, not a utility forecast.
export const hours = {
  home:[.46,.4,.36,.35,.34,.38,.52,.74,.66,.55,.5,.51,.59,.56,.52,.55,.66,.84,.97,1,.94,.83,.7,.55],
  civic:[.46,.44,.43,.43,.44,.5,.62,.83,1.08,1.15,1.19,1.21,1.18,1.2,1.22,1.2,1.15,1.08,1.04,1,.88,.78,.65,.53],
  // Illustrative AC delivery as a fraction of PV module nameplate. No night output.
  solar:[0,0,0,0,0,0,.04,.17,.33,.48,.59,.66,.68,.65,.58,.46,.28,.09,0,0,0,0,0,0]
};
export const sum=(a,f=x=>x)=>a.reduce((v,x)=>v+f(x),0);
const eta=Math.sqrt(.9), positive=x=>Math.max(0,x);
export function power(plan,pop,u){
  // Relocating the conceptual site does not change the assigned local share.
  const nuclearSite=plan.blocks.find(b=>b.id==='E3');
  if(!nuclearSite||nuclearSite.key!=='E3')throw Error('总图缺少 E3 微型核电场址');
  const area=k=>sum(plan.blocks.filter(b=>b.key===k||b.id===k),b=>b.w*b.d*(plan.scale/1000)**2);
  const ground=area('E2')*u.cover/100*.20, roof=area('S3')*.35*.20;
  const turbines=plan.blocks.filter(b=>b.key==='E1').length;
  const cap=u.battery, rate=cap?u.batteryRate:0;
  // Protected capacity is physically assigned to the hospital feeder and
  // unavailable to the city battery. No energy or inverter is allocated twice.
  const ring=cap*u.protect/100, spare=cap-ring;
  const protectedKW=rate*u.protect/100, sharedKW=rate-protectedKW;
  let soc=0, reserve=ring;
  const household=sum(plan.blocks,b=>b.units||0)*u.fixed+pop*u.personLoad;
  // Bridge and ramp lighting remain part of the assumed non-residential
  // demand. Lane counts alone do not establish additional load or supply.
  const loads=hours.home.map((n,h)=>n*household+hours.civic[h]*u.business);
  const shift=Math.min(u.move,loads[18]*.25,loads[19]*.25);
  const rows=loads.map((baseline,h)=>{
    const change=([12,13].includes(h)?1:[18,19].includes(h)?-1:0)*shift;
    const need=baseline+change;
    const event=h>=18&&h<=21;
    const offline=event&&u.fault==='grid';
    const g1=offline?0:u.g1;
    const nuclear=(event&&u.fault==='nuclear')?0:u.nuclear;
    const wind=turbines*100*u.wind/100;
    const pv=(ground+roof)*hours.solar[h]*u.sun/100;
    const available=pv+wind+nuclear;
    const local=Math.min(g1,need);
    const clean=Math.min(local,available);
    const gas=Math.min(u.gas,positive(local-clean));
    const balance=local-clean-gas;
    const discharge=Math.min(sharedKW,soc*eta,positive(balance));
    soc=positive(soc-discharge/eta);
    const inlet=Math.min(u.tie,positive(balance-discharge));
    const buy=u.deal&&h>=18&&h<22?Math.min(inlet,u.neighborSupply):0;
    // The contracted emergency circuit is isolated when G1 goes down. We
    // assume a transfer switch works. Critical load is part of the city load.
    const hospital=offline?Math.min(need,u.critical,protectedKW,reserve*eta):0;
    reserve=positive(reserve-hospital/eta);
    const missing=positive(need-clean-gas-discharge-buy-hospital);
    const room=positive(g1-local);
    const surplus=positive(available-clean);
    const charge=Math.min(sharedKW,room,surplus,positive(spare-soc)/eta);
    soc=Math.min(spare,soc+charge*eta);
    const offer=Math.min(u.tie,positive(room-charge),positive(surplus-charge));
    const sell=u.deal&&h>=9&&h<16?Math.min(offer,u.neighborTake):0;
    const spill=positive(surplus-charge-sell);
    const serving=need-missing;
    return {h,baseline,change,need,pv,wind,nuclear,available,clean,gas,discharge,buy,sell,charge,
      soc,spill,missing,offer,inlet,hospital,reserve,serving,g1,
      feederGap:positive(need-g1-hospital),
      gridUse:clean+gas+buy+discharge+sell+charge,
      drop:offline?'G1 中断':event&&u.fault==='nuclear'?'E3 检修':''};
  });
  const total=Object.fromEntries('baseline change need pv wind nuclear available clean gas discharge buy sell charge spill missing offer inlet hospital serving feederGap'.split(' ').map(k=>[k,sum(rows,r=>r[k])]));
  const worst=rows.reduce((m,x)=>m.missing>=x.missing?m:x);
  const best=rows.reduce((m,x)=>m.offer>=x.offer?m:x);
  // No claim that potential generation is consumed. Unused energy is curtailed.
  const peak=rows.reduce((m,x)=>m.need>=x.need?m:x);
  return {rows,total,nuclearSite,ground,roof,turbines,ring,spare,protectedKW,sharedKW,peak,worst,best,shift,
    worstEvening:Math.max(...rows.slice(18,22).map(r=>r.missing)),
    evening:sum(rows.slice(18,22),r=>r.missing),balanceLoss:total.charge-total.discharge-soc,
    end:soc,backupHours:protectedKW>=u.critical?ring*eta/u.critical:0,
    unsupported:positive(u.critical-protectedKW),at19:rows[19]};
}
