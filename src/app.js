import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {makeModel} from './blocks.js';
import {initial,valid,plots,slots,banks,island} from './data.js';
import {busRoute,busStops} from './roads.js';
import {printPlan} from './print.js';
import {icon} from './icons.js';
import {exportGLB} from './glb.js';
import {freeLook} from './fly.js';
import {createRiver} from './reflections.js';
import {makeSky,duskSun} from './sky.js';
import {webTreeFactory} from './webtrees.js';
import {textures} from './materials.js';
import {loadMetro} from './metro.js';
const $=id=>document.getElementById(id),on=(id,cb)=>$(id).onclick=cb;
const canvas=$('model'), reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const key='silverville-layout-v1',v3=(...a)=>new T.Vector3(...a);
let ids=initial.slice(),undo=[],selected=null,swapFrom=null,filter='全部',showLabels=true,toastTimer;
try{const data=JSON.parse(localStorage.getItem(key)); if(valid(data))ids=data;}catch{}
document.querySelectorAll('[data-i]').forEach(b=>b.insertAdjacentHTML('afterbegin',icon(b.dataset.i,b.id==='export'?18:b.dataset.i==='down'?13:18)));
function notice(message){
  $('toast').textContent=message;$('toast').hidden=false;
  clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,3500)
}
let renderer;
try{
  renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:'high-performance'});
}catch(e){$('wait').textContent='浏览器未能启用 WebGL 2，请开启图形加速后刷新。';throw e}
const scene=new T.Scene(),camera=new T.OrthographicCamera(-400,400,300,-300,.5,4000);
const controls=new OrbitControls(camera,canvas);
controls.maxPolarAngle=Math.PI*.463;controls.minPolarAngle=.0001;
controls.zoomToCursor=true;controls.minZoom=.55;controls.maxZoom=12;controls.enableDamping=false;
controls.screenSpacePanning=false;controls.rotateSpeed=.72;
const {world,groups,rotors,count}=makeModel({treeFactory:webTreeFactory});scene.add(world);
const updateSky=makeSky(scene);
const lightMode=textures(world);
const metro=new T.Group();
metro.visible=false;scene.add(metro);
let started=false;
const riverFX=createRiver(scene,groups,renderer);
const sun=new T.DirectionalLight(0xfff6df,2.12);
sun.position.set(-350,620,310);sun.castShadow=true;
Object.assign(sun.shadow.camera,{left:-410,right:410,top:440,bottom:-440,near:10,far:1650});
sun.shadow.mapSize.set(3072,3072);sun.shadow.normalBias=.23;sun.shadow.bias=-.00008;
renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=true;
const fill=new T.DirectionalLight(0xe7f1ff,.43);fill.position.set(300,300,-420);
const hemi=new T.HemisphereLight(0xf5faff,0xd2dff7,1.45);
scene.add(sun,fill,hemi);
let override=null;
function setTime(dusk){
  sun.position.copy(dusk?duskSun:v3(-350,620,310).normalize()).multiplyScalar(850);
  sun.color.set(dusk?'#ffb372':'#fff6df');sun.intensity=dusk?2.53:2.12;
  hemi.color.set(dusk?'#b7d4fa':'#f5faff');hemi.intensity=dusk?.91:1.45;
  fill.intensity=dusk?.21:.43;
  lightMode.value=dusk?1:0;
  $('time').setAttribute('aria-pressed',dusk);$('time').title=dusk?'切换为白天':'切换为黄昏';
  $('time').innerHTML=icon(dusk?'moon':'sun',18);
  renderer.shadowMap.needsUpdate=true;
  document.body.classList.toggle('evening',dusk);
}
// A soft, translucent contact shadow under the removable board.
const paper=document.createElement('canvas');paper.width=1024;paper.height=790;
let ctx=paper.getContext('2d');
ctx.filter='blur(37px)';ctx.fillStyle='rgba(22,53,79,.32)';ctx.fillRect(102,92,820,606);
ctx.filter='blur(12px)';ctx.fillStyle='rgba(26,46,62,.21)';ctx.fillRect(108,84,805,611);
const contact=new T.Mesh(new T.PlaneGeometry(755,583),new T.MeshBasicMaterial({map:new T.CanvasTexture(paper),transparent:true,depthWrite:false}));
contact.rotation.x=-Math.PI/2;contact.position.set(3,-15.6,0);scene.add(contact);

