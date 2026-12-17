// No autoplay. Range and elevation govern the city mix; the rail and buses
// move through stereo according to their real positions, not the film edit.
// This mix is an audible classroom cue, not an acoustic exposure estimate.

// Clip the open source/listener segment to a finite box in the bay's frame.
// Zero transverse thickness is the original panel, including its top edge.
function intersects(box,sx,sy,sz,dx,dy,dz){
  const {x,y,u,v,length,left,right,bottom,top}=box;
  const rx=sx-x,ry=sy-y;
  let enter=0,exit=1;
  function clip(p,d,lo,hi){
    if(Math.abs(d)<1e-9)return lo<hi&&p>=lo&&p<=hi;
    const a=(lo-p)/d,b=(hi-p)/d;
    enter=Math.max(enter,Math.min(a,b));
    exit=Math.min(exit,Math.max(a,b));
    return enter<=exit;
  }
  return clip(ry*u-rx*v,dy*u-dx*v,left,right)
    &&clip(rx*u+ry*v,dx*u+dy*v,0,length)
    &&clip(sz,dz,bottom,top)&&enter<1&&exit>0;
}

// Match railway.py _chain and build_line: sample by arc length, and use
// the chord through s +/- 2 m for the lateral direction at each joint.
function railSections(rail){
  const path=[];
  let length=0;
  for(const [x,y] of rail){
    const p=path.at(-1);
    if(p){
      const gap=Math.hypot(x-p.x,y-p.y);
      if(gap<1e-5)continue;
      length+=gap;
    }
    path.push({x,y,s:length});
  }
  if(!length)return [];
  let i=0;
  function point(s){
    s=Math.max(0,Math.min(length,s));
    while(i>0&&path[i].s>s)i--; // Last step may be shorter than the chord.
    while(i+2<path.length&&path[i+1].s<=s)i++;
    const a=path[i],b=path[i+1],t=(s-a.s)/(b.s-a.s);
    return [a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t];
  }
  const sections=[];
  for(let s=0;;){
    const [a,b]=point(s-2),[x,y]=point(s),[c,d]=point(s+2);
    const angle=Math.atan2(d-b,c-a);
    sections.push({x,y,nx:-Math.sin(angle),ny:Math.cos(angle)});
    if(s===length)return sections;
    const step=x>-430&&x<480?4:Math.abs(x)<950?12:23;
    s=Math.min(length,s+Math.max(step,length/430));
  }
}

// Two-sided segment/triangle intersection. The direction is unnormalised
// so t is a fraction of the finite car-to-listener distance.
function hitsFace(a,b,c,sx,sy,sz,dx,dy,dz){
  const ux=b[0]-a[0],uy=b[1]-a[1],uz=b[2]-a[2];
  const vx=c[0]-a[0],vy=c[1]-a[1],vz=c[2]-a[2];
  const px=dy*vz-dz*vy,py=dz*vx-dx*vz,pz=dx*vy-dy*vx;
  const det=ux*px+uy*py+uz*pz;
  if(Math.abs(det)<1e-10)return false;
  const x=sx-a[0],y=sy-a[1],z=sz-a[2];
  const u=(x*px+y*py+z*pz)/det;
  if(u<0||u>1)return false;
  const qx=y*uz-z*uy,qy=z*ux-x*uz,qz=x*uy-y*ux;
  const v=(dx*qx+dy*qy+dz*qz)/det;
  if(v<0||u+v>1)return false;
  const t=(vx*qx+vy*qy+vz*qz)/det;
  return t>0&&t<1;
}

// Keep the flared underside and both open parapet ends at T1. Do not
// span the gap by connecting the last western wall to the first eastern one.
function addViaduct(parts,sections){
  const deck=[[-4.68,16.13],[4.68,16.13],[4.68,15.63],[3.67,15.52],
    [3.13,13.92],[-3.13,13.92],[-3.67,15.52],[-4.68,15.63],[-4.68,16.13]];
  const wall=[[4.24,16.13],[4.24,16.94],[4.71,16.94],[4.71,16.21],[4.71,16.08],[4.71,15.85]];
  function strip(frames,profile,side,bottom,top){
    let prev;
    for(const {x,y,nx,ny} of frames){
      const next=profile.map(([d,h])=>[x+nx*d*side,y+ny*d*side,h]);
      if(prev){
        const faces=[];
        let minX=Infinity,maxX=-Infinity,minY=Infinity,maxY=-Infinity;
        for(let i=0;i<next.length;i++){
          minX=Math.min(minX,prev[i][0],next[i][0]);
          maxX=Math.max(maxX,prev[i][0],next[i][0]);
          minY=Math.min(minY,prev[i][1],next[i][1]);
          maxY=Math.max(maxY,prev[i][1],next[i][1]);
          if(i)faces.push(prev[i-1],next[i-1],next[i],prev[i-1],next[i],prev[i]);
        }
        parts.push({minX,maxX,minY,maxY,bottom,top,faces});
      }
      prev=next;
    }
  }
  strip(sections,deck,1,13.92,16.13);
  for(const part of [sections.filter(p=>p.x<-239),sections.filter(p=>p.x>-111)]){
    for(const side of [-1,1])strip(part,wall,side,15.85,16.94);
  }
}

