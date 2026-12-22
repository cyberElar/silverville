import {renderEnglish} from './capacity-en.js';
import {exportEnglish} from './exports-en.js';
import {headings,titles,scenariosEN,phaseFields,options,officeAllocation,bridgeUse,deckControls,deckOverlay,tripLayer,tripOverlay,carSegments,tripLabel,homeWalk,approachProfiles,deckTable,bottleneck,layerName,busCrossing,bridgeRows,landRows,farmLabels} from './capacity-lang.js';
import {base,scenarios,setting,assess,rainBudget} from './living.mjs';
import {power,sum} from './power.mjs';
import {journey} from './travel.mjs';

const $=id=>document.getElementById(id);
const data=id=>JSON.parse($(id).textContent);
const plan=data('city'), r=data('routes'), sources=data('references');
const main=document.querySelector('main');
const formatters=[0,1,2,3].map(d=>new Intl.NumberFormat('zh-CN',{maximumFractionDigits:d}));
const n=(v,d=0)=>formatters[d].format(v);
const hr=h=>String(h).padStart(2,'0')+':00';
const per=v=>n(v*100,1)+'%';
const labels={D:'独栋',R:'联排',A:'公寓'};
const bridge={T2:'北桥 T2',T3:'河心公园步行桥',T5:'南桥 T5'};
const pages={overview:'城市总览',transport:'通勤与桥梁',power:'逐时供电',living:'居住与食水',water:'河岸与水源',trade:'邻城互助',cases:'真实城市案例'};
const presets={
 storage:{label:'公用储能',mods:{battery:600,batteryRate:300,protect:0}},
 hospital:{label:'医院备用',mods:{battery:800,batteryRate:300,protect:35,fault:'grid'}},
 shift:{label:'商场预冷',mods:{move:100}},
 trade:{label:'签约试算',mods:{deal:true}},
 safe:{label:'分仓储能',mods:{battery:800,batteryRate:300,protect:35,move:100}}
};
const modes={...scenarios,...presets};
const flds=[
 ['同一组住户',[
  ['D','独栋户均人数',2,8],['R','联排户均人数',1,4],['A','公寓户均人数',1,6],
  ['floors','独栋和联排层数',1,2,1],['net','低层可用比例 %',50,95],['flat','公寓可用比例 %',50,95],
  ['goal','自定居住目标 m²/人',10,65],['workers','就业人数占比 %',35,65],['pupils','学龄人口占比 %',8,25],
  ['seats1','S1 小学学位',1,600,1],['seats2','S2 初中学位',1,600,1],['seats3','S3 高中学位',1,600,1]
 ]],
 ['早高峰一小时',[
  ['closed','桥梁应急情景',{open:'两桥通行',T2:'北桥整桥中断',T5:'南桥整桥中断'}],
  ['traffic','单桥主方向外来车/时',0,2200],['green','桥头有效绿灯 %',15,80],['through','外来车直行及区域出口比例 %',25,100],
  ['walkSpeed','步速 km/h',2,6],['carBias','开车倾向倍数',.2,3],
  ['busSeats','每班可用人数',10,120,1],['U1','U1 班距 分钟',3,45,1],['U2','U2 班距 分钟',3,45,1],['U3','U3 班距 分钟',3,45,1],
  ['schoolWave','到校集中度（15 分钟 %）',25,100],['dwell','落客占位 秒',20,240]
 ]],
 ['供电与事故',[
  ['fixed','19 时每户基础 kW',0,4],['personLoad','19 时每人增量 kW',0,1.8],['business','19 时非住宅 kW',300,4500],
  ['nuclear','E3 分配给本区 kW',0,5000],['gas','E4 可调上限 kW',0,4000],
  ['wind','风机平均出力 %',0,100],['cover','地面光伏覆盖率 %',5,65],['sun','日照曲线倍率 %',0,120],
  ['g1','G1 通过上限 kW',100,9000],['move','18、19 时各前移 kW',0,450],
  ['battery','总可用电量 kWh',0,8000],['batteryRate','总变流功率 kW',0,3000],
  ['protect','医院专用比例 %',0,100],['critical','医院关键负荷 kW',10,240],
  ['fault','18–21 时故障',{none:'无故障',grid:'G1 中断',nuclear:'E3 检修'}]
 ]],
 ['食物、供水与排水',[
  ['dry','人均干粮 kg/日',.1,1.5],['fresh','人均鲜食 kg/日',.2,2.5],
  ['grainStock','干粮存量 吨',0,30],['coldStock','鲜食可用量 吨',0,20],['stockFloor','保留干粮 天',1,14],
  ['delivery','常规到货中断 %',0,100],['roadDays','断路天数',1,14,1],
  ['water','生活用水 L/人·日',50,350],['safeWater','应急净水储量 m³',0,500],
  ['waterPlant','净水能力 m³/日',0,1300],['sewage','污水能力 m³/日',0,1300],['rain','单场降水 mm',0,150]
 ]],
 ['跨城协议假设',[
  ['deal','启用假设协议','check'],['tie','双向联络线限额 kW',0,2000],
  ['neighborTake','邻城可接纳上限 kW',0,2000],['neighborSupply','邻城可送达上限 kW',0,2000],
  ['backupFood','替代到货 吨/日',0,10]
 ]]
];
const context=new URLSearchParams(location.hash.slice(1));
let en=context.get('lang')==='en'||location.hash==='#en';
let tab=Object.hasOwn(pages,context.get('page'))?context.get('page'):'overview', u=setting('base'), stats, selected=19, origin=r.homes.some(h=>h[0]===context.get('home'))?context.get('home'):'A06',dest=Object.hasOwn(r.paths.open.ped.A03,context.get('dest'))?context.get('dest'):'T1',vehicle=context.get('dest')?'walk':'bus',partner=1;
let deck='upper';
const pageNames=Object.entries(pages);
const act=(name,attr,primary=false)=>`<button ${attr} class="${primary?'primary':''}">${name}</button>`;
const jump=(id,label=pages[id])=>act(label,`data-go="${id}"`);
const preset=(id,label=modes[id].label)=>act(label,`data-preset="${id}"`);
const goEdit=(label,group)=>act(label,'data-edit="'+group+'"');
const download=(type,title)=>act(title,'data-file="'+type+'"');
const link=(i,t)=>`<a href="${sources[i].url}" target="_blank" rel="noopener noreferrer">${t||'查看来源'}</a>`;
const number=(v,unsafe)=>`<b class="${unsafe?'bad':'good'}">${v}</b>`;
const top=(t,desc,action='')=>`<div class="title"><div><h1>${t}</h1><p>${desc}</p></div><div class="actions">${action}</div></div>`;
const actions=(...a)=>`<div class="actions">${a.join('')}</div>`;
const note=(t)=>`<p class="note">${t}</p>`;
const cell=(t,v)=>`<div class="stat"><span>${t}</span><strong>${v}</strong></div>`;
const call=(t,p,warn=false)=>`<div class="call ${warn?'warn':''}"><h3>${t}</h3><p>${p}</p></div>`;
const figures=rows=>`<div class="quarter">${rows.map(([k,v,s])=>`<div><small>${k}</small><strong class="digit">${v}</strong><span class="note">${s}</span></div>`).join('')}</div>`;
const table=(labels,rows,focus=-1)=>`<div class="table"><table><thead><tr>${labels.map(t=>'<th>'+t+'</th>').join('')}</tr></thead><tbody>${rows.map((row,i)=>'<tr'+(i===focus?' class="chosen"':'')+'>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`;
const detail=(title,...text)=>`<details><summary>${title}</summary>${text.map(x=>'<p>'+x+'</p>').join('')}</details>`;
const part=(title,content)=>`<div class="panel"><h2>${title}</h2>${content}</div>`;
const legend=rows=>`<div class="legend">${rows.map(([c,t])=>`<span><i style="background:${c}"></i>${t}</span>`).join('')}</div>`;
const direction=b=>bridge[b.id]+' '+(b.way==='E'?'向东':'向西');
const nav=document.querySelector('nav');
nav.innerHTML=pageNames.map(([k,v])=>jump(k,v)).join('');
const opt=(k,label,match)=>`<option value="${k}" ${match?'selected':''}>${label}</option>`;
$('scenario').innerHTML=Object.entries(modes).map(([k,s])=>opt(k,s.label,false)).join('')+'<option value="custom" disabled>自定义</option>';
function inputFor([k,label,min,max,step]){
  if(en)label=phaseFields[k]||label;
  const props=`name="${k}" id="in-${k}"`;
  let control;
  if(min==='check')control=`<input type="checkbox" ${props} ${u[k]?'checked':''}>`;
  else if(typeof min==='object')control=`<select ${props}>${Object.entries(min).map(([v,t])=>opt(v,en?options[v]:t,u[k]===v)).join('')}</select>`;
  else control=`<input type="number" inputmode="decimal" required min="${min}" max="${max}" step="${step||'any'}" value="${u[k]}" ${props}>`;
  return '<label>'+label+control+'</label>';
}
function edit(index=0){
  $('fields').innerHTML=flds.map(([name,fields],j)=>`<h3 id="group${j}">${en?headings[j]:name}</h3><div class="fields">${fields.map(inputFor).join('')}</div>`).join('');
  $('edit').showModal();
  const el=$('group'+index);
  $('fields').scrollTop=el.offsetTop-$('fields').firstElementChild.offsetTop;
  el.nextElementSibling.querySelector('input,select').focus({preventScroll:true});
}
$('inputs').onclick=()=>edit();
$('closeEdit').onclick=()=>$('edit').close();
$('edit').querySelector('form').onsubmit=e=>{
  e.preventDefault();
  for(const [,fields]of flds)for(const [k,,type]of fields){
    const field=$('in-'+k);
    u[k]=type==='check'?field.checked:typeof type==='object'?field.value:field.valueAsNumber;
  }
  $('edit').close();
  $('scenario').value='custom';
  compute();
};
function switchTo(k){
  u={...base,...modes[k].mods};
  $('scenario').value=k;
  compute();
}
$('scenario').onchange=e=>switchTo(e.target.value);
$('reset').onclick=()=>switchTo('base');
if(window.parent!==window){
  window.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('edit').open)$('return').click()});
  window.addEventListener('message',e=>{
    if(e.source!==parent||!['silverville:navigate','silverville:home'].includes(e.data?.type))return;
    const a=e.data;
    if(a.lang)en=a.lang==='en';
    if(a.home&&r.homes.some(b=>b[0]===a.home))origin=a.home;
    if(a.dest&&Object.hasOwn(r.paths.open.ped[origin],a.dest)){dest=a.dest;vehicle='walk'}
    tab=Object.hasOwn(pages,a.page)?a.page:a.home?'transport':'overview';
    if(tab==='power')selected=19;
    translate();show();window.scrollTo(0,0);
  });
  $('return').hidden=false;
  $('return').onclick=()=>parent.postMessage('silverville:closeCapacity','*');
}
function path(points,color,width,dash=''){
  return `<polyline fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="${dash}" points="${points.map(x=>x.join(',')).join(' ')}"/>`;
}
function cityMap(overlay='',pins=[]){
  let plain=plan.blocks.map(b=>{
    if(b.key==='E1')return path([[b.x,b.y],[b.x,b.y-20]],'#335455',1.9)+[0,2.094,4.189].map(a=>path([[b.x,b.y-20],[b.x+Math.sin(a)*9,b.y-20-Math.cos(a)*9]],'#34566b',1.9)).join('');
    if(b.key==='E2')return Array.from({length:Math.round(b.d/7)},(_,j)=>path([[b.x-b.w/2+2,b.y-b.d/2+4+j*7],[b.x+b.w/2-2,b.y-b.d/2+4+j*7]],'#335e80',4)).join('');
    const c=b.key==='A'?'#347a71':b.key==='B2'?'#646ad5':b.key==='E3'?'#bca15a':'#fffef7';
    return `<rect transform="translate(${b.x} ${b.y}) rotate(${-b.a*180/Math.PI})" x="${-b.w/2}" y="${-b.d/2}" width="${b.w}" height="${b.d}" fill="${c}" stroke="#527572" stroke-width=".55"/>`;
  }).join('');
  return `<div class="map"><img alt="银溪平原首期总图，北向上" src="${$('base').src}"><svg viewBox="0 0 ${plan.width} ${plan.height}" aria-hidden="true">${plain}${overlay}</svg>${pins.map(([x,y,id,t,w])=>`<button class="pin ${w?'warn':''}" data-go="${id}" style="left:${100*x/plan.width}%;top:${100*y/plan.height}%">${t}</button>`).join('')}</div>`;
}
function overview(){
  const {land:l,electric:e,goods:g,roads:t}=stats;
  const b=t.worst,a=t.bays.K1,z=l.homes.slice().sort((a,b)=>a.per-b.per)[0];
  const rows=[
    ['power',e.worst.missing>.1?`${hr(e.worst.h)} 缺 ${n(e.worst.missing)} kW`:'逐时需求均有供给',
      `全天可用清洁电力中有 ${n(e.total.spill/1000,2)} MWh 未消纳。医院关键回路可独立满载 ${n(e.backupHours,1)} 小时。`],
    ['transport',`${direction(b)}，负荷率 ${per(b.ratio)}`,`最忙 15 分钟，西校区约 ${n(a.arrivals)} 辆落客，预计可接 ${n(a.capacity)} 辆。桥头放行与校门分别核算。`],
    ['living',`${labels[z.key]}人均面积最小，约 ${n(z.per,1)} m²`,
      `按自定目标 ${u.goal} m²/人，${l.homes.every(h=>h.pass)?'三类户均情景都达标':'有住宅类型低于目标'}。学校按年级分开核对。`],
    ['trade',`每天需从区外采购 ${n(g.need/1000,2)} 吨食物`,
      `干粮可用 ${n(g.grainDays,1)} 天，鲜食 ${n(g.freshDays,1)} 天。${u.deal?'正在模拟邻城协议。':'邻城的口头意向未计入供应。'}`]
  ];
  const e3=e.nuclearSite, bay=plan.bays.find(b=>b.id==='K1'), market=plan.blocks.find(b=>b.id==='B1');
  const west=sum(plan.blocks.filter(b=>b.units&&b.x<plan.seam),b=>b.units);
  const overlay=deckOverlay(plan,r);
  return top(`${n(l.pop,1)} 人的一天，哪里最吃紧？`,`固定 600 户，西岸 ${west} 户，东岸 ${600-west} 户。人数、通勤和用电均为情景估计。`,goEdit('改变入住人数',0))+
    `<div class="layout"><figure>${cityMap(overlay,[...farmLabels(plan).map(([x,y,id])=>[x,y-6,'living',id]),[264,231,'living','住宅'],...plan.bridges.filter(b=>b.lanes).map(b=>[b.x,b.y,'transport',bridge[b.id]]),[e3.x,e3.y,'power','E3 供电',e.worst.missing>.1],[bay.x,bay.y,'transport','落客',a.extra>0],[market.x,market.y,'trade','物资'],[602,489,'cases','光伏与储能']])}
    <figcaption>点击标注查看详情。深绿是临河公寓，蓝紫是办公楼，多数在城区外侧。北侧上游是 F1、F2 农地，东南下游是 E3 概念场址。T2、T5 上层沿金色直坡接外侧道路，U1、U3 走上层。下层转接两岸滨河路。河心公园的木桥仅供步行。</figcaption></figure>
    <div>${part('本轮先核对这四件事',rows.map(([id,title,desc])=>`<div class="row"><div class="lead"><h3>${title}</h3><p>${desc}</p></div>${jump(id,'查看')}</div>`).join(''))}
    ${actions(preset('growth'),preset('storm'),preset('exchange'),jump('water'))}
    ${call('与邻城谈什么',`先验证本城用电和备用，再报逐小时余量。商谈食物到货、替代路线、跨城通勤和下游预警。当前${u.deal?'按假设的上限演算交换':'没有计入任何互供'}。`)}
    </div></div>`+
    `<section>${part('同一张总图，三种入住情况',table(['户均人数（独栋 / 联排 / 公寓）','人口','人均室内','19 时用电','每天食物','学龄人口'],[[3,2,1.5],[4,2.5,2],[5,3,2.5],[u.D,u.R,u.A]].map(([a,b,c],i)=>{
      const pop=a*200+b*100+c*300;
      return [(i===3?'本轮　':'')+[a,b,c].join(' / '),n(pop),n(l.net/pop,1)+' m²',n(600*u.fixed+pop*u.personLoad+u.business-e.shift)+' kW',n(pop*(u.dry+u.fresh)/1000,2)+' t',n(pop*u.pupils/100)];
    }),3))}${note('比较只改变户均人数。住房面积来自底面和假设层数，可用比例、年龄结构及用电强度均在“调整假设”中。')}</section>`;
}


