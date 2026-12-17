const $=id=>document.getElementById(id);
const all=selector=>[...document.querySelectorAll(selector)];
const {views,lots,roads,river,island}=JSON.parse($('data').textContent);
const stages=$('stage'),strip=$('frames'),plan=$('plan'),buttons=all('button[data-mode]');
const remember=all('[data-en]').map(node=>[node,node.textContent]);
const clamp=(v,min,max)=>Math.min(max,Math.max(min,v));
const urls=new Map(),seen=new Set();
let index=-1,sequence=0,mode='split',english=false,split=.47;
let zoom=1,dx=0,dy=0,drag=null,spots=[];

function resource(id){
  if(!urls.has(id)){
    const src=$(id);
    const raw=atob(src.textContent);
    const bytes=new Uint8Array(raw.length);
    for(let j=0;j<bytes.length;j++)bytes[j]=raw.charCodeAt(j);
    urls.set(id,URL.createObjectURL(new Blob([bytes],{type:'image/jpeg'})));
    src.remove();
  }
  return urls.get(id);
}
async function loadImage(id){
  const img=new Image();
  img.decoding='async';img.alt='';img.draggable=false;
  img.src=resource(id);
  await img.decode();
  return img;
}

function map(){
  const w=plan.clientWidth,h=plan.clientHeight;
  if(!w||!h||index<0)return;
  const d=Math.min(devicePixelRatio||1,2);
  plan.width=w*d;plan.height=h*d;
  const g=plan.getContext('2d'),s=Math.min(w/1110,h/1010);
  const cx=w*.5,cy=h*.5+135*s;
  g.scale(d,d);g.fillStyle='#193e49';g.fillRect(0,0,w,h);
  g.save();g.translate(cx,cy);g.scale(s,-s);
  function area(points,color){
    g.fillStyle=color;g.beginPath();
    for(const [x,y]of points)g.lineTo(x,y);
    for(let i=points.length-1;i>=0;i--)g.lineTo(points[i][2],points[i][1]);
    g.closePath();g.fill();
  }
  area(river,'#58959c');area(island,'#28515a');
  g.strokeStyle='#53717b';g.lineJoin='round';
  for(const [width,points]of roads){
    g.beginPath();g.lineWidth=Math.max(width,3.5);
    for(const [x,y]of points)g.lineTo(x,y);
    g.stroke();
  }
  g.fillStyle='#476771';
  for(const [x,y,a,b,l] of lots){
    g.save();g.translate(x,y);g.rotate(a);g.fillRect(-b/2,-l/2,b,l);g.restore();
  }
  g.restore();
  spots=views.map(v=>[cx+s*v.x,cy-s*v.y]);
  for(const [i,[x,y]]of spots.entries()){
    if(i===index)continue;
    g.fillStyle='#ceeee9aa';g.beginPath();g.arc(x,y,2,0,Math.PI*2);g.fill();
  }
  const [x,y]=spots[index],yaw=-views[index].yaw-Math.PI/2;
  const half=Math.atan(18/views[index].lens);
  g.beginPath();g.moveTo(x,y);g.arc(x,y,27,yaw-half,yaw+half);g.closePath();
  g.fillStyle='#ffca787d';g.fill();
  g.beginPath();g.arc(x,y,4.8,0,Math.PI*2);g.fillStyle='#ffca78';g.fill();
  g.strokeStyle='#132e39';g.lineWidth=1.8;g.stroke();
  g.fillStyle='#e2f8f4';g.textAlign='right';g.font='600 11px Segoe UI';g.fillText('N ↑',w-8,15);
}
plan.onclick=event=>{
  const get=p=>Math.hypot(p[0]-event.offsetX,p[1]-event.offsetY);
  const choices=spots.map((p,i)=>[get(p),i]).filter(([d])=>d<14).sort(([a],[b])=>a-b);
  if(choices.length){
    const close=choices.filter(([d])=>d<choices[0][0]+2);
    const j=close.findIndex(([,i])=>i===index);
    show(close[(j+1)%close.length][1]);
  }
};

