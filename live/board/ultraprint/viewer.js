import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'

const $=id=>document.getElementById(id)
const data=JSON.parse($('payload').textContent)
$('payload').remove()
const {rows,palette,meshes,files,nodes}=data
const index=new Map(rows.map(r=>[r.id,r]))
const flags=new Set(['T2W','T3E','T5E','T6'])
const canvas=$('scene'),container=$('viewport')
const assembly=r=>r.id==='T1'?'T6':r.group==='Bridges'||r.group==='Railway'?r.span:null
const cam=new T.OrthographicCamera(-1,1,1,-1,.05,6000)
const scene=new T.Scene()
const controls=new OrbitControls(cam,canvas)
controls.minZoom=.4;controls.maxZoom=180
controls.maxPolarAngle=Math.PI*.488
controls.screenSpacePanning=true
const stage=new T.Group(),models=new Map()
scene.add(stage)
const plate=new T.Mesh(new T.BoxGeometry(760,4.2,570),new T.MeshStandardMaterial({color:0xede9dc}))
plate.position.y=-2.12;plate.receiveShadow=true;scene.add(plate)
const top=new T.Mesh(new T.PlaneGeometry(760,570),new T.MeshBasicMaterial({color:0xffffff}))
top.rotation.x=-Math.PI/2;top.position.y=-.006
top.receiveShadow=true;scene.add(top)
const floor=new T.Mesh(new T.PlaneGeometry(4800,4800),new T.ShadowMaterial({opacity:.14}))
floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;floor.position.y=-4.26;scene.add(floor)
const sun=new T.DirectionalLight(0xfff2d9,2.18)
sun.castShadow=true
sun.shadow.bias=-.00012;sun.shadow.normalBias=.022
sun.shadow.mapSize.set(2048,2048)
scene.add(new T.HemisphereLight(0xfcffff,0xdce5e3,1.81),sun,sun.target)
const fill=new T.DirectionalLight(0xe2f1ff,.54)
fill.position.set(80,102,-80);scene.add(fill)
const materials=Object.fromEntries(Object.entries(palette).map(([key,[label,hex]])=>[
  key,new T.MeshStandardMaterial({color:hex,roughness:.71,flatShading:true})
]))
function bytes(s){
  const b=atob(s),array=new Uint8Array(b.length)
  for(let i=0;i<b.length;i++)array[i]=b.charCodeAt(i)
  return array
}
const v3=(x,y,z)=>new T.Vector3(x,y,z)
const textureLoader=new T.TextureLoader()
function sheet(src){
  const tx=textureLoader.load('data:image/png;base64,'+src,()=>{render();if(renderer)$('loading').hidden=true})
  tx.colorSpace=T.SRGBColorSpace;tx.anisotropy=8
  return tx
}
const surface=sheet(data.terrain),map=sheet(data.map)
const docs={}
function fileUrl(name){
  if(!docs[name])docs[name]=URL.createObjectURL(new Blob([bytes(data.docs[name])],{type:name.endsWith('pdf')?'application/pdf':'text/csv;charset=utf-8'}))
  return docs[name]
}
// 254 dpi detail cells. Only a few need to be resident at an inspection zoom.
const activeCells=new Map(),cellGeometry=new T.PlaneGeometry(95.002,95.002)
function updateTiles(){
  const area=(mode==='map'||mode==='roads')&&Math.max(cam.right-cam.left,cam.top-cam.bottom)/cam.zoom<355
  const x=controls.target.x,z=controls.target.z
  const dx=48+cam.right/cam.zoom,dz=48+cam.top/cam.zoom
  for(const cell of data.tiles){
    const visible=area&&Math.abs(cell.x-x)<dx&&Math.abs(cell.y-z)<dz
    const item=activeCells.get(cell)
    if(visible&&!item){
      const tx=textureLoader.load('data:image/webp;base64,'+cell.src,()=>{
        const q=activeCells.get(cell)
        if(q&&q.material.map===tx){q.visible=true;render()}
      })
      tx.colorSpace=T.SRGBColorSpace;tx.repeat.set(950/954,950/954);tx.offset.set(2/954,2/954)
      const panel=new T.Mesh(cellGeometry,new T.MeshBasicMaterial({map:tx}))
      panel.rotation.x=-Math.PI/2;panel.position.set(cell.x,.026,cell.y);panel.visible=false
      activeCells.set(cell,panel);scene.add(panel)
    }else if(!visible&&item){
      scene.remove(item);item.material.map.dispose();item.material.dispose();activeCells.delete(cell)
    }
  }
}
const feet=new T.Group(),heel=new T.RingGeometry(.89,1,56)
scene.add(feet)
const heelPaint=new T.MeshBasicMaterial({color:0xb74222,side:T.DoubleSide})
function highlightContacts(r){
  let ids
  if(r.railDeck){
    ids=rows.filter(q=>q.pier&&q.stationMm>=r.start-1&&q.stationMm<=r.end+1).map(q=>q.id)
  }else if(r.arch||r.roadPier||r.deck)ids=[r.span+'_L']
  else if(r.ramp||r.span==='T3'||r.id==='Q1')ids=[r.id]
  if(!ids)return false
  for(const k of ids)for(const [u,v]of data.contacts[k]||[]){
    const pin=new T.Mesh(heel,heelPaint)
    pin.rotation.x=-Math.PI/2;pin.position.set(u-380,.11,v-285)
    pin.scale.setScalar(r.railDeck?3.66:2.55)
    feet.add(pin)
  }
  return true
}
const pins=new T.Group()
scene.add(pins)
const paint={signal:0xb03321,stop:0x116085,yield:0x007550}
for(const q of nodes){
  const marker=new T.Mesh(new T.CircleGeometry(3.22,20),new T.MeshBasicMaterial({color:paint[q.rule]}))
  marker.rotation.x=-Math.PI/2;marker.position.set(q.x-380,.062,q.y-285)
  pins.add(marker)
}
const detail=new T.MeshStandardMaterial({color:0xffffff,map:surface,roughness:1})
const atlas=new T.MeshBasicMaterial({color:0xffffff,map})
const cursor=new T.Box3Helper(new T.Box3(),0xd04a25);cursor.visible=false;scene.add(cursor)
const marker=new T.Mesh(new T.RingGeometry(.955,1,96),new T.MeshBasicMaterial({color:0xd9441c,side:T.DoubleSide}))
marker.rotation.x=-Math.PI/2;marker.visible=false;scene.add(marker)
let renderer,mode='city',filter='all',current=index.get('T1'),picked=false,explode=false
let road=nodes.find(n=>n.lower==='T2W')||nodes[0]
let topDown=false,extent={x:856,y:553},nextFrame,zoomed=false
for(const r of rows){
  const group=new T.Group()
  group.name=r.id
  for(const part of meshes[r.id]){
    const geo=new T.BufferGeometry()
    const pts=new Float32Array(bytes(part.xyz).buffer)
    const [w,d,h]=r.dims
    for(let k=0;k<pts.length;k+=3){
      let x=pts[k],y=pts[k+1],z=pts[k+2]
      pts[k]=x-w/2
      pts[k+1]=z
      pts[k+2]=d/2-y
    }
    geo.setAttribute('position',new T.BufferAttribute(pts,3))
    geo.setIndex(new T.BufferAttribute(new Uint16Array(bytes(part.tri).buffer),1))
    geo.computeBoundingBox()
    const obj=new T.Mesh(geo,materials[part.shade])
    obj.castShadow=obj.receiveShadow=true
    obj.userData.id=r.id
    group.add(obj)
  }
  stage.add(group)
  models.set(r.id,group)
}
function render(){
  if(!renderer||nextFrame)return
  nextFrame=requestAnimationFrame(()=>{
    updateTiles()
    renderer.render(scene,cam)
    nextFrame=0
  })
}
function size(){
  const w=container.clientWidth,h=container.clientHeight
  const aspect=w/Math.max(1,h)
  renderer.setPixelRatio(Math.min(2,devicePixelRatio))
  renderer.setSize(w,h,false)
  const s=Math.max(extent.x/aspect,extent.y)*.5
  cam.left=-s*aspect;cam.right=-cam.left;cam.top=s;cam.bottom=-s
  cam.updateProjectionMatrix();render()
}
function focus(center,span,bird=false){
  extent=span
  let d=Math.max(span.x,span.y)
  const v=bird?v3(0,1,.000001):mode==='city'?v3(.105,1.22,.86):v3(.74,.72,1.1)
  cam.position.copy(center).addScaledVector(v.normalize(),1500)
  cam.zoom=1;cam.up.set(0,1,0)
  controls.target.copy(center);controls.update()
  sun.target.position.copy(center)
  sun.position.copy(center).add(v3(-420,740,401))
  const edge=Math.max(d*.83,12)
  Object.assign(sun.shadow.camera,{near:2,far:2150,left:-edge,right:edge,top:edge,bottom:-edge})
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.normalBias=Math.min(.10,d*.00055)
  sun.shadow.bias=-.000012
  renderer.shadowMap.needsUpdate=true
  size()
}
function staged(){
  const collection=new T.Box3()
  const asMap=mode==='map'||mode==='roads'
  feet.clear();pins.visible=mode==='roads'&&!zoomed
  stage.visible=!asMap
  const withGround=mode==='city'||asMap
  top.visible=withGround;plate.visible=withGround
  top.material=asMap?atlas:detail
  floor.position.y=withGround?-4.26:-.015
  marker.visible=false;cursor.visible=false
  for(const r of rows){
    const g=models.get(r.id)
    const single=mode==='single'
    g.visible=mode==='city'||single&&r===current||mode==='bridge'&&assembly(r)===assembly(current)
    if(!g.visible)continue
    g.rotation.order='YXZ'
    g.rotation.set(single?0:(r.tilt||0),single?0:r.angle,0,'YXZ')
    const lift=mode==='bridge'&&explode?(r.arch?23:r.railDeck?24:r.roadPier?5.5:r.deck==='upper'?11:r.ramp?4:0):0
    if(single)g.position.set(0,0,0)
    else g.position.set(r.x-380,r.elevation+lift+(r.arch?r.dims[1]/2:0),r.y-285)
    if(r.arch&&!single){
      // Rotate upright about the piece's centre, then centre its thickness.
      g.translateY(-r.dims[2]/2)
    }
    g.updateMatrixWorld(true)
    if(!withGround)collection.expandByObject(g,true)
  }
  const bird=topDown||asMap
  if(mode==='city'&&picked){
    cursor.box.setFromObject(models.get(current.id),true).expandByScalar(.36);cursor.visible=true
  }
  if(asMap&&(picked||mode==='roads')){
    const r=mode==='roads'?road:current
    marker.position.set(r.x-380,.1,r.y-285)
    marker.scale.setScalar(mode==='roads'?(zoomed?10:7):Math.max(4,Math.hypot(...r.dims.slice(0,2))*.53))
    marker.visible=mode==='roads'||!highlightContacts(r)
  }
  controls.enableRotate=!asMap
  $('explode').hidden=mode!=='bridge'
  $('explode').setAttribute('aria-pressed',String(explode))
  $('top').hidden=asMap
  $('top').setAttribute('aria-pressed',String(topDown))
  if(withGround){
    const r=mode==='roads'?road:current
    if(picked&&zoomed){
      const field=mode==='roads'?47:Math.max(33,Math.max(...r.dims)*2.8)
      focus(v3(r.x-380,asMap?0:r.elevation+r.dims[r.arch?1:2]*.42,r.y-285),{x:field,y:field*.92},bird)
    }else focus(v3(0,0,0),{x:856,y:bird?620:553},bird)
  }else{
    const c=collection.getCenter(v3(0,0,0))
    const size=collection.getSize(v3(0,0,0))
    const horiz=bird?size.x:size.x*.85+size.z*.59
    const vert=bird?size.z:.56*(size.z*.85+size.x*.56)+.88*size.y
    if(mode==='bridge'&&zoomed&&picked){
      const bounds=new T.Box3().setFromObject(models.get(current.id),true)
      const field=Math.max(48,Math.max(...current.dims)*1.85)
      cursor.box.copy(bounds).expandByScalar(.36);cursor.visible=true
      focus(bounds.getCenter(v3(0,0,0)),{x:field,y:field*.71},bird)
    }else focus(c,{x:Math.max(1,horiz)*1.32,y:Math.max(1,vert)*1.38},bird)
  }
  $('hint').textContent=asMap?'拖动平移 · 滚轮缩放 · 点选列表定位':
    mode==='bridge'?'点分解看上下层 · 复位看整组 · 下载当前零件':'拖动旋转 · 右键平移 · 滚轮缩放 · 点选零件'
  controls.mouseButtons.LEFT=asMap?T.MOUSE.PAN:T.MOUSE.ROTATE
  controls.touches.ONE=asMap?T.TOUCH.PAN:T.TOUCH.ROTATE
  render()
}
function link(key,label,href,name){
  const el=$(key);el.textContent=label;el.href=href
  if(name)el.download=name
  else el.removeAttribute('download')
}
function caption(){
  const r=current
  $('swatches').replaceChildren()
  $('switch').hidden=false
  $('secondary').hidden=false
  if(mode==='roads'){
    const q=road
    $('title').textContent=q.name
    $('unit').textContent=q.id+'  ·  '+q.roads.join(' / ')
    $('extra').textContent=q.detail
    $('switch').textContent=zoomed?'看全路网':'放大路口'
    link('primary','路口清单',fileUrl('Junctions.csv'),'Silverville-Junctions.csv')
    $('secondary').hidden=true
    return
  }
  if(mode==='map'||mode==='city'&&!picked){
    $('title').textContent=mode==='map'&&picked?r.id+'  ·  '+r.name:'滨河街区 R2　1∶2000'
    $('unit').textContent=mode==='map'&&picked?'X '+r.x.toFixed(2)+'   Y '+r.y.toFixed(2)+' mm':'600 户   /   273 件主体   /   83 件交通与滨水设施'
    $('extra').textContent='三页沿岸裁切与两页整板任选一套，100% 原大单面打印。'
    $('switch').textContent='看单件'
    link('secondary','直拼 2 页',fileUrl('Board_A2_x2.pdf'),'Board_A2_x2.pdf')
    link('primary','沿岸裁切 3 页',fileUrl('Banks_A2_x3.pdf'),'Banks_A2_x3.pdf')
    return
  }
  $('title').textContent=r.id+'　'+r.name
  $('unit').textContent=r.dims.map(v=>+v.toFixed(3)).join(' × ')+' mm'
  $('extra').textContent=(r.members?'分户 '+r.members.join(' · '):r.span?'装配组 '+r.span:r.side+'岸 · '+(r.units?r.units+' 户 · ':'')+'每个文件 1 件')+
    (flags.has(r.id)?'　跨缝，保留可拆':r.arch?'　平打后竖起 90°':'')
  const site=data.offices[r.id]
  if(site)$('extra').textContent=r.side+'岸 · 距河岸 '+site.shoreM+' m · 距最近住宅 '+site.nearest+' 约 '+site.housingGapM+' m（外墙净距）'
  if(r.id==='C3')$('extra').textContent='东岸 · 医院以东，接支路 33 · 原址已改为市政广场'
  if(r.pier)$('extra').textContent='墩脚 3.6 × 4.6 mm · 宽顶向上 · 对准底图 '+String(r.pier).padStart(2,'0')+' 号位'
  if(r.railDeck)$('extra').textContent='独立梁段 · 两段间留 1 mm'+(r.id==='T6'?' · 跨缝，架在 16、17 号墩之间，保留可拆':' · 平放在墩帽上')
  if(r.roadPier)$('extra').textContent='下层桥面白色定位块上放置，一座桥用四个。'
  if(r.group==='Shelters')$('extra').textContent='光伏顶朝上，座椅开口对准橙线和车道。'
  for(const k of r.shades){
    const label=document.createElement('span'),chip=document.createElement('i')
    chip.style.background=palette[k][1];label.append(chip,palette[k][0]);$('swatches').append(label)
  }
  $('switch').textContent=mode==='single'?(assembly(r)?'看装配':'看位置'):'看单件'
  for(const [id,ext,desc]of [['primary','3mf','彩色 3MF'],['secondary','stl','单色 STL']]){
    link(id,desc,'data:application/octet-stream;base64,'+files[r.id][ext],r.id+'.'+ext)
  }
}
function markActive(){
  const row=mode==='roads'?road:current
  for(const b of $('list').children)b.setAttribute('aria-current',String(b.dataset.id===row.id&&(picked||mode==='single'||mode==='bridge')))
}
function choose(r,move=true){
  if(mode==='roads')road=r
  else current=r
  picked=true;zoomed=move
  markActive();caption()
  if(!move&&mode==='city'){
    cursor.box.setFromObject(models.get(r.id),true).expandByScalar(.35);cursor.visible=true
    render()
  }else staged()
}
function matching(){
  const term=$('query').value.trim().toUpperCase()
  const candidates=mode==='roads'?nodes:mode==='bridge'?rows.filter(assembly):rows
  if(mode==='roads'&&/^J[0-9]{3}$/.test(term))return candidates.filter(r=>r.id===term&&(filter==='all'||r.kind===filter))
  return candidates.filter(r=>{
    const k=mode==='roads'?r.kind:mode==='bridge'?assembly(r):r.group
    return (filter==='all'||filter===k)&&[r.id,r.name,r.link,r.span,...(r.members||[]),...(r.roads||[]),...(r.aliases||[]),r.detail||''].join(' ').toUpperCase().includes(term)
  })
}
function list(search=false){
  const found=matching()
  $('list').replaceChildren();$('amount').textContent=found.length
  for(const r of found){
    const b=document.createElement('button')
    b.dataset.id=r.id
    const label=document.createElement('b'),name=document.createElement('span'),hint=document.createElement('small')
    label.textContent=r.id;name.textContent=r.name
    hint.textContent=mode==='roads'?r.short:assembly(r)||r.span||r.side+'岸'
    b.title=r.id+' '+r.name;b.append(label,name,hint)
    b.onclick=()=>choose(r)
    $('list').append(b)
  }
  if(!found.length)$('list').innerHTML='<div id="empty">没有匹配项</div>'
  if(search&&found.length){
    const exact=found.find(r=>r.id.toUpperCase()===$('query').value.trim().toUpperCase())
    choose(exact||found[0])
  }
  markActive()
}
function tabs(){
  $('heading').textContent=mode==='roads'?'路口清单':mode==='bridge'?'桥梁与城铁':'零件目录'
  $('query').placeholder=mode==='roads'?'路口编号、道路或桥名':'编号、名称或联排门牌'
  document.querySelector('.side-note').textContent=mode==='roads'?
    '路网总览中，红点为信号灯，蓝点为停车让行，绿点为减速让行。点选查看实物底图局部。':
    '联排按整段打印。商家整批生产时只用排盘包，单件仅供查看或补印。'
  const filters=mode==='bridge'?[['all','全部'],['T2','北桥'],['T3','步行桥'],['T5','南桥'],['T6','城铁']]:
    mode==='roads'?[['all','全部'],['cross','十字'],['tee','丁字'],['complex','复合'],['ramp','匝道']]:
    [['all','全部'],['Buildings','建筑'],['Houses','独栋'],['Bridges','桥梁'],['Railway','城铁'],['Riverside','滨水'],['Shelters','站亭']]
  $('tabs').replaceChildren()
  for(const [code,txt] of filters){
    const b=document.createElement('button')
    b.dataset.key=code;b.textContent=txt;b.setAttribute('aria-pressed',String(filter===code))
    b.onclick=()=>{
      $('query').value='';filter=code
      for(const el of $('tabs').children)el.setAttribute('aria-pressed',String(el===b))
      list(true)
      if(mode==='bridge'){zoomed=false;staged()}
    }
    $('tabs').append(b)
  }
}
function show(next,keep=false){
  mode=next;filter='all';topDown=false;explode=false
  $('query').value=''
  for(const b of document.querySelectorAll('[data-mode]'))b.setAttribute('aria-pressed',String(b.dataset.mode===mode))
  if(mode==='bridge'&&(!assembly(current)||!keep))current=index.get('T2_L')
  picked=keep||!['city','map'].includes(mode);zoomed=picked&&mode!=='bridge'
  tabs();list();caption();staged()
  if(picked)$('list').querySelector('[aria-current=true]')?.scrollIntoView({block:'nearest',inline:'nearest'})
}
$('query').oninput=()=>list(true)
$('switch').onclick=()=>{
  if(mode==='roads'){zoomed=!zoomed;caption();staged();return}
  show(mode==='single'?(assembly(current)?'bridge':'city'):'single',true)
}
$('fit').onclick=()=>{zoomed=false;topDown=false;caption();staged()}
$('top').onclick=()=>{topDown=!topDown;staged()}
$('explode').onclick=()=>{explode=!explode;staged()}
for(const b of document.querySelectorAll('[data-mode]'))b.onclick=()=>show(b.dataset.mode)
for(const [key,factor]of [['plus',1.36],['minus',1/1.36]])$(key).onclick=()=>{
  cam.zoom=T.MathUtils.clamp(cam.zoom*factor,.4,180);cam.updateProjectionMatrix();render()
}
let press
canvas.addEventListener('pointerdown',e=>{press=[e.clientX,e.clientY]})
canvas.addEventListener('pointerup',e=>{
  if(!press||e.button!==0||mode==='single'||Math.hypot(press[0]-e.clientX,press[1]-e.clientY)>5)return
  const b=canvas.getBoundingClientRect(),ray=new T.Raycaster()
  ray.setFromCamera({x:2*(e.clientX-b.left)/b.width-1,y:1-2*(e.clientY-b.top)/b.height},cam)
  if(mode==='map'||mode==='roads'){
    const pos=ray.intersectObject(top)[0]?.point
    if(!pos)return
    const x=pos.x+380,y=pos.z+285
    const list=mode==='map'?rows:nodes
    const score=r=>Math.hypot(r.x-x,r.y-y)
    const r=list.reduce((a,b)=>score(a)<score(b)?a:b)
    if(score(r)<18)choose(r,true)
  }else{
    const hit=ray.intersectObjects([...models.values()].filter(g=>g.visible),true)[0]
    if(hit)choose(index.get(hit.object.userData.id),false)
  }
})
try{
  renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'high-performance'})
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap
  controls.addEventListener('change',render)
  new ResizeObserver(size).observe(container)
  show('city')
}catch(error){
  $('loading').textContent='请在支持 WebGL 2 的 Chrome 或 Edge 中打开。原大图纸在 Maps 文件夹。'
  console.error(error)
}