// The line runs west to east. Index the static geometry once, then clip
// the ray to each 16 m slice before considering individual bays or faces.
function indexRail(parts){
  const bins=new Map(),width=16;
  for(const part of parts){
    for(let i=Math.floor(part.minX/width);i<=Math.floor(part.maxX/width);i++){
      if(!bins.has(i))bins.set(i,[]);
      bins.get(i).push(part);
    }
  }
  return (sx,sy,sz,dx,dy,dz)=>{
    const first=Math.floor(Math.min(sx,sx+dx)/width),last=Math.floor(Math.max(sx,sx+dx)/width);
    for(let i=first;i<=last;i++){
      const bin=bins.get(i);
      if(!bin)continue;
      const a=dx?(i*width-sx)/dx:0,b=dx?((i+1)*width-sx)/dx:1;
      const t0=Math.max(0,Math.min(a,b)),t1=Math.min(1,Math.max(a,b));
      const y0=sy+dy*t0,y1=sy+dy*t1,z0=sz+dz*t0,z1=sz+dz*t1;
      const minY=Math.min(y0,y1),maxY=Math.max(y0,y1),lo=Math.min(z0,z1),hi=Math.max(z0,z1);
      for(const p of bin){
        if(lo>p.top||hi<p.bottom||minY>p.maxY||maxY<p.minY)continue;
        const f=p.faces;
        if(!f){
          if(intersects(p,sx,sy,sz,dx,dy,dz))return true;
        }else for(let j=0;j<f.length;j+=3){
          if(hitsFace(f[j],f[j+1],f[j+2],sx,sy,sz,dx,dy,dz))return true;
        }
      }
    }
    return false;
  };
}

// mobility.py runs both directions 2.1 m right of the centreline. Outside
// the mapped bays use the car tangent for at most one carriage spacing
// either way. Only the low supporting structure continues past the panels.
function underCar(angle,sz,dx,dy,dz){
  const u=Math.cos(angle),v=Math.sin(angle),reach=19.2;
  const frame={x:-reach*u-2.1*v,y:-reach*v+2.1*u,u,v,length:2*reach};
  const hit=(left,right,bottom,top)=>
    intersects({...frame,left,right,bottom,top},0,0,sz,dx,dy,dz);
  return hit(-4.68,4.68,15.63,16.13)||hit(-4.71,-4.24,16.13,16.94)
    ||hit(4.24,4.71,16.13,16.94);
}