const station=k=>r.stations[k][0]+(k==='T1'?'公交站':'');
const pinAt=(x,y,c)=>`<circle cx="${x}" cy="${y}" r="10" fill="${c}" stroke="white" stroke-width="3"/>`;
function tripMap(j){
  let overlay='';
  const draw=(pts,c,dash='')=>{
    const coords=pts.map(idx=>r.xy[idx]);
    overlay+=path(coords,'#fffef4',10)+path(coords,c,5.5,dash);
  };
  const first=r.xy[j.ped[2][0]],last=r.xy[j.ped[2].at(-1)];
  if(vehicle==='bus'&&j.bus){
    const b=j.bus;
    draw(b.first[2],'#175c44','6 7');
    for(const ride of b.trips)for(const a of ride.parts)draw(r.legs[a.i].pts,'#174f99');
    draw(b.last[2],'#175c44','6 7');
    for(const ride of b.trips)for(const k of [ride.from,ride.to]){
      const [,x,y]=r.stations[k];overlay+=`<circle cx="${x}" cy="${y}" r="5.5" fill="#fff" stroke="#174f99" stroke-width="3"/>`;
    }
  }else if(vehicle==='car'){
    const {drive,access}=carSegments(plan,r,j);
    draw(drive,'#ab5334');
    if(access.length)draw(access,'#175c44','6 6');
    if(j.last)draw(j.last[2],'#175c44','6 6');
  }else draw(j.ped[2],'#087866');
  const routeLayer=tripLayer(r,j,vehicle);
  overlay=tripOverlay(plan,r,deck,routeLayer,overlay);
  overlay+=pinAt(...first,'#155249')+pinAt(...last,'#cd502d');
  const location=([x,y,code,size])=>`<text x="${x}" y="${y}" font-size="${size}" font-weight="700" text-anchor="middle" fill="#103e3b" paint-order="stroke" stroke="white" stroke-width="5">${code}</text>`;
  overlay+=location(tripLabel(plan,first,origin,first[1]>last[1]))+location(tripLabel(plan,last,dest,first[1]<=last[1]));
  return deckControls(deck,routeLayer)+cityMap(overlay);
}
const homeSelect=()=>r.homes.slice().sort((a,b)=>a[0].localeCompare(b[0])).map(([i,t])=>opt(i,i+' '+labels[t],i===origin)).join('');
function transport(){
  const t=stats.roads,j=journey(r,u,origin,dest),b=j.bus;
  const office=officeAllocation(plan,r.work);
  if(!b&&vehicle==='bus')vehicle='walk';
  const route=b?b.trips.map(x=>x.line+' '+station(x.from)+' 至 '+station(x.to)+busCrossing(r,x)).join('，换乘'):'无可用衔接';
  const options=[['walk','步行',j.foot,n(j.ped[0])+' m，'+(bridge[j.ped[1]]||'同岸步行')],
    ['bus','公交',b?.time,b?`步行 ${n(b.walk)} m，候车与换乘 ${n(b.wait,1)} 分钟`:'两端需在站点 400 m 内'],
    ['car','驾车',j.auto,`${j.carWalk?'先步行 '+n(j.carWalk,1)+' m 到上车点，再':''}行车 ${n(j.car[0]-j.carWalk,1)} m，${j.car[1]?bridge[j.car[1]]+' '+layerName(j.car[3]):'同岸行驶'}${j.last?'，落客后步行 '+n(j.last[0])+' m':''}`]];
  const best=options.filter(x=>x[2]!==undefined).sort((a,b)=>a[2]-b[2])[0];
  const w=t.worst;
  return top('从家门到目的地',`${n(t.journeys.work)} 人上班，${n(t.journeys.pupil)} 人上学。约 ${n(t.journeys.paired)} 位司机送学后继续上班，按一条出行链计。`,
    goEdit('改班次与路口',1)+download('transport','导出客流与桥梁'))+
    `<div class="splitControls"><label>从<select id="origin">${homeSelect()}</select></label><label>到<select id="dest">${Object.entries(r.facilities).filter(([i])=>!i.startsWith('K')).map(([i,b])=>opt(i,i+' '+b[2],dest===i)).join('')}</select></label>
    ${['walk','bus','car'].map((v,i)=>act(options[i][1],`data-trip="${v}" aria-pressed="${vehicle===v}" ${!b&&v==='bus'?'disabled':''}`)).join('')}</div>
    <div class="layout"><figure>${tripMap(j)}<figcaption>${vehicle==='bus'?'蓝线为乘车段，虚线为步行段。U1 走 T2 上层，U3 走 T5 上层。':vehicle==='car'?'棕线为行车，绿虚线为坡旁步行接驳或落客后步行进校。':'绿色为步行路径。允许经过河心岛，车辆须绕行南桥或北桥。'} 绿点出发，橙点到达。蓝紫色为办公楼。</figcaption></figure>
    <div>${part('这趟路怎样走',options.map(([id,label,time,desc])=>`<div class="row"><div class="lead"><h3>${label}${id===best[0]?'　·　预计最快':''}</h3><p>${desc}</p></div><b>${time==null?'—':n(time,1)+' 分'}</b></div>`).join(''))}
    ${call('可选公交',route+(b?'。车内约 '+n(b.run,1)+' 分钟，站前与下车后的步行合计 '+n(b.walk*60/(1000*u.walkSpeed),1)+' 分钟。':''))}
    ${note(`${n(t.coverage)} / 600 户能沿步行网络在 400 m 内到站。户均 ${n(t.avgStop)} m，最远 ${t.far.i} 约 ${n(t.far.m)} m。到站近，等车久，短途仍可能步行更快。`)}
    ${u.closed==='open'?'':call(bridge[u.closed]+' 中断','对应跨河公交全线暂时停运。外来车转另一座桥，步行可走河心公园。',true)}
    ${actions(preset('rush'),preset('storm'),preset('base'))}</div></div>`+
    call('办公楼外移，通勤会更远吗？',`在“到”里切换 B2 和外围的 O 编号办公楼，比较同一住址的路程。试算把早峰上班人次的 ${per(office.share)} 分给 ${office.count} 栋办公楼。假设层高和单位面积岗位数相同，按底面积 × 楼高分摊。实际岗位待调查。${Object.hasOwn(r.work,dest)?`当前终点 ${dest} 占全部上班人次的 ${per(r.work[dest])}。`:''}`)+
    `<section>${part('桥上通得过，路口放得走吗？',table(['方向','早峰车流','最忙 15 分钟折小时','双向两车道对照','双层合计上限','负荷率','积车估计','瓶颈'],t.bridges.map(a=>[direction(a),n(a.vph),n(a.peak),n(a.before),n(a.cap),number(per(a.ratio),a.ratio>1),n(a.queued)+' 辆',bottleneck(a)])))}
    ${call('双层车桥怎样通车？',bridgeUse(r))}
    ${approachProfiles(plan)}
    ${part('上下层各走多少车？',deckTable(t,table,n,per))}
    ${note(`除公交班次外，流量和上限均为单向当量小客车/小时。每层取桥面、进口、信号与出口的最小值。按各层高峰流量占比折算整桥上限，再与共享区域支路比较。以 ${direction(w)} 为例，支路上限约 ${n(w.regionalCap)}，整桥约 ${n(w.cap)}，瓶颈为${bottleneck(w)}。`)}
    ${call('别让校门的队列倒灌',`在最忙的 15 分钟，西侧 K1 约 ${n(t.bays.K1.arrivals,1)} 辆到达，${n(t.bays.K1.capacity,1)} 辆能完成落客。东侧 K2 到达 ${n(t.bays.K2.arrivals,1)} 辆，可接 ${n(t.bays.K2.capacity,1)} 辆。${t.bays.K1.extra+t.bays.K2.extra>.01?'将不同年级到校时间错开，安排步行接力，校门前不加临停位。':`保留 K1 的 ${t.bays.K1.places} 个和 K2 的 ${t.bays.K2.places} 个路外落客位，主线上不停车。`}`,t.bays.K1.extra+t.bays.K2.extra>.01)}
    </section>
    <div class="pair">${part('最满的一段公交',table(['线路','从站到站','15 分钟乘客','可用位','负荷率'],r.lines.map(([id])=>{
      const a=t.legs.filter(x=>x.line===id).sort((a,b)=>b.crowd-a.crowd)[0];
      const closed=t.suspended.includes(id);
      const cross=r.legs.find(l=>l.line===id&&l.bridge);
      const line=cross?id+' · '+cross.bridge+' '+layerName(cross.layer):id;
      return closed?[line,'停运','—','—','—']:[line,station(a.from)+' 至 '+station(a.to),n(a.wave,1),n(a.cap/4,1),number(per(a.crowd),a.crowd>1)];
    }))+note('每班可用 '+u.busSeats+' 个位置，15 分钟容量按均匀班距折算。实际发车可能扎堆，换乘须以时刻表复核。'))}
    ${part('谁在用这些路线',cell('步行 / 乘公交 / 乘汽车',`${n(t.journeys.foot)} / ${n(t.journeys.transit)} / ${n(t.journeys.driver)} 人`)+cell('城铁站最忙 15 分钟所需席位',Math.ceil(t.journeys.railWave)+' 个')+cell('经公园步行过河',n(t.journeys.viaPark)+' 人')+note('城铁需求是到站换乘的假设人数。与邻组协调发车时，应从列车容量扣掉已有乘客。'))}</div>`+
    detail('怎样算路线、出行选择与容量',
    '道路按交点和站点拆分，再沿街网找最短路。住宅中心用避开其他楼和水面的短线接街，铁路按有专用过街设施处理。未模拟真实出入口、单行限制、红灯逐次等待、坡度和无障碍条件。',
    `人口按住宅类型加权。就业者 72%、学生 95% 在早峰出发。假设上班目的地分布为城铁外出 ${per(r.work.T1)}、办公 ${per(office.share)}、商场 ${per(r.work.B1)}、医院 ${per(r.work.C4)}、市政 ${per(r.work.C1)}、工业 ${per(r.work.B3)}。小学、初中、高中比例为 50%、25%、25%。`,
    `步速可调，公交按 18 km/h，每个中间站加 0.35 分钟，平均等半个班距，最多换乘一次另加 2 分钟。驾车按 ${n(r.carMetresPerMinute*.06,1)} km/h，过桥下层加 ${n(r.bridgeDelayMin.lower,2)} 分钟，上层加 ${n(r.bridgeDelayMin.upper,2)} 分钟。停车步行加 5 分钟，送学改为 3 分钟加落客后步行。`,
    '三种方式权重取 exp(−分钟/3)，汽车再乘开车倾向，送学乘 0.65，归一化后分流。普通车 1.15 人，送学车 1.25 名学生，送学司机从直达通勤人口扣除。短时超载会排队，试算不反复迭代拥堵后的改道。',
    '桥头参考 '+link(5,'FHWA 信号路口方法')+'。取每车道 1,900 辆/绿灯小时，综合折减 0.85，乘车道数和绿信比。外来车中的直行部分走上层，其余走下层。共享区域出口按单车道、50% 有效绿灯折算，再除以直行比例。双车道对照每向一条，需求相同。公交每车折 2 辆小客车。积车为最忙 15 分钟净超额，未计红灯周期内短队。',
    '北桥向西、南桥向东采用所填外来流量，反向取 65%。通勤及外来车 28% 集中在最忙 15 分钟，送学按可调到校比例。落客按车位数 × 900 秒 ÷ 停留秒数 × 0.85。其余系数均为对照假设。');
}


