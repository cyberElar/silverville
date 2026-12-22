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
function grid(){
  const cells=new Map();
  const addr=(x,y)=>Math.floor(x/50)*256+Math.floor(y/50);
  function add(item,a,b,ext){
    for(let x=Math.floor((a-ext)/50);x<=Math.floor((a+ext)/50);x++)
      for(let y=Math.floor((b-ext)/50);y<=Math.floor((b+ext)/50);y++){
        const id=x*256+y;
        if(!cells.has(id))cells.set(id,[]);
        cells.get(id).push(item)
      }
  }
  return {add,at:(x,y)=>cells.get(addr(x,y))||[]}
}

// Grounded approach rows run outwards from the two joints, in world metres.
// Project onto a single continuous centreline so bends and joints have no gaps.
function decks({riverfront,roads=[]}){
  const arms=riverfront?.approaches?.arms,segments=grid(),pads=grid();
  // The widest collar is .78 m. Use the same .23 m body margin as the lots.
  const radius=.78+.23;
  for(const {supports} of Object.values(arms||{})){
    for(const section of supports)for(const [x,y] of section.pads)pads.add([x,y],x,y,radius)
  }
  for(const [id,spec] of Object.entries(riverfront?.bridges||{})){
    const west=arms?.[id+'W'],east=arms?.[id+'E'];
    const road=roads.find(r=>r.name===spec.road);
    if(!west||!east||!road)continue;
    const half=road.w/2+road.sw;
    function approach({line}){
      return line.map(([s,x,y,z])=>({x,y,z,end:line.at(-1)[0]-s,
        w:7.5+(half-7.5)*Math.max(0,1-s/30)}))
    }
    const left=approach(west).reverse(),right=approach(east);
    const a=left.at(-1),b=right[0];
    // Both river roads run west to east. Retain the actual knots over water.
    const middle=road.points.filter(([x])=>x>a.x&&x<b.x)
      .map(([x,y])=>({x,y,z:a.z,w:half,end:a.end}));
    const path=[...left,...middle,...right];
    for(let i=1;i<path.length;i++){
      const p=path[i-1],q=path[i],dx=q.x-p.x,dy=q.y-p.y,len=Math.hypot(dx,dy);
      const main=i>=left.length&&i<=left.length+middle.length?{a,b,skew:id==='T2'?1:-1}:null;
      segments.add({p,q,dx,dy,len,main,depth:spec.deckThickness},
        (p.x+q.x)/2,(p.y+q.y)/2,len/2+half+1)
    }
  }
  function project(x,y){
    let best=null,d2=Infinity;
    for(const seg of segments.at(x,y)){
      const {p,dx,dy,len}=seg;
      const t=clamp(((x-p.x)*dx+(y-p.y)*dy)/(len*len),0,1);
      const X=p.x+t*dx,Y=p.y+t*dy,d=(x-X)**2+(y-Y)**2;
      if(d<d2){best={seg,t,X,Y};d2=d}
    }
    if(!best)return null;
    const {seg:{p,q,dx,dy,len,main,depth},t,X,Y}=best;
    const w=p.w+t*(q.w-p.w);
    if(d2>(w+.23)**2)return null;
    const end=p.end+t*(q.end-p.end),z=p.z+t*(q.z-p.z);
    const nx=-dy/len,ny=dx/len,side=(x-X)*nx+(y-Y)*ny<0?-1:1;
    // The lower dividers stop short at the skew quay paths (crossings._edges).
    const divider=main&&Math.hypot(X-main.a.x,Y-main.a.y)>(side===main.skew?9.7:5)
      &&Math.hypot(X-main.b.x,Y-main.b.y)>(side===main.skew?5:9.7);
    return {X,Y,nx,ny,side,d:Math.sqrt(d2),w,z,end,main,divider,depth}
  }
  return {project,pier:(x,y)=>pads.at(x,y).some(([a,b])=>(a-x)**2+(b-y)**2<radius**2)}
}

// Inner rail at 6.43 m and outer guard .16 m inboard (approaches/model.py).
const onPath=({d,w})=>d>=6.76&&d<=w-.55;