// railway.py build_line / _station and riverfront/noise.py _seats, in metres.
// Never extend a screen to ground.
export function railOcclusion(screens=[],rail=[]){
  const parts=[],sections=railSections(rail),mapped=sections.length>1;
  if(mapped)addViaduct(parts,sections);
  function box(x,y,u,v,length,left,right,bottom,top){
    const minX=x+Math.min(0,length*u)+Math.min(-v*left,-v*right);
    const maxX=x+Math.max(0,length*u)+Math.max(-v*left,-v*right);
    const minY=y+Math.min(0,length*v)+Math.min(u*left,u*right);
    const maxY=y+Math.max(0,length*v)+Math.max(u*left,u*right);
    parts.push({x,y,u,v,length,left,right,bottom,top,minX,maxX,minY,maxY});
  }
  // T1's short screens share two continuous platforms. The outer screen
  // overhangs the east end, but the station slab itself stops at X=-111.
  const atStation=s=>s.mount==='platform'&&s.side===-1&&s.points[0]?.[1]===237.92
    &&s.points[0][0]>=-239&&s.points[0][0]<-111;
  const station=screens.some(atStation);
  if(station){
    if(!mapped)box(-239,247,1,0,128,-4.68,4.68,15.63,16.13);
    for(const sign of [-1,1]){
      box(-239,247+sign*6.46,1,0,128,-2.74,2.74,16.20,17.64);
    }
  }
  // Legacy plans without the centreline can only infer the deck from
  // mounting points and the known T1 straight. Never join panels over a gap.
  const runs=new Map();
  for(const screen of screens){
    const {points,tops,base,mount,side}=screen;
    if(!tops.length)continue;
    const t1=atStation(screen);
    const start=points[0][0],end=points.at(-1)[0];
    const shortWall=station&&mount==='deck'&&points[0][1]===247+side*4.475
      &&start>=-111&&start<-110&&end<-100;
    if(shortWall){
      const left=start-.16,right=end-.25;
      if(!mapped)box(-111,247,1,0,end+111,-4.68,4.68,15.63,16.13);
      box(left,points[0][1],1,0,right-left,-.19,.19,16.13,base);
    }
    if(t1&&end>-111){
      // End plate and stepped brackets supporting the overhang.
      box(-111,237.92,1,0,.08,-.115,.115,16.44,base);
      for(const [length,lo,hi] of [[end+.10+110.92,17.39,base],[1.05,17.09,17.39],[.53,16.79,17.09]]){
        box(-110.92,237.92,1,0,length,-.11,.11,lo,hi);
      }
    }
    const mounted=mount==='platform'||mount==='parapet'||mount==='deck';
    // noise.build_noise aligns each post and its wider foot with the
    // chord across adjacent bays. The last deck post belongs to the wall.
    if(mounted){
      const platform=mount==='platform';
      const foot=platform ? .10 : .15,depth=platform ? .105 : .17;
      const half=platform ? .09 : .11;
      for(let i=0;i<points.length;i++){
        if(i===tops.length&&mount==='deck')break;
        const [x,y]=points[i],[a,b]=points[i-1]??points[i],[c,d]=points[i+1]??points[i];
        const length=Math.hypot(c-a,d-b);
        if(!length)continue;
        const u=(c-a)/length,v=(d-b)/length;
        const top=Math.max(tops[i-1]??base,tops[i]??base);
        box(x-foot*u,y-foot*v,u,v,2*foot,-depth,depth,base,base+.08);
        box(x-.07*u,y-.07*v,u,v,.14,-half,half,base+.08,top);
      }
    }
    for(let i=0;i<tops.length;i++){
      const [a,b]=points[i],[c,d]=points[i+1];
      const length=Math.hypot(c-a,d-b);
      if(!length)continue;
      const u=(c-a)/length,v=(d-b)/length;
      box(a,b,u,v,length,0,0,base,tops[i]);
      if(mounted&&length>.14)box(a+.07*u,b+.07*v,u,v,length-.14,-.10,.10,tops[i]-.075,tops[i]);
      if(t1||shortWall||Math.abs(side)!==1)continue;
      if(mapped&&mount==='parapet')continue;
      // Points run west to east. Positive side is left of the tangent.
      function slab(offset,halfWidth,bottom,top){
        const center=offset*side;
        box(a,b,u,v,length,center-halfWidth,center+halfWidth,bottom,top);
      }
      if(station&&mount==='parapet'&&a>-111&&c<=287&&b===d&&b===247+side*4.475){
        const run=runs.get(side)??{from:a,to:c};
        run.from=Math.min(run.from,a);
        run.to=Math.max(run.to,c);
        runs.set(side,run);
      }else if(mount==='parapet'||mount==='deck'){
        if(!mapped)slab(-4.475,4.68,15.63,16.13);
        slab(0,mount==='deck' ? .19 : .235,16.13,base);
      }else if(mount==='platform'){
        if(!mapped)slab(-9.08,4.68,15.63,16.13);
        slab(6.46-9.08,2.74,base-1.44,base);
      }
    }
  }
  for(const [side,{from,to}] of runs){
    // The first full parapet starts 25 cm before the first panel post.
    const x=from-.25;
    box(x,247,1,0,to-x,-4.68,4.68,15.63,16.13);
    box(x,247+side*4.475,1,0,to-x,-.235,.235,16.13,16.94);
  }
  const hit=indexRail(parts);
  return (source,x,y,z)=>{
    const sx=source.x,sy=source.y,sz=source.z+.65;
    const dx=x-sx,dy=y-sy,dz=z-sz;
    if(hit(sx,sy,sz,dx,dy,dz))return true;
    return !mapped&&station&&(sx>287||sx<-239)&&z<16.94&&Number.isFinite(source.a)
      &&underCar(source.a,sz,dx,dy,dz);
  };
}

