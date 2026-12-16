import * as T from 'three';
import { randomStream, surface, pieces } from './craft.js';

function path(g,pts) {
  g.beginPath();
  for (const pt of pts) g.lineTo(...pt);
  g.closePath();
}

// Very fine fibres on the landscape and the facades. A fixed seed keeps all
// details steady as the camera moves and between offline reloads.
export function fibre(g, amount) {
  const w=g.canvas.width, h=g.canvas.height, random=randomStream(102);
  const pixels=g.getImageData(0,0,w,h);
  for(let i=0;i<pixels.data.length;i+=4) {
    const n=(random()-.5)*amount;
    pixels.data[i]+=n; pixels.data[i+1]+=n; pixels.data[i+2]+=n;
  }
  g.putImageData(pixels,0,0);
}

export function contactArt(data,image) {
  const g=surface(image.naturalWidth,image.naturalHeight);
  g.drawImage(image,0,0);
  g.scale(g.canvas.width/760,g.canvas.height/570);
  // Printed craft paper, with a tight ambient shadow along each actual cut.
  for(const b of [...pieces(data), ...data.kit.bridges]) {
    g.save();
    g.translate(b.x,b.y);g.rotate(-b.a);
    for(const [w,a] of [[1.6,.038],[.85,.08],[.42,.17]]){
      g.fillStyle='rgba(72,49,17,'+a+')';
      g.beginPath();
      g.roundRect(-b.w/2-w,-b.d/2-w,b.w+2*w,b.d+2*w,w);
      g.fill();
    }
    g.restore();
  }
  for(const p of data.kit.grass) {
    path(g,p.points);g.strokeStyle='#264c2252';g.lineWidth=.7;g.stroke();
  }
  g.fillStyle='#6f5f4e80';g.fillRect(379.84,0,.32,570);
  g.fillStyle='#ffffffa0';g.fillRect(380.2,0,.26,570);
  fibre(g,11);
  return g.canvas;
}

function turf() {
  const g=surface(384,384),rand=randomStream(9);
  g.fillStyle='#80a751';g.fillRect(0,0,384,384);
  const colors=['#557c39','#a0b951','#819f3d','#629345','#b2c867','#d0d984','#416b34'];
  g.lineWidth=1.35;
  for(let i=0;i<42000;i++){
    const x=rand()*384, y=rand()*384;
    g.strokeStyle=colors[Math.floor(rand()*colors.length)];
    g.beginPath();g.moveTo(x,y);g.lineTo(x+rand()*3-1.5,y+rand()*3.1);g.stroke();
  }
  return g.canvas;
}

function liner(data) {
  const g=surface(1024,3072);
  g.scale(1024/168,3072/570);g.translate(-296,0);
  g.fillStyle='#2797ae';g.fillRect(296,0,168,570);
  // Draw larger contours first for both banks and the island. This keeps
  // the narrow channels from getting a hard colour boundary at midstream.
  const banks=[];
  for(const id of ['P3','P1']) {
    const line=data.zones.find(z=>z.id===id).lines[0];
    const side=new Path2D();
    for(const [j,[x,y]] of line.entries()){
      const prev=line[(j+line.length-1)%line.length];
      if(j && !(y===prev[1]&&(y===0||y===570)))side.lineTo(x,y);
      else side.moveTo(x,y);
    }
    if(id==='P1')side.closePath();
    banks.push(side);
  }
  g.lineJoin='round';
  for(let i=64;i>0;i--){
    const f=(1-i/65)**1.45;
    g.strokeStyle=`rgb(${39+f*129},${151+f*68},${174+f*27})`;
    g.lineWidth=i*.52;
    for(const side of banks)g.stroke(side);
  }
  const rand=randomStream(245);
  for(let i=0;i<340;i++){
    const x=296+rand()*168,y=rand()*570;
    const width=rand()*6+1;
    g.strokeStyle='rgba(234,255,255,'+(.06+.35*rand())+')';
    g.lineWidth=.05+.23*rand();
    g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+width/2,y-.6,x+width,y);g.stroke();
  }
  for(const [x,y] of [[392,109],[355,216],[372,445],[391,544]]){
    g.strokeStyle='#daffff';g.lineWidth=.74;
    g.beginPath();g.moveTo(x,y-5);g.lineTo(x,y+5);g.moveTo(x-2,y+2);g.lineTo(x,y+5);g.lineTo(x+2,y+2);g.stroke();
  }
  // Long, muted reflections from the transparent cover on the printed liner.
  const sheen=g.createLinearGradient(340,256,457,314);
  for(const t of [0,.18,.21,.27,.32,.34,.43,.81,.88,1]){
    const alpha=({.18:.12,.21:.012,.27:.012,.32:.17,.34:.13,.81:.015,.88:.105})[t]||0;
    sheen.addColorStop(t,'rgba(235,255,255,'+alpha+')');
  }
  g.fillStyle=sheen;g.fillRect(296,0,168,570);
  g.fillStyle='#16425366';g.fillRect(379.85,0,.3,570);
  return g.canvas;
}