const colors={pv:'#e1a339',wind:'#358b7b',nuclear:'#4075a6',gas:'#956647',battery:'#664a91',buy:'#3f8fa9',gap:'#cc5137'};
function chart(e){
  const yHigh=Math.max(...e.rows.map(a=>Math.max(a.available+a.gas,a.need)));
  const step=Math.max(100,Math.ceil(yHigh/400)*100);
  const y=v=>285-v*246/(4*step), x=h=>67+h*27;
  let art=`<rect x="${x(selected)-13.5}" y="14" width="27" height="278" fill="#e1efeb"/>`;
  for(let j=0;j<=4;j++){
    art+=`<line x1="52" x2="703" y1="${y(j*step)}" y2="${y(j*step)}" stroke="#c8d9d4"/><text x="46" y="${y(j*step)+5}" text-anchor="end" font-size="13" fill="#456561">${n(j*step)}</text>`;
  }
  art+='<text x="18" y="20" font-size="14" fill="#456561">kW</text>';
  for(const a of e.rows){
    const px=x(a.h);
    let top=0;
    const bands=[[a.nuclear,'nuclear'],[a.wind,'wind'],[a.pv,'pv'],[a.gas,'gas']];
    for(const [value,k] of bands){
      art+=`<rect x="${px-9}" y="${y(top+value)}" width="18" height="${y(top)-y(top+value)}" fill="${colors[k]}"/>`;
      top+=value;
    }
    if(a.missing>.001){
      art+=`<rect x="${px-10}" y="${y(a.need)}" width="20" height="${Math.max(2,y(a.serving)-y(a.need))}" fill="${colors.gap}" stroke="#fff" stroke-width=".9"/>`;
    }
    if(a.h%3===0||a.h===23)art+=`<text x="${px}" y="308" fill="#456561" font-size="14" text-anchor="middle">${a.h}时</text>`;
  }
  const curve=e.rows.map(a=>[x(a.h),y(a.need)]);
  art+=path(curve,'white',6)+path(curve,'#133e42',3.3);
  art+=path(e.rows.map(a=>[x(a.h),y(a.serving)]),'#8b273b',1.8,'4 4');
  art+=`<circle cx="${x(selected)}" cy="${y(e.rows[selected].need)}" r="5" fill="white" stroke="#163e3d" stroke-width="3"/>`;
  art+=e.rows.map(a=>`<rect data-hour="${a.h}" x="${x(a.h)-13.5}" y="14" width="27" height="288" fill="transparent"><title>${hr(a.h)} 需要 ${n(a.need)} kW，缺 ${n(a.missing)} kW</title></rect>`).join('');
  return `<svg viewBox="0 0 720 320" role="img" aria-label="逐小时本地潜在电源和需求">${art}</svg>`;
}
function ledger(a){
  const energy=stats.electric;
  return `<div class="panel"><h2 id="clock">${hr(a.h)} 时段收支</h2>
   ${cell('需求 / 送达',n(a.need)+' / '+n(a.serving)+' kW')}
   ${cell('风、光、核可用',n(a.available)+' kW')}
   ${cell('燃气实际调度',n(a.gas)+' kW')}
   ${cell('储能充入 / 放出¹',n(a.charge)+' / '+n(a.discharge+a.hospital)+' kW')}
   ${cell('向邻城送 / 从邻城收',n(a.sell)+' / '+n(a.buy)+' kW')}
   ${cell('可用但未消纳',n(a.spill)+' kW')}
   ${cell('未满足负荷',number(n(a.missing,1)+' kW',a.missing>.001))}
   ${note('¹ 含医院专用放电 '+n(a.hospital,1)+' kW。小时末公用存电 '+n(a.soc,1)+' kWh，医院专用 '+n(a.reserve,1)+' kWh。')}
   ${a.feederGap>.001?call(a.drop||'G1 配送受限','其中 '+n(a.feederGap,1)+' kW 受输送能力限制，增加发电量无法单独解决。',true):''}
   ${a.drop&&!a.feederGap?call(a.drop,'此时段切换到事故情景。',true):''}
  </div>`;
}
function electric(){
  const e=stats.electric, l=stats.land;
  const compare=[
    ['不加措施',{battery:0,move:0,deal:false}],
    ['商场预冷',{battery:0,move:100,deal:false}],
    ['只用电池',{battery:600,batteryRate:300,protect:0,move:0,deal:false}],
    ['只开互助',{battery:0,move:0,deal:true}],
    ['公用与医院分开',{battery:800,batteryRate:300,protect:35,move:100,deal:false}],
    ['当前设置',{}]
  ].map(([title,mods])=>{
    const p=power(plan,l.pop,{...u,...mods});
    return [title,n(p.at19.missing),n(p.total.missing,1),n(p.total.spill),n(p.total.buy),n(p.backupHours,1)];
  });
  return top(e.worst.missing>.01?`${hr(e.worst.h)} 的最大缺口为 ${n(e.worst.missing)} kW`:'这一日的 24 个小时都能满足需求',
    '按小时核算电源、输送、储能和互供。切换情景查看风光不足、检修或联络线受限的影响。',
    goEdit('改电源与储能',2)+download('power','导出逐时表'))+
    `<div class="layout wide"><figure>
    <div class="chart"><div id="plot">${chart(e)}</div>${legend([[colors.nuclear,'核电分配'],[colors.wind,'风电'],[colors.pv,'光伏'],[colors.gas,'燃气调度'],['#133e42','需求实线'],['#8b273b','送达虚线'],[colors.gap,'缺口']])}
    <div class="timeline"><label for="hour">选时刻</label><input type="range" min="0" max="23" step="1" value="${selected}" id="hour"><output class="time" for="hour">${hr(selected)}</output></div></div>
    <figcaption>柱高表示本地可用风光核加实际调度燃气，含未消纳部分。送达量另计电池和互供。点柱或拖动查看各小时。东南下游 E3 为概念选址，分配给本区的功率仍按情景假设计算。</figcaption>
    ${actions(preset('base'),preset('shift'),preset('safe'),preset('trade'),preset('calm'))}
    </figure><div id="ledger">${ledger(e.rows[selected])}</div></div>`+
    `<section>${figures([
      ['当日总需求',n(e.total.need/1000,2)+' MWh','峰值 '+n(e.peak.need)+' kW'],
      ['当日未消纳',n(e.total.spill/1000,2)+' MWh','可用出力上限减实际利用'],
      ['18–21 时仍缺',n(e.evening,1)+' kWh','全日缺 '+n(e.total.missing,1)+' kWh'],
      ['医院独立供应',n(e.backupHours,1)+' 小时',e.unsupported>0?'供电功率还差 '+n(e.unsupported,1)+' kW':'按 '+n(u.critical)+' kW 关键负荷']])}</section>
    <section>${part('先改用电时间，再决定电池多大',table(['同一人口与天气','19 时缺 kW','全日缺 kWh','未用 kWh','调入 kWh','医院备用 h'],compare,5))}
    ${note('预冷前移 100 kW 两小时。只用电池按 600 kWh / 300 kW，全部公用。分开方案为 800 kWh / 300 kW，医院独占 35%，并前移制冷。互助使用当前协商上限。所有选项均为试算。')}</section>
    <div class="pair">${part('电池的两个上限',
      cell('公用可存 / 最大放电',n(e.spare)+' kWh / '+n(e.sharedKW)+' kW')+
      cell('医院专用 / 最大放电',n(e.ring)+' kWh / '+n(e.protectedKW)+' kW')+
      call('医院保障目标由你们决定','若按 4 小时试验目标，需要预留至少 '+n(u.critical*4/Math.sqrt(.9),1)+' kWh 和 '+n(u.critical)+' kW。专用部分假设已预充且能独立切换。')+
      actions(preset('hospital'),jump('cases','看真实案例')))}
    ${part('光伏先看占地，再看时刻',cell('地面阵列估计',n(e.ground,1)+' kWp')+cell('高中屋顶估计',n(e.roof,1)+' kWp')+
      note('地面 54,000 m² × '+n(u.cover,1)+'% 铺设比例，S3 屋顶 453.6 m² × 35%。都按组件 0.20 kWp/m² 估。多云和夜间按逐时曲线折减。')+
      call('G1 是独立约束','主配电设施假定最多通过 '+n(u.g1)+' kW。联络线最多 '+n(u.tie)+' kW。按当前方案，全天可外送上界 '+n(e.total.offer)+' kWh，实际试算送出 '+n(e.total.sell)+' kWh。'))}</div>`+
    detail('逐时口径与假设',
    `19 时未移峰需求为 600 × ${u.fixed} + ${n(l.pop,1)} × ${u.personLoad} + ${u.business} = ${n(e.at19.baseline,1)} kW。其余各时按住宅、非住宅两套假设曲线分别缩放。已从 18 时、19 时各移 ${n(e.shift,1)} kWh 到 12 时、13 时。最多前移相应晚间负荷的 25%，暂按等量转移。`,
    '风电按 3 台各 100 kW、固定出力比例。E3 是分配给本区的小时功率假设，不能从微型核电站外壳尺寸推出额定容量。燃气最高可调 '+n(u.gas)+' kW。功率均按净可用交流口径。未模拟燃机爬坡、电网潮流、季节或实际许可。',
    '先用风光核满足本地需求，不足时依次调燃气、放电、按协议调入。富余时先给公用电池充电，再按协议送出，剩余记为未消纳。G1 限制主网送达及外送、充电的合计。电池往返效率假设 90%，充放电效率各取平方根。公用仓从空开始，日末存量单列。',
    '医院专用部分功率和电量独立锁定，只有 G1 中断时才启动。商用冷库、医院应急切换开关、真实负荷和合同都需核实。能量以 kWh 计，一小时平均功率 kW 乘一小时即该时段电量。')+
    detail('查看 24 小时能量表',table(['时','需求','可用风光核','气','充','放¹','买','卖','未用','未供','公用余量'],e.rows.map(a=>[hr(a.h),...[a.need,a.available,a.gas,a.charge,a.discharge+a.hospital,a.buy,a.sell,a.spill,a.missing,a.soc].map(x=>n(x,1))]),selected));
}