export function landSurvey(data={}){
  const cells=grid(),{project,pier}=decks(data);
  for(const l of data.lots||[]){
    cells.add({...l,c:Math.cos(l.a),s:Math.sin(l.a)},l.x,l.y,Math.hypot(l.w,l.d)/2+1)
  }
  const station=data.riverfront?.nuclear;
  // Local dimensions from riverfront/nuclear.py and detail/sites/microstation.py.
  // The raised plinth and open forecourt are walkable around the two shells.
  function stationFloor(x,y){
    const {x:a,y:b,a:angle,w,d}=station,c=Math.cos(angle),s=Math.sin(angle);
    const u=Math.abs((x-a)*c+(y-b)*s),v=(y-b)*c-(x-a)*s;
    if(u>w/2||Math.abs(v)>d/2)return .11;
    if(u<12.75&&v> -12.23&&v<18.55)return null;
    if(u<10.23&&v> -18.57&&v< -12)return null;
    if(Math.abs(v+18.82)<.43&&(Math.abs(u-4.5)<.43||Math.abs(u-9.45)<.43))return null;
    return .145+.18
  }
  const crossings=(data.roads||[]).slice(2,4).map(r=>({
    radius:(r.w*.5+r.sw-.55)**2,
    curve:r.points.filter(([x])=>Math.abs(x)<300)
  }));
  function ground(x,y){
    if(pier(x,y))return null;
    for(const l of cells.at(x,y)){
      const a=x-l.x,b=y-l.y;
      if(Math.abs(a*l.c+b*l.s)<l.w*.5+.23&&Math.abs(-a*l.s+b*l.c)<l.d*.5+.23)return null
    }
    const bridge=data.walkEnds;
    if(bridge&&x>=bridge[0][0]&&x<=bridge[1][0]&&Math.abs(y+45)<2.78)return .23;
    const banks=span(data.river,y);
    if(!banks||x<banks[0]-.38||x>banks[1]+.38)return station?stationFloor(x,y):.11;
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
  // The previous foot height selects the level, independently of jumps and
  // crouching. Only the unguarded final 12 m join the municipal crossing.
  function floor(x,y,from=0){
    const deck=project(x,y);
    if(deck&&deck.end>12){
      const {d,z,depth}=deck;
      if(onPath(deck)&&Math.abs(from-z-.05)<.28)return z+.05;
      if(z-depth<.11+1.9)return null;
      if(deck.divider&&Math.abs(d-6.31)<.32)return null
    }
    if(from>.45)return null;
    return ground(x,y)
  }
  function ceiling(x,y,feet){
    const deck=project(x,y);
    return deck&&feet<deck.z-deck.depth?deck.z-deck.depth:Infinity
  }
  function slide(x,y,feet,dx,dy){
    const deck=project(x,y);
    if(!deck||deck.end<=12||!onPath(deck)||Math.abs(feet-deck.z-.05)>.1)return null;
    // Slide along the guard instead of getting stuck at an oblique bend.
    const {nx,ny}=deck,t=dx*ny-dy*nx;
    let X=x+t*ny,Y=y-t*nx;
    // The edge tapers over the first 30 m of each approach.
    const next=project(X,Y);
    if(next&&next.end>12){
      const shift=next.side*(clamp(next.d,6.77,next.w-.56)-next.d);
      X+=shift*next.nx;Y+=shift*next.ny
    }
    const b=floor(X,Y,feet);
    return b===null?null:[X,Y,b]
  }
  function landing(x,y,eye=0){
    const deck=project(x,y);
    if(deck&&deck.end>12&&deck.d<=deck.w){
      const {X,Y,nx,ny,z,main,side}=deck;
      const upper=eye>=z+.25;
      if(upper||main){
        const u=X+side*6.86*nx,v=Y+side*6.86*ny;
        const b=floor(u,v,upper?z:0);
        if(b!==null)return [u,v,b]
      }
    }
    // A centre pin faces north by default. Observe the beds from the south
    // headland, without making either demonstration field an obstacle.
    for(const {points} of data.riverfront?.farms||[]){
      const mean=i=>points.reduce((sum,p)=>sum+p[i],0)/points.length;
      if(Math.hypot(x-mean(0),y-mean(1))>1)continue;
      const [a,b]=[...points].sort((p,q)=>p[1]-q[1]);
      const u=(a[0]+b[0])/2,v=(a[1]+b[1])/2-1,f=floor(u,v);
      if(f!==null)return [u,v,f]
    }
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
  return {floor,landing,ceiling,slide}
}
export function movement(data,position,notify=()=>{}){
  const keys=new Set(),map=landSurvey(data);
  let foot=false,base=0,feet=0,lift=0,velocity=0,eye=1.66,running=false;
  let lastSpace=-1000,lastW=-1000;
  function reset(){
    keys.clear();running=false;lastW=lastSpace=-1000;
  }
  function walk(on,home=false){
    foot=on;reset();lift=velocity=0;eye=1.66;
    if(on){
      const [x,y,b]=map.landing(home?-24:position.x,home?-45:-position.z,position.y);
      position.set(x,b+eye,-y);base=feet=b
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
        const next=map.floor(X,-Z,feet);
        if(next!==null){position.x=X;position.z=Z;feet=next;continue}
        const along=map.slide(position.x,-position.z,feet,dx/n,-dz/n);
        if(along){position.x=along[0];position.z=-along[1];feet=along[2];continue}
        const a=map.floor(X,-position.z,feet);
        if(a!==null){position.x=X;feet=a}
        const b=map.floor(position.x,-Z,feet);
        if(b!==null){position.z=Z;feet=b}
      }
    }
    const old=position.y;
    eye+=(eyeGoal-eye)*Math.min(1,dt*18);
    base+=(feet-base)*Math.min(1,dt*13);
    lift=Math.max(0,lift+velocity*dt-5.95*dt*dt);
    velocity=lift>0?velocity-dt*11.9:0;
    if(lift>0){
      const room=map.ceiling(position.x,-position.z,feet)-base-eye-.2;
      if(lift>room){lift=Math.max(0,room);velocity=Math.min(0,velocity)}
    }
    position.y=base+lift+eye;
    return !!len||Math.abs(old-position.y)>.0001||lift>0
  }
  return {walk,press,up,step,reset,get foot(){return foot},get held(){return keys.size>0}}
}
