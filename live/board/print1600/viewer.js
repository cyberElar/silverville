import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'

const $=id=>document.getElementById(id)
const data=JSON.parse($('payload').textContent)
$('payload').remove()
const {rows,files,meshes,palette}=data
const index=new Map(rows.map(r=>[r.id,r]))
const families={
  T2:['北桥','North bridge'],T3:['岛桥','Island'],T5:['南桥','South bridge'],T6:['高架铁路','Railway']
}
const sides={all:['全部','All'],'上游':['上游','Upstream'],'下游':['下游','Downstream'],'合板':['合板','Join']}
const categories={
  all:['所有类别','All parts'],main:['主体建筑','Buildings'],apartments:['公寓','Apartments'],houses:['独栋住宅','Detached houses'],
  rows:['联排住宅','Townhouses'],offices:['办公室','Offices'],civic:['公共服务','Public services'],schools:['学校','Schools'],
  shops:['商业与酒店','Shops & hotels'],energy:['工业与能源','Industry & energy'],bridges:['桥梁','Bridges'],
  railway:['高架铁路','Railway'],piers:['全部桥墩','All piers'],roadPiers:['层间桥墩','Bridge piers'],railPiers:['铁路桥墩','Rail piers'],
  beams:['铁路梁段','Rail beams'],shelters:['公交站亭','Bus shelters'],river:['滨水设施','Waterfront']
}
const colors={Ivory:'Ivory',Clay:'Terracotta',Stone:'Light grey',Sand:'Sand',Slate:'Slate',Solar:'Dark blue',Ochre:'Yellow',Red:'Red'}
const names={
  B1:'Community market',B2:'Office park',B3:'Industrial park',C1:'City hall',C2:'Courthouse',C3:'Jail',C4:'General hospital',
  E1:'Wind farm · 3 turbines',E2:'Solar array',E3:'Microreactor',E4:'Gas cogeneration',G1:'Substation',
  S1:'Elementary school',S2:'Middle school',S3:'High school',T1:'Silver Creek Station',
  'P1-A':'Island bandstand','P1-B':'South kiosk','P1-C':'North kiosk',Q1:'Station pier & steps',
  T2_North:'North arch · high',T2_South:'South arch · low',T3W:'West footbridge',T3E:'East footbridge',
  T6C:'West station approach',T6D:'Station exit',T6:'River span',T6F:'East span · barriers',T6G:'East end span'
}
const parts={D:'Detached house',O:'Office tower',L:'Townhouse row',A:'Apartment building',H:'Hotel',M:'Shop'}
const icons={
  board:'M12 3 2 8l10 5 10-5-10-5Zm-10 9 10 5 10-5M2 16l10 5 10-5',
  part:'M12 2 3 7v10l9 5 9-5V7L12 2ZM3 7l9 5 9-5M12 12v10',
  assembly:'M2 18h20M4 6v12m16-12v12M2 9h20M8 9v4m8-4v4M4 15q8-6 16 0',
  map:'M3 5 9 3l6 2 6-2v16l-6 2-6-2-6 2ZM9 3v16M15 5v16',
  fit:'M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5',
  top:'M3 5h18v14H3zM8 5v14m0-9h13m-6 0v9',
  check:'m5 12 4 4L19 6', close:'M5 5l14 14M19 5 5 19',
  help:'M9 9a3 3 0 1 1 4.3 2.7c-1.2.6-1.3 1.4-1.3 2.3M12 17v.1M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',
  full:'M3 9V3h6m6 0h6v6m0 6v6h-6M3 15v6h6',
  out:'M9 3v6H3m12-6v6h6M3 15h6v6m6 0v-6h6',
  piers:'M2 5h20M6 5v13m4-13v13m4-13v13m4-13v13M3 19h18',
  more:'M4 12h16M12 4v16', less:'M4 12h16',
  download:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6',
  locate:'M12 2v4m0 12v4M2 12h4m12 0h4M19 12a7 7 0 1 1-14 0 7 7 0 0 1 14 0m-5 0a2 2 0 1 1-4 0 2 2 0 0 1 4 0',
  undo:'M4 10h10a6 6 0 0 1 0 12H9M9 5l-5 5 5 5',
  blank:'M4 4h16v16H4z',layer:'m5 9 7-4 7 4-7 4-7-4Zm0 6 7 4 7-4M12 1v2m0 18v2'
}
const icon=k=>'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+icons[k]+'"/></svg>'
const press=(el,value)=>el.setAttribute('aria-pressed',String(value))
const val=(el,value)=>{el.textContent=value}
const safe=text=>String(text).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const title=(el,text)=>{el.title=text;el.setAttribute('aria-label',text)}
const pad=i=>String(i).padStart(2,'0')
const round=(x,n=2)=>Number(x.toFixed(n))
const priorKey='silverville.assembly.1600.v1',key='silverville.assembly.1600.r3'
const keepFrom=(value,older)=>value.filter(k=>index.has(k)&&(!older||!index.get(k).ramp))
let lang='zh',done=new Set(),saved=true
try{
  const savedR3=localStorage.getItem(key)
  const previous=JSON.parse(savedR3||localStorage.getItem(priorKey)||'{}')
  if(previous.lang==='en')lang='en'
  if(Array.isArray(previous.done))done=new Set(keepFrom(previous.done,!savedR3))
}catch{saved=false}
function save(){
  try{localStorage.setItem(key,JSON.stringify({lang,done:[...done]}));saved=true}catch{saved=false}
}
const en=()=>lang==='en'
const tx=(zh,english)=>en()?english:zh
const tr=arr=>tx(...arr)
const sideName=r=>tr(sides[r.side])
const group=r=>r.id==='T1'?'T6':r.span==='P1'?'T3':families[r.span]?r.span:null
const pier=r=>!!(r.pier||r.roadPier)
const display=r=>en()?r.english:r.name
const main=r=>['Buildings','Houses'].includes(r.group)
const angle=r=>round(((r.angle*180/Math.PI)%360+360)%360,1)%360
const short=(x,n=1)=>x.toFixed(n)
function englishName(r){
  if(names[r.id])return names[r.id]
  if(r.pier)return 'Rail pier '+pad(r.pier)
  if(r.group==='Shelters')return 'Solar shelter '+(r.route||'')+(r.id==='U09'?' · slim':'')
  if(r.group==='Bridges'){
    const base=r.span==='T2'?'North':'South'
    if(r.roadPier)return base+' pier '+r.roadPier
    if(r.deck)return base+' '+r.deck+' deck'
    if(r.ramp)return base+(r.id.endsWith('E')?' east':' west')+' ramp'
  }
  return parts[r.id[0]]||r.id
}
function categoriesOf(r){
  const k=r.id[0]
  const out=[]
  if(main(r))out.push('main')
  if(r.group==='Bridges')out.push('bridges')
  if(r.group==='Railway')out.push('railway')
  if(r.group==='Riverside')out.push('river')
  if(r.group==='Shelters')out.push('shelters')
  if(r.pier)out.push('piers','railPiers')
  if(r.roadPier)out.push('piers','roadPiers')
  if(r.railDeck)out.push('beams')
  if(main(r)){
    if(k==='A')out.push('apartments')
    if(k==='D')out.push('houses')
    if(k==='L')out.push('rows')
    if(k==='S')out.push('schools')
    if(k==='C'||r.id==='T1')out.push('civic')
    if(k==='M'||k==='H'||r.id==='B1')out.push('shops')
    if(k==='O'||r.id==='B2')out.push('offices')
    if(k==='E'||k==='G'||r.id==='B3')out.push('energy')
  }
  return out
}
const norm=s=>s.normalize('NFKC').trim().toLowerCase()
for(const job of [...new Set(rows.map(r=>r.job))].sort((a,b)=>a-b)){
  categories['job'+job]=['商家盘 '+pad(job),'Tray '+pad(job)]
}
for(const row of rows){
  row.english=englishName(row)
  row.tags=categoriesOf(row)
  row.tags.push('job'+row.job)
  row.search=norm([row.id,row.name,row.english,...(row.members||[]),row.span||'',row.side,...sides[row.side],
    ...row.tags.flatMap(k=>categories[k]),...row.shades.flatMap(k=>[k,palette[k][0],colors[k]]),
    row.id==='C3'?'prison detention 看守所':'',row.key==='D'?'single-family 独立屋':'',
    row.key==='R'?'townhomes townhouses 排屋':'',row.id==='T1'?'rail train station 火车站':'',
    row.id==='E2'?'solar panels 太阳能板':'',row.plate||''].join(' '))
}
const tabs={city:['整板','Board'],single:['单件','Part'],bridge:['装配','Assembly'],map:['底图','Map']}
let mode='city',current=null,side='all',kind='all',pending=false,assembly='T2'
let topView=false,pins=false,exploded=false,focused=false,results=rows,selectedIDs=new Set(),interest=false
const byType=(r,k)=>k==='all'||r.tags.includes(k)
const member=(r,s)=>r.members?.some(m=>norm(m)===s)
function activeRows(){
  const term=norm($('query').value)
  const words=term.split(/\s+/)
  return rows.filter(r=>(mode!=='bridge'||group(r)===assembly)&&
    (side==='all'||r.side===side)&&byType(r,kind)&&(!pending||!done.has(r.id))&&words.every(s=>r.search.includes(s)))
}
function compute(){
  results=activeRows()
  selectedIDs=new Set(results.map(r=>r.id))
  interest=side!=='all'||kind!=='all'||pending||!!$('query').value.trim()
}
function tally(){
  const n=done.size,total=rows.length
  $('tally').style.setProperty('--fraction',100*n/total+'%')
  val($('tally').querySelector('span'),tx('清点','Checklist'))
  val($('tally').querySelector('b'),n+' / '+total)
  title($('tally'),tx('已清点 '+n+' 件，打开进度与备份','Checked '+n+' parts. Open progress and backups.'))
  val($('amount'),String(results.length))
  const checked=results.filter(r=>done.has(r.id)).length
  val($('progressText'),tx('本组已清点 ','Checked ')+checked+' / '+results.length)
  $('export').disabled=!results.length
  if(current){
    const completed=done.has(current.id)
    press($('check'),completed)
    $('check').innerHTML=icon(completed?'check':'blank')+tx(completed?'已清点':'清点此件',completed?'Checked':'Check off')
    title($('check'),(completed?tx('取消清点 ','Uncheck '):tx('清点 ','Check '))+current.id)
  }
}
function drawList(scroll=false){
  const list=$('list')
  const previous=list.scrollTop,x=list.scrollLeft
  list.replaceChildren()
  if(!results.length)list.innerHTML='<div id="empty">'+tx('当前条件下没有零件','No matching parts')+'<button id="reset">'+tx('清除筛选','Clear filters')+'</button></div>'
  const fragment=document.createDocumentFragment()
  for(const r of results){
    const wrap=document.createElement('div')
    wrap.className='listitem'+(current===r?' selected':'')+(done.has(r.id)?' checked':'')
    wrap.dataset.id=r.id
    const checkedTitle=tx('清点 ','Check off ')+r.id
    const name=display(r)
    const sub=mode==='bridge'?(r.railDeck?'T6':r.roadPier?'P'+r.roadPier:''):sideName(r)
    const shade=r.shades.at(-1)
    wrap.innerHTML='<button class="item" aria-current="'+(current===r)+'" title="'+safe(r.id+' · '+name)+'">'+
      '<span class="code"><i style="--chip:'+palette[shade][1]+'"></i>'+r.id+'</span>'+
      '<span class="name">'+safe(name)+'</span><small>'+safe(sub)+'</small></button>'+
      '<button class="tick" role="checkbox" aria-checked="'+done.has(r.id)+'" aria-label="'+checkedTitle+'" title="'+checkedTitle+'"><i>'+icon('check')+'</i></button>'
    fragment.append(wrap)
  }
  list.append(fragment)
  list.scrollTop=previous;list.scrollLeft=x
  if(scroll)list.querySelector('.selected')?.scrollIntoView({block:'nearest',inline:'nearest'})
  tally()
}
function updateSelection(scroll=false){
  const old=$('list').querySelector('.selected')
  old?.classList.remove('selected')
  old?.querySelector('.item').setAttribute('aria-current','false')
  const row=current&&$('list').querySelector('[data-id="'+current.id+'"]')
  row?.classList.add('selected')
  row?.querySelector('.item').setAttribute('aria-current','true')
  if(scroll)row?.scrollIntoView({block:'nearest',inline:'nearest'})
  tally()
}
function panel(){
  const bridge=mode==='bridge'
  val($('listTitle'),bridge?tr(families[assembly]):tx('零件目录','Parts list'))
  $('sides').innerHTML=Object.entries(sides).map(([v,label])=>'<button data-side="'+v+'" aria-pressed="'+(side===v)+'">'+tr(label)+'</button>').join('')
  $('type').replaceChildren()
  const source=rows.filter(r=>(!bridge||group(r)===assembly)&&(side==='all'||r.side===side))
  for(const [k,label]of Object.entries(categories)){
    const n=source.filter(r=>byType(r,k)).length
    if(n||k===kind||k==='all')$('type').add(new Option(tr(label)+' · '+n,k))
  }
  $('type').value=kind
  press($('pending'),pending)
  $('pending').innerHTML=icon('blank')+tx('待清点','Pending')
  $('assemblyBar').hidden=!bridge
  $('assemblyBar').innerHTML=Object.keys(families).map(k=>'<button data-assembly="'+k+'" title="'+tr(families[k])+'" aria-pressed="'+(assembly===k)+'">'+k+'</button>').join('')
  for(const b of $('modes').children)press(b,b.dataset.mode===mode)
  $('stamp').hidden=bridge
  $('explode').hidden=!bridge
  $('piers').hidden=mode==='single'||bridge&&assembly==='T3'
  $('top').hidden=mode==='map'
  controlsText()
}
function bytes(s){
  const raw=atob(s),b=new Uint8Array(raw.length)
  for(let i=0;i<raw.length;i++)b[i]=raw.charCodeAt(i)
  return b
}
const docs={}
function doc(name){
  return docs[name]??=URL.createObjectURL(new Blob([bytes(data.docs[name])],{type:'application/pdf'}))
}
function link(el,name,href,download){
  el.hidden=false;el.innerHTML=icon('download')+name;el.href=href;el.download=download
}
function getPart(r,ext){return 'data:application/octet-stream;base64,'+files[r.id][ext]}
function info(r){
  if(r.id==='L18')return tx('R073 接 L19 端部。留 0.45 mm 胶缝，正面对齐橙线。','R073 adjoins L19. Keep a 0.45 mm glue gap. Face the orange line.')
  if(r.id==='E1')return tx('机头朝南，图右略偏上。三台风机共用底座。','Face south, slightly up to the right. Three turbines share a base.')
  if(r.id==='E2')return tx('九组组件低边朝南，图右略偏上。屋顶光伏在 S2。','Face the low edges south, slightly up to the right. Rooftop PV is on S2.')
  if(r.id==='E3')return tx('临水候选点。配额仅用于情景试算，尚未核准。','Candidate riverside site. Its assumed power allocation is unapproved.')
  if(r.members)return tx('对应门牌 ','Addresses ')+r.members.join(' · ')
  if(r.id==='B2')return tx('跨中缝。双板拼好后放置，收板时先取下。','Crosses the seam. Place after joining the panels and remove before separating them.')
  if(r.span==='P1')return tx('河心岛 P1 保留可拆，合板后再放上岛。','Install on removable island P1 after joining the panels.')
  if(r.pier){
    const list=rows.filter(b=>b.supports?.includes(r.pier)).map(b=>b.id).join(' · ')
    return tx('墩高 9 mm，宽顶朝上，按底图 '+pad(r.pier)+' 号位落墩。承托 ','9 mm pier, wide cap up. Use pad '+pad(r.pier)+'. Supports ')+list
  }
  if(r.railDeck)return tx('承托墩号 ','Rail piers ')+r.supports.map(pad).join(' · ')+(['T6C','T6D'].includes(r.id)?tx(' 和银溪站 T1',' and station T1'):'')+
    tx('。轨顶高 11.05 mm，标称接缝 1.25 mm。','. Rail top 11.05 mm, nominal gap 1.25 mm.')
  if(r.roadPier)return tx('置于 '+r.span+'_L 定位块和 '+r.span+'_U 之间，不能直接贴地。','Seat on '+r.span+'_L under '+r.span+'_U. Keep off the ground.')
  if(r.deck)return tx(r.deck==='lower'?'下层靠两岸桥座，四个定位块朝上。':'搭在四个层间墩上，与引道高端齐平。',
    r.deck==='lower'?'Landings on both banks, four pads up. ':'Seat flush on four piers. ')+
    tx('桥面总高 6.75 mm，标称接缝 1.25 mm。','Deck stack 6.75 mm, nominal gap 1.25 mm.')
  if(r.arch)return tx('平放打印，立起 90° 装在上层桥面。','Print flat. Turn upright 90° and install on the upper deck.')
  if(r.ramp)return tx('只用 R3 第 08 盘，清通桥洞。高端接 6.75 mm 上层桥面，留约 1.25 mm 缝。','Use R3 plate 08. Clear supports. Meet the 6.75 mm deck with a 1.25 mm gap.')
  if(r.span==='T3')return tx('对准 R3 棕框，岸端不得伸入车道。分板前先取下。','Use the R3 brown marks, clear of traffic. Remove before splitting the boards.')
  if(r.id==='T1')return tx('T6C 和 T6D 接车站两端，先试放再固定。','Fit T6C and T6D on opposite ends of the station before fixing.')
  if(r.id==='Q1')return tx('阶梯接岸，木平台伸向水面。','Steps on the bank with the timber deck over the water.')
  if(r.group==='Shelters')return tx('开口朝车道，绿色通道与橙色上车区留空。','Face traffic, keeping the green aisle and orange boarding zone clear.')
  return tx('按底图编号摆放，正面对齐橙线。','Match the printed ID and face the orange mark.')
}
function caption(){
  const r=current
  $('colors').replaceChildren()
  $('locate').hidden=!webgl&&!r
  $('check').hidden=!r
  if(!r){
    const units=results.reduce((n,v)=>n+v.units,0)
    val($('eyebrow'),tx('银溪平原　/　长边版','Silverville  /  Long river'))
    val($('title'),interest?tx('筛选结果','Filtered parts'):tx('城市装配图','City assembly'))
    val($('numbers'),interest?tx(results.length+' 件　/　'+units+' 户',results.length+' parts  /  '+units+' homes'):
      tx('600 户　/　273 件主体　/　64 件配套','600 homes  /  273 buildings  /  64 other parts'))
    val($('note'),tx('左板上游，右板下游。B2 和河心岛合板后摆放，保留可拆。','Upstream on the left. Add removable B2 and the island once the panels meet.'))
  }else{
    const tag=r.units?tx(r.units+' 户',r.units+(r.units===1?' home':' homes')):group(r)?tr(families[group(r)]):''
    val($('eyebrow'),[sideName(r),tag,tr(categories['job'+r.job])].filter(Boolean).join('　/　'))
    val($('title'),r.id+'　'+display(r))
    const size=r.dims.map(v=>round(v,3)).join(' × ')+' mm'
    const xy='X '+short(r.x,2)+'   Y '+short(r.y,2)+' mm'
    val($('numbers'),mode==='map'?xy+'   ↺ '+angle(r)+'°':size+'   /   '+xy)
    val($('note'),info(r))
    for(const name of r.shades){
      const chip=document.createElement('span')
      chip.className='swatch'
      chip.innerHTML='<i style="--chip:'+palette[name][1]+'"></i>'+safe(en()?colors[name]||name:palette[name][0])
      chip.title=palette[name][1]
      $('colors').append(chip)
    }
    const pose=document.createElement('span')
    pose.className='swatch'
    val(pose,(mode==='map'?size:'↺ '+angle(r)+'°')+(r.elevation>0?'　Z +'+round(r.elevation,3)+' mm':''))
    $('colors').append(pose)
    if(r.side!=='合板'){
      const local=document.createElement('span')
      local.className='swatch'
      val(local,tx('本板 X ','Panel X ')+short(r.x-(r.side==='下游'?380:0),2)+' mm')
      $('colors').append(local)
    }
    if(data.spares){
      const bed=document.createElement('button')
      bed.className='trayLink';bed.id='onTray'
      val(bed,tx('料盘找件','Find on tray'))
      bed.onclick=()=>tray(r.job,r.id)
      $('colors').append(bed)
    }
  }
  if(mode==='map'&&webgl||!r){
    link($('primary'),tx('沿岸 3 页','Banks · 3'),doc('Banks_A2_x3.pdf'),'Banks_A2_x3.pdf')
    link($('secondary'),tx('直拼 2 页','Panels · 2'),doc('Board_A2_x2.pdf'),'Board_A2_x2.pdf')
    $('locate').innerHTML=icon(r?'part':'map')+(r?tx('看单件','Part'):mode==='map'?tx('回整板','Board'):tx('摆放底图','Placement map'))
    if(!r&&mode==='map')val($('note'),tx('两套任选一套。100% 单面彩印，实测标尺 50 mm。原点在左上角。','Choose one set. Print single-sided at 100%. Verify the 50 mm bar. Origin at upper left.'))
  }else{
    link($('primary'),tx('彩色 3MF','3MF'),getPart(r,'3mf'),r.id+'.3mf')
    link($('secondary'),tx('单色 STL','STL'),getPart(r,'stl'),r.id+'.stl')
    $('locate').innerHTML=!webgl?icon('map')+tx('底图文件','Print PDFs'):mode==='single'?icon('locate')+tx('看位置','Locate'):icon('part')+tx('看单件','Part')
  }
  tally()
}