function place(){
  ids.forEach((id,i)=>{
    const {x,z}=slots[i];groups[id].position.set(x,0,z);
    if(!plots[id].height)plots[id].height=Math.ceil(new T.Box3().setFromObject(groups[id]).max.y);
  });
  world.updateMatrixWorld(true);renderer.shadowMap.needsUpdate=true;
  $('editbar').hidden=!undo.length&&ids.join()===initial.join();$('undo').hidden=!undo.length;
}
place();
const layers=[
  ['全部','map','#2367d8',''],['住宅','home','#c35b26',count.detached+' 栋独栋　'+count.town+' 户联排　'+count.flats+' 套公寓'],
  ['公共与商业','civic','#6950bc','市政　医疗　教育　商业　办公'],
  ['交通','transit','#1477b9','8 对公交站　1 座公交桥　2 段步行桥'],
  ['能源与工业','bolt','#b96909','风能　太阳能　生物质能　天然气'],
  ['自然','leaf','#178359','水流向图下方　风向图上方']
];
const colorFor=category=>layers.find(l=>l[0]===category)[2];
const dock=layers.map(([category,svg,color],i)=>{
  const btn=document.createElement('button');btn.innerHTML=icon(svg,20)+['全城','住宅','公共','交通','能源','生态'][i];btn.title=category;
  btn.style.setProperty('--c',color);btn.onclick=()=>{closeDetails();choose(category===filter?'全部':category)};
  $('dock').appendChild(btn);return btn;
});

