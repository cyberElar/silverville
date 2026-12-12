import * as T from 'three';
import {bounds, isle} from './data.js';

const LEVEL = -3.2, WIDTH = 166, LENGTH = 450;

// Distance to the lower lip of the cardboard banks, including both island channels.
function depthField() {
  const w = 256, h = 768, data = new Uint8Array(w*h);
  for(let j=0;j<h;j++) {
    const z = ((j+.5)/h-.5)*LENGTH;
    const [l,,r] = bounds(z), [il,,ir] = isle(z);
    for(let i=0;i<w;i++) {
      const x = ((i+.5)/w-.5)*WIDTH;
      let depth = Math.min(x-l-3,r-3-x);
      if (z>=-14 && z<=126) depth = Math.min(depth, Math.max(il-x,x-ir));
      else depth = Math.min(depth,Math.hypot(x-(il+ir)*.5,Math.abs(z-56)-70));
      data[j*w+i] = Math.round(255*T.MathUtils.clamp(depth/17,0,1));
    }
  }
  const field = new T.DataTexture(data,w,h,T.RedFormat);
  field.minFilter = field.magFilter = T.LinearFilter;
  field.needsUpdate = true;
  return field;
}

const vertexShader = /* glsl */ `
  #include <common>
  #include <shadowmap_pars_vertex>
  #include <fog_pars_vertex>
  varying vec3 vRiverPos;
  varying vec4 vMirror;
  varying float vTop;
  uniform mat4 mirrorVP;
  void main(){
    vec4 worldPosition = modelMatrix * vec4(position,1.0);
    vec4 mvPosition = viewMatrix * worldPosition;
    vec3 transformedNormal = normalMatrix * normal;
    vTop = normal.y;
    vRiverPos = worldPosition.xyz;
    vMirror = mirrorVP * worldPosition;
    gl_Position = projectionMatrix * mvPosition;
    #include <shadowmap_vertex>
    #include <fog_vertex>
  }
`;

