// Shared by WebGL and solids.py → Blender. Millimetres, X east, Y south, Z up.
// Each approach is a one-fold card plus a removable transverse spacer.
function mesh() {
  const vertices=[],faces=[],slots=[];
  function vertex(x,y,z){return vertices.push([x,y,z])-1;}
  function quad(a,b,c,d,slot=0){
    if(a!==b && b!==c && a!==c){faces.push([a,b,c]);slots.push(slot);}
    if(a!==c && c!==d && a!==d){faces.push([a,c,d]);slots.push(slot);}
  }
  return {geometry:{vertices,faces,slots},vertex,quad};
}

function spacer(p,[depth,width,h]) {
  const m=mesh();
  for(const z of [0,h])for(const [dx,dy] of [[-1,-1],[1,-1],[1,1],[-1,1]]){
    m.vertex(p.x+dx*depth/2,p.y+dy*width/2,z);
  }
  m.quad(3,2,1,0,6);
  m.quad(4,5,6,7,6);
  for(let i=0;i<4;i++){
    const j=(i+1)%4;
    m.quad(i,j,j+4,i+4,6);
  }
  return m.geometry;
}

// Paint is part of the surface triangulation. Slot numbers match blender.py.
// Offset u is positive on the outbound half, including on the west bank.
function bands(offset,lane,separator,half) {
  function side(dir){
    const x=dir*offset;
    const h=x<=.45 ? .25 : x<.6 ? .25+(x-.45)/.15*.5 : Math.max(.2,.75-(x-.6)/1.4*.55);
    return [.25,lane*.5-h,lane*.5+h,lane-.225,lane+.225,
            lane*1.5-h,lane*1.5+h,2*lane,2*lane+separator,half];
  }
  return [...side(-1).reverse().map(v=>-v),...side(1)];
}

function paint(s,band,offset){
  if(band===0)return 4;
  if(band===9)return 2;
  if(band===8)return 3;
  if(band===4 && (s+3.3)%4.8<3)return 5;
  if((band===2 || band===6) && Math.abs(offset)<2)return 5;
  return 1;
}

export function rampMesh(r,b){
  const [[x,y,h],[fx,fy,fz],[ex,ey,ez]]=r.points;
  const [p]=r.supports, sign=r.id.endsWith('W')?-1:1;
  const flat=sign*(fx-x), length=sign*(ex-x), t=b.deckThickness;
  const [depth,width,height]=r.padSize;
  const close=(a,b)=>Math.abs(a-b)<.0001;
  if(r.id.slice(0,2)!==b.id || r.points.length!==3 || !close(x,b.x+sign*b.w/2) || !close(y,b.y) ||
     !close(fy,y) || !close(ey,y) || h!==b.h || fz!==h || ez!==0 ||
     flat!==15 || length!==125 || r.width!==b.d || r.lanes!==4 || r.laneWidth!==b.laneWidth ||
     flat!==r.flat || length!==r.flat+r.run || !close(r.run*r.grade,h) ||
     length!==b.approachLength || r.run!==b.rampLength || !b.upperConnected ||
     Math.abs(flat+Math.hypot(r.run,h)-r.sheetLength)>.001 ||
     r.supports.length!==1 || !close(p.x,fx-sign*depth/2) || !close(p.y,y) || p.z!==h ||
     depth!==2 || width!==13 || width!==p.width || !close(height,h-t) || !close(Math.sin(p.a),0)){
    throw Error(r.id+' does not fit the one-fold approach');
  }
  const m=mesh(), grade=r.grade;
  // Transfer both arrows from the unfolded template (31 mm from each end).
  const project=u=>flat+(u-flat)*r.run/Math.hypot(r.run,h);
  const arrows=[project(31),project(r.sheetLength-31)];
  const arrowOffset=s=>s-arrows[s<length/2?0:1];
  // A 0.8 mm card under the road surface narrows to a common edge at Z=0.
  const stations=[0,flat,length-t/grade,length];
  for(let s=1.5;s<length;s+=4.8)stations.push(s,Math.min(s+3,length));
  for(const s of arrows){
    for(const d of [-2,-.6,-.45,.45,.6,2])stations.push(s+d);
  }
  let prev;
  const cuts=stations.sort((a,b)=>a-b).filter((v,i,a)=>!i || v-a[i-1]>1e-6);
  for(const s of cuts){
    const z=s===length?0:Math.min(h,(length-s)*grade);
    const top=[],base=[];
    for(const u of bands(arrowOffset(s),r.laneWidth,b.separator,r.width/2)){
      const i=m.vertex(x+sign*s,y+sign*u,z);
      top.push(i);
      base.push(z===0?i:m.vertex(x+sign*s,y+sign*u,Math.max(0,z-t)));
    }
    const n=top.length-1;
    if(!prev){
      for(let j=0;j<n;j++)m.quad(top[j],top[j+1],base[j+1],base[j]);
    }else{
      const {top:a,base:c}=prev, mid=(prev.s+s)/2;
      for(let j=0;j<n;j++){
        m.quad(a[j],top[j],top[j+1],a[j+1],paint(mid,Math.abs(j-(n-1)/2),arrowOffset(mid)));
        m.quad(c[j+1],base[j+1],base[j],c[j]);
      }
      m.quad(top[0],a[0],c[0],base[0]);
      m.quad(a[n],top[n],base[n],c[n]);
    }
    prev={s,top,base};
  }
  return {card:m.geometry,pad:spacer(p,r.padSize)};
}

export function rampMeshes({approaches,bridges,width,height,seam}){
  const ramps={};
  for(const r of approaches){
    const west=r.id.endsWith('W');
    if(!r.points.every(([x,y])=>(west?x>0 && x<seam:x>seam && x<width) &&
        y>=r.width/2 && y<=height-r.width/2))throw Error(r.id+' outside its panel');
    ramps[r.id]=rampMesh(r,bridges.find(b=>b.id===r.bridge));
  }
  if(approaches.length!==4 || Object.keys(ramps).sort().join()!=='T2E,T2W,T5E,T5W'){
    throw Error('Expected four approaches');
  }
  return ramps;
}
