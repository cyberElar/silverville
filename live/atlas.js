import {atlas} from './guide.js';
import {position} from './webmotion.js';
const $=id=>document.getElementById(id);
const data=JSON.parse($('network').textContent);
const {farms,bridges}=data.riverfront;
// Standalone Field Kit coordinates. Older study files have only the 22 original pins.
function pin(id,kind,cn,en,x,y){
  const existing=data.study.sites.find(s=>s.id===id);
  if(existing){Object.assign(existing,{cn,en});return}
  const tile='ABC'[Math.floor((615-y)/375)]+(1+Math.floor((750+x)/500));
  data.study.sites.push({id,kind,cn,en,x,y,tile})
}
for(const {id,points} of farms){
  const mean=i=>points.reduce((sum,p)=>sum+p[i],0)/points.length;
  pin(id,'nature','北部上游农田','Upstream farm',mean(0),mean(1))
}
// Intersect each segment with the two banks once, retaining the bend over water.
function span(road){
  const pts=data.roads.find(r=>r.name===road).points,bank=data.river,hits=[];
  for(let i=1;i<pts.length;i++){
    const [x,y]=pts[i-1],[u,v]=pts[i];
    for(let j=1;j<bank.length;j++){
      const a=bank[j-1],b=bank[j];
      if(a[1]>Math.max(y,v)||b[1]<Math.min(y,v))continue;
      for(const k of [0,2]){
        const slope=(b[k]-a[k])/(b[1]-a[1]),t=(a[k]-x+slope*(y-a[1]))/(u-x-slope*(v-y));
        const h=y+t*(v-y);
        if(t>=0&&t<=1&&h>=a[1]&&h<=b[1])hits.push({i,p:[x+t*(u-x),h]})
      }
    }
  }
  const [west,east]=hits;
  return [west.p,...pts.slice(west.i,east.i),east.p]
}
const spans=Object.entries(bridges).map(([id,b])=>{
  const path=span(b.road),north=id==='T2';
  const [a,c]=[path[0],path.at(-1)];
  pin(id,'travel',(north?'北桥':'南桥')+' · 双层各 4 车道',
      (north?'North':'South')+' double-decker',(a[0]+c[0])/2,(a[1]+c[1])/2);
  return {path,north}
});
function locate(v){
  const target=$('result');
  if(!v){target.hidden=true;return}
  target.hidden=false;
  const xy=' 600 × 450 mm 底图，距左边 '+((v.x+750)*.4).toFixed(1)+' mm，距上边 '+((615-v.y)*.4).toFixed(1)+' mm。';
  const note=bridges[v.id]?'上下各 4 条机动车道，每层双向各 2 条，每桥共 8 条。河心岛步行桥和铁路另计。':
    v.id==='E3'?'南端下游概念选址，需与公共供水部门和下游社区协调。':'';
  target.textContent=v.id.length===1?('已突出显示'+v.cn+'。'):((v.cn||v.en)+'　'+(v.tile?'底图 '+v.tile+'。':'')+xy+note)
}
const panel=atlas(data,locate,true,{blocks:[],categories:farms.map(f=>({key:f.id,color:'#566a1c'}))});
const c=$('movingMap'),g=c.getContext('2d');
let t=9,speed=1,run=true,last=0;
$('playMap').onclick=()=>{run=!run;$('playMap').textContent=run?'暂停':'继续'};
$('pace').onclick=()=>{speed=speed===1?2:speed===2?4:1;$('pace').textContent=speed+'×'};
$('restart').onclick=()=>{t=9;draw()};
function resize(){
  c.width=c.clientWidth*2;c.height=c.clientHeight*2;
  draw()
}
// The guide redraws its base and rebuilds the pins together on zoom, hover and
// section changes. Keep the printed features off the animated traffic canvas.
function drawSites(){
  if(!['travel','nature'].includes($('atlas').dataset.section))return;
  const base=$('guideMap'),g=base.getContext('2d'),k=base.width/1500;
  g.save();
  g.setTransform(k,0,0,-k,750*k,615*k);
  if($('atlas').dataset.section==='nature'){
    for(const {points} of farms){
      g.save();g.beginPath();for(const p of points)g.lineTo(...p);
      g.closePath();g.fillStyle='#d5b550';g.fill();g.clip();
      const [a,b,,d]=points;
      g.strokeStyle='#68863b';g.lineWidth=4;
      for(let j=1;j<8;j++){
        const x=a[0]+j*(b[0]-a[0])/8,y=a[1]+j*(b[1]-a[1])/8;
        g.beginPath();g.moveTo(x,y);g.lineTo(x+d[0]-a[0],y+d[1]-a[1]);g.stroke()
      }
      g.restore()
    }
  }else for(const {path,north} of spans){
    g.save();g.lineJoin='round';g.lineCap='square';
    g.beginPath();for(const p of path)g.lineTo(...p);
    g.strokeStyle=north?'#773f96':'#274357';g.lineWidth=19;g.stroke();
    g.strokeStyle='#566674';g.lineWidth=13;g.stroke();
    g.strokeStyle='#ffda75';g.lineWidth=1.2;g.stroke();
    g.strokeStyle='#fff';g.setLineDash([5,4]);
    for(const dy of [-3,3]){
      g.beginPath();for(const [x,y] of path)g.lineTo(x,y+dy);g.stroke()
    }
    g.restore()
  }
  g.setTransform(2,0,0,2,0,0);
  const dy=base.clientWidth<500?24:32;
  const offsets={F1:[0,-dy],F2:[dy,dy*.5],T2:[0,-dy],T5:[0,dy]};
  for(const btn of $('guideTags').children){
    const id=btn.textContent;
    if(!offsets[id])continue;
    const pin=data.study.sites.find(s=>s.id===id);
    const x=(750+pin.x)*k/2,y=(615-pin.y)*k/2;
    const [u,v]=offsets[id],X=Math.max(18,x+u),Y=Math.max(14,y+v);
    btn.style.left=X+'px';btn.style.top=Y+'px';
    g.beginPath();g.moveTo(x,y);g.lineTo(X,Y);
    g.strokeStyle='white';g.lineWidth=2.5;g.stroke();
    g.strokeStyle=id[0]==='F'?'#566a1c':'#773f96';g.lineWidth=1.3;g.stroke()
  }
  g.restore()
}
new MutationObserver(drawSites).observe($('guideTags'),{childList:true});
panel();
function draw(){
  const k=c.width/1500;
  g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,c.width,c.height);
  if(!['travel','nature'].includes($('atlas').dataset.section))return;
  g.setTransform(k,0,0,-k,750*k,615*k);
  for(const a of data.motion.actors){
    const p=position(a,data.motion.paths,t);
    if(!p||Math.abs(p.x)>760||p.y< -522||p.y>628)continue;
    const boat=a.kind==='water',bus=a.kind==='bus',train=a.kind==='rail',car=a.kind==='road';
    if($('atlas').dataset.section==='nature'&&!boat)continue;
    g.save();g.translate(p.x,p.y);g.rotate(p.a);
    const color=boat?'#084d73':bus?'#812c95':train?'#0d8878':'#32475a';
    const w=boat?21:bus?23:train?18:5,d=car?3:11;
    g.fillStyle=color;g.strokeStyle='#fff';g.lineWidth=1.8;
    g.beginPath();g.roundRect(-w/2,-d/2,w,d,car?1:3);
    g.fill();if(!car)g.stroke();
    if(!car&&a.asset!=='railMid'&&a.asset!=='railTail'){g.fillStyle='#fff';g.fillRect(w/2-6,-3,3,6)}
    g.restore();
  }
}
new ResizeObserver(resize).observe(c);resize();
document.addEventListener('visibilitychange',()=>last=0);
function tick(now){
  if(!document.hidden&&(now-last>33||!last)){
    if(run)t+=last?(now-last)*.001*speed:0;
    last=now;draw()
  }
  requestAnimationFrame(tick)
}
requestAnimationFrame(tick);