const fragmentShader = /* glsl */ `
  #include <common>
  #include <packing>
  #include <lights_pars_begin>
  #include <shadowmap_pars_fragment>
  #include <shadowmask_pars_fragment>
  #include <fog_pars_fragment>
  varying vec3 vRiverPos;
  varying vec4 vMirror;
  varying float vTop;
  uniform sampler2D reflections;
  uniform sampler2D depths;
  uniform float clockSec;
  uniform float mirrorWeight;
  uniform vec3 toEye;
  uniform vec3 toSun;

  float hash21(vec2 p){
    vec3 a=fract(p.xyx*vec3(.1031,.1030,.0973));
    a+=dot(a,a.yzx+33.33);
    return fract((a.x+a.y)*a.z);
  }
  float riverNoise(vec2 p){
    vec2 f=fract(p), i=floor(p);
    f=f*f*(3.0-2.0*f);
    return mix(mix(hash21(i), hash21(i+vec2(1.,0.)), f.x),
               mix(hash21(i+vec2(0.,1.)), hash21(i+1.), f.x), f.y);
  }

  void main(){
    vec2 p=vRiverPos.xz;
    vec2 flow=p-vec2(0.,clockSec*1.65);
    float d=texture2D(depths,p/vec2(166.,450.)+.5).r;
    float grain=riverNoise(flow*.084);
    float warp=riverNoise(flow*vec2(.4,.24)+vec2(.19*clockSec,0.));
    vec2 uv=flow*vec2(.56,1.63)+warp*1.7;
    // Fade the smallest waves below one pixel to avoid shimmer at city scale.
    float scale=max(fwidth(p.x),fwidth(p.y));
    float fine=1.-smoothstep(.1,1.4,scale);
    vec2 delta=vec2(riverNoise(uv*.47),riverNoise(uv*.47+14.))-.5;
    delta+=(vec2(riverNoise(uv*1.56),riverNoise(uv*2.1+clockSec*.5))-.5)*fine*.84;
    delta+=vec2(sin(p.x*.31+flow.y*.7+grain*6.),cos(flow.y*1.5+warp*5.))*.18;
    delta*=1.-.84*smoothstep(.85,4.,scale);
    vec3 n=normalize(vec3(delta.x*.16,1.,delta.y*.29));
    vec3 v=isOrthographic?toEye:normalize(cameraPosition-vRiverPos);
    float fresnel=pow(1.-clamp(dot(v,n),0.,1.),4.);
    vec3 skyDir=reflect(-v,n);
    vec3 sky=mix(vec3(.68,.83,.92),vec3(.12,.43,.72),smoothstep(0.,.85,skyDir.y));
    vec2 projected=vMirror.xy/max(.0001,vMirror.w)*.5+.5;
    vec2 offset=delta*vec2(.013,.034)*mix(.45,1.,fresnel);
    vec2 coord=projected+offset;
    float edge=max(abs(coord.x-.5),abs(coord.y-.5));
    vec4 reflected=texture2D(reflections,clamp(coord,.001,.999));
    vec3 reflection=mix(sky,reflected.rgb+sky*(1.-reflected.a),
      mirrorWeight*(1.-smoothstep(.474,.5,edge)));
    float shallows=smoothstep(.0,1.,d+grain*.14-.05);
    vec3 tint=mix(vec3(.083,.5,.39),vec3(.006,.182,.209),shallows);
    tint*=.92+grain*.12+warp*.1;
    float sunlight=getShadowMask();
    tint*=.53+.47*sunlight;
    float sheen=min(.91,.173+.74*fresnel+.033*delta.y);
    vec3 ocean=mix(tint,reflection,sheen);
    float sun=clamp(dot(skyDir,toSun),0.,1.);
    float sparkle = smoothstep(.48,.68,delta.y)*smoothstep(.01,.69,abs(delta.x));
    ocean+=vec3(1.,.94,.8)*sunlight*(.21*pow(sun,28.)+.92*pow(sun,360.)+.54*sparkle);
    ocean+=vec3(.8,.95,.91)*(1.-smoothstep(.0,.075,d))*(.16+.17*warp);
    gl_FragColor=vec4(mix(vec3(.035,.26,.32),ocean,max(vTop,0.)),1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    #include <fog_fragment>
  }
`;

// Reflect the camera across y=LEVEL. Reconstruct the far corner by inverting the
// full projection so the near-plane cut works with both overview and flight.
function projectMirror(source,mirror,plane,corner) {
  const up = new T.Vector3(0,1,0);
  mirror.position.setFromMatrixPosition(source.matrixWorld);
  if(mirror.position.y<=LEVEL) return false;
  mirror.position.y = 2*LEVEL-mirror.position.y;
  mirror.up.setFromMatrixColumn(source.matrixWorld,1).reflect(up);
  const look = new T.Vector3().setFromMatrixColumn(source.matrixWorld,2).negate().reflect(up);
  mirror.lookAt(look.add(mirror.position));
  mirror.updateMatrixWorld();
  mirror.near=source.near;
  mirror.far=source.far;
  const proj=mirror.projectionMatrix.copy(source.projectionMatrix);
  const cut=new T.Plane(up,-LEVEL-.005).applyMatrix4(mirror.matrixWorldInverse);
  plane.set(cut.normal.x,cut.normal.y,cut.normal.z,cut.constant);
  corner.set(Math.sign(plane.x),Math.sign(plane.y),1,1).applyMatrix4(source.projectionMatrixInverse);
  const distance=plane.dot(corner);
  if(distance<=.0001) return false;
  plane.multiplyScalar(2/distance);
  const e=proj.elements;
  for(let i=0;i<4;i++) e[4*i+2]=plane.getComponent(i)-e[4*i+3];
  mirror.projectionMatrixInverse.copy(proj).invert();
  return true;
}

