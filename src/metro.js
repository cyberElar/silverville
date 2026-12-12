import * as T from 'three';
export async function loadMetro(target,time){
  const data=document.getElementById('metro').textContent;
  const bytes=Uint8Array.from(atob(data),x=>x.charCodeAt(0));
  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  const buffer=await new Response(stream).arrayBuffer(), view=new DataView(buffer);
  const material=new T.MeshLambertMaterial({vertexColors:true,flatShading:true,side:T.DoubleSide});
  material.onBeforeCompile=shader=>{
    shader.uniforms.duskTime=time;
    shader.vertexShader='attribute float brightness; varying float glow;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nglow=brightness;');
    shader.fragmentShader='varying float glow; uniform float duskTime;\n'+shader.fragmentShader.replace('#include <opaque_fragment>','outgoingLight+=glow*(.06+1.88*duskTime)*diffuseColor.rgb;\n#include <opaque_fragment>');
  };
  const lin=Array.from({length:256},(_,k)=>(k/255)**2.2);
  let offset=0;
  while(offset<buffer.byteLength){
    const n=view.getUint32(offset,true),tri=view.getUint32(offset+4,true);
    offset+=8;
    const pos=new Float32Array(n*3), color=new Float32Array(n*3), b=new Float32Array(n);
    for(let i=0;i<n*3;i++,offset+=2)pos[i]=view.getInt16(offset,true)/16;
    for(let i=0;i<n;i++,offset+=4){
      for(let k=0;k<3;k++)color[i*3+k]=lin[view.getUint8(offset+k)];
      b[i]=view.getUint8(offset+3)/160;
    }
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.BufferAttribute(pos,3));
    g.setAttribute('color',new T.BufferAttribute(color,3));
    g.setAttribute('brightness',new T.BufferAttribute(b,1));
    g.setIndex(new T.BufferAttribute(new Uint32Array(buffer.slice(offset,offset+tri*12)),1));
    offset+=tri*12;
    const mesh=new T.Mesh(g,material);
    mesh.receiveShadow=true;target.add(mesh);
  }
}