function updateText(){
  if(index<0)return;
  const shot=views[index];
  $('number').textContent=shot.id;
  $('site').textContent=({Stops:'6A / 6B',Island:english?'Island':'河心岛',Quay:english?'Quay':'码头'})[shot.site]||shot.site;
  $('lens').textContent=shot.lens+' mm';
  $('name').textContent=english?shot.en:shot.title;
  $('secondary').textContent=english?shot.title:shot.en;
  $('note').textContent=shot.notes[english?1:0];
  $('count').textContent=(index+1)+' / '+views.length;
  $('language').textContent=english?'中文':'English';
  $('base').setAttribute('aria-label',(english?'Before · ':'原景 · ')+$('name').textContent);
  $('detail').setAttribute('aria-label',(english?'After · ':'精修 · ')+$('name').textContent);
  for(const [node,text]of remember)node.textContent=english?node.dataset.en:text;
  for(const [i,btn]of [...strip.children].entries()){
    btn.title=views[i].id+' · '+(english?views[i].en:views[i].title);
    btn.setAttribute('aria-label',btn.title);
    btn.setAttribute('aria-current',String(i===index));
  }
  strip.children[index].scrollIntoView({inline:'nearest',block:'nearest'});
  map();
}
function toggleLanguage(){
  english=!english;document.documentElement.lang=english?'en':'zh-CN';updateText();
}
function transform(){
  const maxX=stages.clientWidth*(zoom-1)*.5,maxY=stages.clientHeight*(zoom-1)*.5;
  dx=clamp(dx,-maxX,maxX);dy=clamp(dy,-maxY,maxY);
  stages.style.setProperty('--zoom',zoom);
  stages.style.setProperty('--dx',dx+'px');stages.style.setProperty('--dy',dy+'px');
  stages.dataset.zoom=String(zoom>1);
  $('fit').textContent=Math.round(zoom*100)+'%';
}
function enlarge(z,x=0,y=0){
  const next=clamp(z,1,4);
  dx=x-(x-dx)*next/zoom;dy=y-(y-dy)*next/zoom;
  zoom=next;transform();
}
function setSplit(value){
  split=clamp(value,.01,.99);
  $('split').setAttribute('aria-valuenow',Math.round(100*split));
  const t=mode==='base'?1:mode==='detail'?0:split;
  stages.style.setProperty('--cut',100*t+'%');
  $('oldLabel').hidden=t<.135;$('newLabel').hidden=t>.865;
}
function setMode(next){
  mode=next;
  stages.dataset.mode=mode;
  for(const btn of buttons)btn.setAttribute('aria-pressed',String(btn.dataset.mode===mode));
  $('split').hidden=mode!=='split';
  setSplit(split);
  if(index>=0){
    const key=views[index].id+(mode==='base'?'-base':'');
    $('download').href=resource(key);
    $('download').download='Silverville-'+key+'.jpg';
    $('download').title=mode==='base'?'下载原景 / Save original':'下载精修图 / Save detailed render';
  }
}
function focus(){
  const on=document.body.classList.toggle('focus');
  $('focus').setAttribute('aria-pressed',String(on));
  if(!on)updateText();
}
async function show(n){
  const token=++sequence;
  const i=(n+views.length)%views.length,id=views[i].id;
  try{
    const [after,before]=await Promise.all([loadImage(id),loadImage(id+'-base')]);
    if(token!==sequence)return;
    $('detail').replaceChildren(after);$('base').replaceChildren(before);
    index=i;enlarge(1);setMode(mode);updateText();
    $('status').hidden=true;
    if(location.hash!=='#'+id)location.replace('#'+id);
  }catch(e){
    $('status').textContent='无法读取 '+id+' · Could not load this view';
    $('status').hidden=false;console.error(e);
  }
}
function move(by){if(index>=0)show(index+by)}
function hashView(){
  const n=views.findIndex(v=>v.id===location.hash.slice(1));
  if(n!==index||index<0)show(Math.max(0,n));
}

