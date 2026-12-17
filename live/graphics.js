import * as T from 'three';
import {webTreeFactory} from '../src/webtrees.js';
import {makeSky,duskSun,extendRiver} from './sky.js';
import {makeWater} from './water.js';
import {viewCache} from './cache.js';
import {visibility} from './visibility.js';
import {streetMaterials,plantHedges,wetStreet} from './studio/surfaces.js';
import {grove} from './studio/foliage.js';
import {furnishings} from './studio/items.js';
import {installUpperFlow} from './studio/upperflow.js';
import {installDetails} from './studio/detail.js';
import {createOutlinePass} from './studio/outlines.js';

const vec=(...args)=>new T.Vector3(...args);
const palette=[
  // sun, ambient, fill, sky, ground, fog, density, emissive multiplier, river brightness
  [0xfff0d4,0xe0f1ff,0xb1bfd4,2.45,1.54,0xaac9dc,.00057,.05,1.0],
  [0xffb269,0xd8e6ff,0xb1acc3,2.95,1.08,0xd4b7ae,.00067,.86,.66],
  [0x9eafff,0x9ebee8,0x435377,.59,.65,0x294358,.00082,1.03,.15]
];
function makeMaterials(surfaces){
  const illumination={value:0};
  const shadowTint={value:new T.Color(0x9caebb)};
  const sun={value:vec(0,1,0)};
  let seed=1551;
  const pixels=Uint8Array.from({length:65536},()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)>>>24));
  const grain=new T.DataTexture(pixels,256,256,T.RedFormat);
  grain.wrapS=grain.wrapT=T.RepeatWrapping;grain.generateMipmaps=true;
  grain.minFilter=T.LinearMipMapLinearFilter;grain.magFilter=T.LinearFilter;grain.needsUpdate=true;
  function surface(walking,ground){
    const m=new T.MeshLambertMaterial({flatShading:true,vertexColors:true,side:T.DoubleSide});
    m.customProgramCacheKey=()=>['silver',walking,ground].join('|');
    m.onBeforeCompile=s=>{
      Object.assign(s.uniforms,{illumination,shadowTint,solar:sun,grain:{value:grain}});
      const v='varying float lights; varying vec3 livePos;\n';
      s.vertexShader=v+'attribute float lightSize;\n'+(walking?'attribute vec3 advanceTo; attribute float fraction;\n':'')+s.vertexShader
        .replace('#include <begin_vertex>','#include <begin_vertex>\n'+(walking?'transformed=mix(position,advanceTo,fraction);':''))
        .replace('#include <project_vertex>',`
          lights=lightSize;
          vec4 absolutePos=vec4(transformed,1.);
          #ifdef USE_INSTANCING
            absolutePos=instanceMatrix*absolutePos;
          #endif
          livePos=(modelMatrix*absolutePos).xyz;
          #include <project_vertex>
        `);
      s.fragmentShader=v+'uniform float illumination;uniform vec3 solar;uniform vec3 shadowTint;uniform sampler2D grain;\n'+s.fragmentShader.replace('#include <color_fragment>',`
        #include <color_fragment>
        vec3 raw=diffuseColor.rgb;
        vec2 uv=livePos.xz+vec2(.713,.156)*livePos.y;
        float fine=texture2D(grain,uv*.067).r;
        float mask=texture2D(grain,uv*.0028).r;
        `+(ground?`
          float grassMask=step(raw.r*1.26,raw.g)*step(raw.b*1.18,raw.g);
          float mottled=.81+.33*mask+.28*(fine-.5);
          float grit=.91+.22*fine;
          float shift=texture2D(grain,uv*.00031).r;
          diffuseColor.rgb*=mix(grit,mottled*(.73+.39*shift),grassMask);
        `:`
          diffuseColor.rgb*=.937+fine*.116;
          if(lights>.08 && lights<1.9)diffuseColor.rgb=mix(vec3(.047,.113,.155),raw,.28*illumination);
        `)).replace('#include <opaque_fragment>',`
          vec3 viewPoint=normalize(cameraPosition-livePos);
          vec3 wsNormal=normalize(vec3(dot(viewMatrix[0].xyz,normal),dot(viewMatrix[1].xyz,normal),dot(viewMatrix[2].xyz,normal)));
          vec3 reflection=reflect(-viewPoint,wsNormal);
          float nDotV=abs(dot(wsNormal,viewPoint));
          float fresnel=pow(1.-clamp(nDotV,0.,1.),4.);
          float glint=pow(max(dot(reflection,solar),.0),118.);
          float glass=step(raw.r*1.78+.014,raw.b)*step(.023,raw.g)*step(raw.b,.43);
          if(lights>.08)glass=0.;
          vec3 horizon=mix(shadowTint,vec3(.1,.26,.54),smoothstep(.0,.8,reflection.y));
          outgoingLight+=horizon*(.062+.36*fresnel)*glass*(.96-.45*illumination);
          outgoingLight+=glint*vec3(1.,.71,.38)*(.05+1.6*glass);
          outgoingLight+=raw*min(lights,2.95)*illumination;
          #include <opaque_fragment>
        `);
    };
    return m;
  }
  const textured=surfaces?streetMaterials(surfaces,{illumination,shadowTint,solar:sun},grain):{};
  return {illumination,shadowTint,sun,city:surface(false,false),walk:surface(true,false),
    ground:surface(false,true),...textured};
}