export function createRiver(scene,groups,renderer) {
  const original=groups.river.children.filter(m=>m.isInstancedMesh && m.geometry.type==='BoxGeometry');
  const visible=original.map(m=>m.visible);
  // These are the slab and old white dashes. Keep both intact for export.
  original.forEach(m=>m.visible=false);
  const rt=new T.WebGLRenderTarget(1,1,{depthBuffer:true,stencilBuffer:false});
  const size=new T.Vector2(), nearPlane=new T.Vector4(), corner=new T.Vector4();
  const ortho=new T.OrthographicCamera(),perspective=new T.PerspectiveCamera();
  const reduced=globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  const uniforms=T.UniformsUtils.merge([T.UniformsLib.lights,T.UniformsLib.fog]);
  Object.assign(uniforms,{
    reflections:{value:rt.texture},depths:{value:depthField()},
    mirrorVP:{value:new T.Matrix4()},clockSec:{value:0},mirrorWeight:{value:0},
    toEye:{value:new T.Vector3()},toSun:{value:new T.Vector3(-350,620,310).normalize()}
  });
  const material=new T.ShaderMaterial({name:'Silver Creek',uniforms,vertexShader,fragmentShader,lights:true,fog:true});
  const water=new T.Mesh(new T.BoxGeometry(WIDTH,1.8,LENGTH),material);
  water.position.set(0,LEVEL-.9,0);
  water.receiveShadow=true;
  water.userData.skipExport=true;
  water.renderOrder=1;
  groups.river.add(water);
  let dirty=true,last=-Infinity;
  const oldPose=new T.Matrix4(),oldLens=new T.Matrix4();
  function resize(){
    renderer.getDrawingBufferSize(size);
    const factor=Math.min(.7,1200/Math.max(size.x,size.y,1));
    rt.setSize(Math.max(1,Math.round(size.x*factor)),Math.max(1,Math.round(size.y*factor)));
    dirty=true;
  }
  resize();
  function update(t,camera,dusk=false){
    if(dusk)uniforms.toSun.value.set(.169,.231,-.958).normalize();
    else uniforms.toSun.value.set(-350,620,310).normalize();
    uniforms.clockSec.value=reduced?0:t*.001;
    camera.updateMatrixWorld();
    uniforms.toEye.value.setFromMatrixColumn(camera.matrixWorld,2);
    if(!dirty&&!renderer.shadowMap.needsUpdate&&t-last<200&&
       oldPose.equals(camera.matrixWorld)&&oldLens.equals(camera.projectionMatrix))return;
    oldPose.copy(camera.matrixWorld);oldLens.copy(camera.projectionMatrix);
    dirty=false;last=t;
    const mirror=camera.isOrthographicCamera?ortho:perspective;
    uniforms.mirrorWeight.value=0;
    if(!projectMirror(camera,mirror,nearPlane,corner))return;
    uniforms.mirrorVP.value.multiplyMatrices(mirror.projectionMatrix,mirror.matrixWorldInverse);
    const current=renderer.getRenderTarget(),exclude=[];
    // Exclude UI outlines/route markers, but preserve bridge piers and paddlers.
    scene.traverseVisible(m=>{
      if(m===water || (m.isMesh && m.material.depthTest===false && m.renderOrder>=3))exclude.push(m);
    });
    exclude.forEach(m=>m.visible=false);
    try{
      renderer.setRenderTarget(rt);
      if(!renderer.autoClear)renderer.clear();
      renderer.render(scene,mirror);
      uniforms.mirrorWeight.value=1;
    }finally{
      renderer.setRenderTarget(current);
      exclude.forEach(m=>m.visible=true);
    }
  }
  function dispose(){
    groups.river.remove(water);
    original.forEach((m,i)=>m.visible=visible[i]);
    rt.dispose();material.dispose();uniforms.depths.value.dispose();water.geometry.dispose();
  }
  return {update,resize,dispose};
}