function deckArt(b) {
  const g=surface(1024,Math.ceil(1024*b.d/b.w));
  const w=b.w,d=b.d;
  g.scale(1024/w,g.canvas.height/d);
  const fill=(x,y,l,t,c)=>{g.fillStyle=c;g.fillRect(x,y,l,t)};
  fill(0,0,w,d,'#bfa484');
  if(b.id.startsWith('T3')){
    // Share the plan view of the planks and low parapets with Canvas.
    fill(0,0,w,d,'#995f36');
    for(let x=0;x<w;x++)fill(x+.05,0,.9,d,x%3?'#dfaa6b':'#edbe81');
    const rail=b.rail??.8;
    for(const y of [0,d-rail]){
      // Bleed past the inner face by two texels so it samples the dark rail.
      const bleed=2*w/1024;
      fill(0,y-bleed,w,rail+2*bleed,'#63422f');
      for(let x=0;x<w;x+=4)fill(x-.1,y,1.2,rail,'#895b3c');
      fill(0,y+.12,w,.08,'#c38c57');
    }
  }else if(b.lanes===4){
    fill(0,0,w,d,'#f3e6c8');
    fill(0,1.5,w,12,'#94b4a7');
    fill(0,2,w,11,'#697f83');
    for(const sign of [-1,1]){
      fill(0,d/2+sign*.19-.105,w,.21,'#ffd18a');
      fill(0,d/2+sign*5.39-.1,w,.2,'#ffffff');
      for(let x=0;x<w;x+=4.8)fill(x,d/2+sign*2.75-.12,3,.24,'#ffffff');
    }
  }else if(b.id==='T6'){
    fill(0,0,w,d,'#475867');
    for(let x=0;x<w;x+=2) fill(x,.55,.67,d-1.1,'#e7cfb8');
    for(const y of [1.05,d-1.42])fill(0,y,w,.37,'#faf6eb');
  }else{
    fill(0,.6,w,d-1.2,'#859397');
    for (const y of [.55,d-1.03])fill(0,y,w,.5,'#fff8e0');
    for(let x=0;x<w;x+=4)fill(x,d*.5-.19,2.25,.39,'#fff6ca');
  }
  fibre(g,12);
  return g.canvas;
}

export function materials(data,image) {
  return {sheet:contactArt(data,image),water:liner(data),turf:turf(),decks:data.kit.bridges.map(deckArt)};
}

function horizontal(polygons,y,uv) {
  const points=[],coords=[],indices=[];
  for(const poly of polygons) {
    const offset=points.length/3;
    const vertices=poly.map(([x,z])=>new T.Vector2(x,z));
    const faces=T.ShapeUtils.triangulateShape(vertices,[]);
    for (const [x,z] of poly) {
      points.push(x-380,y,z-285);
      coords.push(...uv(x,z));
    }
    for(const [a,b,c] of faces)indices.push(offset+a,offset+c,offset+b);
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(points,3));
  geo.setAttribute('uv',new T.Float32BufferAttribute(coords,2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function edges(polygons,bottom,top,color) {
  const v=[];
  for(const p of polygons) {
    for(let i=0;i<p.length;i++){
      const [x,z]=p[i], [u,w]=p[(i+1)%p.length];
      const a=[x-380,bottom,z-285], b=[u-380,bottom,w-285];
      v.push(...a,...b,b[0],top,b[2], ...a,b[0],top,b[2],a[0],top,a[2]);
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(v,3));
  geo.computeVertexNormals();
  return new T.Mesh(geo,new T.MeshLambertMaterial({color,side:T.DoubleSide}));
}

export function parkTrees(data) {
  return data.trees ?? data.kit.grass.flatMap(p=>p.trees).concat(data.ecology?.shade??[]);
}

const lawnHeight=.59;

function onLawn(x,y,points) {
  let inside=false;
  for(let i=0,j=points.length-1;i<points.length;j=i++){
    const [a,b]=points[i], [c,d]=points[j];
    if((b>y)!==(d>y) && x<a+(c-a)*(y-b)/(d-b))inside=!inside;
  }
  return inside;
}

function sponge(trees,plots) {
  const pos=[],tints=[],rnd=randomStream(605);
  const shades=['#49712d','#568536','#689638','#689244','#89ad42','#5b8037'];
  const base=new T.IcosahedronGeometry(1,1);
  const points=base.getAttribute('position');
  for(const [x,z,r] of trees) {
    // Riverside shade can sit on bare paper or on one of the raised turf cuts.
    const ground=plots.some(poly=>onLawn(x,z,poly))?lawnHeight:0;
    const shade=Math.floor(rnd()*4);
    for(let tuft=0;tuft<13;tuft++){
      const theta=tuft*2.4;
      const reach=tuft?(.35+.45*rnd())*r:0;
      const u=x+reach*Math.sin(theta),v=z+reach*Math.cos(theta);
      const h=ground+.04+r*(tuft===0 ? .69 : .27+rnd()*.49);
      const radius=r*(tuft===0 ? .8 : .3+rnd()*.21);
      const leaf=new T.Color(shades[shade+Math.floor(rnd()*3)]);
      const seed=53*rnd();
      for(let j=0;j<points.count;j++){
        const a=points.getX(j),b=points.getY(j),c=points.getZ(j);
        const noise=Math.sin(seed+a*70+b*84+c*46);
        const jitter=radius*(1+.23*noise);
        pos.push(u-380+a*jitter,Math.max(ground,h+b*jitter),v-285+c*jitter);
        const shade=(.85+b*.23+noise*.11);
        tints.push(leaf.r*shade,leaf.g*shade,leaf.b*shade);
      }
    }
  }
  base.dispose();
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));
  geo.setAttribute('color',new T.Float32BufferAttribute(tints,3));
  geo.computeVertexNormals();
  return new T.Mesh(geo,new T.MeshLambertMaterial({vertexColors:true,flatShading:true}));
}

function parkGeometry({left,north,kind,mesh:[vertices,faces]},bridge) {
  const positions=[],uv=[],colors=[],color=new T.Color();
  for(const [x,y,h] of vertices){
    positions.push(left+x-380,h,north+y-285);
    if(bridge){
      uv.push(x/bridge.w,1-y/bridge.d);
    }else{
      // The first 0.6 mm is a continuous plinth under the rocks or seat.
      const tint=kind==='stone'
        ? (h<=.6?0x707973:h<1.1?0xa3aaa2:0xc4c1b4)
        : (h<=.6?0xb58458:h<=1?0xe1a565:0x96552f);
      color.setHex(tint).toArray(colors,colors.length);
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));
  if(bridge)geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
  else geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));
  // Local X,Y,Z becomes east,height,south. Swapping Y and Z reverses winding.
  geo.setIndex(faces.flatMap(([a,b,c])=>[a,c,b]));
  geo.computeVertexNormals();
  return geo;
}

