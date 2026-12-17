import {Vector3} from 'three';
import {icon} from '../icons.js';
import flow from '../riverfront/upperflow.json' with {type:'json'};

// A diagram over a fixed photo. Use the very same sampled car, screens and
// elevations as the scene. The camera controls remain active through the ink.
const gold='#ffd485',mint='#73f6d2',lavender='#dec3ff';
const $=id=>document.getElementById(id);
const cues={
  4:[31.5,'北桥支点','North bridge supports',
    '两道拱肋的四个拱脚通过支座和横梁接到桥墩。每层双向四车道。',
    'Four bearings join the two arch ribs to crossbeams and piers. Each deck carries two lanes each way.'],
  5:[49,'南桥断面','South bridge decks',
    '上层跨过滨河路，下层接岸边街道。上下层各四车道，下层净高 6 米。',
    'The upper deck crosses the riverfront streets. The lower deck connects to them. Four lanes per deck, with 6 m of headroom below.'],
  7:[45.5,'北桥东端','North bridge · east bank',
    '沿 262 米回转匝道下桥，左转进入东岸路。向南行约 109 米，右转可上桥下层。',
    'Take the 262 m curved ramp. Turn left onto East Bank Road, travel 109 m south, then turn right for the lower deck.'],
  8:[62,'南桥换层','South bridge connections',
    '西侧上层接市场街，东侧接大学街。沿大学街南行约 44 米，右转接下层。',
    'The upper deck links Market Street with University Street. Travel 44 m south on University Street and turn right onto the lower deck.'],
  9:[7.2,'住宅侧声屏障','Trackside noise barriers',
    '轨道 100 米内共 222 户。8 段屏障合计约 618 米，下部吸声，上部透光。降噪量还需实测。',
    '222 homes are within 100 m of the tracks. Eight barriers span about 618 m. Clear tops admit daylight. Noise reduction needs field tests.']
};
export function transportGuide({model,camera,scene,seek,refresh}){
  const nav=$('detailNav');
  nav.insertAdjacentHTML('beforeend','<button id="explainRoute" hidden aria-pressed="false" aria-controls="routeDiagram">'+icon('angle',16)+'<span>图解</span><kbd>J</kbd></button>');
  $('hud').insertAdjacentHTML('beforeend','<aside id="routeDiagram" hidden><canvas aria-hidden="true"></canvas><div class="glass"><strong></strong><p></p></div></aside>');
  const btn=$('explainRoute'),box=$('routeDiagram'),canvas=box.querySelector('canvas');
  const ctx=canvas.getContext('2d'),point=new Vector3(),from=new Vector3(),turn=camera.quaternion.clone();
  let current=-1,hash='',car=null;
  function clear(){
    current=-1;btn.hidden=true;box.hidden=true;hash='';car=null;
    btn.setAttribute('aria-pressed','false');
  }
  function select(index){
    clear();
    if(!cues[index])return;
    current=index;btn.hidden=false;
    from.copy(camera.position);turn.copy(camera.quaternion);
    seek(cues[current][0]);
  }
  function toggle(){
    if(btn.hidden)return;
    box.hidden=!box.hidden;
    if(!box.hidden)seek(cues[current][0]);
    btn.setAttribute('aria-pressed',String(!box.hidden));
    hash='';refresh();
  }
  btn.onclick=toggle;
  document.addEventListener('keydown',e=>{
    if(!btn.hidden&&e.code==='KeyJ'&&!e.repeat&&!e.altKey&&!e.ctrlKey&&!e.metaKey&&
       !e.target.matches?.('input,textarea,select,[contenteditable]')&&!document.querySelector('dialog[open]')){
      e.preventDefault();toggle();
    }
  });
  const project=([x,y,z])=>{
    point.set(x,z,-y).project(camera);
    return [(point.x+1)*innerWidth/2,(1-point.y)*innerHeight/2,point.z];
  };
  function stroke(pts,color,w=4){
    ctx.beginPath();
    let pen=false;
    for(const [x,y,z] of pts){
      if(z>1||z<-1){pen=false;continue}
      if(pen)ctx.lineTo(x,y);else ctx.moveTo(x,y);
      pen=true;
    }
    ctx.lineCap=ctx.lineJoin='round';
    ctx.strokeStyle='#071c2be6';ctx.lineWidth=w+3;ctx.stroke();
    ctx.strokeStyle=color;ctx.lineWidth=w;ctx.stroke();
  }
  function tag(at,offset,name,color){
    const [x,y,z]=project(at);
    if(z< -1||z>1||x<0||x>innerWidth||y<0||y>innerHeight)return;
    ctx.font='600 13px "Segoe UI","Microsoft YaHei",sans-serif';
    const w=ctx.measureText(name).width+22;
    const X=Math.max(w/2+12,Math.min(innerWidth-w/2-12,x+offset[0]));
    const Y=Math.max(105,Math.min(innerHeight-94,y+offset[1]));
    stroke([[x,y,z],[X,Y,z]],color,1.7);
    ctx.beginPath();ctx.arc(x,y,5,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
    ctx.lineWidth=2;ctx.strokeStyle='#102d3b';ctx.stroke();
    ctx.beginPath();ctx.roundRect(X-w/2,Y-14,w,28,7);ctx.fillStyle='#092431f7';ctx.fill();
    ctx.lineWidth=1;ctx.strokeStyle=color;ctx.stroke();
    ctx.textBaseline='middle';ctx.textAlign='center';ctx.fillStyle=color;ctx.fillText(name,X,Y+.3);
  }
  function direction(pts,color){
    let gap=0;
    for(let i=1;i<pts.length;i++){
      const [x,y,z]=pts[i],dx=x-pts[i-1][0],dy=y-pts[i-1][1],len=Math.hypot(dx,dy);
      if(!len||z< -1||z>1)continue;
      gap+=len;
      if(gap<88)continue;
      gap=0;
      const u=dx/len,v=dy/len;
      stroke([[x-u*8-v*6,y-v*8+u*6,z],[x,y,z],[x-u*8+v*6,y-v*8-u*6,z]],color,3);
    }
  }
  function draw(){
    if(current<0)return;
    if(from.distanceToSquared(camera.position)>.01||turn.angleTo(camera.quaternion)>.0001){
      clear();return;
    }
    if(box.hidden||$('hud').hidden)return;
    const en=document.documentElement.lang==='en';
    const dpr=Math.min(2,devicePixelRatio||1),w=Math.round(innerWidth*dpr),h=Math.round(innerHeight*dpr);
    const key=[w,h,camera.fov,current,en].join('/');
    if(key!==hash){
      hash=key;
      canvas.width=w;canvas.height=h;ctx.setTransform(dpr,0,0,dpr,0,0);
      const words=cues[current];
      box.querySelector('strong').textContent=words[en?2:1];
      box.querySelector('p').textContent=words[en?4:3];
      if(current===4){
        for(const [x,y] of [[15.5266,95.1903],[110.706,106.891]]){
          stroke([[x,y,7.7],[x,y,.1]].map(project),mint,4);
        }
        tag([15.5266,95.1903,7.7],[-46,-76],en?'Arch bearing':'钢拱座',gold);
        tag([110.706,106.891,1.6],[65,46],en?'Pier':'桥墩',mint);
      }else if(current===5){
        tag([-61,-320,7.03],[-32,-55],en?'Upper · 4 lanes':'上层 · 4 车道',gold);
        tag([-92,-322,.07],[48,58],en?'Lower · 4 lanes':'下层 · 4 车道',mint);
      }else if(current===9){
        for(const s of model.railScreens){
          if(s.side!==-1)continue;
          const pts=s.points.map(([x,y],i)=>project([x,y,s.tops[Math.min(i,s.tops.length-1)]]));
          stroke(pts,lavender,3);
        }
        tag([234,242.525,19.3],[-40,-61],en?'Clear upper panel':'透光上板',lavender);
        tag([251,242.525,17.6],[66,69],en?'Absorptive panel':'吸声下板',mint);
      }else{
        const north=current===7;
        const clip=flow.clips.find(c=>c.id===(north?'T2Ebound':'T5Ebound'));
        const at=t=>clip.keys.reduce((a,b)=>Math.abs(a[0]-t)<Math.abs(b[0]-t)?a:b);
        const tip=at(north?62:76)[0];
        const route=clip.keys.filter(([t])=>t>=(north?32:26)&&t<=(north?85:114));
        for(const [color,rows] of [[mint,route.filter(([s])=>s>=tip)],[gold,route.filter(([s])=>s<=tip)]]){
          const pts=rows.map(([,x,y,z])=>project([x,y,z+.25]));
          stroke(pts,color);direction(pts,color);
        }
        const label=(t,delta,name,color)=>tag(at(t).slice(1,4),delta,name,color);
        if(north){
          label(50,[55,42],en?'Upper ramp':'上层匝道',gold);
          label(69,[-78,-16],en?'East Bank Rd':'东岸路',mint);
          label(80,[-82,-32],en?'Lower deck':'下层入口',mint);
        }else{
          label(27,[-14,-48],en?'Market St':'市场街',gold);
          label(76,[31,-52],en?'University St':'大学街',gold);
          label(91,[41,57],en?'Lower return':'下层回程',mint);
        }
        car=scene.getObjectByName('Upper • '+clip.id);
      }
    }
    const locator=box.querySelector('i');
    if(car?.visible){
      const at=car.position;
      const [x,y,z]=project([at.x,-at.z,at.y+1]);
      if(!locator)box.insertAdjacentHTML('beforeend','<i></i>');
      const dot=box.querySelector('i');
      dot.hidden=z>1||z< -1;
      dot.style.transform='translate('+x+'px,'+y+'px)';
    }else if(locator)locator.hidden=true;
  }
  return {draw,select,clear};
}