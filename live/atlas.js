import {atlas} from './guide.js';
import {position} from './webmotion.js';
const $=id=>document.getElementById(id);
const data=JSON.parse($('network').textContent);
function locate(v){
  const target=$('result');
  if(!v){target.hidden=true;return}
  target.hidden=false;
  const xy=' 距左边 '+((v.x+750)*.4).toFixed(1)+' mm，距上边 '+((615-v.y)*.4).toFixed(1)+' mm。';
  target.textContent=v.id.length===1?('已突出显示'+v.cn+'。'):((v.cn||v.en)+'　'+(v.tile?'底图 '+v.tile+'。':'')+xy)
}
const panel=atlas(data,locate,true);panel();
const c=$('movingMap'),g=c.getContext('2d');
let t=9,speed=1,run=true,last=0;
$('playMap').onclick=()=>{run=!run;$('playMap').textContent=run?'暂停':'继续'};
$('pace').onclick=()=>{speed=speed===1?2:speed===2?4:1;$('pace').textContent=speed+'×'};
$('restart').onclick=()=>{t=9;draw()};
function resize(){
  c.width=c.clientWidth*2;c.height=c.clientHeight*2;
  draw()
}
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