export function terrain(data,art,texture) {
  const {bank,panels,grass,bridges,details={}}=data.kit;
  const assembly=new T.Group();
  const waterMesh=new T.Mesh(new T.PlaneGeometry(168,570),
    new T.MeshPhongMaterial({map:texture(art.water),specular:0x87b0ae,shininess:36}));
  waterMesh.rotation.x=-Math.PI/2;
  waterMesh.position.y=-bank;
  const stock=horizontal(panels,0,(x,z)=>[x/760,1-z/570]);
  const paper=new T.Mesh(stock,new T.MeshBasicMaterial({map:texture(art.sheet),side:T.DoubleSide}));
  const contact=new T.Mesh(stock,new T.ShadowMaterial({color:0x332311,opacity:.32,side:T.DoubleSide}));
  contact.position.y=.012;
  const edge=edges(panels,-bank,0,0xb19a71);
  const plots=grass.map(p=>p.points);
  const blades=texture(art.turf);
  blades.wrapS=blades.wrapT=T.RepeatWrapping;
  const lawn=new T.Mesh(horizontal(plots,lawnHeight,(x,z)=>[x/23,z/23]),
    new T.MeshLambertMaterial({map:blades,side:T.DoubleSide}));
  const fringe=edges(plots,0,lawnHeight,0x57713a);
  const trees=sponge(parkTrees(data),plots);
  for(const obj of [waterMesh,paper,contact,edge,lawn,fringe,trees]){
    obj.receiveShadow=true;
    obj.castShadow=obj!==paper&&obj!==contact&&obj!==waterMesh;
    assembly.add(obj);
  }
  const fittings=new T.MeshLambertMaterial({vertexColors:true,flatShading:true});
  for(const [id,detail] of Object.entries(details)){
    let bridge,material=fittings;
    if(detail.kind==='walk'){
      const i=bridges.findIndex(b=>b.id===id);
      bridge=bridges[i];
      material=new T.MeshLambertMaterial({map:texture(art.decks[i]),flatShading:true});
    }
    const part=new T.Mesh(parkGeometry(detail,bridge),material);
    part.name=id;
    part.castShadow=part.receiveShadow=true;
    assembly.add(part);
  }
  for(const [i,b] of bridges.entries()){
    if(details[b.id])continue;
    const geo=new T.BoxGeometry(b.w,b.h,b.d);
    const card=new T.MeshLambertMaterial({color:0xb9976d});
    const top=new T.MeshLambertMaterial({map:texture(art.decks[i])});
    const deck=new T.Mesh(geo,[card,card,top,card,card,card]);
    deck.castShadow=deck.receiveShadow=true;
    deck.rotation.y=b.a;
    deck.position.set(b.x-380,b.h/2,b.y-285);
    assembly.add(deck);
  }
  return {assembly,contact};
}
