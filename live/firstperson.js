import {travel} from '../src/fly.js';

// Ground travel uses the actual street plan (XY north). World up in Three is Y.
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const strideCodes=new Set(['KeyW','KeyS','KeyA','KeyD','Space','ShiftLeft','ShiftRight','ControlLeft','ControlRight','KeyR']);
const distance2=(x,y,a,b,c,d)=>{
  const u=c-a,v=d-b,k=clamp(((x-a)*u+(y-b)*v)/(u*u+v*v||1),0,1);
  return (x-a-k*u)**2+(y-b-k*v)**2
};
function span(points,y){
  if(!points?.length||y<points[0][1]||y>points.at(-1)[1])return null;
  let i=0,j=points.length-1;
  while(j>i+1){let k=(i+j)>>1;if(points[k][1]<y)i=k;else j=k}
  const a=points[i],b=points[j],t=(y-a[1])/(b[1]-a[1]||1);
  return [a[0]+(b[0]-a[0])*t,a[2]+(b[2]-a[2])*t]
}
export function landSurvey(data={}){
  const cells=new Map();
  const addr=(x,y)=>Math.floor(x/50)*256+Math.floor(y/50);
  for(const l of data.lots||[]){
    const item={...l,c:Math.cos(l.a),s:Math.sin(l.a)};
    const ext=Math.hypot(l.w,l.d)/2+1;
    for(let x=Math.floor((l.x-ext)/50);x<=Math.floor((l.x+ext)/50);x++)
      for(let y=Math.floor((l.y-ext)/50);y<=Math.floor((l.y+ext)/50);y++){
        const id=x*256+y;
        if(!cells.has(id))cells.set(id,[]);
        cells.get(id).push(item)
      }
  }
  const crossings=(data.roads||[]).slice(2,4).map(r=>({
    radius:(r.w*.5+r.sw-.55)**2,
    curve:r.points.filter(([x])=>Math.abs(x)<300)
  }));
  function floor(x,y){
    for(const l of cells.get(addr(x,y))||[]){
      const a=x-l.x,b=y-l.y;
      if(Math.abs(a*l.c+b*l.s)<l.w*.5+.23&&Math.abs(-a*l.s+b*l.c)<l.d*.5+.23)return null
    }
    const bridge=data.walkEnds;
    if(bridge&&x>=bridge[0][0]&&x<=bridge[1][0]&&Math.abs(y+45)<2.78)return .23;
    const banks=span(data.river,y);
    if(!banks||x<banks[0]-.38||x>banks[1]+.38)return .11;
    const isle=span(data.island,y);
    if(isle&&x>isle[0]+.4&&x<isle[1]-.4)return .23;
    for(const {curve,radius} of crossings){
      for(let i=1;i<curve.length;i++){
        const [a,b]=curve[i-1],[c,d]=curve[i];
        if(distance2(x,y,a,b,c,d)<radius)return .1
      }
    }
    return null
  }
  function landing(x,y){
    const here=floor(x,y);
    if(here!==null)return [x,y,here];
    // Land on the nearest clear verge instead of trapping the camera in a wall.
    for(let r=1;r<=100;r+=1.8){
      for(let i=0;i<24;i++){
        const X=x+Math.cos(i*Math.PI/12)*r,Y=y+Math.sin(i*Math.PI/12)*r,f=floor(X,Y);
        if(f!==null)return [X,Y,f]
      }
    }
    return [-24,-45,.23]
  }
  return {floor,landing}
}
export function movement(data,position,notify=()=>{}){
  const keys=new Set(),map=landSurvey(data);
  let foot=false,base=0,lift=0,velocity=0,eye=1.66,running=false;
  let lastSpace=-1000,lastW=-1000;
  function reset(){
    keys.clear();running=false;lastW=lastSpace=-1000;
  }
  function walk(on,home=false){
    foot=on;reset();lift=velocity=0;eye=1.66;
    if(on){
      const [x,y,b]=map.landing(home?-24:position.x,home?-45:-position.z);
      position.set(x,b+eye,-y);base=b
    }else position.y=Math.max(1.88,position.y);
    notify(foot)
  }
  function press(code,repeat,stamp){
    if(!strideCodes.has(code))return false;
    if(repeat||keys.has(code))return true;
    if(code==='Space'){
      if(stamp-lastSpace<345){
        walk(!foot);
        if(!foot)position.y+=.55;
        return true
      }
      lastSpace=stamp;
      if(foot&&lift===0)velocity=5.28
    }
    if(code==='KeyW'){
      if(stamp-lastW<310)running=true;
      lastW=stamp
    }
    keys.add(code);return true
  }
  function up(code){keys.delete(code);if(code==='KeyW')running=false}
  function step(yaw,dt){
    const sprint=running||keys.has('ControlLeft')||keys.has('ControlRight')||keys.has('KeyR');
    if(!foot){
      return travel(position,keys,yaw,dt*(sprint?2.25:1))
    }
    const duck=keys.has('ShiftLeft')||keys.has('ShiftRight');
    const eyeGoal=duck?1.23:1.66;
    const walkSpeed=duck?1.68:sprint?6.28:4.12;
    let x=Number(keys.has('KeyD'))-Number(keys.has('KeyA'));
    let z=Number(keys.has('KeyS'))-Number(keys.has('KeyW'));
    const len=Math.hypot(x,z),amount=dt*walkSpeed/(len||1);
    const dx=(Math.cos(yaw)*x+Math.sin(yaw)*z)*amount;
    const dz=(-Math.sin(yaw)*x+Math.cos(yaw)*z)*amount;
    if(len){
      const n=Math.max(1,Math.ceil(Math.max(Math.abs(dx),Math.abs(dz))/.18));
      for(let i=0;i<n;i++){
        const X=clamp(position.x+dx/n,-1240,1240);
        const Z=clamp(position.z+dz/n,-1220,1220);
        if(map.floor(X,-position.z)!==null)position.x=X;
        if(map.floor(position.x,-Z)!==null)position.z=Z;
      }
    }
    const b=map.floor(position.x,-position.z)??base;
    const old=position.y;
    eye+=(eyeGoal-eye)*Math.min(1,dt*18);
    base+=(b-base)*Math.min(1,dt*13);
    lift=Math.max(0,lift+velocity*dt-5.95*dt*dt);
    velocity=lift>0?velocity-dt*11.9:0;
    position.y=base+lift+eye;
    return !!len||Math.abs(old-position.y)>.0001||lift>0
  }
  return {walk,press,up,step,reset,get foot(){return foot},get held(){return keys.size>0}}
}
