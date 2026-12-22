import * as T from 'three';
import { buildFaces, localPoint, pieces } from './craft.js';
import { paperAtlas } from './finishes.js';
import { fibre, materials, parkTrees } from './materials.js';
import { rampMeshes } from './phase1/rampforms.mjs';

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

// Use the same folded cards, lane paint and transverse pads as the 3D view.
// Batch visible triangles by material so shared edges don't leave hairlines.
const rampColors=['#d4b68e','#697f83','#f3e6c8','#94b4a7','#ffd18a','#fffdf2','#9c623c'];
// The two renderers share one display mesh. Keep these surface markings out
// of the closed solids used by the separately printable ramps.
export function paintedRamps(data) {
  const ramps=rampMeshes(data), paint=data.rampPaint;
  if(!paint)return ramps; // Previous offline layouts have only the through arrows.
  for(const {id,points} of data.approaches){
    const {card}=ramps[id], start=card.vertices.length;
    const [x,y]=points.at(-1), sign=Math.sign(x-points[0][0]);
    for(const [u,v,z] of paint.vertices)card.vertices.push([x+sign*u,y+sign*v,z]);
    for(const face of paint.faces){
      card.faces.push(face.map(i=>start+i));
      card.slots.push(paint.slot);
    }
  }
  return ramps;
}

function drawRamp(g,p,{pad,card}) {
  for(const {vertices,faces,slots} of [pad,card]){
    const pts=vertices.map(v=>p.project(...v));
    const paths=[];
    for(let i=0;i<faces.length;i++){
      const [a,b,c]=faces[i];
      const [x,y]=pts[a],[u,v]=pts[b],[s,t]=pts[c];
      if((u-x)*(t-y)<=(s-x)*(v-y))continue;
      const path=paths[slots[i]]??=new Path2D();
      path.moveTo(x,y);path.lineTo(u,v);path.lineTo(s,t);path.closePath();
    }
    paths.forEach((path,i)=>{g.fillStyle=rampColors[i];g.fill(path)});
  }
}

// Each strip is a single fold. Keep its glue tab on the residential side.
export function screenPanels(data) {
  return (data.noiseScreens || []).flatMap(({id,x1,x2,y,h,side,foot,thickness:t})=>{
    const dir=side==='N'?-1:1, x=(x1+x2)/2, w=x2-x1;
    return [
      {id:id+' tab',x,y:y+dir*(t+foot)/2,w,d:foot-t,h:t,color:'#dad6eb'},
      {id,x,y:y+dir*t/2,w,d:t,h,color:'#534780'}
    ];
  });
}

function drawScreen(g,p,{x,y,w,d,h,color}) {
  const top=[[x-w/2,y-d/2],[x+w/2,y-d/2],[x+w/2,y+d/2],[x-w/2,y+d/2]]
    .map(([u,v])=>p.project(u,v,h));
  g.fillStyle=color;
  const drop=p.k*p.r*h;
  for(const [i,[u,v]] of top.entries()){
    const [a,b]=top[(i+1)%4];
    if(a>=u)continue;
    g.beginPath();g.moveTo(u,v);g.lineTo(a,b);
    g.lineTo(a,b+drop);g.lineTo(u,v+drop);g.closePath();g.fill();
  }
  g.beginPath();for(const pt of top)g.lineTo(...pt);g.closePath();g.fill();
}