const meter=(title,used,max,units,caption='')=>`<div class="bar"><div class="row" style="border:0;padding:0"><span>${title}</span><span>${number(n(used,1)+' / '+n(max,1)+' '+units,used>max)}</span></div><div class="meter"><i style="width:${Math.min(100,100*used/Math.max(max,.001))}%;background:${used>max?'#bf5239':'#118675'}"></i></div>${note(caption)}</div>`;
function living(){
  const {land:l,goods:g}=stats;
  return top(`人均 ${n(l.per,1)} m²，谁家更挤？`,'面积按模型底面折算，扣除假设的公共与非使用部分。人均指标按全体居民加权。',goEdit('改户均人数和面积',0)+goEdit('改库存和用水',3)+download('land','导出土地与水源'))+
  figures(l.homes.map(h=>[labels[h.key]+' · '+n(h.count)+' 户',number(n(h.per,1)+' m²/人',!h.pass),`户均 ${n(u[h.key],1)} 人，可用 ${n(h.perHome,1)} m²`]).concat([['河心公园',n(l.park,1)+' m²/人','不含西北预留地和球场']]))+
  call('临河住宅，公共岸线','六栋公寓在模型中朝河的视线均无遮挡。A02、A03、A05、A06 有专用小路直通公共步道。A01 靠近银溪站站楼，A04 靠近高中。单户河景、防洪安全和家庭能否负担租金与通勤费仍需核实。')+
  `<section>${part('户型压力测试',table(['户型','假设层数','户均建筑面积','可用比例','每户可用','按目标最多住','压力情景'],l.homes.map(h=>{
    const max={D:8,R:4,A:4}[h.key];
    return [labels[h.key],h.floor,n(h.gross/h.count,1)+' m²',n(h.key==='A'?u.flat:u.net)+'%',n(h.perHome,1)+' m²',h.limit+' 人',max+' 人时 '+number(n(h.perHome/max,1)+' m²/人',h.perHome/max<u.goal)];
  })))}
  ${note(`目标 ${u.goal} m²/人是小组选用的比较线。独栋 2–8 人、联排 1–4 人来自项目书，公寓住 4 人仅作压力测试。户均情况不能说明每户都达标。`)}
  ${actions(preset('growth'),preset('base'))}</section>
  <div class="pair">${part('入学与开放空间',l.seats.map((b,i)=>meter(['小学','初中','高中'][i],b.need,b.capacity,'人',b.remaining<0?'约需补 '+n(Math.ceil(-b.remaining))+' 个学位':'按本轮假设剩余约 '+n(b.remaining)+' 个学位')).join('')+
  call('先看学位，再动用预留地',`西北 P6 约 ${n(plan.reserveArea/10000,2)} 公顷目前是开放草地，相当于每人 ${n(l.reserve,1)} m²。若缺学位，先核实各年级人数和教室余量，再讨论扩校，保持公共岸线连续。`))}
  ${part('居民食物从哪里来',cell('每天干粮',n(g.dry,1)+' kg')+cell('每天鲜食',n(g.fresh,1)+' kg')+cell('干粮 / 鲜食能撑',n(g.grainDays,1)+' / '+n(g.freshDays,1)+' 天')+
  meter('仓储面积需求',g.storage,g.room,'m²','B1 商场暂划 100 m²，拟另将短期周转品分至两岸街铺。')+
  cell('北侧上游农地 F1 + F2',n(l.farmArea,2)+' m²')+
  note(plan.farms.map(f=>`${f.id} ${n(f.areaM2,2)} m²`).join('，')+'，共 '+(l.farmArea/10000).toFixed(5)+' 公顷。面积含田间作业面，产量尚未核实，食物仍按全部区外采购安排。按每车可运 2 t，每天约 '+g.loads+' 车次，建议避开上学高峰和步行主街。'))}</div>
  <div class="pair">${part('净水与污水分别算',meter('净水需求',g.water,u.waterPlant,'m³/日','家庭生活 '+n(g.domestic,1)+' m³/日，另留 20% 公建用水。')+meter('污水处理',g.waste,u.sewage,'m³/日','暂按供水量的 80% 回流。超出能力时先落实扩容或协议处理。')+
    call('应急净水约 '+n(g.waterBackup,1)+' 天',`按 ${link(4,'WHO 紧急供水参考')} 每人每天 15 L，需 ${n(g.emergency,2)} m³/日。该量级用于应急，平日按 ${n(u.water)} L/人·日另算。`))}
  ${part('加宽车道的下游代价',cell('新增陆上硬化带约',n(plan.addedPavement)+' m²')+cell(n(u.rain)+' mm 降雨新增径流',n(g.runoff,1)+' m³')+
    cell('按 '+g.rain.runoffDepth+' m 深折算所需有效面积',n(g.rainGarden)+' m²')+note('比较两座桥及引道拓宽前后，扣除河面和原有路口的重叠面积。上下层投影重合处只算一次。原、现径流系数暂设 0.25 和 0.90。')+
    call('先截流，后分段排放','仅对适宜清洁径流考虑下凹绿地。车道初期雨水和工业地块独立收集处理。要向下游组通报排水时刻、流量和水质。')+actions(jump('water','核对雨水花园容量')))}</div>`+
  detail('哪些量还要量实物或问邻组','独栋、联排按板面宽 × 深 × 1.44 × 层数。公寓 6 栋，每栋 10 层、每层 5 套。没有户内图，墙体、楼梯、设备和公摊按比例估算。学校容量取可调班额假设，未从白模直接推断。','干粮与鲜食按储存和运输重量假设做物流预算，未评估营养或热量。仓储按干粮每平方米 250 kg、鲜食 125 kg，再乘 1.5 留出通道。占地、承重、保质期和冷链都要核实。净水厂、污水厂、冷库和储能均为待落实能力，板上没有虚构新建筑。');
}
function riverMap(){
  const {water,gardens,fittings,shade}=plan.ecology;
  const zone=id=>plan.zones.find(z=>z.id===id);
  const polygon=(points,fill,stroke=fill,width=.6)=>
    `<polygon points="${points.join(' ')}" fill="${fill}" stroke="${stroke}" stroke-width="${width}"/>`;
  const area=(id,color)=>zone(id).lines.map(pts=>polygon(pts,color)).join('');
  const text=(x,y,title,anchor='middle')=>`<text x="${x}" y="${y}" text-anchor="${anchor}">${title}</text>`;
  const label=({x,y},title,right,dy=0)=>{
    const end=right?561:199, elbow=right?454:306;
    return path([[x,y],[elbow,y+dy],[end,y+dy]],'#527b78',1)+
      text(end,y+dy-6,title,right?'end':'start');
  };
  const [north,check,south]=['W0','W1','W2'].map(id=>water.find(w=>w.id===id));
  const bank=plan.blocks.filter(b=>b.key==='A');
  const sites=plan.blocks.filter(b=>['B3','E3'].includes(b.id));
  const walk=plan.zones.filter(z=>z.key==='trail').map(z=>
    z.lines.map(pts=>path(pts,'#fffdf2',z.width)).join('')).join('');
  const marker=({x,y,id})=>`<circle cx="${x}" cy="${y}" r="7" fill="#fff" stroke="#155c7c" stroke-width="3" ${id==='W0'?'stroke-dasharray="5 3"':''}/>`;
  return `<figure class="river-map"><svg viewBox="178 -16 404 602" role="img" aria-label="银溪自北向南。W0 指向北界外，沿途经过上游农地、工业区下游 W1、无车岛、两岸公寓与南桥，再经东南 E3 至南界 W2。">
    ${plan.farms.map(f=>polygon(f.points,'#e3d08c')).join('')}
    ${area('P4','#9dcca4')+area('P5','#9dcca4')+area('P3','#acddea')+area('P1','#93c99a')}
    ${['T2','T5'].map(id=>area(id,'#b0c3bf')).join('')}
    ${walk+area('T3','#a16b38')}
    ${shade.map(([x,y,r])=>`<circle cx="${x}" cy="${y}" r="${r}" fill="#4a9264"/>`).join('')}
    ${fittings.map(f=>polygon(f.points,f.kind==='seat'?'#974718':'#536875')).join('')}
    ${[...bank,...sites].map(b=>`<rect x="${b.x-b.w/2}" y="${b.y-b.d/2}" width="${b.w}" height="${b.d}" fill="${b.units?'#398b7e':'#efc06d'}" stroke="#39655a"/>`).join('')}
    ${[[373,60],[385,112],[389,466],[376,514]].map(([x,y])=>`<path d="M${x} ${y-17}v27m-7-8 7 8 7-8" stroke="#206885" stroke-width="3" fill="none"/>`).join('')}
    ${label(north,'W0  板外调查',false,13)+label(check,'W1  拟监测',true,11)+label(south,'W2  南界',false)}
    ${water.map(marker).join('')}
    ${farmLabels(plan).map(p=>text(...p)).join('')}
    ${text(199,81,'北端上游','start')+text(199,105,'水向南流 ↓','start')}
    ${sites.map(s=>text(s.x,s.y+s.d/2+19,s.id==='E3'?'E3  微型核电':'B3  工业区')).join('')}
    ${plan.bridges.filter(b=>b.lanes).map(b=>text(199,b.y+5,b.id+'  双层车桥','start')).join('')}
    ${bank.map(b=>text(b.x+(b.x<plan.seam?-34:34),b.y+5,b.id)).join('')}
    ${plan.bridges.filter(b=>b.access==='walk').map(b=>label({x:b.x,y:b.y},b.id+'  步行',b.x>plan.seam)).join('')}
    ${text(380,245,'无车岛')}
    ${gardens.map(g=>label(g,g.id+'  花园',g.x>plan.seam)+polygon(g.points,'#4bbd8a','#00634a',2)).join('')}
    ${text(559,501,'向下游预警','end')}
  </svg><figcaption>总图局部，北向上。黄色地块是上游农地 F1、F2。六栋深绿公寓均临河，其中 A02、A03、A05、A06 有专用小路接入公共步道。灰色石脚 RP1–8 和树荫座椅 BK1–2 沿步道布置。圆圈标示调查方向或拟议点位。</figcaption></figure>`;
}

