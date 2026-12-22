import * as T from 'three';
import {installCrops} from './studio/crops.js';

// Ten degrees east of -Z, elevation 13.35°. Keep water glints and shadows in
// step with the disk by reusing this direction (from the viewer to the sun).
export const duskSun=new T.Vector3(.1689558125,.2308989083,-.9581960277).normalize();

// A single seeded, repeatable noise tile supplies both the clouds and the
// trees along the river. No imagery or network dependencies.
function textures() {
  let seed=143701;
  const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  const data=Uint8Array.from({length:256*256},()=>random()*256);
  const tile=new T.DataTexture(data,256,256,T.RedFormat);
  tile.wrapS=tile.wrapT=T.RepeatWrapping;
  tile.minFilter=T.LinearMipmapLinearFilter;
  tile.magFilter=T.LinearFilter;
  tile.generateMipmaps=true;
  tile.needsUpdate=true;
  const at=(i,j)=>data[(i&255)+256*(j&255)]/255;
  const fade=t=>t*t*(3-2*t);
  function noise(x,z){
    const i=Math.floor(x),j=Math.floor(z),a=fade(x-i),b=fade(z-j);
    return (1-b)*((1-a)*at(i,j)+a*at(i+1,j))+b*((1-a)*at(i,j+1)+a*at(i+1,j+1));
  }
  const uniforms={night:{value:false},elapsed:{value:0},grain:{value:tile},dusk:{value:true},sunsetDirection:{value:duskSun}};
  return {random,noise,uniforms};
}

const shared=`
  varying vec3 svPosition;
  uniform sampler2D grain;
  uniform bool dusk;uniform bool night;uniform float elapsed;
  uniform vec3 sunsetDirection;
  float n(vec2 p) {return texture2D(grain,(p+.5)/256.).r;}
  const vec3 lightDir=vec3(-.451,.798,.399);
  const vec3 haze=vec3(.75,.857,.934);
  const mat2 oct=mat2(1.6,1.2,-1.2,1.6);
  float fBm(vec2 p){
    float q=.52*n(p);p=oct*p+7.;
    q+=.26*n(p);p=oct*p-3.;
    q+=.13*n(p);p=oct*p+19.;
    q+=.063*n(p);p=oct*p+6.;
    return q+.027*n(p);
  }
`;
const output=`
  gl_FragColor=vec4(col,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  // One output-code step of static dither prevents visible gradient bands.
  float jitter=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5;
  gl_FragColor.rgb+=jitter/255.;
}`;
function skyDome(uniforms) {
  const material=new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,uniforms,
    vertexShader:`
      varying vec3 svPosition;
      void main(){
        svPosition=position;
        gl_Position=(projectionMatrix * vec4(mat3(viewMatrix)*position,1.)).xyww;
      }`,
    fragmentShader:shared+`
      void main(){
        vec3 d=normalize(svPosition);
        float y=max(.0,d.y);
        float sun=max(0.,dot(d,dusk?sunsetDirection:lightDir));
        vec3 col=mix(haze,vec3(.066,.311,.612),1.-exp(-3.75*y));
        col+=vec3(.52,.405,.253)*pow(sun,8.);
        vec2 p=d.xz*(1.26/(.10+y))+vec2(4.,23.)+elapsed*.0018;
        float lumps=fBm(p);
        float billow=fBm(p*3.75+.9*lumps);
        float mass=lumps*.72+billow*.28;
        float coverage=smoothstep(.51,.635,mass);
        float veil=fBm(p*vec2(1.7,6.2)+21.);
        col=mix(col,vec3(1.),.21*smoothstep(.46,.72,veil));
        vec3 cloud=mix(vec3(.68,.79,.89),vec3(1.,.994,.968),
          clamp(.23+.83*billow+.4*sun-.69*(mass-.6),0.,1.));
        col=mix(col,cloud,.96*coverage*smoothstep(.015,.22,y));
        col+=vec3(.8,.74,.59)*(pow(sun,190.)*.45+smoothstep(.99984,.99995,sun));
        col=mix(col,vec3(.37,.56,.53),smoothstep(.03,.35,-d.y));
        if(dusk){
          float glow=pow(sun,5.);
          float halo=pow(sun,33.);
          float distanceToSun=length(d-sunsetDirection);
          float disc=1.-smoothstep(.0125,.0155,distanceToSun);
          vec3 horizon=mix(vec3(.44,.414,.416),vec3(1.,.528,.281),glow);
          vec3 middle=mix(vec3(.115,.179,.35),vec3(.29,.226,.378),glow);
          vec3 zenith=vec3(.012,.05,.148);
          col=mix(horizon,middle,smoothstep(.095,.356,y));
          col=mix(col,zenith,smoothstep(.247,.62,y));
          // Thin wisps sit higher than the heavier, purple-bottomed clouds.
          float under=smoothstep(.54,.707,mass);
          float rim=1.-smoothstep(.49,.60,mass);
          float facing=smoothstep(.19,.85,billow);
          float warmth=(1.-smoothstep(.20,.65,y))*(.54+.46*glow);
          vec3 pink=mix(vec3(.412,.308,.292),vec3(.95,.585,.33),glow*glow);
          vec3 shadow=mix(vec3(.058,.085,.166),vec3(.206,.124,.204),warmth);
          vec3 duskCloud=mix(shadow,pink,clamp((1.-under)*(.41+.45*facing)+rim*.52,0.,1.)*warmth);
          float wisps=smoothstep(.45,.75,veil)*smoothstep(.04,.2,y);
          col=mix(col,mix(vec3(.23,.195,.305),pink,warmth),.35*wisps);
          col=mix(col,duskCloud,.9*smoothstep(.47,.568,mass)*smoothstep(.035,.17,y));
          col+=vec3(.218,.08,.031)*glow;
          col+=vec3(.497,.219,.063)*halo*(1.-.55*under);
          col+=vec3(.96,.61,.245)*exp(-distanceToSun*24.);
          col+=vec3(4.6,3.25,1.95)*disc;
          col=mix(col,vec3(.052,.097,.122),smoothstep(.0,.42,-d.y));
        }
        if(night){
          float stars=pow(max(.0,n(d.xz*1586.)),39.)*smoothstep(.09,.56,y);
          col=vec3(.008,.021,.052)+vec3(.06,.078,.115)*exp(-y*6.)+vec3(.17,.19,.22)*stars;
          col=mix(col,vec3(.035,.055,.10),.47*coverage);
          col+=vec3(1.3,1.45,1.64)*pow(sun,4500.)+vec3(.042,.082,.12)*pow(sun,16.);
        }
        // Blend the sky into the same linear fog colour as the far fields.
        vec3 horizonFog=night?vec3(.022,.056,.097):
          (dusk?vec3(.658,.474,.423):vec3(.402,.584,.716));
        col=mix(horizonFog,col,smoothstep(-.01,.095,d.y));
    `+output
  });
  // Rendering at the far depth keeps the expensive parts of the sky shader
  // behind the buildings and terrain, including in mirror passes.
  const dome=new T.Mesh(new T.BoxGeometry(2,2,2),material);
  dome.frustumCulled=false;
  dome.renderOrder=11;
  return dome;
}