// Project the removable road bridges at the same heights as their hit areas.
function doubleDeck(g,p,b,art) {
  const {w,d,deckThickness:t,deckRise:rise,padSize:[pw,pd,ph]}=b;
  const point=(x,y,z)=>p.project(...localPoint(b,x,y,z));
  function sides(x,y,width,depth,z,height,colors) {
    const l=x-width/2,r=x+width/2,n=y-depth/2,s=y+depth/2;
    const top=[point(l,n,z),point(r,n,z),point(r,s,z),point(l,s,z)];
    const drop=height*p.k*p.r;
    for(const [i,[x1,y1]] of top.entries()){
      const [x2,y2]=top[(i+1)%4];
      if(x2>=x1)continue; // Only front-facing edges of the clockwise top.
      g.fillStyle=colors[i%2];
      g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);
      g.lineTo(x2,y2+drop);g.lineTo(x1,y1+drop);g.closePath();g.fill();
    }
  }
  function deck(z) {
    if(p.r)sides(0,0,w,d,z,t,['#d4b68e','#b79871']);
    g.save();
    g.translate(0,-z*p.k*p.r);
    g.transform(...p.ground);g.translate(b.x,b.y);g.rotate(-b.a);
    g.drawImage(art,-w/2,-d/2,w,d);
    // Match the center line and dash widths where the approaches meet the deck.
    if(b.upperConnected){
      const lane=b.laneWidth;
      g.fillStyle=rampColors[1];g.fillRect(-w/2,-2*lane,w,4*lane);
      g.fillStyle=rampColors[4];g.fillRect(-w/2,-.25,w,.5);
      g.fillStyle=rampColors[5];
      for(const sign of [-1,1])for(let x=1.5;x+3<=w;x+=4.8){
        g.fillRect(x-w/2,sign*lane-.225,3,.45);
      }
    }
    g.fillStyle='#fffdf2';
    for(const sign of [-1,1])for(let lane=0;lane<b.lanesPerDeck/2;lane++){
      const y=sign*(lane+.5)*b.laneWidth;
      for(const x of [-w/4,w/4]){
        g.beginPath();
        g.moveTo(x-2*sign,y-.25);g.lineTo(x+.5*sign,y-.25);
        g.lineTo(x+.5*sign,y-.75);g.lineTo(x+2*sign,y);
        g.lineTo(x+.5*sign,y+.75);g.lineTo(x+.5*sign,y+.25);
        g.lineTo(x-2*sign,y+.25);g.closePath();g.fill();
      }
    }
    g.restore();
  }
  if(!p.r)return deck(b.h);
  deck(t);
  // Spacers sit under the sidewalks. Their tops meet the upper slab.
  const pads=b.pads.slice().sort(([x,y],[u,v])=>point(x,y,0)[1]-point(u,v,0)[1]);
  for(const [x,y] of pads)sides(x,y,pw,pd,rise,ph,['#9c623c','#79462e']);
  deck(b.h);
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
  // Farms, stones and seats are printed on the sheet. Paint trees above the turf.
  for(const [x,y,r] of parkTrees(data)){
    for(const [u,v,c] of [[.5,.75,'#29482d'],[0,0,'#437232'],[-.56,-.72,'#7a9e46']]){
      g.fillStyle=c;g.beginPath();g.arc(x+u,y+v,r*.85,0,2*Math.PI);g.fill();
    }
  }
  g.restore();
  // Only build the meshes on first use of the fallback. Older kits have no ramps.
  const approaches=data.approaches||[];
  if(approaches.length)craft.ramps??=paintedRamps(data);
  data.kit.bridges.forEach((b,i)=>{
    if(b.levels===2){
      // When looking along the road, the near ramp can obscure the lower deck.
      const ramps=approaches.filter(r=>r.bridge===b.id);
      const near=r=>(r.points[0][0]-b.x)*p.s>0;
      for(const r of ramps)if(!near(r))drawRamp(g,p,craft.ramps[r.id]);
      doubleDeck(g,p,b,art.decks[i]);
      for(const r of ramps)if(near(r))drawRamp(g,p,craft.ramps[r.id]);
      return;
    }
    // Rail, island footbridges and older single-deck plans.
    g.save();g.transform(...p.ground);g.translate(b.x,b.y);g.rotate(-b.a);
    g.drawImage(art.decks[i],-b.w/2,-b.d/2,b.w,b.d);g.restore();
  });
  craft.screenPanels??=screenPanels(data);
  for(const panel of craft.screenPanels)drawScreen(g,p,panel);
  const order=items.map(part=>({...part,depth:p.project(part.b.x,part.b.y)[1]})).sort((a,b)=>a.depth-b.depth);
  for(const {b,faces} of order){
    const [x,y]=p.project(b.x,b.y),r=p.k*(b.h+Math.max(b.d,b.w));
    if (x<-r||x>p.width+r||y<-r||y>p.height+r)continue;
    g.globalAlpha=active&&active!==b.key ? .43 : 1;
    for(const face of faces)face2d(g,atlas,face,p.project);
  }
  g.globalAlpha=1;
}