function rainfall(g){
  const {gardenArea,effectiveArea,effectiveShare,runoffDepth,storageLimit,minimumUnstored}=g.rain;
  const scale=Math.max(g.runoff,storageLimit,rainBudget(plan,scenarios.storm.mods.rain).runoff,1);
  const bar=(title,value,kind)=>`<div class="rain-bar ${kind}"><div>${title}<strong>${n(value,1)} m³</strong></div>
    <div class="meter"><i style="width:${100*value/scale}%"></i></div></div>`;
  const buttons=[base.rain,scenarios.storm.mods.rain].map(mm=>
    `<button data-rain="${mm}" aria-pressed="${u.rain===mm}">${mm} mm</button>`).join('');
  const result=minimumUnstored>0?`至少 ${n(minimumUnstored,1)} m³ 需另行调蓄或处理`:
    g.runoff?'暂蓄上限高于增量，仍须核查汇水范围':'本场无新增径流';
  return `<div class="rain-controls"><b>只改这场雨</b>${actions(buttons)}</div>
    <div aria-live="polite" aria-atomic="true">
      ${bar(n(u.rain,2)+' mm · 新增径流',g.runoff,'rain-in')}
      ${bar('RG1 + RG2 · 暂蓄上限',storageLimit,'rain-limit')}
      ${call(result,'按雨前空置、雨中不外排也不下渗比较。只让核实可接入且水质适宜的雨水入园。车道初期雨水先截流，工业区单独收集处理。',minimumUnstored>0)}
    </div>
    ${note(`车桥及引道新增陆上硬化 ${n(plan.addedPavement,2)} m² × 雨深 ${n(u.rain,2)} mm ÷ 1,000 × 径流系数差 (0.90 − 0.25)。只算拓宽增量。`)}
    ${note(`两桥上层桥面 ${n(g.rain.upperDeckArea,1)} m²，本场径流约 ${n(g.rain.upperDeckRunoff,1)} m³。四条引道按水平投影 ${n(g.rain.rampArea,1)} m² 另计约 ${n(g.rain.rampRunoff,1)} m³。两项均为表面径流总量，单列处理，不加到陆上增量，也未分给雨水花园。`)}
    ${note(`两园占地 ${n(gardenArea,2)} m² × 有效比例 ${per(effectiveShare)} ≈ ${n(effectiveArea,1)} m²，再乘 ${runoffDepth} m 暂蓄深度。尚未核实高程、进水口和溢流路径。`)}`;
}

