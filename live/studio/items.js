import * as T from 'three';

// Packed prototypes have signed 0.4 mm coordinates. Each pose is position,
// rotation around Y, and uniform scale in Three.js coordinates.
export function readProps(bytes){
  const view=new DataView(bytes),decoder=new TextDecoder(),result=[];
  const linear=Float32Array.from({length:256},(_,i)=>(i/255)**2.2);
  for(let p=0;p<bytes.byteLength;){
    const tag=view.getUint32(p,true),nv=view.getUint32(p+4,true),ni=view.getUint32(p+8,true);
    p+=12;
    const props=JSON.parse(decoder.decode(new Uint8Array(bytes,p,tag)));
    p+=tag;
    const pos=new Int16Array(bytes,p,nv*3);p+=nv*6;
    const rgba=new Uint8Array(bytes,p,nv*4);p+=nv*4;
    const colors=new Float32Array(nv*3),power=new Float32Array(nv);
    for(let i=0;i<nv;i++){
      for(let j=0;j<3;j++)colors[3*i+j]=linear[rgba[4*i+j]];
      power[i]=rgba[4*i+3]/74;
    }
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.BufferAttribute(Float32Array.from(pos,x=>x*.0004),3));
    geo.setAttribute('color',new T.BufferAttribute(colors,3));
    geo.setAttribute('lightSize',new T.BufferAttribute(power,1));
    geo.setIndex(new T.BufferAttribute(new Uint16Array(bytes,p,ni).slice(),1));
    p+=2*ni;
    geo.computeBoundingSphere();
    result.push({...props,geo});
  }
  return result;
}

function furnitureMaterial(street,illumination){
  const m=new T.MeshLambertMaterial({flatShading:true,vertexColors:true,side:T.DoubleSide});
  m.customProgramCacheKey=()=>'street-prop-v1';
  m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,{streetLamps:street.uniforms.streetLamps,illumination});
    const vars='varying vec3 propWorld; varying float glow;\n';
    s.vertexShader=vars+'attribute float lightSize;\n'+s.vertexShader.replace('#include <project_vertex>',`
      propWorld=(modelMatrix*instanceMatrix*vec4(transformed,1.)).xyz;
      glow=lightSize;
      #include <project_vertex>
    `);
    s.fragmentShader=vars+'uniform sampler2D streetLamps; uniform float illumination;\n'+
      s.fragmentShader.replace('#include <opaque_fragment>',`
        vec2 pools=texture2D(streetLamps,propWorld.xz/1536.+.5).rg;
        float falloff=mix(pools.x,pools.y,smoothstep(.3,1.72,propWorld.y));
        float occult=mix(.38,1.,smoothstep(.11,.61,propWorld.y));
        outgoingLight*=occult*mix(1.,.55,smoothstep(.05,.88,illumination));
        outgoingLight+=diffuseColor.rgb*(vec3(1.,.55,.29)*falloff*1.11+glow)*illumination;
        #include <opaque_fragment>
      `);
  };
  return m;
}

export function furnishings(scene,street,illumination){
  const material=furnitureMaterial(street,illumination);
  const o=new T.Object3D();
  const groups=street.props.map(({name,geo,poses,range})=>{
    const batch=new T.InstancedMesh(geo,material,poses.length);
    batch.castShadow=batch.receiveShadow=true;
    batch.instanceMatrix.setUsage(T.DynamicDrawUsage);
    batch.name='Street / '+name;
    scene.add(batch);
    const rows=poses.map(([x,y,z,a,k])=>{
      o.position.set(x,y,z);o.rotation.y=a;o.scale.setScalar(k);
      o.updateMatrix();
      return {p:o.position.clone(),matrix:o.matrix.clone(),active:false};
    });
    return {batch,rows,range};
  });
  const last=new T.Vector3(Infinity,Infinity,Infinity);
  let level=-1;
  return function refresh(camera,tier){
    if(level===tier&&last.distanceToSquared(camera.position)<1.44)return false;
    last.copy(camera.position);level=tier;
    let dirty=false;
    for(const {batch,rows,range} of groups){
      let changed=false;
      for(const row of rows){
        const limit=range*[.63,1,1.47][tier]*(row.active?1.08:1.);
        const visible=last.distanceToSquared(row.p)<limit*limit;
        changed ||= visible!==row.active;
        row.active=visible;
      }
      if(!changed&&batch.userData.ready)continue;
      batch.userData.ready=true;
      let n=0;
      for(const row of rows)if(row.active)batch.setMatrixAt(n++,row.matrix);
      batch.count=n;batch.visible=n>0;batch.instanceMatrix.needsUpdate=true;
      if(n)batch.computeBoundingSphere();
      dirty=true;
    }
    return dirty;
  };
}