// Board space is in print mm, Y increasing down the page. Render space is
// X right, Y up, Z toward the bottom of the sheet. Keep as-printed axes for
// the part view, and rotate every part into its actual seat in assembly mode.
const viewport=$('viewport'),canvas=$('scene'),overlay=$('overlay'),ctx=overlay.getContext('2d')
const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.1,5200)
const controls=new OrbitControls(camera,canvas)
controls.minZoom=.35;controls.maxZoom=120;controls.screenSpacePanning=true
controls.maxPolarAngle=Math.PI*.488
const vec=(...v)=>new T.Vector3(...v)
const models=new Map(),stage=new T.Group()
const shader=color=>new T.MeshStandardMaterial({color,roughness:.7,flatShading:true})
const materials=Object.fromEntries(Object.entries(palette).map(([k,v])=>[k,shader(v[1])]))
const emphasis=shader('#f67731'),related=shader('#36b69c')
const muted=new T.MeshStandardMaterial({color:'#aab5b0',transparent:true,opacity:.23,depthWrite:false,flatShading:true})
const texture=new T.Texture()
texture.colorSpace=T.SRGBColorSpace;texture.anisotropy=8
const base=new T.Mesh(new T.BoxGeometry(760,4,570),shader('#eee9d8'))
base.position.y=-2.04;base.receiveShadow=true
const ground=new T.Mesh(new T.PlaneGeometry(760,570),new T.MeshStandardMaterial({map:texture,roughness:1}))
ground.rotation.x=-Math.PI/2;ground.receiveShadow=true;ground.position.y=-.01
const islandShape=new T.Shape(data.island.map(([x,y])=>new T.Vector2(x-380,285-y)))
const island=new T.Mesh(new T.ShapeGeometry(islandShape),ground.material)
const islandGeometry=island.geometry.attributes
for(let i=0;i<islandGeometry.uv.count;i++){
  islandGeometry.uv.setXY(i,islandGeometry.position.getX(i)/760+.5,islandGeometry.position.getY(i)/570+.5)
}
island.rotation.x=-Math.PI/2;island.receiveShadow=true;island.position.y=-.009
scene.add(island)
const floor=new T.Mesh(new T.PlaneGeometry(3500,3500),new T.ShadowMaterial({opacity:.17}))
floor.rotation.x=-Math.PI/2;floor.receiveShadow=true
const sun=new T.DirectionalLight(0xfff3df,1.98)
sun.castShadow=true;sun.shadow.mapSize.set(2048,2048)
const fill=new T.DirectionalLight(0xd9edff,.5)
fill.position.set(1,.91,-1)
scene.add(stage,ground,base,floor,sun,sun.target,fill,new T.HemisphereLight(0xfcffff,0xc9d7db,1.54))
let renderer=null,webgl=true,ready=false,drawFrame=0,explosion=0,motion=null
let extent={x:810,y:605},W=1,H=1,ratio=1,shown=[],partners=new Set(),flags=[]
const mapImage=new Image(),terrainImage=new Image()
function model(r){
  const g=new T.Group()
  g.name=r.id
  const [w,d]=r.dims
  for(const c of meshes[r.id]){
    const verts=new Float32Array(bytes(c.xyz).buffer),indices=new Uint16Array(bytes(c.tri).buffer)
    for(let i=0;i<verts.length;i+=3){
      const y=verts[i+1]
      verts[i]-=w/2;verts[i+1]=verts[i+2];verts[i+2]=d/2-y
    }
    const geo=new T.BufferGeometry()
    geo.setAttribute('position',new T.BufferAttribute(verts,3))
    geo.setIndex(new T.BufferAttribute(indices,1));geo.computeBoundingBox();geo.computeBoundingSphere()
    const mesh=new T.Mesh(geo,materials[c.shade])
    mesh.userData={id:r.id,shade:c.shade};mesh.receiveShadow=true;mesh.castShadow=true
    g.add(mesh)
  }
  stage.add(g);models.set(r.id,g)
  return g
}
function neighbours(r){
  if(!r)return new Set()
  if(r.railDeck)return new Set([...r.supports.map(i=>'T6P'+pad(i)),...(['T6C','T6D'].includes(r.id)?['T1']:[])])
  if(r.pier)return new Set(rows.filter(q=>q.supports?.includes(r.pier)).map(q=>q.id))
  if(r.id==='T1')return new Set(['T6C','T6D'])
  if(r.roadPier)return new Set([r.span+'_L',r.span+'_U'])
  if(r.deck)return new Set(rows.filter(q=>q.roadPier&&q.span===r.span).map(q=>q.id))
  if(r.arch||r.ramp)return new Set([r.span+'_U'])
  return new Set()
}
function lift(r){
  if(mode!=='bridge')return 0
  return r.arch?52:r.railDeck?56:r.roadPier?11:r.deck==='upper'?26:r.ramp?10:r.span==='T3'?16:0
}
function place(r,t){
  const g=models.get(r.id),single=mode==='single'
  g.rotation.set(single?0:(r.tilt||0),single?0:r.angle,0,'YXZ')
  if(single)g.position.set(0,0,0)
  else{
    g.position.set(r.x-380,r.elevation+lift(r)*t+(r.arch?r.dims[1]/2:0),r.y-285)
    if(r.arch)g.translateY(-r.dims[2]/2)
  }
  g.updateMatrixWorld(true)
}
function appearance(){
  partners=neighbours(current)
  for(const r of shown){
    const obj=models.get(r.id)
    const glow=pins&&pier(r),associate=partners.has(r.id)&&mode==='bridge'
    const ghost=mode!=='single'&&r!==current&&!glow&&!associate&&
      (pins||interest&&!selectedIDs.has(r.id))
    for(const m of obj.children){
      m.material=ghost?muted:glow?emphasis:associate&&(current?.railDeck||current?.deck)?related:materials[m.userData.shade]
      m.castShadow=!ghost
    }
  }
  dirtyShadows()
}
function dirtyShadows(){
  if(renderer)renderer.shadowMap.needsUpdate=true
}
function controlsText(){
  $('piers').innerHTML=icon('piers')+tx('桥墩','Piers')
  $('top').innerHTML=icon('top')+(topView?tx('立体','3D'):tx('俯视','Top'))
  $('explode').innerHTML=icon('layer')+(exploded?tx('合拢','Join'):tx('分解','Explode'))
  press($('piers'),pins);press($('top'),topView);press($('explode'),exploded)
  title($('piers'),tx('高亮当前组的桥墩','Highlight piers in this view'))
  title($('fit'),tx('显示整组，恢复镜头','Fit view'))
  title($('plus'),tx('放大','Zoom in'));title($('minus'),tx('缩小','Zoom out'))
  $('full').innerHTML=icon(document.fullscreenElement?'out':'full')
  title($('full'),document.fullscreenElement?tx('退出全屏','Exit fullscreen'):tx('全屏','Fullscreen'))
  $('full').hidden=!document.fullscreenEnabled
  val($('hint'),mode==='map'?tx('拖动平移　·　滚轮缩放　·　点选定位','Drag to pan · Scroll to zoom · Click to locate'):
    mode==='bridge'?tx('拖动旋转　·　点选部件　·　分解看装配顺序','Orbit · Select a part · Explode to see the stack'):
    tx('拖动旋转　·　右键平移　·　滚轮缩放','Drag to orbit · Right-drag to pan · Scroll to zoom'))
}
function resize(){
  W=Math.max(1,viewport.clientWidth);H=Math.max(1,viewport.clientHeight);ratio=Math.min(2,devicePixelRatio)
  if(renderer&&(canvas.width!==Math.floor(W*ratio)||canvas.height!==Math.floor(H*ratio))){
    renderer.setPixelRatio(ratio);renderer.setSize(W,H,false)
  }
  overlay.width=Math.round(W*ratio);overlay.height=Math.round(H*ratio)
  ctx.setTransform(ratio,0,0,ratio,0,0)
  const padding=Math.min(H*.21,H>520?98:H>360?74:42)
  const units=Math.max(extent.x/Math.max(1,W-20),extent.y/Math.max(1,H-padding))
  camera.left=-W*units/2;camera.right=-camera.left;camera.top=H*units/2;camera.bottom=-camera.top
  camera.updateProjectionMatrix()
  draw()
}
function frame(){
  controls.enableRotate=mode!=='map'
  controls.mouseButtons.LEFT=mode==='map'?T.MOUSE.PAN:T.MOUSE.ROTATE
  controls.touches.ONE=mode==='map'?T.TOUCH.PAN:T.TOUCH.ROTATE
  const bird=topView||mode==='map'
  const portrait=viewport.clientHeight>viewport.clientWidth*1.1
  const dir=bird?vec(0,1,.00001):mode==='city'?vec(.115,1.32,.89):mode==='bridge'?
    (portrait?vec(.31,1.19,1):assembly==='T6'?vec(1,.52,.27):vec(1,.63,.38)):vec(.74,.68,1.06)
  const box=new T.Box3()
  if(current&&focused&&mode!=='single'){
    if(mode==='map'){
      const c=vec(current.x-380,0,current.y-285)
      box.setFromCenterAndSize(c,vec(1,.01,1))
      const w=Math.max(...current.dims.slice(0,2))
      box.expandByVector(vec(Math.max(13,w*.75),0,Math.max(11,w*.69)))
      if(current.railDeck)for(const id of partners){
        const q=index.get(id)
        box.expandByPoint(vec(q.x-380,0,q.y-285))
      }
    }else{
      box.setFromObject(models.get(current.id),true)
      box.expandByVector(vec(6,1,6))
      if(mode==='bridge'&&pier(current)){
        for(const id of partners){
          const q=index.get(id)
          box.expandByPoint(vec(current.x-380,q.elevation+lift(q)*explosion+q.dims[2],current.y-285))
        }
      }
    }
  }else if(mode==='map'||mode==='city'){
    box.set(vec(-380,-4,-285),vec(380,0,285))
  }else for(const r of shown)box.expandByObject(models.get(r.id),true)
  if(box.isEmpty())box.set(vec(-20,0,-20),vec(20,10,20))
  const center=box.getCenter(vec())
  camera.position.copy(center).addScaledVector(dir.normalize(),1500)
  camera.up.set(0,1,0);camera.zoom=1
  controls.target.copy(center)
  controls.update();camera.updateMatrixWorld()
  const projected=box.clone().applyMatrix4(camera.matrixWorldInverse).getSize(vec())
  const pad=mode==='single'?1.30:focused?1.27:mode==='bridge'?1.12:1.045
  extent={x:Math.max(1,projected.x)*pad,y:Math.max(1,projected.y)*pad}
  sun.target.position.copy(center)
  sun.position.copy(center).add(vec(-400,820,427))
  const e=Math.max(7,Math.max(extent.x,extent.y)*.9)
  Object.assign(sun.shadow.camera,{left:-e,right:e,top:e,bottom:-e,near:2,far:2100})
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.bias=-.000018
  sun.shadow.normalBias=Math.min(.14,e*.001)
  dirtyShadows();resize()
}
function stageScene(reset=true){
  motion=null
  explosion=exploded&&mode==='bridge'?1:0
  stage.visible=mode!=='map'
  base.visible=ground.visible=mode==='city'
  island.visible=mode==='bridge'&&assembly==='T3'
  floor.position.y=mode==='city'?-4.08:-.022
  shown=[]
  for(const r of rows){
    const include=mode==='city'||mode==='single'&&r===current||mode==='bridge'&&group(r)===assembly
    const g=models.get(r.id)
    if(g)g.visible=include
    if(!include)continue
    if(!g)model(r)
    place(r,explosion)
    shown.push(r)
  }
  appearance()
  if(reset)frame()
  else draw()
  controlsText()
}
function explodeToggle(){
  if(mode!=='bridge')return
  const begin=explosion
  exploded=!exploded;focused=false
  stageScene()
  if(matchMedia('(prefers-reduced-motion: reduce)').matches)return
  motion={start:performance.now(),begin,end:explosion}
  draw()
}
const project=p=>{
  const a=p.project(camera)
  return [W*(a.x+1)/2,H*(1-a.y)/2]
}
function pinPoint(r){
  if(mode==='map')return project(vec(r.x-380,0,r.y-285))
  const g=models.get(r.id),v=vec(0,r.dims[2]/2,0)
  return project(g.localToWorld(v))
}
function contacts(r){
  if(r.railDeck)return r.supports.flatMap(i=>data.contacts['T6P'+pad(i)])
  if(r.roadPier||r.deck||r.arch)return data.contacts[r.span+'_L']
  return data.contacts[r.id]||[[r.x,r.y]]
}
function mapPad(r){
  return r.group==='Bridges'||r.railDeck||r.pier||r.id==='Q1'
}
function border(x,y,r,color='#cf4d27'){
  ctx.lineWidth=4.1;ctx.strokeStyle='#fffcf2e8';ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.stroke()
  ctx.lineWidth=2.2;ctx.strokeStyle=color;ctx.stroke()
}
function chip(x,y,text,color='#9e3e21',offset=20){
  ctx.save()
  ctx.font='600 12px Consolas, monospace'
  const wide=ctx.measureText(text).width+15,half=wide/2
  const positions=[[0,-offset],[0,offset],[wide*.8,-offset],[-wide*.8,-offset],[wide*.8,offset],[-wide*.8,offset],
    [wide+6,0],[-wide-6,0],[0,-offset-23],[0,offset+23]]
  const pos=positions.map(([a,b])=>[T.MathUtils.clamp(x+a,half+6,W-half-6),y+b])
    .find(([u,v])=>v>12&&v<H-12&&!flags.some(f=>Math.abs(f.x-u)<(f.wide+wide)/2+4&&Math.abs(f.y-v)<24))
  if(!pos){ctx.restore();return}
  const [u,v]=pos
  ctx.strokeStyle=color;ctx.lineWidth=1.4
  ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke()
  ctx.fillStyle=color;ctx.beginPath();ctx.roundRect(u-half,v-10,wide,20,5);ctx.fill()
  ctx.fillStyle='white';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(text,u,v+.5)
  flags.push({x:u,y:v,wide,text,id:text})
  ctx.restore()
}
// Project the eight corners of the actual oriented print envelope. This
// follows the angle of a narrow deck or row instead of marking a whole block.
function envelope(r){
  const [w,d,h]=r.dims,points=[]
  const g=models.get(r.id)
  for(const x of [-w/2,w/2])for(const z of [-d/2,d/2])for(const y of [0,h]){
    if(mode==='map'){
      const v=r.arch?y-h/2:z,s=Math.sin(r.angle),c=Math.cos(r.angle)
      points.push(project(vec(r.x-380+c*x+s*v,0,r.y-285-s*x+c*v)))
    }else points.push(project(g.localToWorld(vec(x,y,z))))
  }
  points.sort(([a,b],[x,y])=>a-x||b-y)
  const side=points=>{
    const stack=[]
    for(const [x,y]of points){
      while(stack.length>=2){
        const [u,v]=stack.at(-2),[a,b]=stack.at(-1)
        if((a-u)*(y-v)-(b-v)*(x-u)>1e-5)break
        stack.pop()
      }
      stack.push([x,y])
    }
    return stack.slice(0,-1)
  }
  return [...side(points),...side(points.reverse())]
}
function ringSize(r,scale){
  const w=Math.max(...r.dims.slice(0,2))
  return Math.max(7,w*scale*.62+2)
}
function boardOverlay(){
  const map=mode==='map'
  const scale=W*camera.zoom/(camera.right-camera.left)
  if(map){
    const [x,y]=project(vec(-380,0,-285))
    if(mapImage.naturalWidth){
      ctx.save()
      ctx.shadowBlur=10;ctx.shadowColor='#15333236';ctx.shadowOffsetY=3
      ctx.drawImage(mapImage,x,y,760*scale,570*scale)
      ctx.restore()
    }
  }
  if(!focused&&(map||mode==='city')&&camera.zoom<1.6){
    const a=project(vec(0,.05,-285)),b=project(vec(0,.05,285))
    ctx.save();ctx.beginPath();ctx.setLineDash([3,5]);ctx.strokeStyle='#345a50aa'
    ctx.lineWidth=1.1;ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();ctx.restore()
  }
  if(mode==='bridge'&&explosion>0){
    ctx.save()
    for(const r of shown.filter(r=>r.roadPier||r.pier)){
      const q=r.pier?shown.find(a=>a.supports?.includes(r.pier)):index.get(r.span+'_U')
      if(!q)continue
      const from=project(vec(r.x-380,r.elevation,r.y-285))
      const to=project(vec(r.x-380,q.elevation+lift(q)*explosion,r.y-285))
      ctx.setLineDash([3,4]);ctx.strokeStyle=r===current?'#bb482c':'#316c68aa'
      ctx.lineWidth=r===current?1.9:1
      ctx.beginPath();ctx.moveTo(...from);ctx.lineTo(...to);ctx.stroke()
    }
    ctx.restore()
  }
  const active=mode==='map'?rows:shown
  if(interest&&mode!=='single'&&results.length<rows.length){
    if(map){
      ctx.fillStyle='rgba(240,244,237,.43)'
      ctx.fillRect(0,0,W,H)
    }
    ctx.save()
    for(const r of active){
      if(!selectedIDs.has(r.id)||r===current)continue
      const targets=map&&mapPad(r)?contacts(r).map(([u,v])=>project(vec(u-380,0,v-285))):[pinPoint(r)]
      for(const [x,y]of targets){
        if(x<0||y<0||x>W||y>H)continue
        const radius=T.MathUtils.clamp(map&&mapPad(r)?scale*3:ringSize(r,scale),results.length>75?2.2:4,results.length>75?3.2:11)
        ctx.strokeStyle='#056d5f';ctx.lineWidth=1.6;ctx.fillStyle='#48ddaf38'
        ctx.beginPath();ctx.arc(x,y,radius,0,2*Math.PI);ctx.fill();ctx.stroke()
      }
    }
    ctx.restore()
  }
  if(mode==='single')return
  if(map&&current&&mapPad(current)){
    if(!current.railDeck)for(const [u,v]of contacts(current)){
      const [x,y]=project(vec(u-380,0,v-285))
      if(x>=0&&x<=W&&y>=0&&y<=H){
        border(x,y,T.MathUtils.clamp(scale*(current.pier?5.9:3.6),7,60))
        if(scale>1)chip(x,y,current.id,'#9e3e21',Math.min(82,scale*4+22))
      }
    }
  }else if(current){
    const r=current,[x,y]=pinPoint(r),radius=ringSize(r,scale)
    if(x>=-40&&y>=-40&&x<=W+40&&y<=H+40){
      if(radius>20){
        const points=envelope(r)
        ctx.save();ctx.beginPath();ctx.moveTo(...points[0]);for(const p of points.slice(1))ctx.lineTo(...p);ctx.closePath()
        ctx.lineJoin='round';ctx.lineWidth=4;ctx.strokeStyle='#fffcf2c9';ctx.stroke()
        ctx.lineWidth=1.7;ctx.strokeStyle='#b34018';ctx.stroke();ctx.restore()
        const top=Math.min(...points.map(t=>t[1]))
        chip(x,Math.max(30,top),r.id,'#9e3e21',16)
      }else{
        border(x,y,radius);chip(x,y,r.id,'#9e3e21',radius+21)
      }
    }
  }
  if(map&&pins){
    for(const key of ['T2_L','T5_L'])for(const [u,v]of data.contacts[key]){
      const [x,y]=project(vec(u-380,0,v-285))
      if(x>=0&&x<=W&&y>=0&&y<=H)border(x,y,T.MathUtils.clamp(scale*3.6,4,13))
    }
  }
  if(pins||current?.railDeck||current?.deck||current?.id==='T1'){
    const priority=active.filter(r=>pier(r)&&r!==current&&(pins||partners.has(r.id))&&(!map||r.pier))
      .sort((a,b)=>Number(partners.has(b.id))-Number(partners.has(a.id)))
    const labels=[]
    for(const r of priority){
      const [x,y]=pinPoint(r)
      if(x<0||y<0||x>W||y>H)continue
      const color=partners.has(r.id)?'#087867':'#b34d23'
      border(x,y,T.MathUtils.clamp(scale*3,4,13),color)
      if(mode==='bridge'||scale>2.8)labels.push([x,y,r.pier?pad(r.pier):'P'+r.roadPier,color,r.id])
    }
    for(const [x,y,text,color,id]of labels){
      const length=flags.length
      chip(x,y,text,color,27)
      if(flags.length>length)flags.at(-1).id=id
    }
  }
}
function draw(){
  if(!ready||drawFrame)return
  drawFrame=requestAnimationFrame(t=>{
    drawFrame=0
    if(motion){
      const k=T.MathUtils.clamp((t-motion.start)/430,0,1)
      explosion=T.MathUtils.lerp(motion.begin,motion.end,k*k*(3-2*k))
      for(const r of shown)place(r,explosion)
      dirtyShadows()
      if(k<1)draw()
      else motion=null
    }
    camera.updateMatrixWorld()
    canvas.style.opacity=mode==='map'?'0':'1'
    if(renderer&&mode!=='map')renderer.render(scene,camera)
    ctx.clearRect(0,0,W,H);flags=[]
    boardOverlay()
    val($('zoom'),Math.round(camera.zoom*100)+'%')
  })
}