function water(){
  const {goods:g,land:l}=stats;
  const steps=[
    ['W0','北端上游 · 板外供水调查',`本轮需净水 ${n(g.water,1)} m³/日。先调查公共水源、枯水流量和下游生态需水，核查 F1、F2 农田径流与取水点的关系。取水仍需许可。`],
    ['W1','北部工业区下游 · 拟监测','雨前雨后对比上游与 W1 的浊度和电导率。发现异常先截留可疑排水、复采查源并通知下游。'],
    ['T3','居住岸线 · 无车岛','两岸保留公共步道，T3W、T3E 只供步行。块石保护易冲刷的岸脚，其余岸段保留植被。南桥附近两座花园拟暂存部分雨水。'],
    ['W2','南界 · 邻城联测',`拟与邻城联测 E3 下游水质。本场新增 ${n(g.runoff,1)} m³ 径流，抵达 W2 的时间和水量待测。先确认同一支流及对方取水时段，再约定错峰排水、水质复核和停排通知。`]
  ];
  return top('上游取水，下游会受什么影响？','水向南流。上游取水会减少下游可用水，硬化地面又会加快雨水汇流。取水、处理和调蓄工程均未建，图上点位待验证。',goEdit('改用水与降雨',3)+jump('trade','讨论下游协作')+download('land','导出土地与水源'))+
    `<div class="river-layout">${riverMap()}
      <ol class="river-steps">${steps.map(([id,title,body])=>`<li><span>${id}</span><div><h3>${title}</h3><p>${body}</p></div></li>`).join('')}</ol>
      ${part('雨量翻倍，两座花园能接住吗？',rainfall(g))}
    </div>
    <div class="pair river-checks">
      ${part('从原水到污水 · '+n(l.pop,1)+' 人',note('原水须经处理和水质检验才能供给居民。W0 可取量、制水损失和管网漏损未知，不能用净水需求倒推已获准取水量。')+
        meter('净水需求',g.water,u.waterPlant,'m³/日',`生活用水每人每天 ${n(u.water,1)} L，公建另加 20%。${g.waterShort?'拟定能力还差 '+n(g.waterShort,1)+' m³/日。':'仍需验证枯水期原水供应。'}`)+
        meter('污水处理需求',g.waste,u.sewage,'m³/日',`按净水需求的 80% 回流。${g.sewageShort?'处理能力还差 '+n(g.sewageShort,1)+' m³/日。':''}污水处理达标后再谈回用或排放，单场雨量另计。`))}
      ${part('E3 在谁的下游？',`<p>东南侧 E3 位于住宅区下游、南界 W2 上游。${link(6,'微型核电')}仅作概念选址。河流继续向南，仍需和供水方及邻城核对取水位置、用水需求和水质。</p>`+
        call('保留连续河岸和内陆备选地','场址尚未论证。核查洪泛、岸坡和施工排水影响，再与内陆备选地比较。W1 只跟踪北部工业区下游，E3 下游另看 W2。'))}
    </div>`;
}
const peers=[
  ['中部湖区',207,152,'共同监测','报告本城降雨、取水和排水时间，约定异常停排。','核对真实支流与监测点，交换水位和水质记录。'],
  ['东南河谷',361,233,'下游预警','提前通报暴雨径流、污水异常和施工时段，协商错峰排水。','请对方告知取水口、洪峰时间和道路中断，确认是否同一支流。'],
  ['西北山地',63,82,'调峰互助','报出正午可外送的电量和联络线限制。','询问傍晚可调电量与检修计划，先核实是否有电网互联。'],
  ['西南片区',65,237,'粮食备援','提供 B1 的临时分拨和合并订单，讨论两岸街铺代售。','核实粮源、每天可送吨数和运输时效。地图不能证明这里有农业产能。'],
  ['南部河口',205,288,'替代运输','分享道路通行和列车余位信息，协调错峰收货。','询问可绕行通道、冷链和装卸时间，不能由海岸位置推定港口存在。']
];
function regional(){
  const shapes=['M130 106 Q201 57 275 99 L290 174 228 217 162 191 124 160Z','M312 166 L413 152 442 254 356 288 294 230Z','M9 45 Q58 -3 138 34 L137 96 109 149 21 130Z','M20 185 L109 160 142 241 61 288 9 257Z','M155 242 L227 221 286 272 246 312 154 312 127 274Z'];
  const peer=peers[partner];
  const water='M384 15 Q291 49 361 91 T366 180 Q391 230 358 264 T328 327';
  return `<figure class="region"><svg viewBox="0 0 470 346" aria-label="六城相对位置，右上为银溪平原，水往南。">
    <path d="M0 320 Q142 304 266 317 T470 290 V346 H0Z" fill="#c3e4eb"/>
    ${shapes.map((s,i)=>`<path d="${s}" fill="${i===partner?'#fae5b5':'#deece2'}" stroke="${i===partner?'#ab792a':'#9ebcb0'}" stroke-width="1.3"/>`).join('')}
    <path d="M280 38 Q341 6 416 21 L439 119 370 145 289 119Z" fill="#006b5c"/>
    <path d="M167 125 Q203 83 241 137 T200 198 Q139 184 167 125Z" fill="#a8d9e4"/>
    <path d="${water}" fill="none" stroke="#77c7dc" stroke-width="5" stroke-dasharray="6 4"/>
    ${path([[325,94],[peer[1],peer[2]]],'#8a5421',2.7,'7 5')}
    ${peers.map(([name,x,y],i)=>`<text x="${x}" y="${y+4}" text-anchor="middle" font-weight="bold" font-size="14" fill="${i===partner?'#764514':'#205043'}" stroke="${i===partner?'#fae5b5':'#eef4ea'}" stroke-width="4" paint-order="stroke">${name}</text>`).join('')}
    <text x="359" y="75" text-anchor="middle" font-size="17" fill="white" font-weight="bold" stroke="#006b5c" stroke-width="5" paint-order="stroke">银溪平原</text>
    <text x="202" y="337" fill="#215c70" font-size="13" text-anchor="middle">南部海域</text>
    <path d="M452 115 V28 M447 36 L452 28 457 36" fill="none" stroke="#306c4c" stroke-width="2"/>
    <text x="445" y="125" font-size="12" text-anchor="middle" fill="#205043">风向北</text>
    <path d="M446 187 V275 M441 267 L446 275 451 267" fill="none" stroke="#22758d" stroke-width="2"/>
    <text x="446" y="178" font-size="12" text-anchor="middle" fill="#215c70">水向南</text>
  </svg><figcaption>依据老师 2026–27 地图的相对方位重绘。蓝虚线仅示意总体水向，棕虚线表示商谈对象。实际河网、道路和联络线仍要双方确认。</figcaption></figure>`;
}
function depot(){
  const {west,east,backup}=r.paths[u.closed].freight;
  const {land:l,goods:g}=stats;
  const westKg=g.need*l.west/l.pop, eastKg=g.need-westKg;
  const paint=(route,c,dashes='')=>{
    const pts=route[2].map(idx=>r.xy[idx]);
    return path(pts,'#fbfffa',9)+path(pts,c,5,dashes)+pinAt(...pts.at(-1),c);
  };
  const mark=paint(backup,'#9f4825','7 5')+paint(west,'#176858')+paint(east,'#235b99');
  return `<div class="pair"><figure>${cityMap(deckOverlay(plan,r,backup[3])+mark)}
    ${legend([['#176858','北口至 B1'],['#235b99','东口至 M03'],['#9f4825','东口至 B1 备选']])}
    <figcaption>图内是候选分拨路径。边界外的公路、货源和装卸许可仍待邻组确认。第三条是替代路径，不能计作一份额外供货。</figcaption></figure>
    ${part('让两岸分别收货',table(['图内路径','距离','常规安排'],[
      ['北口至 B1',n(west[0])+' m','西岸 '+n(westKg)+' kg/日'],
      ['东口至 M03',n(east[0])+' m','东岸 '+n(eastKg)+' kg/日'],
      ['东口至 B1',n(backup[0])+' m','改走'+bridge[backup[1]]+' '+layerName(backup[3])]])+
      call('先保鲜，再决定分给谁',`北口断路时，可从东口改送 B1。${u.closed==='T2'?'北桥同时中断，需经南桥绕行并避开校门。':'北桥可用时，优先避开南侧学校。'} 建议 10–15 时错峰卸货，街铺仅短暂停靠与周转。`)+
      note('按两岸人口分配日常净重。需核实 B1 冷库、M03 卸货空间和车辆转弯半径。跨城车辆排班、食物冷藏和伙伴库存都需要单独确认。')+actions(goEdit('试算交通中断',1),preset('storm'),preset('base')))}
  </div>`;
}
function trade(){
  const {electric:e,goods:g,roads:t}=stats;
  const peer=peers[partner];
  return top('银溪平原能交换什么？',u.deal?'模拟签约后 09–16 时送出、18–22 时调入。时段均为左闭右开，尚未获得真实承诺。':'本城位于东北河流平原。尚无协议，外送、调入和替代粮源均未计入。',goEdit('商定数量',4)+download('proposal','保存提案'))+
   `<div class="layout"><div>${regional()}</div><div>${part('选一座邻城谈合作',actions(...peers.map((p,i)=>act(p[0],`data-partner="${i}" aria-pressed="${i===partner}"`))))}
    ${call(peer[0]+' · '+peer[3],peer[4])}<h3>需要对方确认</h3><p>${peer[5]}</p>
    ${note('今年的地图尚未标邻城名字。这里按方位暂称，所有城市均为候选伙伴。以下全城上限必须在伙伴间分摊。')}
    ${actions(act(u.deal?'取消试算协议':'试算签约后的结果','data-deal',true),download('trade','导出分时交换'))}
    </div></div>
    <section>${part('谈判前先扣除本地需求',table(['议题','本城可提议','本城希望获得','当前情景实际计入'],[
      ['电力',n(e.best.offer)+' kW 峰值可送',n(Math.max(...e.rows.map(a=>a.inlet)))+' kW 峰值可调入',n(e.total.sell)+' kWh 送出 / '+n(e.total.buy)+' kWh 调入'],
      ['干粮',n(g.aid/1000,2)+' t 额外可调上限',n(g.dry)+' kg/日常规采购','未对外承诺库存'],
      ['应急到货','协商备用分拨',n(g.lost)+' kg/日中断量',n(g.accepted)+' kg/日替代到货'],
      ['通勤','站前换乘、错峰收货','早峰 15 分钟约 '+Math.ceil(t.journeys.railWave)+' 个乘车位','跨城列车班次待核实'],
      ['下游保护','拟拦蓄 '+n(g.runoff,1)+' m³ 新增径流','共享水位和取水口预警','排水工程尚待设计']
    ]))}${note(`09 至 16 时外送，18 至 22 时调入，按逐小时确认的上限结算。没有线路时将联络线上限改为 0。常规食物采购按计划到货，替代到货另计，不能把同一批干粮许给多座城市。`)}</section>
   ${depot()}
  <div class="pair">${part('如果进货路线中断',cell('每天常规缺货 / 替代到货',n(g.lost)+' / '+n(g.accepted)+' kg')+cell('未补部分每天动用',n(g.residual)+' kg 库存')+
      call(u.roadDays+' 天后仍缺 '+n(g.dryGap+g.freshGap,1)+' kg',`干粮缺 ${n(g.dryGap,1)} kg，鲜食缺 ${n(g.freshGap,1)} kg。拟保留 ${u.stockFloor} 天干粮，超出预计动用量与保留量的部分才能商谈外借。断电时还要核实冷链。`,g.dryGap+g.freshGap>0)+actions(preset('storm'),goEdit('改中断比例',3)))}
      ${part('把交换条件写清楚',`<p>先约定物资种类、交付地点与时段，再写每日上限、备用路线和费用。供电按每小时签收，双方有权在本地关键负荷不足时减供并提前通知。</p>
      <p>施工时保留河岸，限制雨天土方作业。北向风会把部分影响带向北侧图外，南侧来风也可能影响本城。水向南流，需要与可能的下游共享浑浊度、排水时段和异常通知。</p>`+actions(jump('power'),jump('living')))}</div>`+
      detail('分时外送与调入限额',table(['时段','可送上界 kW','可调入 kW','试算送出 kW','试算调入 kW','未补足 kW'],e.rows.map(a=>[hr(a.h),...[a.offer,a.inlet,a.sell,a.buy,a.missing].map(x=>n(x,1))])))+
      detail('库存和协议的边界','正常到货按居民每天所需重量安排，未认定供货城市。中断时按同一比例削减两类到货，替代物资也按原构成补足。假设库存可用、仓储和运输条件满足，未模拟食品变质。干粮可调量先扣除整个中断期预计动用与保底量。','协议试算仅改变电力和替代物流。未把可讨论的医院转诊、校际学位、施工调蓄或干粮外借当作既成交易。实际承诺前，需用双方逐日库存与逐时负荷复核。');
}


