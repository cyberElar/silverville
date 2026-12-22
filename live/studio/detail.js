import * as T from 'three';
import {relocateDetailBatches} from './civic.js';
import {relocateOfficeDetails} from './waterfront.js';

// The buffer is shared by all delivery formats. Positions here have already
// been rotated to Y-up and placed at the true world origin by detail/web.py.
export function readDetails(buffer) {
  const length=new DataView(buffer).getUint32(0,true);
  const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,length)));
  if(doc.version!==1||!(doc.units>0)||length%4)throw Error('Unsupported detail geometry');
  const palette=doc.materials.map(({hex,roughness,metalness,emission})=>{
    const c=new T.Color(hex);
    return [c.r,c.g,c.b].map(x=>Math.round(x*65535)).concat(
      [roughness,metalness,emission/4].map(x=>Math.round(T.MathUtils.clamp(x,0,1)*255)));
  });
  let vertices=0,offset=0;
  const counts=[0,0,0];
  const batches=doc.rows.map(([level,gx,gy,n,faces,start])=>{
    if(start!==offset||!Number.isInteger(level)||level<0||level>2||!n||!faces)
      throw Error('Invalid detail batch');
    const pos=4+length+start;
    const deltas=new Int32Array(buffer,pos,n*3);
    const slots=new Uint16Array(buffer,pos+12*n,n);
    const indices=new Int16Array(buffer,pos+14*n,faces*3);
    offset=(start+14*n+6*faces+3)&~3;
    const xyz=new Float32Array(n*3),rgb=new Uint16Array(n*3),finish=new Uint8Array(n*3);
    const index=n<65536?new Uint16Array(faces*3):new Uint32Array(faces*3);
    for(let j=0;j<3;j++){
      let p=0;
      for(let i=0;i<n;i++)xyz[3*i+j]=(p+=deltas[j*n+i])/doc.units;
    }
    for(let i=0;i<n;i++){
      const slot=palette[slots[i]];
      if(!slot)throw Error('Missing detail material');
      for(let j=0;j<3;j++){
        rgb[3*i+j]=slot[j];finish[3*i+j]=slot[j+3];
      }
    }
    let k=0;
    for(let i=0;i<indices.length;i++){
      k+=indices[i];
      if(k<0||k>=n)throw Error('Detail index out of bounds');
      index[i]=k;
    }
    vertices+=n;counts[level]+=faces;
    const geometry=new T.BufferGeometry();
    geometry.setAttribute('position',new T.BufferAttribute(xyz,3));
    geometry.setAttribute('color',new T.BufferAttribute(rgb,3,true));
    geometry.setAttribute('finish',new T.BufferAttribute(finish,3,true));
    geometry.setIndex(new T.BufferAttribute(index,1));
    geometry.computeBoundingBox();geometry.computeBoundingSphere();
    return {geometry,level,gx,gy,faces};
  });
  if(4+length+offset!==buffer.byteLength||vertices!==doc.stats.vertices||
      counts.some((n,i)=>n!==doc.stats.tierTriangles[i])||counts.reduce((a,b)=>a+b)!==doc.stats.triangles)
    throw Error('Incomplete detail geometry');
  if(doc.civic)relocateDetailBatches(batches,doc.civic);
  if(doc.waterfront)relocateOfficeDetails(batches,doc.waterfront);
  return {batches,stats:doc.stats,hash:doc.sha};
}

function detailMaterial(illumination){
  // One PBR draw per spatial batch. Vertex finishes keep each object's own
  // metalness and roughness. Emission follows the city's lighting controls.
  const m=new T.MeshStandardMaterial({flatShading:true,vertexColors:true,roughness:1,metalness:1});
  m.customProgramCacheKey=()=>'sv-urban-detail-1';
  m.onBeforeCompile=shader=>{
    shader.uniforms.svIllumination=illumination;
    const varying='varying vec3 svFinish;\n';
    shader.vertexShader=varying+'attribute vec3 finish;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>','#include <begin_vertex>\nsvFinish=finish;');
    shader.fragmentShader=varying+'uniform float svIllumination;\n'+shader.fragmentShader
      .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=svFinish.x;')
      .replace('#include <metalnessmap_fragment>','#include <metalnessmap_fragment>\nmetalnessFactor=svFinish.y;')
      .replace('#include <emissivemap_fragment>',`
        #include <emissivemap_fragment>
        totalEmissiveRadiance+=diffuseColor.rgb*svFinish.z*4.*svIllumination;
        // A soft sky reflection for alloys without a full environment map.
        vec3 reflected=inverseTransformDirection(reflect(-normalize(vViewPosition),normal),viewMatrix);
        float sky=mix(.07,.38,smoothstep(-.3,.55,reflected.y));
        totalEmissiveRadiance+=diffuseColor.rgb*metalnessFactor*sky*(1.-.72*svIllumination);
      `);
  };
  return m;
}

// Three additive tiers. Keep the largest silhouettes visible furthest away.
// A small hysteresis band avoids toggling façades as the viewer moves slowly.
const ranges=[[210,78,30],[560,180,68],[1640,380,135]];
export function installDetails(scene,data,illumination){
  if(!data)return null;
  const root=new T.Group(),material=detailMaterial(illumination);
  root.name='Silverville • Architectural detail';
  scene.add(root);
  const items=data.batches.map(({geometry,level,gx,gy,faces})=>{
    const mesh=new T.Mesh(geometry,material);
    mesh.name='Detail '+level+' · '+gx+', '+gy;
    mesh.visible=false;mesh.matrixAutoUpdate=false;
    mesh.castShadow=level===0;mesh.receiveShadow=true;
    root.add(mesh);
    return {mesh,level,faces,bounds:geometry.boundingBox};
  });
  let changed=true,triangles=0,lastTier=-1,shadowsChanged=false;
  const lastEye=new T.Vector3(Infinity,Infinity,Infinity);
  function update(camera,tier){
    shadowsChanged=changed;
    if(!changed&&tier===lastTier&&lastEye.equals(camera.position))return false;
    let dirty=changed;
    changed=false;lastTier=tier;lastEye.copy(camera.position);
    triangles=0;
    if(!root.visible)return dirty;
    for(const {mesh,bounds,level,faces} of items){
      const distance=bounds.distanceToPoint(lastEye);
      const visible=distance<ranges[tier][level]*(mesh.visible?1.08:1);
      if(visible)triangles+=faces;
      if(mesh.visible!==visible){
        if(mesh.castShadow)shadowsChanged=true;
        mesh.visible=visible;dirty=true;
      }
    }
    return dirty;
  }
  return {update,stats:data.stats,get shadowsChanged(){return shadowsChanged},get enabled(){return root.visible},get triangles(){return triangles},
    setEnabled(next){if(next!==root.visible){root.visible=next;changed=true}}};
}
