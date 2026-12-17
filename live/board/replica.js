import * as T from 'three';
import { buildFaces, pieces } from './craft.js';
import { paperAtlas } from './finishes.js';
import { fibre, materials, parkTrees } from './materials.js';

export function assemble(data,image) {
  const art=materials(data,image), atlas=paperAtlas(data);
  const items=pieces(data).map(b=>({b,faces:buildFaces(b,atlas)}));
  fibre(atlas.canvas.getContext('2d'),19);
  return {art,items,atlas:atlas.canvas};
}

export function buildings(craft,texture){
  const batches=new Map();
  for(const {b,faces} of craft.items){
    if(!batches.has(b.key))batches.set(b.key,{coords:[],uv:[],indices:[]});
    const {coords,uv,indices}=batches.get(b.key);
    for (const {vertices,stamp} of faces) {
      const first=coords.length/3;
      for(const [j,[x,y,h]] of vertices.entries()){
        coords.push(x-380,h,y-285);
        const u=(stamp.x+(j===1||j===2?stamp.width-.5:.5))/craft.atlas.width;
        const v=(stamp.y+(j>1?stamp.height-.5:.5))/craft.atlas.height;
        uv.push(u,1-v);
      }
      indices.push(first,first+2,first+1);
      if(vertices.length===4)indices.push(first,first+3,first+2);
    }
  }
  const mat=new T.MeshLambertMaterial({map:texture(craft.atlas),side:T.DoubleSide});
  return [...batches.entries()].map(([key,{coords,uv,indices}])=>{
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(coords,3));
    geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    geo.setIndex(indices);
    geo.computeVertexNormals();
    geo.computeBoundingSphere();
    return [key,new T.Mesh(geo,mat)];
  });
}

// Draw the same paper faces when WebGL is disabled and for the legend samples.
function face2d(g,atlas,face,project){
  const {vertices,stamp}=face;
  const pts=vertices.map(pt=>project(...pt));
  const [[a,b],[c,d],[e,f]]=pts;
  if((c-a)*(f-b)-(d-b)*(e-a)<.001)return;
  const {x,y,width,height}=stamp;
  const tint=face.role==='foam'||face.role==='wood'||face.role==='rotor'?
    (d>b?'#36261112':'#33240e3a'):face.role==='tile'&&d>b?'#45271823':null;
  const tri=(origin,u,v)=>{
    const [x0,y0]=origin;
    const m=(u[0]-x0)/width, n=(u[1]-y0)/width;
    const r=(v[0]-x0)/height, s=(v[1]-y0)/height;
    g.transform(m,n,r,s,x0,y0);
    g.drawImage(atlas,x-1,y-1,width+2,height+2,-1,-1,width+2,height+2);
  };
  g.save();g.beginPath();for(const p of pts)g.lineTo(...p);g.closePath();g.clip();
  if(pts.length===3)tri(pts[0],pts[1],[e-c+a,f-d+b]);
  else if(Math.abs(pts[3][0]-e+c-a)+Math.abs(pts[3][1]-f+d-b)>.01){
    // The hipped roof has a shorter ridge than its eave. Map its two triangles
    // separately, just as the indexed mesh does in the WebGL view.
    g.save();g.beginPath();g.moveTo(a,b);g.lineTo(c,d);g.lineTo(e,f);g.clip();
    tri(pts[0],pts[1],[e-c+a,f-d+b]);g.restore();
    g.save();g.beginPath();g.moveTo(a,b);g.lineTo(e,f);g.lineTo(...pts[3]);g.clip();
    tri(pts[0],[e-pts[3][0]+a,f-pts[3][1]+b],pts[3]);g.restore();
  } else tri(pts[0],pts[1],pts[3]);
  if(tint){g.fillStyle=tint;g.fillRect(0,0,width,height)}
  g.restore();
}

export function sampleIcons(craft) {
  const result=new Map();
  for(const {b,faces} of craft.items){
    if(result.has(b.key)||b.key==='R'&&b.units!==5)continue;
    // A consistent three-quarter view regardless of each address's road angle.
    const canvas=document.createElement('canvas');
    canvas.width=canvas.height=112;
    const g=canvas.getContext('2d');
    const angle=.48-b.a, c=Math.cos(angle),s=Math.sin(angle);
    const k=102/Math.max(b.w*.89+b.d*.47,(b.d*.89+b.w*.47)*.57+b.h*.822);
    const project=(x,y,h)=>[56+k*((x-b.x)*c+(y-b.y)*s),
      56+k*(.57*((y-b.y)*c-(x-b.x)*s)-.822*(h-b.h/2))];
    for(const face of faces)face2d(g,craft.atlas,face,project);
    result.set(b.key,canvas.toDataURL());
  }
  return result;
}

export function flatCraft(g,craft,p,data,active) {
  const {art,atlas,items}=craft;
  const path=pts=>{g.beginPath();for(const a of pts)g.lineTo(...a);g.closePath()};
  g.save();g.transform(...p.ground);
  g.fillStyle='#f8f3df';
  for(const x of [-20,380])g.fillRect(x,-15,399.8,600);
  g.drawImage(art.sheet,0,0,760,570);
  g.save();
  path(data.zones.find(z=>z.id==='P3').lines[0]);g.clip();
  g.drawImage(art.water,296,0,168,570);
  path(data.zones.find(z=>z.id==='P1').lines[0]);g.clip();
  g.drawImage(art.sheet,0,0,760,570);
  g.restore();
  for(const plot of data.kit.grass){
    path(plot.points);
    const pattern=g.createPattern(art.turf,'repeat');
    pattern.setTransform(new DOMMatrix().scale(23/art.turf.width));
    g.fillStyle=pattern;g.fill();
  }
  // Stones and seats are printed on the sheet. Paint all trees above the turf.
  for(const [x,y,r] of parkTrees(data)){
    for(const [u,v,c] of [[.5,.75,'#29482d'],[0,0,'#437232'],[-.56,-.72,'#7a9e46']]){
      g.fillStyle=c;g.beginPath();g.arc(x+u,y+v,r*.85,0,2*Math.PI);g.fill();
    }
  }
  data.kit.bridges.forEach((b,i)=>{
    g.save();g.translate(b.x,b.y);g.rotate(-b.a);
    g.drawImage(art.decks[i],-b.w/2,-b.d/2,b.w,b.d);g.restore();
  });
  g.restore();
  const order=items.map(part=>({...part,depth:p.project(part.b.x,part.b.y)[1]})).sort((a,b)=>a.depth-b.depth);
  for(const {b,faces} of order){
    const [x,y]=p.project(b.x,b.y),r=p.k*(b.h+Math.max(b.d,b.w));
    if (x<-r||x>p.width+r||y<-r||y>p.height+r)continue;
    g.globalAlpha=active&&active!==b.key ? .43 : 1;
    for(const face of faces)face2d(g,atlas,face,p.project);
  }
  g.globalAlpha=1;
}