function vegetation(scene,trees){
  const bucket=new Map(),tmp=new T.Object3D();
  const add=(geo,x,y,z,w,h,d,c,ry=0,rx=0,rz=0)=>{
    tmp.position.set(x,y,z);tmp.scale.set(w,h,d);tmp.rotation.set(rx,ry,rz,'YXZ');tmp.updateMatrix();
    if(!bucket.has(geo))bucket.set(geo,[]);
    bucket.get(geo).push([tmp.matrix.clone(),c])
  }
  const tree=webTreeFactory({add});
  const simple=new T.IcosahedronGeometry(1,0),trunk=new T.CylinderGeometry(.042,.057,.42,4);
  const broadleaf=['#628343','#476e42','#95a748','#39715a','#809d43'];
  trees.forEach(([x,y,h,style],i)=>{
    if(x*x+y*y<165000)tree(x,-y,h,0,style);
    else{
      add(simple,x,h*.65,-y,h*.31,h*.4,h*.34,broadleaf[i%5],x);
      add(trunk,x,h*.21,-y,h,h,h,'#79594a')
    }
  });
  const foliage=new T.MeshLambertMaterial({flatShading:true,side:T.DoubleSide});
  for(const [g,items] of bucket){
    const mesh=new T.InstancedMesh(g,foliage,items.length);
    const color=new T.Color();
    items.forEach(([matrix,c],i)=>{mesh.setMatrixAt(i,matrix);mesh.setColorAt(i,color.set(c))});
    mesh.castShadow=mesh.receiveShadow=true;
    mesh.name='Street trees';mesh.computeBoundingSphere();scene.add(mesh)
  }
}