export function behindScreen(screens,source,x,y,z,rail){
  return railOcclusion(screens,rail)(source,x,y,z);
}

export function soundscape(screens=[],rail=[]){
  let ac,master,blocked,components={},time=0;
  const enable=()=>{
    if(ac)return;
    ac=new AudioContext();
    blocked=railOcclusion(screens,rail);
    master=ac.createGain();master.gain.value=0;master.connect(ac.destination);
    let seed=17234;
    const n=ac.createBuffer(2,ac.sampleRate*7,ac.sampleRate);
    for(let ch=0;ch<2;ch++){
      let b=n.getChannelData(ch),v=0;
      for(let i=0;i<b.length;i++){
        seed=(Math.imul(seed,1664525)+1013904223)>>>0;
        v=v*.86+((seed/4294967296)-.5)*.44;
        b[i]=v*Math.min(1,i/220,(b.length-i)/220)
      }
    }
    const band=(id,f,q,wave,base=0)=>{
      const filt=ac.createBiquadFilter();filt.type='bandpass';filt.frequency.value=f;filt.Q.value=q;
      const p=ac.createStereoPanner(),g=ac.createGain();g.gain.value=base;
      let src;
      if(wave){src=ac.createOscillator();src.type=wave;src.frequency.value=f}
      else {src=ac.createBufferSource();src.buffer=n;src.loop=true;src.playbackRate.value=.82+Math.random()*.35}
      src.connect(filt).connect(g).connect(p).connect(master);src.start();
      components[id]={src,g,p}
    };
    band('wind',185,.42,null,.125);band('river',1680,.45);band('river2',510,.65);
    band('rail',655,.9);band('screened',325,.76);
    band('tires',1160,.45);band('bus',98,1.3);band('motor',128,1.52,'sine');
  };
  const level=(key,amp,pan=0)=>{
    const c=components[key];c.g.gain.setTargetAtTime(amp,ac.currentTime,.22);
    c.p.pan.setTargetAtTime(Math.max(-1,Math.min(1,pan)),ac.currentTime,.15)
  };
  function update(camera,actors,river,paused){
    if(!ac||ac.state!=='running'||ac.currentTime-time<.12)return;
    time=ac.currentTime;
    const [x,h,z]=camera.position.toArray(),north=-z;
    const [l,,r]=river[Math.max(0,Math.min(river.length-1,Math.round((north-river[0][1])/4)))];
    const k=Math.max(l-x,x-r,h,0);
    const theta=camera.matrixWorld.elements;
    let rail=0,muffled=0,softPan=0,car=0,bus=0,pan=0,bc=0,cp=0,vel=0;
    for(const a of actors){
      const dx=a.x-x,dz=-a.y-z,v=Math.hypot(dx,dz,a.z-h);
      const s=(theta[0]*dx+theta[2]*dz)/(v+1);
      if(a.kind==='rail'&&v<250){
        const q=Math.min(1,a.speed/16)/(1+(v/65)**2);
        if(blocked(a,x,north,h)){muffled+=q;softPan+=q*s}
        else{rail+=q;pan+=q*s}
      }
      if(a.kind==='bus'||a.kind==='water'){
        let d=1/(1+(v/18)**2);if(d>bus){bus=d;bc=s;vel=a.speed}
      }
      if(a.kind==='road'&&v<110){const t=1/(1+(v/14)**2);car+=t;cp+=t*s}
    }
    const motion=paused?0:1;
    level('wind',.118+.02*Math.sin(ac.currentTime*.34));
    level('river',.31/(1+k/12));level('river2',.13/(1+k*.10));
    const railGain=motion*Math.min(.29,.84/(rail+muffled+.0001));
    level('rail',railGain*rail,pan/(rail+.008));
    level('screened',railGain*muffled*.40,softPan/(muffled+.008));
    level('tires',Math.min(.52,car*.42)*motion,cp/(car+.008));
    level('bus',bus*.56*motion,bc);
    level('motor',.023*bus*motion,bc);components.motor.src.frequency.setTargetAtTime(93+vel*4,ac.currentTime,.3)
  }
  async function toggle(on){
    enable();await ac.resume();
    master.gain.setTargetAtTime(on?.81:0,ac.currentTime,.08);
    if(!on)setTimeout(()=>{if(master.gain.value<.005)ac.suspend()},560);
  }
  return {toggle,update};
}