// Tracks and plot outlines are separate from the exportable city.
const routes=new T.Group(), highlight=new T.Group(); scene.add(routes,highlight);
const routeMat=new T.MeshBasicMaterial({color:'#008dff',depthTest:false,transparent:true,opacity:.93});
for(let i=1;i<busRoute.length;i++){
  const [x,z]=busRoute[i-1],[u,v]=busRoute[i];
  let span=new T.Mesh(new T.BoxGeometry(Math.abs(u-x)||2.8,.2,Math.abs(v-z)||2.8),routeMat);
  span.position.set((x+u)/2,1,(z+v)/2);span.renderOrder=3;routes.add(span)
}
for(let [x,z] of busStops){
  for(let k=0;k<2;k++){
    const dot=new T.Mesh(new T.SphereGeometry(k?2.6:4.6,16,8),k?new T.MeshBasicMaterial({color:0xffffff,depthTest:false,transparent:true}):routeMat);
    dot.position.set(x,2,z);dot.renderOrder=4+k;routes.add(dot)
  }
}
for(let i=0;i<4;i++){
  const across=i<2;
  const line=new T.Mesh(new T.BoxGeometry(across?86:1.55,.38,across?1.55:69),new T.MeshBasicMaterial({color:'#0962f2',depthTest:false,transparent:true,opacity:.95}));
  line.position.set(across?0:i===2?-42:42,1,across?(i?-34:34):0);line.renderOrder=6;highlight.add(line);
}
const iconFor=id=>({utility:'wind',office:'tower',bridge:'bridge',river:'water',walk:'bridge'})[id]||layers.find(l=>l[0]===plots[id].category)[1];
const marks=Object.keys(plots).map(id=>{
  const btn=document.createElement('button');btn.className='pin';
  btn.style.setProperty('--c',colorFor(plots[id].category));btn.innerHTML=icon(iconFor(id),15)+plots[id].title;
  btn.onclick=()=>select(id);$('labels').appendChild(btn);return {id,btn};
});
function choose(v){
  filter=v;const index=layers.findIndex(l=>l[0]===v);
  dock.forEach((btn,i)=>btn.setAttribute('aria-pressed',i===index));
  $('stats').innerHTML=index?'<span>'+layers[index][3]+'</span>':'';
  routes.visible=v==='交通';
  for(const id of initial){
    if(!groups[id].userData.modelHeight)groups[id].userData.modelHeight=plots[id].height;
    groups[id].scale.y=v==='全部'||plots[id].category===v?1:.14;
  }
  renderer.shadowMap.needsUpdate=true;
  dirty=true;
}
function project(pos){
  const point=pos.clone().project(viewCamera());
  if(point.z>1||point.z< -1)return [-999,-999];
  return [(1+point.x)*W/2,(1-point.y)*H/2];
}
let W=0,H=0,dirty=true,top=false,ppi=1,tween=null,normalAzimuth=.46;
const flight=freeLook(canvas,camera,controls,{
  enter(){tween=null;closeDetails();menu(false);canvas.focus({preventScroll:true})},
  blocked(){return $('guide').open||!!swapFrom},
  redraw(){dirty=true}
});
const viewCamera=()=>flight.active?flight.eye:camera;
function pinUpdate(){
  const available=[];
  let defaults=['office','utility','island','sports'];
  const compact=W<760||H<550;
  if(compact)defaults=['office','island','utility'];
  $('labels').hidden=(!showLabels&&!swapFrom)||!!selected&&!swapFrom;
  const order=[...marks].sort((a,b)=>defaults.indexOf(b.id)-defaults.indexOf(a.id));
  for(const {id,btn} of order){
    let allowed=swapFrom?initial.includes(id)&&id!==swapFrom:filter!=='全部'?plots[id].category===filter:defaults.includes(id)||(!flight.active&&camera.zoom>fitZoom(top)*1.65);
    if(!allowed||$('labels').hidden){btn.hidden=true;continue}
    const [x,y]=project(v3(...plots[id].anchor).add(groups[id].position));
    const gap=compact?82:105;
    if(!(x>46&&x<W-48&&y>(compact?132:88)&&y<H-54)||available.some(p=>Math.abs(p[0]-x)<gap&&Math.abs(p[1]-y)<43)){
      btn.hidden=true;continue;
    }
    available.push([x,y]);btn.hidden=false;btn.style.left=x+'px';btn.style.top=y+'px';
  }
}
function metrics(){
  const polar=controls.getPolarAngle(),azimuth=controls.getAzimuthalAngle();
  const plan=polar<.012&&!flight.active;
  $('plan').setAttribute('aria-pressed',plan);$('perspective').setAttribute('aria-pressed',!plan&&!flight.active);
  $('fly').setAttribute('aria-pressed',flight.active);
  $('needle').style.transform='rotate('+(flight.active?flight.yaw:azimuth)+'rad)';
  document.body.classList.toggle('flying',flight.active);contact.visible=!flight.active;
  document.querySelector('.scale').hidden=flight.active;$('flight').hidden=!flight.active;
  $('scenes').hidden=!flight.active;
  if(flight.active){$('height').textContent='高度 '+flight.eye.position.y.toFixed(1)+' m';return}
  ppi=W*camera.zoom/(camera.right-camera.left);
  let length=[1,2,5,10,20,25,50,100,200].filter(x=>x*ppi<Math.min(107,W*.22)).at(-1)||1;
  $('bar').style.width=length*ppi+'px';$('measure').textContent=length+' mm';
}
function animateTo(pos,polar,azimuth,zoom){
  const from=new T.Spherical().setFromVector3(camera.position.clone().sub(controls.target));
  const diff=azimuth-from.theta;
  tween={start:performance.now(),from,fromPos:controls.target.clone(),fromZoom:camera.zoom,pos,polar,azimuth:from.theta+Math.atan2(Math.sin(diff),Math.cos(diff)),zoom};
  dirty=true;
}
function fitZoom(plan){
  const a=plan?0:normalAzimuth;
  const span=600*Math.cos(a)+450*Math.sin(a);
  const h=plan?453:(450*Math.cos(a)+600*Math.sin(a))*Math.sin(.692)+52;
  const cap=W<760||H<550;
  const maxH=H-(cap?H<550?110:232:156);
  return Math.max(.56,Math.min((W*(W<760?.94:.91)-12)/span,Math.max(150,maxH)/h));
}
function resetView(plan,instant=false){
  flight.leave();
  top=plan;
  animateTo(v3(0,plan?0:9,0),plan?.0001:Math.PI/2-.692,plan?0:normalAzimuth,fitZoom(plan));
  if(instant)tween.start-=900;
}
function resize(){
  W=canvas.clientWidth;H=canvas.clientHeight;
  renderer.setPixelRatio(Math.min(2,devicePixelRatio||1));renderer.setSize(W,H,false);
  riverFX.resize();
  Object.assign(camera,{left:-W/2,right:W/2,top:H/2,bottom:-H/2});
  camera.updateProjectionMatrix();
  if(flight.active)flight.resize();else resetView(top,true);
}
controls.addEventListener('change',()=>{dirty=true;top=controls.getPolarAngle()<.012});
controls.addEventListener('start',()=>{tween=null});
window.addEventListener('resize',resize);
camera.position.set(250,740,940);resize();
choose('全部');highlight.visible=false;
let last=0;
function render(t){
  flight.frame(t);
  if(tween){
    const f=tween,u=reduced?1:Math.min(1,Math.max(0,(t-f.start)/460)),k=u*u*(3-2*u);
    const blend=(x,y)=>x+(y-x)*k;
    controls.target.lerpVectors(f.fromPos,f.pos,k);
    camera.position.setFromSphericalCoords(1170,blend(f.from.phi,f.polar),blend(f.from.theta,f.azimuth)).add(controls.target);
    camera.zoom=blend(f.fromZoom,f.zoom);camera.updateProjectionMatrix();controls.update();dirty=true;if(u===1)tween=null;
  }
  if(!document.hidden&&(dirty||(!reduced&&t-last>49))){
    if(!reduced)rotors.forEach((v,i)=>v.rotation.z=-(.0006+.00004*i)*t);
    const dusk=override??flight.active;
    if($('time').getAttribute('aria-pressed')!==String(dusk))setTime(dusk);
    if(flight.active&&!started){
      started=true;
      loadMetro(metro,lightMode).then(()=>{dirty=true}).catch(e=>{console.warn(e);notice('浏览器未能加载远景，请用新版 Chrome 或 Edge')});
    }
    metro.visible=flight.active;
    last=t;if(dirty)metrics();updateSky(viewCamera(),flight.active,dusk);riverFX.update(t,viewCamera(),dusk);renderer.render(scene,viewCamera());
    if(dirty){pinUpdate();dirty=false}
  }
  requestAnimationFrame(render);
}
render(performance.now());$('wait').hidden=true;