// Selecting a listed part centres it. Clicking in the scene keeps the camera
// fixed so that nearby pieces can be identified in succession.
function select(r,move=true){
  if(!r)return
  current=r
  if(mode==='bridge')assembly=group(r)
  if(!selectedIDs.has(r.id)){
    clearFilters();compute();panel();drawList(true)
  }else updateSelection(!move)
  focused=move&&mode!=='bridge'&&mode!=='single'
  caption()
  if(move||mode==='single')stageScene()
  else{appearance();draw()}
}
function clearFilters(){
  side='all';kind='all';pending=false;$('query').value=''
  $('list').scrollTop=0;$('list').scrollLeft=0
}
function show(next,keep=false){
  if(!webgl&&next!=='map')return
  const old=mode
  if(next==='bridge'&&!group(current||{})){
    current=index.get('T2_L');assembly='T2'
  }
  if(next==='bridge'){
    assembly=group(current)
    clearFilters();exploded=true;pins=false
  }else{
    if(old==='bridge')clearFilters()
    if(next==='single'&&!current)current=results[0]||index.get('T1')
    if(!keep&&next==='city'&&old==='city'){clearFilters();current=null}
    exploded=false;pins=false
  }
  mode=next;topView=false
  focused=!!current&&(mode==='map'||mode==='city')&&(keep||old==='single'||old==='bridge')
  compute();panel();drawList(true);caption();stageScene()
}
function filter(search=false){
  const value=norm($('query').value)
  if(search&&value){
    const exact=rows.find(q=>norm(q.id)===value||member(q,value))
    if(exact){
      if(!byType(exact,kind))kind='all'
      if(side!==exact.side)side='all'
      if(done.has(exact.id))pending=false
      if(mode==='bridge'){
        if(group(exact))assembly=group(exact)
        else{mode='city';exploded=false;pins=false}
      }
    }
  }
  compute()
  const found=results.find(q=>norm(q.id)===value||member(q,value))
  if(search&&found){
    current=found
  }else if(mode==='single'||mode==='bridge'){
    current=results.find(q=>q===current)||results[0]||current
  }else current=results.length===1?results[0]:null
  focused=!!current&&(mode==='city'||mode==='map')
  if(mode==='bridge'&&current)assembly=group(current)
  panel();drawList(!!found)
  $('list').scrollTop=found?$('list').scrollTop:0
  $('list').scrollLeft=found?$('list').scrollLeft:0
  caption();stageScene()
}
function toggleChecked(id){
  if(done.has(id))done.delete(id)
  else done.add(id)
  save()
  if(pending){
    const prev=results.indexOf(current)
    compute()
    if(!selectedIDs.has(current?.id)){
      current=results[Math.min(Math.max(0,prev),results.length-1)]||null
      focused=!!current&&['city','map'].includes(mode)
    }
    if(!current&&['bridge','single'].includes(mode)){
      mode='city';exploded=false;pins=false;topView=false;compute()
    }
    panel();drawList(true);caption();stageScene()
  }else{
    const row=$('list').querySelector('[data-id="'+id+'"]')
    row?.classList.toggle('checked',done.has(id))
    row?.querySelector('.tick').setAttribute('aria-checked',String(done.has(id)))
    tally()
  }
}
function saveAs(name,type,contents){
  const url=URL.createObjectURL(new Blob([contents],{type})),a=document.createElement('a')
  a.href=url;a.download=name;document.body.append(a);a.click();a.remove()
  setTimeout(()=>URL.revokeObjectURL(url),15000)
}
function csv(list){
  const h=tx(['件号','名称','分工','已清点','图心 X mm','图心 Y mm','逆时针 °','安装高差 mm','打印宽 mm','打印深 mm','打印高 mm','颜色','户数','门牌','对应料盘'],
    ['ID','Part','Panel','Checked','X mm','Y mm','CCW deg','Seat height mm','Print W mm','Print D mm','Print H mm','Colours','Homes','Addresses','Plate'])
  const body=list.map(r=>[r.id,display(r),sideName(r),done.has(r.id)?tx('是','Yes'):tx('否','No'),
    round(r.x,4),round(r.y,4),round(r.angle*180/Math.PI,4),round(r.elevation,4),...r.dims.map(d=>round(d,4)),
    r.shades.map(k=>en()?colors[k]||k:palette[k][0]).join(' + '),r.units,(r.members||[]).join(' '),r.plate||''])
  saveAs('Silverville-1600-'+list.length+'.csv','text/csv;charset=utf-8','\uFEFF'+[h,...body].map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n'))
}
function meter(label,list){
  const n=list.filter(q=>done.has(q.id)).length
  return '<div class="count"><span>'+label+'</span><div class="progress"><i style="width:'+100*n/list.length+'%"></i></div><b>'+n+' / '+list.length+'</b></div>'
}
// Plate coordinates are measured from the bottom left, unlike drawing
// coordinates. Display footprints at their original sizes relative to one
// another. The handoff includes 28 spare copies, separate from progress.
function tray(job=1,part=null,large=false){
  $('dialog').classList.add('tray')
  val($('modalTitle'),tx('料盘找件','Find on tray'))
  const here=rows.filter(r=>r.job===job)
  const extras=data.spares.filter(s=>index.get(s.source).job===job)
  const blocks=here.map(r=>({r,id:r.id,x:r.bedX,y:r.bedY,spare:false}))
    .concat(extras.map(s=>({...s,r:index.get(s.source),spare:true})))
  $('modal').innerHTML='<div id="trayBar"><select id="trayNo" aria-label="'+tx('商家盘号','Shop plate')+'"></select>'+
    '<b>'+tx(here.length+' 件正式件　+　'+extras.length+' 件备用',here.length+' parts + '+extras.length+' spares')+'</b>'+
    '<button id="trayZoom">'+icon(large?'less':'more')+tx(large?'看全盘':'放大',large?'Fit tray':'Enlarge')+'</button></div>'+
    '<div id="trayScroll"><div id="trayGrid"></div></div><p id="trayRead"></p>'+
    '<div class="row"><button id="findTray"></button><button id="markTray"></button><button id="tallyBack"></button></div>'+
    '<p>'+tx('对照商家下板前的俯视照片。图中为零件的外接框，按热床左下角坐标排列，只显示有件区域。橙色 ＋ 为备件，绿色为已清点。商家若重排过盘，请按件号核对。',
      'Compare with a top view of the shop plate. Boxes follow the parts’ bounds from the lower-left bed origin. Only the occupied area is shown. Amber + marks a spare. Green is checked. Use the ID list if the shop rearranged a plate.')+'</p>'
  const pick=$('trayNo')
  for(const n of [...new Set(rows.map(r=>r.job))].sort((a,b)=>a-b))
    pick.add(new Option(tx('商家盘 ','Tray ')+pad(n),n))
  pick.value=job;pick.onchange=()=>tray(Number(pick.value))
  val($('tallyBack'),tx('清点概览','Checklist'))
  $('tallyBack').onclick=()=>modal('tally')
  if(!$('dialog').open)$('dialog').showModal()
  const left=Math.min(...blocks.map(b=>b.x))-3
  const top=Math.max(...blocks.map(b=>b.y+b.r.dims[1]))+3
  const width=Math.max(...blocks.map(b=>b.x+b.r.dims[0]))+3-left
  const height=top-Math.min(...blocks.map(b=>b.y))+3
  const k=Math.min(($('trayScroll').clientWidth-16)/width,innerHeight*.48/height,15)
  const scale=large?Math.max(9,k*1.55):k
  const grid=$('trayGrid')
  grid.style.width=width*scale+'px';grid.style.height=height*scale+'px'
  function choose(b,scroll=false){
    grid.querySelector('[aria-pressed="true"]')?.setAttribute('aria-pressed','false')
    press(b.element,true)
    if(scroll)b.element.scrollIntoView({block:'nearest',inline:'nearest'})
    const r=b.r
    $('trayZoom').onclick=()=>tray(job,b.id,!large)
    val($('trayRead'),b.id+' · '+display(r)+'　'+(b.spare?tx('备用件，对应 ','Spare for ')+r.id:sideName(r))+
      '　X '+short(b.x,2)+'　Y '+short(b.y,2)+' mm')
    val($('findTray'),tx('定位 ','Locate ')+r.id)
    $('findTray').onclick=()=>{
      $('dialog').close();clearFilters();current=r
      show(webgl?'city':'map',true)
    }
    const check=$('markTray')
    check.hidden=b.spare
    press(check,done.has(r.id))
    val(check,done.has(r.id)?tx('撤销清点','Uncheck'):tx('清点此件','Check off'))
    check.onclick=()=>{
      toggleChecked(r.id)
      b.element.classList.toggle('checked',done.has(r.id));choose(b)
    }
  }
  for(const b of blocks){
    const [w,h]=b.r.dims,e=document.createElement('button')
    b.element=e;e.dataset.trayPart=b.id
    val(e,b.spare?'+':!large&&job===1?b.id.slice(1):b.id)
    e.className=b.spare?'spare':done.has(b.id)?'checked':''
    title(e,b.id+' · '+display(b.r))
    Object.assign(e.style,{width:w*scale+'px',height:h*scale+'px',top:(top-b.y-h)*scale+'px',left:(b.x-left)*scale+'px'})
    e.style.fontSize=Math.max(4,Math.min(13,h*scale*.76,w*scale*1.43/e.textContent.length))+'px'
    e.onclick=()=>choose(b);grid.append(e)
  }
  choose(blocks.find(b=>b.id===part)||blocks[0],true)
}
function modal(which){
  $('dialog').classList.remove('tray')
  const box=$('modal')
  if(which==='help'){
    val($('modalTitle'),tx('装配与操作','Assembly guide'))
    box.innerHTML=tx(
      '<h3>图纸与方向</h3><p>底图横放，河流向右，北朝左略偏下。所有 X、Y 都从 760 × 570 mm 图幅的左上角量，向右、向下为正。中缝在 X = 380 mm。1 mm 对应实景 1.6 m。</p>'+
      '<h3>两组怎么分工</h3><p>分别筛选上游和下游，导出各组清单。合板后再装 B2 和河心岛 P1，岛上的三件小建筑随岛一起收纳。600 户分布在 200 栋独栋、25 段联排和 6 栋公寓里。</p>'+
      '<h3>看位置与装配</h3><p>搜件号或联排门牌，点列表放大。整板上拖动旋转，右键拖动平移，滚轮或双指缩放。选装配后切换 T2、T3、T5、T6，橙色标出桥墩，青绿色标出当前梁的支点。</p>'+
      '<h3>桥与铁路</h3><p>公路桥桥面总高 6.75 mm。铁路墩高 9 mm，轨顶高 11.05 mm。桥端和梁段标称接缝 1.25 mm。底图只标接地点，层间墩装在下层桥面上。商家 11 盘含 337 件正式件和 28 件备件。这里只清点正式件。</p>'+
      '<h3>打印与清点</h3><p>底图两种方案选一套，100% 单面彩印，先量 50 mm 标尺。单件 3MF 保留材质分区，STL 为单色。已经整盘生产时只用这里补件，避免重复。勾选进度只保存在本机，换设备前先导出备份。</p>',
      '<h3>Page and coordinates</h3><p>River flows to the right. North points left and slightly down. X runs right and Y runs down from the upper-left corner of the 760 × 570 mm sheet. Join at X = 380 mm. Each millimetre represents 1.6 metres.</p>'+
      '<h3>Divide the work</h3><p>Filter upstream and downstream to export each team’s list. Fit B2 and removable island P1 after joining the boards. Store the three small island parts with P1. The 600 homes use 200 houses, 25 rows and six apartment buildings.</p>'+
      '<h3>Inspect a part</h3><p>Search by ID or townhouse address. Drag to orbit, right-drag to pan and pinch or scroll to zoom. In Assembly, choose T2, T3, T5 or T6. Orange highlights piers and teal shows supports for the selected span.</p>'+
      '<h3>Bridge and rail</h3><p>Road deck stack 6.75 mm. Rail piers 9 mm, railhead 11.05 mm. Nominal end gap 1.25 mm. Only ground seats are marked on the map. Road piers sit on the lower deck. The 11 shop plates include 337 parts and 28 spares. Only the 337 parts are tracked here.</p>'+
      '<h3>Printing and inventory</h3><p>Choose one paper set and print single-sided at 100%. Measure the 50 mm scale first. Each 3MF carries material regions. STL has one colour. Use individual files only for replacements if printing by plate. Back up progress before switching devices.</p>')
  }else{
    val($('modalTitle'),tx('零件清点','Parts checklist'))
    box.innerHTML='<p>'+tx('勾选实物已收到并核对件号的零件。','Check each part once its ID and delivery are verified.')+'</p>'+
      meter(tx('全部零件','All parts'),rows)+
      ['上游','下游','合板'].map(s=>meter(tr(sides[s]),rows.filter(r=>r.side===s))).join('')+
      '<h3>'+tx('分组进度','By component')+'</h3>'+
      ['main','bridges','railway','shelters','river'].map(k=>meter(tr(categories[k]),rows.filter(r=>r.tags.includes(k)))).join('')+
      '<p>'+(!saved?tx('浏览器未允许保存。关闭前请导出备份。','Storage unavailable. Back up before closing.'):
      tx('保存于本机。合并旧版时保留收货进度，R3 的第 08 盘四件须重新核对。','Saved locally. When importing a previous edition, recheck the four R3 ramps on plate 08.'))+'</p>'+
      '<div class="row"><button id="accept">'+icon('download')+tx('完整 CSV','All CSV')+'</button>'+
        '<button id="backup">'+tx('备份进度','Backup')+'</button><button id="merge">'+tx('合并进度','Merge')+'</button>'+
        '<input id="upload" type="file" accept=".json,application/json"></div><p id="success" role="status"></p>'+
        '<button id="clear">'+tx('清空本机勾选','Clear local checks')+'</button>'
    $('accept').onclick=()=>csv(rows)
    if(data.spares){
      const bed=document.createElement('button')
      bed.id='trayBrowser';val(bed,tx('料盘找件','Find on tray'))
      bed.onclick=()=>tray(current?.job,current?.id)
      $('accept').before(bed)
    }
    $('backup').onclick=()=>saveAs('Silverville-1600-progress.json','application/json',JSON.stringify({edition:key,done:[...done]},null,2))
    $('merge').onclick=()=>$('upload').click()
    $('upload').onchange=async e=>{
      const file=e.target.files[0]
      if(!file)return
      try{
        if(file.size>100000)throw Error()
        const value=JSON.parse(await file.text())
        if(![key,priorKey].includes(value.edition)||!Array.isArray(value.done)||!value.done.every(k=>index.has(k)))throw Error()
        const before=done.size
        for(const k of keepFrom(value.done,value.edition===priorKey))done.add(k)
        save();filter();modal('tally')
        val($('success'),tx('已新增 '+(done.size-before)+' 件。','Added '+(done.size-before)+' checks.')+(value.edition===priorKey?tx('旧版引道请按 R3 另核。','Recheck the R3 ramps separately.'):''))

      }catch{val($('success'),tx('请选用本版导出的 JSON 进度备份。','Choose a JSON backup from this edition.'))}
      e.target.value=''
    }
    $('clear').onclick=()=>{
      if(!confirm(tx('确认清空本机的全部清点记录？','Clear all checks stored on this device?')))return
      done.clear();save();filter();modal('tally')
    }
  }
  if(!$('dialog').open)$('dialog').showModal()
}
function labels(){
  document.documentElement.lang=en()?'en':'zh-CN'
  document.title='Silverville R3 · 1∶1600 '+tx('实体装配','Assembly')
  val($('edition'),tx('长边版 R3　/　1∶1600','Long river R3 / 1:1600'))
  val($('studies'),tx('规划','Plan'))
  title($('studies'),tx('出行、封桥与能源模拟','Travel, closures and energy'))
  val($('backCity'),tx('← 返回装配','← Assembly'))
  val($('Mobility'),tx('两岸出行','Routes'))
  val($('Energy'),tx('能源调度','Power'))
  $('modes').innerHTML=Object.entries(tabs).map(([k,v],i)=>
    '<button data-mode="'+k+'"'+(!webgl&&k!=='map'?' disabled':'')+'>'+icon(['board','part','assembly','map'][i])+tr(v)+'</button>').join('')
  val($('lang'),tx('EN','中文'))
  title($('lang'),tx('Switch to English','切换为中文'))
  $('help').innerHTML=icon('help');title($('help'),tx('装配与操作','Assembly guide'))
  title($('close'),tx('关闭','Close'));$('close').innerHTML=icon('close')
  $('lens').innerHTML=icon('search')
  $('query').placeholder=tx('件号、门牌或名称','Part ID, address or name')
  title($('query'),$('query').placeholder)
  title($('type'),tx('选择零件类别','Filter by type'))
  $('export').innerHTML=icon('download')+tx('导出本组','Export CSV')
  title($('export'),tx('导出当前筛选结果','Export filtered checklist'))
  title(canvas,tx('沙盘模型与摆放底图','Scale model and placement plan'))
  val($('fallback'),tx('当前设备不支持 WebGL 2，仍可以查底图、清点和下载。','WebGL 2 unavailable. Map, checklist and downloads remain available.'))
  $('minus').innerHTML=icon('less');$('plus').innerHTML=icon('more');$('fit').innerHTML=icon('fit')
  panel();drawList(true);caption();draw()
}
$('lang').onclick=()=>{lang=en()?'zh':'en';save();labels()}
$('tally').onclick=()=>modal('tally')
$('help').onclick=()=>modal('help')
function study(name){
  if(!$('lab').open)$('lab').showModal()
  for(const id of ['Energy','Mobility']){
    const selected=id===name
    $(id).classList.toggle('active',selected)
    let frame=$('lab'+id)
    if(selected&&!frame){
      frame=document.createElement('iframe')
      frame.id='lab'+id;frame.title=$(id).textContent
      frame.srcdoc=data.studies[id].replace('__STUDY_GROUND__',()=>data.map)
        .replace("new URLSearchParams(location.search).get('lang')==='en'",String(en()))
      $('studyPanel').append(frame)
    }
    if(frame)frame.style.display=selected?'block':'none'
  }
}
$('studies').onclick=()=>study('Mobility')
$('Mobility').onclick=()=>study('Mobility')
$('Energy').onclick=()=>study('Energy')
$('backCity').onclick=()=>$('lab').close()
$('lab').addEventListener('close',()=>$('studyPanel').replaceChildren())
$('close').onclick=()=>$('dialog').close()
$('dialog').onclick=e=>{if(e.target===$('dialog')&&e.target.getBoundingClientRect().top>e.clientY)e.target.close()}
$('query').oninput=e=>{if(!e.isComposing)filter(true)}
$('query').oncompositionend=()=>filter(true)
$('query').onkeydown=e=>{
  if(e.key==='Enter'&&!e.isComposing&&results.length){
    select(results.find(r=>norm(r.id)===norm(e.target.value))||results[0]);e.target.blur()
  }
}
$('list').onclick=e=>{
  if(e.target.closest('#reset')){clearFilters();filter();return}
  const entry=e.target.closest('[data-id]')
  if(!entry)return
  const r=index.get(entry.dataset.id)
  if(e.target.closest('.tick'))toggleChecked(r.id)
  else select(r)
}
$('type').onchange=e=>{kind=e.target.value;filter()}
$('sides').onclick=e=>{
  const b=e.target.closest('[data-side]')
  if(b){side=b.dataset.side;filter()}
}
$('pending').onclick=()=>{pending=!pending;filter()}
$('export').onclick=()=>csv(results)
$('modes').onclick=e=>{
  const b=e.target.closest('[data-mode]')
  if(b)show(b.dataset.mode,!!current&&b.dataset.mode!==mode)
}
$('assemblyBar').onclick=e=>{
  const b=e.target.closest('[data-assembly]')
  if(!b)return
  current=index.get({T2:'T2_L',T5:'T5_L',T3:'T3W',T6:'T6'}[b.dataset.assembly])
  show('bridge')
}
$('check').onclick=()=>{if(current)toggleChecked(current.id)}
$('locate').onclick=()=>{
  if(!webgl){current=null;updateSelection();caption();stageScene();return}
  if(!current)show(mode==='map'?'city':'map')
  else show(mode==='single'?'city':'single',true)
}
$('explode').onclick=explodeToggle
$('top').onclick=()=>{topView=!topView;stageScene()}
$('piers').onclick=()=>{pins=!pins;appearance();controlsText();draw()}
$('fit').onclick=()=>{focused=false;topView=false;stageScene()}
$('full').onclick=async()=>{
  try{
    if(document.fullscreenElement)await document.exitFullscreen()
    else await document.documentElement.requestFullscreen()
  }catch{$('full').hidden=true}
}
document.addEventListener('fullscreenchange',()=>{controlsText();resize()})
function zoom(multiplier){
  camera.zoom=T.MathUtils.clamp(camera.zoom*multiplier,controls.minZoom,controls.maxZoom)
  camera.updateProjectionMatrix();draw()
}
$('plus').onclick=()=>zoom(1.4);$('minus').onclick=()=>zoom(1/1.4)
window.addEventListener('keydown',e=>{
  if($('dialog').open||$('lab').open||e.altKey||e.ctrlKey||e.metaKey||e.isComposing)return
  if(e.key==='Escape'){
    e.preventDefault();$('query').blur();clearFilters()
    if(mode!=='single'&&mode!=='bridge')current=null
    filter();return
  }
  if(e.target.matches('input,select'))return
  if(e.key==='/'){e.preventDefault();$('query').focus();$('query').select()}
  else if(e.key==='Home')$('fit').click()
  else if(e.key==='+'||e.key==='=')zoom(1.4)
  else if(e.key==='-')zoom(1/1.4)
})
let down
canvas.addEventListener('pointerdown',e=>{down=e.isPrimary&&e.button===0?[e.clientX,e.clientY]:null})
canvas.addEventListener('pointercancel',()=>{down=null})
canvas.addEventListener('pointerup',e=>{
  if(!down||e.button!==0||mode==='single'||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5)return
  down=null
  const b=canvas.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top
  const label=flags.find(q=>Math.abs(q.x-x)<q.wide/2&&Math.abs(q.y-y)<11)
  if(label){
    const r=index.get(label.id)
    if(r){select(r,false);return}
  }
  const ray=new T.Raycaster()
  ray.setFromCamera({x:2*x/b.width-1,y:1-2*y/b.height},camera)
  if(mode==='map'){
    const p=ray.ray.intersectPlane(new T.Plane(vec(0,1,0),0),vec())
    if(!p)return
    const pool=interest?results:rows
    let best=null,distance=Infinity
    const tolerance=Math.min(12,12*(camera.right-camera.left)/(camera.zoom*W))
    for(const r of pool){
      if(mapPad(r)){
        if(r.elevation>0&&!interest)continue
        const score=Math.min(...contacts(r).map(([x,y])=>Math.hypot(p.x+380-x,p.z+285-y)))+(r.elevation>0?.2:0)
        if(score<distance&&score<Math.max(5,tolerance)){best=r;distance=score}
        continue
      }
      const dx=p.x+380-r.x,dy=p.z+285-r.y,c=Math.cos(r.angle),s=Math.sin(r.angle)
      const a=dx*c-dy*s,b=dx*s+dy*c
      const w=r.dims[0],d=r.dims[r.arch?2:1]
      const score=Math.hypot(Math.max(0,Math.abs(a)-w/2),Math.max(0,Math.abs(b)-d/2))+.01*Math.hypot(dx,dy)
      if(score<distance&&score<Math.max(tolerance,1.6)){best=r;distance=score}
    }
    if(best)select(best,false)
  }else{
    const hits=ray.intersectObjects(shown.map(q=>models.get(q.id)),true).map(h=>index.get(h.object.userData.id))
    const r=(pins&&hits.find(pier))||hits.find(q=>selectedIDs.has(q.id))||hits[0]
    if(r)select(r,false)
  }
})
controls.addEventListener('change',draw)
new ResizeObserver(resize).observe(viewport)
async function init(){
  try{
    renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'high-performance'})
    renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap
    renderer.shadowMap.autoUpdate=false
  }catch{
    webgl=false;mode='map';$('fallback').hidden=false
  }
  mapImage.src='data:image/png;base64,'+data.map
  terrainImage.src='data:image/png;base64,'+data.terrain
  await Promise.all([mapImage.decode(),terrainImage.decode()])
  texture.image=terrainImage;texture.needsUpdate=true
  compute();labels();stageScene();resize();ready=true;draw()
  $('loading').hidden=true
}
init().catch(err=>{val($('loading'),tx('数据载入失败，请检查文件是否完整。','Could not load the file. Check that the download is complete.'));console.error(err)})