export function renderSystem(canvas,geo,data,surfaces){
  const scene=new T.Scene();
  const renderer=new T.WebGLRenderer({canvas,alpha:false,antialias:true,powerPreference:'high-performance'});
  renderer.info.autoReset=false;
  const camera=new T.PerspectiveCamera(43,1,.22,6200);
  camera.layers.enable(1);
  const cache=viewCache(renderer,scene,camera);
  const outlines=surfaces?.uses?createOutlinePass(renderer,camera,surfaces.uses):null;
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate=false;
  const materials=makeMaterials(surfaces),rotors=[];
  const upperTraffic=installUpperFlow(scene,data,materials);
  const details=installDetails(scene,surfaces?.details,materials.illumination);
  const extended=extendRiver(data.river);
  const sky=makeSky(scene,extended,surfaces?.wetlands);
  const key=new T.DirectionalLight(),hemi=new T.HemisphereLight();
  key.layers.enable(1);hemi.layers.enable(1);
  key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-580,right:580,top:560,bottom:-560,near:20,far:2400});
  key.shadow.normalBias=.25;key.shadow.bias=-.00019;key.castShadow=true;
  key.shadow.camera.updateProjectionMatrix();
  scene.add(key,key.target,hemi);
  const fog=visibility(scene,camera,cache.clear);
  let tier=1,light=1,reflect=true,shadow=true;
  for(const item of geo){
    if(item.kind===1)continue;
    const finish=item.street?(item.glass?materials.glass:item.baked?materials.shop:materials.facade):
      (item.surface?materials.ground:materials.city);
    const mesh=new T.Mesh(item.geo,finish);
    if(item.kind===2){
      mesh.position.set(item.x,item.y,item.z);mesh.scale.setScalar(item.k);
      mesh.rotation.order='YXZ';mesh.rotation.y=item.heading;
      mesh.layers.set(1);rotors.push(mesh)
    }
    mesh.name=item.name;mesh.receiveShadow=true;mesh.castShadow=!item.surface&&!item.glass;
    scene.add(mesh)
  }
  if(surfaces){
    grove(scene,data.trees);
    plantHedges(scene,surfaces.hedges);
  }else vegetation(scene,data.trees);
  const street=surfaces?wetStreet(scene,renderer,surfaces):null;
  const updateProps=surfaces?furnishings(scene,surfaces,materials.illumination):null;
  const river=makeWater(scene,renderer,extended,data.island);
  const daySun=vec(-.451,.798,.399).normalize();
  function setTime(mode){
    cache.clear();
    light=mode;
    const [lamp,skycol,base,intensity,power,haze,density,emit]=palette[mode];
    key.color.set(lamp);key.intensity=intensity;
    hemi.color.set(skycol);hemi.groundColor.set(base);hemi.intensity=power;
    fog.light(haze,density);
    materials.illumination.value=emit;
    materials.shadowTint.value.set(haze);
    materials.sun.value.copy(mode===1?duskSun:daySun);
    key.position.copy(materials.sun.value).multiplyScalar(1200);
    renderer.shadowMap.needsUpdate=true;
  }
  setTime(1);
  function resize(){
    cache.clear();
    const w=canvas.clientWidth,h=canvas.clientHeight;
    const dpr=Math.min(window.devicePixelRatio||1,[.86,1.32,2][tier],Math.sqrt([940000,1980000,3800000][tier]/(w*h)));
    renderer.setPixelRatio(dpr);renderer.setSize(w,h,false);
    camera.aspect=w/h;camera.updateProjectionMatrix();river.resize();street?.resize();
  }
  function quality(level,sh,refl){
    tier=level;
    if(shadow!==sh){shadow=sh;key.castShadow=shadow}
    reflect=refl;resize();renderer.shadowMap.needsUpdate=true;
  }
  let lastMirror=-1;
  function draw(time,model,force=false){
    renderer.info.reset();
    fog.update();
    camera.updateMatrixWorld(true);
    upperTraffic(time);
    if(updateProps?.(camera,tier))cache.clear();
    if(details?.update(camera,tier)){
      cache.clear();
      if(details.shadowsChanged&&shadow)renderer.shadowMap.needsUpdate=true;
    }
    sky(camera,true,light!==0,light===2,time);
    rotors.forEach((o,i)=>o.rotation.z=time*(29+i)*Math.PI/60);
    const refresh=force||!reflect||Math.abs(time-lastMirror)>[.23,.22,.035][tier];
    river.update(time,camera,materials.sun.value,palette[light][8],model.wakes,reflect,refresh);
    if(refresh)lastMirror=time;
    street?.update(time,camera,light,tier,reflect);
    cache.draw(tier);
    outlines?.draw()
  }
  resize();
  function setSun(minutes) {
    // Equinox, 23° N. East is +X, north is -Z.
    const hour = (minutes / 60 - 12) * Math.PI / 12;
    const latitude = 23 * Math.PI / 180;
    materials.sun.value.set(-Math.sin(hour), Math.cos(latitude) * Math.cos(hour),
      Math.sin(latitude) * Math.cos(hour));
    key.position.copy(materials.sun.value).multiplyScalar(1200);
    renderer.shadowMap.needsUpdate = true;
    cache.clear();
  }
  function setUses(mode,focus){outlines?.set(mode,focus)}
  return {renderer,scene,camera,materials,resize,draw,setTime,setSun,setFog:fog.select,quality,setUses,details};
}