function persist(next,push=true){
  if(push){undo.push(ids);if(undo.length>40)undo.shift()}
  ids=next;place();closeDetails();
  try{localStorage.setItem(key,JSON.stringify(ids))}catch{notice('浏览器未允许存储，请导出布局。')}
}
function closeDetails(){
  selected=null;highlight.visible=false;$('detail').hidden=true;
  swapFrom=null;$('swapHint').hidden=true;dirty=true;
}
function select(id){
  const block=ids.indexOf(id);
  if(swapFrom){
    if(block<0){notice('请选择一个矩形街区');return}
    if(id===swapFrom){notice('请选择另一个街区');return}
    const next=ids.slice(),i=ids.indexOf(swapFrom);
    [next[i],next[block]]=[id,swapFrom];
    persist(next);notice('已互换街区，图纸同步更新');return;
  }
  if(!plots[id])return closeDetails();
  const p=plots[id];
  if(filter!=='全部'&&p.category!==filter)choose('全部');
  selected=id;$('type').textContent=p.category+(block<0?'':'　/　地块 '+String(block+1).padStart(2,'0'));
  $('type').style.color=colorFor(p.category);$('name').textContent=p.title;
  $('description').textContent=p.desc;$('tip').textContent=p.tip;
  $('numbers').hidden=block<0;
  if(block>=0){
    $('numbers').textContent='86 × 69 mm　最高约 '+p.height+' mm';
    highlight.position.copy(groups[id].position);
  }
  highlight.visible=block>=0;$('swap').hidden=block<0;
  $('detail').hidden=false;$('detail').scrollTop=0;dirty=true;
}
on('close',closeDetails);on('cancel',closeDetails);
on('swap',()=>{
  swapFrom=selected;choose('全部');$('detail').hidden=true;$('swapHint').hidden=false;resetView(true);
});
on('undo',()=>{if(undo.length)persist(undo.pop(),false)});
on('reset',()=>persist(initial.slice()));
on('focus',()=>{
  flight.leave();
  let p=groups[selected].position.clone();
  if(!initial.includes(selected))p.add(v3(...plots[selected].anchor));
  p.y=(plots[selected].height||22)*.36;
  const az=controls.getAzimuthalAngle();
  const z=Math.min(6,W/187,H/165),offset=W>760?Math.min(155,W*.15)/z:0;
  p.add(v3(-Math.cos(az)*offset,0,Math.sin(az)*offset));
  if(W<=760)p.y-=H*.13/z;
  animateTo(p,top?.0001:.952,az,z);
});
on('tag',()=>{showLabels=!showLabels;$('tag').setAttribute('aria-pressed',showLabels);dirty=true});
on('help',()=>{flight.stop();$('guide').showModal()});
function startTour(index){choose('全部');flight.start(index)}
on('fly',()=>startTour(1));
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>startTour(b.dataset.view));
on('time',()=>{override=!(override??flight.active);dirty=true});
on('perspective',()=>resetView(false));on('plan',()=>resetView(true));
on('fit',()=>{closeDetails();resetView(top)});
on('north',()=>flight.active?flight.north():animateTo(controls.target.clone(),controls.getPolarAngle(),0,camera.zoom));
function zoom(s){
  if(flight.active)return flight.zoom(s);
  animateTo(controls.target.clone(),controls.getPolarAngle(),controls.getAzimuthalAngle(),T.MathUtils.clamp(camera.zoom*s,controls.minZoom,controls.maxZoom));
}
on('plus',()=>zoom(1.35));on('minus',()=>zoom(1/1.35));
on('full',async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{notice('该浏览器不支持全屏')}})
let start;
canvas.addEventListener('pointerdown',e=>{start=e.isPrimary&&e.button===0?[e.clientX,e.clientY]:null});
canvas.addEventListener('pointercancel',()=>start=null);
const ray=new T.Raycaster(),floor=new T.Plane(v3(0,1,0),0);
canvas.addEventListener('pointerup',e=>{
  if(!start||Math.hypot(start[0]-e.clientX,start[1]-e.clientY)>5)return;
  start=null;ray.setFromCamera({x:e.clientX/W*2-1,y:1-2*e.clientY/H},viewCamera());
  const p=ray.ray.intersectPlane(floor,v3());
  if(swapFrom){
    let index=slots.findIndex(s=>Math.abs(p.x-s.x)<=46&&Math.abs(p.z-s.z)<=38);
    return select(ids[index]);
  }
  const hit=ray.intersectObject(world,true)[0];if(!hit)return closeDetails();
  let ref=hit.object;
  while(ref.parent!==world)ref=ref.parent;
  if(ref.name==='base'){
    const index=slots.findIndex(s=>Math.abs(p.x-s.x)<=43&&Math.abs(p.z-s.z)<=34.5);
    if(index>=0)return select(ids[index]);
  }
  if(ref.name==='roads'){closeDetails();choose('交通');return}
  select(ref.name);
});
function menu(state){$('downloads').hidden=!state;$('export').setAttribute('aria-expanded',state)}
on('export',()=>menu($('downloads').hidden));
document.addEventListener('click',e=>{if(!e.target.closest('#export'))menu(false)});
window.addEventListener('keydown',e=>{
  if($('guide').open)return;
  if(!e.altKey&&!e.ctrlKey&&!e.metaKey&&/^[1-4]$/.test(e.key))startTour(e.key);
  if(e.key==='Escape'){closeDetails();menu(false);if(flight.active)resetView(false)}
  if(e.key==='+'||e.key==='=')zoom(1.35);
  if(e.key==='-')zoom(1/1.35);
  if(e.key==='Home')resetView(top);
  if(e.ctrlKey&&e.key==='z')$('undo').click();
});
function download(name,blob){
  const a=document.createElement('a');
  a.download='Silverville-'+name;a.href=URL.createObjectURL(blob);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),45000);
}
on('save',()=>download('layout.json',new Blob([JSON.stringify({version:1,ids},null,2)],{type:'application/json'})));
on('load',()=>$('upload').click());
$('upload').onchange=async e=>{
  const file=e.target.files?.[0];if(!file)return;
  try{if(file.size>100000)throw Error();
  const plan=JSON.parse(await file.text());if(!valid(plan.ids))throw Error();
  persist(plan.ids);notice('已载入街区布局')}catch{notice('请选用沙盘导出的布局 JSON 文件')}
  e.target.value='';
};
on('print',()=>{if(!printPlan({slots,plots,banks,island,ids}))notice('请在浏览器中允许打开图纸窗口')});
on('glb',async()=>{
  $('glb').disabled=true;
  try{
    const old=filter;choose('全部');
    let data;
    try{data=await exportGLB(world)}finally{choose(old)}
    download('model.glb',new Blob([data],{type:'model/gltf-binary'}));
  }catch(e){console.error(e);notice('导出失败，请刷新后再试')}
  finally{$('glb').disabled=false}
});
on('png',()=>{
  const ratio=renderer.getPixelRatio(),out=document.createElement('canvas');
  try{
    renderer.setPixelRatio(Math.min(3,3600/Math.max(W,H)));renderer.render(scene,viewCamera());
    out.width=canvas.width;out.height=canvas.height;const c=out.getContext('2d');
    c.fillStyle='#eaf1f6';c.fillRect(0,0,out.width,out.height);c.drawImage(canvas,0,0);
    out.toBlob(b=>b?download('view.png',b):notice('无法生成图片'));
  }finally{renderer.setPixelRatio(ratio);dirty=true}
});