// Continue the same two banks used by the Blender close-up edition. The
// classroom plan and the simulation grid retain their original coordinates.
export function extendRiver(river){
  function beyond(p,d,side){
    const t=Math.min(1,d/387),f=t*t*(3-2*t);
    const bend=side*(-181*Math.sin(d/340)+46*Math.sin(d/139)+.024*d);
    const center=(p[0]+p[2])/2+(1-f)*(side>0?-.336:.14)*d+f*bend;
    const r=(p[2]-p[0])/2+(1-f)*d*(side>0?-.064:.067)+
      f*(9*Math.sin(d/147)+17*(1-Math.cos(d/273)));
    return [center-r,p[1]+d*side,center+r];
  }
  const before=[],after=[];
  for(let d=25;d<=6800;d+=25){
    before.push(beyond(river[0],d,-1));
    after.push(beyond(river.at(-1),d,1));
  }
  return [...before.reverse(),...river,...after];
}

function floodplain({random,noise,uniforms},river,wetlands){
  const points=[],tri=[],colors=[],trees=wetlands?.trees||[];
  const tints=[0x78854a,0x8a8646,0x697743,0x7e7645,0x818851,0x758144,0x72854d].map(hex=>new T.Color(hex));
  function point(x,y,z,c){
    points.push(x,y,z);
    colors.push(c.r,c.g,c.b);
  }
  const soil=new T.Color(0x544132),margin=new T.Color(0x668143),meadow=new T.Color(0x687e48);
  for(const side of [-1,1]){
    let last=-1,old=null;
    const parcels=Array.from({length:28},()=>tints[Math.floor(random()*tints.length)]);
    for(let i=0;i<river.length;i++){
      const [a,y,b]=river[i],edge=side<0?a:b,z=-y;
      const l=points.length/3;
      // Overlap the perimeter of the current lawn at a sub-centimetre
      // height. Inside the surveyed area, leave the model's lawn visible.
      const outside=Math.abs(y)>1700;
      const bank=outside?Math.max(-1.85,-.008*(Math.abs(y)-1700)):-.121;
      const near=side*edge;
      point(edge,-2.607,z,soil);
      point(edge,bank,z,margin);
      point(edge+side*(11+4*Math.sin(y/51)+6*Math.cos(y/28)),Math.abs(y)>1020 ? .088 : -.162,z,margin);
      for(let j=0;j<parcels.length;j++){
        const x=side*(Math.max(355,near+115)+j*293+32*Math.cos(y/154+j));
        const urban=Math.abs(x)<1170 && Math.abs(y)<1020;
        const height=urban?-.162:Math.abs(x)<1750 && !outside ? .104 :
          (.69+1.45*noise(x*.00118,z*.00127));
        if(random()<(outside ? .098 : .016))parcels[j]=tints[Math.floor(random()*tints.length)];
        point(x,height,z,y<1020?meadow:parcels[j]);
        if(!wetlands&&!urban&&Math.abs(x)<3610&&Math.abs(y)<3900&&random()<(outside ? .33 : .085)){
          trees.push([x+random()*18,height,z,5+random()*8]);
        }
      }
      if(!wetlands&&Math.abs(y)>1060&&Math.abs(y)<4300){
        for(let j=0;j<(outside?4:2);j++){
          const v=side*(6+random()*37);
          trees.push([edge+v,0,z+random()*5,(j===0?2:5)+random()*6]);
        }
      }
      if(last>=0){
        for(let k=0;k<parcels.length+2;k++){
          const n=last+k,v=l+k;
          if(k===0&&!outside&&!old)continue;
          tri.push(n,n+1,v,v,n+1,v+1);
        }
      }
      last=l;old=outside;
    }
  }
  const ground=new T.BufferGeometry();
  ground.setAttribute('position',new T.Float32BufferAttribute(points,3));
  ground.setAttribute('color',new T.Float32BufferAttribute(colors,3));
  ground.setIndex(tri);
  const land=new T.Mesh(ground,new T.MeshLambertMaterial({vertexColors:true,flatShading:true,side:T.DoubleSide}));
  land.name='Floodplain meadow and upstream fields';
  land.material.onBeforeCompile=s=>{
    s.uniforms.grain=uniforms.grain;
    s.vertexShader='varying vec2 plainXZ;\n'+s.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\nplainXZ=position.xz;');
    s.fragmentShader='varying vec2 plainXZ;uniform sampler2D grain;\n'+s.fragmentShader
      .replace('#include <color_fragment>',`
        #include <color_fragment>
        vec2 warped=plainXZ+9.*texture2D(grain,plainXZ*.000061).rg;
        float field=texture2D(grain,(floor(warped/vec2(96.,174.))+.5)/256.).r;
        float rough=texture2D(grain,plainXZ*.0028).r;
        float hedge=1.-smoothstep(.48,.5,abs(fract(warped.x/96.)-.5));
        // Three.js -Z runs upstream. Keep the parcel grid beyond the north edge.
        float north=smoothstep(1020.,1080.,-plainXZ.y);
        vec3 parcels=mix(vec3(.61,.83,.67),vec3(1.21,1.09,.83),field)*(.68+.32*hedge);
        diffuseColor.rgb*=mix(vec3(1.),parcels,north)*(.81+.42*rough);
      `);
  };
  const leaves=new T.IcosahedronGeometry(1,0);
  leaves.translate(0,.97,0);
  const stands=new T.InstancedMesh(leaves,new T.MeshLambertMaterial({flatShading:true}),trees.length);
  const dummy=new T.Object3D();
  trees.forEach(([x,y,z,h],i)=>{
    dummy.position.set(x,y,z);dummy.rotation.y=random()*6.28;
    dummy.scale.set(h*.39,h*.5,h*.38);dummy.updateMatrix();
    stands.setMatrixAt(i,dummy.matrix);
    stands.setColorAt(i,new T.Color([0x345534,0x45643a,0x60733c][i%3]));
  });
  stands.name='River buffer trees';stands.computeBoundingSphere();
  if(!wetlands)return [land,stands];
  const pools=new T.BufferGeometry(),basins=[],faces=[];
  for(const xy of wetlands.pools){
    const i=basins.length/3;
    for(let j=0;j<8;j+=2)basins.push(xy[j],.291,-xy[j+1]);
    faces.push(i,i+1,i+2,i,i+2,i+3);
  }
  pools.setAttribute('position',new T.Float32BufferAttribute(basins,3));
  pools.setIndex(faces);
  const ponds=new T.Mesh(pools,new T.MeshPhongMaterial({
    flatShading:true,side:T.DoubleSide,color:0x70a6aa,specular:0xffdea6,shininess:18
  }));
  ponds.name='Seasonal backwaters';
  return [land,stands,ponds];
}

export function makeSky(scene,river,wetlands){
  installCrops(scene,wetlands?.farms);
  const context=new T.Group();
  let uniforms;
  context.name='Silverville floodplain';
  context.visible=false;scene.add(context);
  return function updateSky(camera,isFlying,dusk=true,night=false,t=0){
    context.visible=Boolean(isFlying&&camera.isPerspectiveCamera);
    if(context.visible&&!context.children.length){
      const params=textures();
      uniforms=params.uniforms;
      context.add(skyDome(uniforms),...floodplain(params,river,wetlands));
    }
    if(uniforms){uniforms.dusk.value=Boolean(dusk);uniforms.night.value=night;uniforms.elapsed.value=t;}
  };
}


