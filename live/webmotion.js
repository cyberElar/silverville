// One simulation clock. City coordinates are east, north, height. Three is Y-up.
import * as T from 'three';
export async function unpack(id){
  const text=document.getElementById(id).textContent;
  const raw=atob(text),stream=new Uint8Array(raw.length);
  for(let i=0;i<stream.length;i++)stream[i]=raw.charCodeAt(i);
  document.getElementById(id).remove();
  return new Response(new Blob([stream]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
}
export function readModels(raw){
  const result=[],decode=new TextDecoder(),v=new DataView(raw);
  const linear=Float32Array.from({length:256},(_,j)=>(j/255)**2.2);
  let p=0;
  while(p<raw.byteLength){
    const size=v.getUint32(p,true),n=v.getUint32(p+4,true),tri=v.getUint32(p+8,true);p+=12;
    const info=JSON.parse(decode.decode(new Uint8Array(raw,p,size)));p+=size;
    const g=new T.BufferGeometry();
    const xyz=new Int32Array(raw,p,3*n);p+=12*n;
    const rgba=new Uint8Array(raw,p,4*n);p+=4*n;
    const pos=new Float32Array(n*3),colors=new Float32Array(n*3),lit=new Float32Array(n);
    for(let i=0;i<n;i++){
      const e=rgba[i*4+3]/60;
      lit[i]=e;
      for(let k=0;k<3;k++){
        pos[i*3+k]=xyz[i*3+k]*.001;
        colors[i*3+k]=linear[rgba[i*4+k]];
      }
    }
    g.setAttribute('position',new T.BufferAttribute(pos,3));
    g.setAttribute('color',new T.BufferAttribute(colors,3));
    g.setAttribute('lightSize',new T.BufferAttribute(lit,1));
    if(info.street){
      // Signed 1/1024 tile coordinates, or 1/32767 for the two artwork sheets.
      g.setAttribute('surfaceUV',new T.BufferAttribute(new Int16Array(raw,p,n*2).slice(),2));p+=4*n;
      g.setAttribute('finish',new T.BufferAttribute(new Uint8Array(raw,p,n).slice(),1));p+=4*Math.ceil(n/4);
      if(info.baked){
        g.setAttribute('localLight',new T.BufferAttribute(new Uint8Array(raw,p,n*2).slice(),2,true));
        p+=4*Math.ceil(n/2);
      }
    }
    const ix=new Uint32Array(raw,p,tri*3);p+=12*tri;
    g.setIndex(new T.BufferAttribute(n<65536?Uint16Array.from(ix):ix.slice(),1));
    g.computeBoundingSphere();
    result.push({...info,geo:g});
  }
  return result;
}
export function sample(path,t){
  let i=0,j=path.length-1;
  if(t<0||t>path[j][0])return null;
  while(j>i+1){let k=(i+j)>>1;if(path[k][0]>t)j=k;else i=k}
  const u=path[i],v=path[j],a=(t-u[0])/Math.max(.00001,v[0]-u[0]),b=1-a;
  return {x:u[1]*b+v[1]*a,y:u[2]*b+v[2]*a,z:u[3]*b+v[3]*a,a:u[4]*b+v[4]*a,s:u[5]*b+v[5]*a,speed:(v[5]-u[5])/Math.max(.00001,v[0]-u[0])};
}
export function position(actor,paths,elapsed,period=120){
  const t=actor.cycle?(elapsed+actor.phase)%actor.cycle:elapsed%period+actor.phase;
  return sample(paths[actor.route],t);
}
export function simulation(scene,prototypes,models,materials){
  const {actors,paths,period}=models;
  const m=new Map(),freq=new Map(),tmp=new T.Object3D();
  const geo=Object.fromEntries(prototypes.map(g=>[g.name,g.geo]));
  for(const a of actors)freq.set(a.asset,(freq.get(a.asset)||0)+1);
  for(const [name,g] of Object.entries(geo)){
    const pedestrian=name.startsWith('person');
    const max=pedestrian?freq.get(name.slice(0,-2)):freq.get(name);
    if(!max)continue;
    if(pedestrian){
      const next=geo[name.slice(0,-1)+((Number(name.slice(-1))+1)%8)];
      g.setAttribute('advanceTo',next.getAttribute('position'));
      g.setAttribute('fraction',new T.InstancedBufferAttribute(new Float32Array(max),1).setUsage(T.DynamicDrawUsage));
    }
    const mesh=new T.InstancedMesh(g,pedestrian?materials.walk:materials.city,max);
    mesh.layers.set(1);
    mesh.count=0;
    mesh.frustumCulled=false;mesh.instanceMatrix.setUsage(T.DynamicDrawUsage);
    mesh.receiveShadow=true;mesh.name=name;m.set(name,mesh);
    scene.add(mesh);
  }
  const inMotion=[],wakes=[];
  const distanceLimit={bike:560,foot:410,rail:2100,road:1080,bus:1360,water:1200};
  // For distant figures, the screen-space height is usually 2–5 pixels. Draw
  // their silhouette directly and reserve full geometry for close-up motion.
  const cheap=new T.InstancedMesh(new T.BoxGeometry(),
    new T.MeshLambertMaterial(),actors.length*3);
  cheap.layers.set(1);cheap.frustumCulled=false;cheap.receiveShadow=true;
  cheap.instanceMatrix.setUsage(T.DynamicDrawUsage);
  scene.add(cheap);
  const scratch=new T.Color(),coats=['#357468','#9d4746','#d8aa49','#e1cfb9','#3781a1','#535450'];
  const autos=['#f3f1de','#246b92','#a54742','#8a857b','#e5b02d','#4a5759','#8ca6a5'];
  const frustum=new T.Frustum(),vp=new T.Matrix4(),sphere=new T.Sphere();
  const sizes={road:4.6,foot:1.7,bike:2.1,bus:12,rail:19,water:12};
  function piece(p,y,w,h,d,c){
    tmp.position.set(p.x,p.z+y,-p.y);
    tmp.rotation.set(0,p.a,0);tmp.scale.set(w,h,d);tmp.updateMatrix();
    cheap.setColorAt(cheap.count,scratch.set(c));cheap.setMatrixAt(cheap.count++,tmp.matrix);
  }
  function detailProxy(a,p,i){
    if(a.kind==='foot'||a.kind==='bike'){
      piece(p,.39,.29,.72,.32,'#333d46');
      piece(p,1.069,.37,.77,.44,coats[i%coats.length]);
      piece(p,1.62,.3,.34,.28,'#996b48');
      if(a.kind==='bike')piece(p,.44,1.9,.71,.24,'#333536');
    }else if(a.kind==='rail'){
      piece(p,1.87,18.7,3.62,3.06,'#b4d3d4');piece(p,2.3,18.46,1.22,3.12,'#28545a');
    }else if(a.kind==='bus'){
      piece(p,1.64,11.94,2.99,2.48,'#078582');piece(p,2.14,12,1.22,2.5,'#243b46');
      piece(p,3.21,11.8,.22,2.47,'#efefe7');
    }else {
      const c=autos[Number(a.asset.at(-1))]||'#e3e3df';
      piece(p,.63,4.44,.94,1.84,c);
      piece(p,1.29,2.62,.51,1.69,'#395461');
    }
  }
  function update(t,camera,quality){
    inMotion.length=0;wakes.length=0;
    cheap.count=0;
    vp.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
    frustum.setFromProjectionMatrix(vp);
    const x=camera.position.x,y=-camera.position.z,h=camera.position.y;
    for(const mesh of m.values())mesh.count=0;
    for(let i=0;i<actors.length;i++){
      const a=actors[i],p=position(a,paths,t,period);
      if(!p)continue;
      p.id=i;p.kind=a.kind;p.asset=a.asset;
      inMotion.push(p);
      const person=a.kind==='foot';
      if(a.kind==='water')wakes.push([p.x,p.y,p.a,Math.min(1,p.speed*.21)]);
      const r=distanceLimit[a.kind]*(quality===0?.69:1)+Math.min(480,h);
      if((x-p.x)**2+(y-p.y)**2>r*r)continue;
      const sz=sizes[a.kind];
      sphere.center.set(p.x,p.z+sz*.25,-p.y);sphere.radius=sz+1;
      if(!frustum.intersectsSphere(sphere))continue;
      const sizeFactor=Math.tan(Math.PI*camera.fov/360)*sphere.center.distanceTo(camera.position);
      const close={foot:47,bike:58,rail:175,road:63,bus:137};
      if(a.kind!=='water'&&quality!==2&&sizeFactor>(quality===0?close[a.kind]:Math.max(close[a.kind]*1.45,sz*18))){
        detailProxy(a,p,i);continue;
      }
      const stride=p.s*8/(1.32*a.k)+i*1.73;
      const key=person?a.asset+'_'+(Math.floor(stride)%8):a.asset;
      const ob=m.get(key);
      tmp.position.set(p.x,p.z,-p.y);
      tmp.rotation.set(0,p.a,0);
      tmp.scale.setScalar(a.k);tmp.updateMatrix();
      if(person)ob.geometry.getAttribute('fraction').setX(ob.count,stride%1);
      ob.setMatrixAt(ob.count++,tmp.matrix);
    }
    cheap.visible=cheap.count>0;
    if(cheap.visible){cheap.instanceMatrix.needsUpdate=true;cheap.instanceColor.needsUpdate=true}
    for(const mesh of m.values()){
      mesh.visible=mesh.count>0;
      if(!mesh.visible)continue;
      mesh.instanceMatrix.needsUpdate=true;
      const mix=mesh.geometry.getAttribute('fraction');if(mix)mix.needsUpdate=true;
    }
  }
  return {update,inMotion,wakes,pose:(idx,t)=>position(actors[idx],paths,t,period),actors,paths};
}