function cases(){
  return top('四座城市，四种应对办法','点击案例试算会重置为首期人口与天气，再改动对应条件。项目数据来自公开资料，本城参数由小组假设。')+
    `<div class="pair">${sources.slice(0,4).map((s,i)=>`<article class="case"><h3>${s.place}</h3><h2>${s.title}</h2>
      <div class="digit">${s.spec}</div><p>${s.story}</p>${call('用在银溪平原',s.apply)}
      ${actions(link(i,'原始资料'),act('带入本城试算','data-case="'+s.preset+'"',true))}</article>`).join('')}</div>
    <section>${part('来源与核对范围',sources.map((s,i)=>`<p class="source">${i+1}. ${s.cite} ${link(i,s.url)}</p>`).join(''))}</section>`+
    note('区域位置、水向与风向来自课堂课件第 12–13 页，住宅与模型要求来自项目书第 2、4–5 页。未复印教材。外部网页需联网，页面和试算可完全离线使用。');
}
function file(name,body){
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([String.fromCharCode(0xfeff),body],{type:name.endsWith('csv')?'text/csv;charset=utf-8':'text/plain;charset=utf-8'}));
  link.download='Silverville-'+name;
  document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
}
function save(kind){
  if(en)return exportEnglish(kind,{plan,r,u,stats,partner,scenario:$('scenario').value,file});
  const {land:l,electric:e,goods:g,roads:t}=stats;
  if(kind==='proposal'){
    const p=peers[partner];
    const lines=['银溪平原与'+p[0]+'的协作提案（未签署）','议题　'+p[3],'可以讨论　'+p[4],'请对方确认　'+p[5],
      '本轮假设人口 '+n(l.pop,1)+'。以下均为全城上限，多个伙伴须合计，须扣除已签约量。',
      '最多外送 '+n(e.best.offer,1)+' kW，发生在 '+hr(e.best.h)+'。拟 09–16 时按小时送电，18–22 时按小时受电，请附分时表。希望调入上限 '+n(Math.max(...e.rows.map(a=>a.inlet)),1)+' kW。',
      '上游农地 F1、F2 共 '+n(l.farmArea,2)+' m²，产量未计入。拟在南界 W2 联测 E3 下游水质，并共同核对公共供水取水点。',
      '正常采购干粮 '+n(g.dry,1)+' kg/日、鲜食 '+n(g.fresh,1)+' kg/日。若常规物流中断 '+u.delivery+'%，替代到货需求 '+n(g.lost,1)+' kg/日。',
      '计划日常从北口进 B1、东口进 M03，10–15 时卸货。北口中断时东口至 B1 经'+bridge[r.paths[u.closed].freight.backup[1]]+' '+layerName(r.paths[u.closed].freight.backup[3])+'，图内约 '+n(r.paths[u.closed].freight.backup[0])+' m，图外待对接。',
      '早高峰 15 分钟城铁希望安排 '+Math.ceil(t.journeys.railWave)+' 人。水系和路口连通性、风向和下游排水影响需共同确认。',
      '对方现有余量 ______　交付地点与方式 ______　承诺时段 ______　计价与分摊 ______',
      '发生中断时先保护本地关键服务。减供应提前多少时间通知 ______　备用方案 ______',
      '双方确认人 ______　复核日期 ______　其他已签约占用量 ______'];
    file('Proposal.txt',lines.join('\r\n'));return;
  }
  let rows;
  if(kind==='transport'){
    rows=[['桥与方向','小时当量','高峰折小时','双向两车道对照（当量小客车/时）','双层合计上限（当量小客车/时）','负荷率','积车'],
      ...t.bridges.map(b=>[direction(b),b.vph,b.peak,b.before,b.cap,b.ratio,b.queued]),
      [],['线路','出发站','到达站','小时乘客','最忙15分钟','折算15分钟位置','跨河桥','所用桥层'],
      ...t.legs.map(b=>[b.line,station(b.from),station(b.to),b.passengers,b.wave,t.suspended.includes(b.line)?0:b.cap/4,r.legs[b.i].bridge,layerName(r.legs[b.i].layer)]),
      [],['住址','户数','最近站','到站步行（m）','沿坡步行至上车点（m）'],...t.access.map(a=>[a.i,a.units,station(a.nearest),a.m,homeWalk(r,t,a.i)]),
      [],['上班目的地','早峰上班人次占比（假设，%）'],...Object.entries(r.work).map(([id,share])=>[id,100*share])];
    rows.push([],...bridgeRows(plan,r,t));
  }else if(kind==='land'){
    rows=landRows(plan,stats);
  }else if(kind==='trade'){
    rows=[['时段','可外送kW','希望调入kW','试算外送kW','试算调入kW','缺口kW','协议状态'],...e.rows.map(a=>[hr(a.h),a.offer,a.inlet,a.sell,a.buy,a.missing,u.deal?'假设签约':'未签'])];
  }else{
    rows=[['时段','原需求kW','前移净变化kW','需求kW','风kW','光kW','东南下游 E3 核电分配kW','气实际kW','电池充电kW','公用放电kW','医院放电kW','外送kW','调入kW','未消纳kW','送达kW','缺kW','公用存量kWh','医院存量kWh','G1实际kW','G1上限kW'],
      ...e.rows.map(a=>[hr(a.h),a.baseline,a.change,a.need,a.wind,a.pv,a.nuclear,a.gas,a.charge,a.discharge,a.hospital,a.sell,a.buy,a.spill,a.serving,a.missing,a.soc,a.reserve,a.gridUse,a.g1])];
  }
  rows.push([],['情景人口',l.pop],['假设（非实测）','值']);
  for(const [,fields] of flds)for(const [k,label]of fields)rows.push([label,u[k]]);
  file(kind+'.csv',rows.map(row=>row.map(v=>'"'+(typeof v==='number'?+v.toFixed(5):String(v).replaceAll('"','""'))+'"').join(',')).join('\r\n'));
}
function translate(){
  const tr=(cn,english)=>en?english:cn;
  document.documentElement.lang=tr('zh-CN','en');
  document.title='Silverville | '+tr('城市承载力与邻城协作','City capacity and regional planning');
  document.querySelector('.brand strong').textContent=tr('城市承载力','City capacity');
  const texts={caseLabel:['情景','Scenario'],lang:['EN','中文'],inputs:['调整假设','Assumptions'],reset:['重置','Reset'],return:['回沙盘','Back to model'],closeEdit:['取消','Cancel'],apply:['更新试算','Apply']};
  for(const [id,pair]of Object.entries(texts))$(id).textContent=tr(...pair);
  document.querySelector('.dialogbar h2').textContent=tr('调整情景假设','Scenario assumptions');
  document.querySelector('.dialogfoot span').textContent=tr('仅本次页面有效，所有主题共用。','Changes apply across tabs during this visit.');
  document.querySelector('footer span').textContent=tr('银溪平原首期　1∶1200　教学推演','Silverville, phase one. Scale 1:1,200.');
  document.querySelector('footer span:last-child').textContent=tr('人口、负荷、班次、库存和交易均可调整。实际需求与邻城协议待核实。','Classroom estimates. Demand, service limits and trade agreements are unverified.');
  const was=$('scenario').value;
  for(const o of $('scenario').options)o.textContent=tr(modes[o.value]?.label||'自定义',scenariosEN[o.value]);
  $('scenario').value=was;
  nav.setAttribute('aria-label',tr('查看主题','Planning topics'));
  for(const b of nav.children)b.textContent=tr(pages[b.dataset.go],titles[b.dataset.go]);
}
$('lang').onclick=()=>{
  en=!en;translate();show();
  if(parent!==window)parent.postMessage({type:'silverville:locale',lang:en?'en':'zh'},'*');
};
window.addEventListener('keydown',e=>{
  if(e.key.toLowerCase()==='l'&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!$('edit').open&&!e.target.matches?.('input,textarea'))$('lang').click();
});
function englishAction(patch){
  if(patch.file)return save(patch.file);
  if(patch.edit!==undefined)return edit(patch.edit);
  if(patch.tab)tab=patch.tab;
  if(patch.origin)origin=patch.origin;
  if(patch.dest)dest=patch.dest;
  if(patch.vehicle)vehicle=patch.vehicle;
  if(patch.selected!==undefined)selected=patch.selected;
  if(patch.partner!==undefined)partner=patch.partner;
  if(patch.deal!==undefined||patch.rain!==undefined){
    if(patch.deal!==undefined)u.deal=patch.deal;
    if(patch.rain!==undefined)u.rain=patch.rain;
    $('scenario').value='custom';compute();
  }else if(patch.preset)switchTo(patch.preset);
  else show();
  if(patch.tab||patch.preset)window.scrollTo(0,0);
}
function show(){
  for(const b of nav.children){
    if(b.dataset.go===tab)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');
  }
  if(en)return renderEnglish({plan,r,sources,u,stats,tab,origin,dest,vehicle,deck,selected,partner,scenario:$('scenario').value,actions:englishAction});
  main.innerHTML=({overview,transport,power:electric,living,water,trade,cases})[tab]();
}
function compute(){
  stats=assess(plan,r,u);show();
}
function changeHour(v){
  selected=Number(v);const e=stats.electric;
  $('hour').value=selected;
  $('plot').innerHTML=chart(e);
  $('ledger').innerHTML=ledger(e.rows[selected]);
  document.querySelector('output').textContent=hr(selected);
}
document.addEventListener('click',ev=>{
  const btn=ev.target.closest('[data-hour],button');
  if(!btn)return;
  const d=btn.dataset;
  if(d.deck){
    deck=d.deck;
    show();
    main.querySelector('[data-deck="'+deck+'"]').focus({preventScroll:true});
    return;
  }
  if(d.hour!==undefined)changeHour(d.hour);
  if(d.go){
    tab=d.go;show();window.scrollTo(0,0);
    nav.querySelector('[aria-current]').scrollIntoView({block:'nearest',inline:'nearest'});
  }
  if(d.preset){
    switchTo(d.preset);window.scrollTo(0,0);
  }
  if(d.case){tab='power';selected=19;switchTo(d.case);window.scrollTo(0,0)}
  if(d.trip){vehicle=d.trip;show()}
  if(d.edit!==undefined)edit(d.edit);
  if(d.rain!==undefined){
    u.rain=Number(d.rain);
    $('scenario').value='custom';
    compute();
    main.querySelector('[data-rain][aria-pressed=true]').focus({preventScroll:true});
  }
  if(d.file)save(d.file);
  if(d.partner!==undefined){partner=+d.partner;show()}
  if('deal' in d){u.deal=!u.deal;$('scenario').value='custom';compute()}
});
main.addEventListener('input',e=>{if(e.target.id==='hour')changeHour(e.target.value)});
main.addEventListener('change',e=>{
  if(e.target.id==='origin')origin=e.target.value;
  else if(e.target.id==='dest')dest=e.target.value;
  else return;
  show();$(e.target.id).focus({preventScroll:true});
});
translate();
compute();