for(const [i,shot]of views.entries()){
  const btn=document.createElement('button');
  btn.innerHTML='<canvas width="256" height="144"></canvas><small>'+shot.id+'</small>';
  btn.onclick=()=>show(i);
  strip.append(btn);
}
const thumbs=new IntersectionObserver(entries=>{
  for(const entry of entries){
    if(!entry.isIntersecting||seen.has(entry.target))continue;
    const el=entry.target;
    seen.add(el);thumbs.unobserve(el);
    const id=el.lastChild.textContent,ctx=el.firstChild.getContext('2d');
    loadImage(id).then(img=>ctx.drawImage(img,0,0,256,144));
  }
},{root:strip,rootMargin:'0px 50%'});
for(const el of strip.children)thumbs.observe(el);
strip.onwheel=e=>{
  if(Math.abs(e.deltaY)>Math.abs(e.deltaX)){
    e.preventDefault();
    strip.scrollLeft+=e.deltaY;
  }
};
for(const btn of buttons)btn.onclick=()=>setMode(btn.dataset.mode);
$('in').onclick=()=>enlarge(zoom*1.35);
$('out').onclick=()=>enlarge(zoom/1.35);
$('fit').onclick=()=>enlarge(1);
$('prev').onclick=()=>move(-1);
$('next').onclick=()=>move(1);
$('language').onclick=toggleLanguage;
$('focus').onclick=focus;
stages.addEventListener('wheel',e=>{
  e.preventDefault();
  const r=stages.getBoundingClientRect();
  enlarge(zoom*Math.exp(-e.deltaY*.0017),e.clientX-r.left-r.width*.5,e.clientY-r.top-r.height*.5);
},{passive:false});
stages.onpointerdown=e=>{
  if(e.button!==0||e.target.closest('button')||drag)return;
  const r=stages.getBoundingClientRect(),x=e.clientX-r.left;
  const slide=mode==='split'&&(zoom===1||Math.abs(x-r.width*split)<22);
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,dx,dy,slide,rect:r};
  stages.setPointerCapture(e.pointerId);
  if(slide)setSplit(x/r.width);
};
stages.onpointermove=e=>{
  if(!drag||drag.id!==e.pointerId)return;
  if(drag.slide){setSplit((e.clientX-drag.rect.left)/drag.rect.width);return}
  dx=drag.dx+e.clientX-drag.x;dy=drag.dy+e.clientY-drag.y;transform();
};
stages.onlostpointercapture=()=>drag=null;
stages.onpointerup=e=>{
  if(drag&&drag.id===e.pointerId&&!drag.slide&&mode!=='split'&&Math.hypot(drag.x-e.clientX,drag.y-e.clientY)<3){
    const r=drag.rect;
    enlarge(zoom>1?1:2,e.clientX-r.left-r.width*.5,e.clientY-r.top-r.height*.5);
  }
  drag=null;
};
document.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.altKey||e.metaKey||e.isComposing)return;
  if(e.target===$('split')&&['ArrowLeft','ArrowRight'].includes(e.code)){
    e.preventDefault();setSplit(split+(e.code==='ArrowRight' ? .025 : -.025));return;
  }
  switch(e.code){
    case 'ArrowLeft':move(-1);break;
    case 'ArrowRight':move(1);break;
    case 'KeyK':move(e.shiftKey?-1:1);break;
    case 'KeyC':setMode('split');setSplit(.5);break;
    case 'KeyU':setMode(mode==='detail'?'base':'detail');break;
    case 'Digit0':enlarge(1);break;
    case 'KeyL':toggleLanguage();break;
    case 'KeyF':focus();break;
    case 'Escape':if(document.body.classList.contains('focus'))focus();else enlarge(1);break;
    default:return;
  }
  e.preventDefault();
});
new ResizeObserver(()=>{transform();map()}).observe(stages);
new ResizeObserver(map).observe(plan);
window.addEventListener('hashchange',hashView);
setMode(mode);hashView();
