// AC-bus trial for the long board. All powers are net hourly means in kW.
// Each time step lasts exactly 1 h. Capacities and state of charge are in kWh.
// Kept portable so energy_plan.py can inline this module in the offline page.
export function trial(input, u, days=2) {
  const {home,civic,solar,ground,roof,groundBlue,dwellings,turbines,eta,load}=input
  const {people,other,shift,shared,reserve,wind,sun,fault,switchOk,tie,roofOn,blue}=u
  const peakPV=(blue?groundBlue:ground)+(roofOn?roof:0)
  const daily=home.map((v,h)=>(dwellings*load.fixed+people*load.personLoad)*v+other*civic[h])
  const move=Math.min(shift,daily[18]/4,daily[19]/4)
  const rate=shared/2, hospitalRate=reserve/2
  let stored=0, protectedStore=reserve
  const pos=x=>Math.max(0,x), out=[]
  for(let d=1;d<=days;d++)for(let h=0;h<24;h++){
    const start=stored, cStart=protectedStore, baseline=daily[h]
    const moved=([12,13].includes(h)?1:[18,19].includes(h)?-1:0)*move
    const need=baseline+moved
    const event=h>=18&&h<22
    const gridOffline=fault==='grid'&&event
    const g1=gridOffline?0:load.g1
    const atomic=(fault==='unlicensed'||(fault==='nuclear'&&event))?0:load.nuclear
    const w=turbines*100*wind/100, pv=peakPV*solar[h]*sun/100
    const supply=atomic+w+pv
    const busLoad=Math.min(need,g1), clean=Math.min(busLoad,supply)
    // Serve variable PV and wind first, then the allocated E3 flow. Spill is explicit.
    const pvLoad=Math.min(pv,clean), windLoad=Math.min(w,pos(clean-pvLoad))
    const atomicLoad=pos(clean-pvLoad-windLoad)
    const gas=Math.min(load.gas,pos(busLoad-clean))
    const discharge=Math.min(rate,start*eta,pos(busLoad-clean-gas))
    // Firm top-up is a hypothetical bilateral contract only. It still uses G1.
    const buy=h>=u.tieStart&&h<22?Math.min(tie,pos(busLoad-clean-gas-discharge)):0
    const through=clean+gas+discharge+buy
    // Critical hospital demand is already included within need. Under normal
    // operation C4 has first call on delivered power, no automatic extra load.
    const critical=Math.min(need,load.critical)
    const directC4=Math.min(through,critical)
    const hospital=gridOffline&&switchOk?Math.min(hospitalRate,cStart*eta,pos(critical-directC4)):0
    const criticalGap=pos(critical-directC4-hospital)
    const missing=pos(need-through-hospital)
    // Reserve has first call on surplus. The explicitly selected recovery test
    // can also use spare gas power from 00:00 to 06:00 for C4 only.
    const surplus=pos(supply-clean)
    const canCharge=Math.min(surplus,pos(g1-through))
    const greenRefill=Math.min(canCharge,hospitalRate,pos(reserve-cStart)/eta)
    const charge=Math.min(pos(canCharge-greenRefill),rate,pos(shared-start)/eta)
    const gasRefill=u.recover&&h<6?Math.min(pos(load.gas-gas),pos(hospitalRate-greenRefill),
      pos((reserve-cStart)/eta-greenRefill),pos(g1-through-greenRefill-charge)):0
    const refill=greenRefill+gasRefill
    const spill=pos(surplus-charge-greenRefill)
    stored=Math.min(shared,pos(start+charge*eta-discharge/eta))
    protectedStore=Math.min(reserve,pos(cStart+refill*eta-hospital/eta))
    const loss=(charge+refill)*(1-eta)+(discharge+hospital)*(1/eta-1)
    const served=need-missing
    const residual=supply+gas+gasRefill+buy-spill-served-(stored-start)-(protectedStore-cStart)-loss
    if(Math.abs(residual)>1e-7||through+charge+refill>g1+1e-7||
       (discharge+hospital)*(charge+refill)>1e-7||criticalGap>missing+1e-7)
      throw Error('Energy accounting error at hour '+h)
    out.push({day:d,hour:h,baseline,moved,need,pv,wind:w,atomic,pvLoad,windLoad,atomicLoad,
      clean,gas,gasRefill,buy,g1,charge,discharge,start,stored,refill,hospital,cStart,protectedStore,critical,
      directC4,criticalGap,spill,served,missing,loss,residual})
  }
  return out
}
