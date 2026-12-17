// All locations and cut sizes come from the same printed plan.
export function workshopLayout(layout, kit) {
  if (layout.revision !== 'phase1-1200') throw Error('请重新生成首期总图');
  return {...layout, kit};
}

export const making = b => b?.method || '';

export const pieces = data => [...data.blocks.filter(b=>!b.row),...data.strips];

export function randomStream(seed) {
  return () => ((seed = Math.imul(seed,1664525)+1013904223>>>0) / 4294967296);
}

export function surface(w,h) {
  const canvas=document.createElement('canvas');
  canvas.width=w; canvas.height=h;
  return canvas.getContext('2d');
}

// Each face is a rectangle on the printed sheet. Its first three corners
// determine the affine projection in Canvas as well as its UVs in WebGL.
export function localPoint(b, x, y, z) {
  const c=Math.cos(b.a), s=Math.sin(b.a);
  return [b.x+c*x+s*y,b.y-s*x+c*y,z];
}

function solid(b,emit) {
  const {w,d,h,id}=b;
  function slab(x,y,bottom,width,depth,top,cap,wall) {
    const l=x-width/2,r=x+width/2,n=y-depth/2,f=y+depth/2;
    const corners=[[l,n],[r,n],[r,f],[l,f]];
    const quad=z=>corners.map(([a,b])=>[a,b,z]);
    const sides=quad(top),base=quad(bottom);
    for(const [i,j] of [[0,3],[3,2],[2,1],[1,0]]){
      emit([sides[i],sides[j],base[j],base[i]],wall,i%2?width:depth,top-bottom,i%2?'x':'y');
    }
    emit(sides,cap,width,depth,'top');
  }
  if(b.key==='E1') {
    slab(0,0,0,w,d,.65,'base','foam');
    const mast=h-w/2;
    slab(0,0,.65,1.9,.75,mast,'base','foam');
    slab(0,.45,mast-1.2,2.4,1.2,mast+1.2,'base','hub');
    for (const a of [0,2*Math.PI/3,-2*Math.PI/3]) {
      const tip=w/2;
      const blade=(r,v)=>[Math.sin(a)*r+Math.cos(a)*v,1.08,mast+Math.cos(a)*r-Math.sin(a)*v];
      const face=[blade(tip,-.34),blade(tip,.34),blade(0,.91),blade(0,-.91)];
      emit(face,'rotor',1.5,tip,'y');
      emit([...face].reverse(),'rotor',1.5,tip,'y');
    }
    return;
  }
  if (b.key==='E2') {
    const x=w/2, y=d/2;
    emit([[-x,-y,h],[x,-y,h],[x,y,.2],[-x,y,.2]],'roof',w,d,'top');
    emit([[x,-y,h],[-x,-y,h],[-x,-y,0],[x,-y,0]],'foam',w,h,'x');
    for (const side of [-1,1]) {
      const a=side*x;
      const face=[[a,-y,h],[a,y,.2],[a,y,0],[a,-y,0]];
      emit(side<0 ? face : face.reverse(),'edge',d,h,'y');
    }
    return;
  }
  slab(0,0,0,w,d,h,'roof','foam');
}

export function buildFaces(b,atlas) {
  const result=[];
  const add=(pts,role,w,h,axis)=>{
    const stamp=atlas.stamp(b,role,w,h,axis);
    const vertices=pts.map(v=>localPoint(b,...v));
    result.push({vertices,stamp,role});
  };
  solid(b,add);
  return result;
}
