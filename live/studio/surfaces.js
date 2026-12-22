import * as T from 'three';
import {relocateEntranceLights} from './waterfront.js';
import {unpack} from '../webmotion.js';
import {horizontalMirror} from '../water.js';
import {readProps} from './items.js';

// The two arrays hold every sampled material at the same resolution. Pack
// roughness in alpha to keep the number of active WebGL samplers small.
async function pixels(src,size){
  const image=new Image();
  image.src='data:image/jpeg;base64,'+src;
  await image.decode();
  const canvas=document.createElement('canvas');
  canvas.width=canvas.height=size;
  const ctx=canvas.getContext('2d');
  ctx.translate(0,size);ctx.scale(1,-1);
  ctx.drawImage(image,0,0,size,size);
  return ctx.getImageData(0,0,size,size).data;
}

async function textureArrays(tiles){
  const n=512,stride=n*n*4;
  const rgb=new Uint8Array(stride*tiles.length),normals=new Uint8Array(rgb.length);
  await Promise.all(tiles.map(async([c,nor,r],i)=>{
    const [color,regular,rough]=await Promise.all([c,nor,r].map(v=>pixels(v,n)));
    rgb.set(color,i*stride);
    normals.set(regular,i*stride);
    for(let j=0;j<stride;j+=4)normals[i*stride+j+3]=rough[j];
  }));
  return [rgb,normals].map(data=>{
    const t=new T.DataArrayTexture(data,n,n,tiles.length);
    t.wrapS=t.wrapT=T.RepeatWrapping;
    t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipMapLinearFilter;
    t.generateMipmaps=true;t.needsUpdate=true;
    return t;
  });
}

// One pair of light maps for the ground and the shop counters. Rasterise
// the contribution from each real lamp at startup, not per fragment.
function lightMap(lights){
  const n=2048, span=1536, density=n/span;
  const data=new Uint8Array(n*n*2);
  for(const [x,z,h,w] of lights){
    const a=x*density+n*.5,b=z*density+n*.5,r=Math.ceil(Math.sqrt(w)*density);
    for(let i=Math.max(0,Math.floor(b-r));i<Math.min(n,b+r);i++){
      for(let j=Math.max(0,Math.floor(a-r));j<Math.min(n,a+r);j++){
        const d=((i+.5-b)**2+(j+.5-a)**2)/(density*density),p=(i*n+j)*2;
        function falloff(y){return Math.max(0,w/(d+(h-y)**2+1.66)-.99)}
        data[p]=Math.min(255,data[p]+falloff(.16)*5);
        data[p+1]=Math.min(255,data[p+1]+falloff(1.9)*4.5);
      }
    }
  }
  const t=new T.DataTexture(data,n,n,T.RGFormat);
  t.minFilter=T.LinearMipMapLinearFilter;t.magFilter=T.LinearFilter;
  t.generateMipmaps=true;t.needsUpdate=true;
  return t;
}

async function page(id,type){
  const node=document.getElementById(id);
  const texture=await new T.TextureLoader().loadAsync('data:image/'+type+';base64,'+node.textContent);
  node.remove();texture.colorSpace=T.SRGBColorSpace;
  texture.anisotropy=4;
  return texture;
}

export async function loadSurfaces(){
  if(!document.getElementById('surfaceData'))return null;
  const data=JSON.parse(new TextDecoder().decode(await unpack('surfaceData')));
  const {names,params,tiles,lights,hedges}=data;
  const moved=document.getElementById('officeLights');
  if(moved)relocateEntranceLights(lights,JSON.parse(moved.textContent));
  const [[pigment,detail],rooms,press,items,terrain]=await Promise.all([
    textureArrays(Object.values(tiles)),page('roomData','jpeg'),page('pressData','png'),
    unpack('itemData'),unpack('wetlandData')]);
  const keys=Object.keys(tiles);
  const properties=[],tints=[];
  for(const key of names){
    const p=params[key];
    properties.push(p?new T.Vector4(p.width,keys.indexOf(p.image),p.grain,p.normal):new T.Vector4(1,0,0,0));
    tints.push(p?new T.Vector4(...p.average.map(c=>c/p.exposure),p.matte):new T.Vector4(1,1,1,.57));
  }
  const uniforms={pigment,detail,rooms,press,properties,tints,streetLamps:lightMap(lights),
    roadMirror:null,roadMatrix:new T.Matrix4(),roadMix:0,streetQuality:1};
  for(const k in uniforms)uniforms[k]={value:uniforms[k]};
  return {names,uniforms,hedges,props:readProps(items),wetlands:JSON.parse(new TextDecoder().decode(terrain))};
}

export function plantHedges(scene,rows){
  const g=new T.IcosahedronGeometry(1,1);
  const a=g.attributes.position;
  for(let i=0;i<a.count;i++){
    const u=Math.abs(Math.sin(a.getX(i)*43+a.getY(i)*93+a.getZ(i)*27))*.18+.88;
    a.setXYZ(i,u*a.getX(i),u*a.getY(i),u*a.getZ(i));
  }
  const m=new T.MeshLambertMaterial({flatShading:true});
  const objects=new T.InstancedMesh(g,m,rows.length),p=new T.Object3D();
  rows.forEach(([x,y,z,w,h,yaw],i)=>{
    p.position.set(x,y,z);p.rotation.y=yaw;
    p.scale.set(.31,.306*h,.306*w);p.updateMatrix();
    objects.setMatrixAt(i,p.matrix);
    objects.setColorAt(i,new T.Color([0x486737,0x506d36,0x566a39,0x45592d][i%4]));
  });
  objects.name='Quayside hedges';objects.castShadow=objects.receiveShadow=true;
  objects.computeBoundingSphere();scene.add(objects);
}

// The materials use the same IDs and per-corner texture coordinates as in
// Blender. Keep one draw call per spatial batch instead of splitting by finish.
export function streetMaterials(data,lights,noise){
  const {names,uniforms}=data;
  const constants=names.slice(1).map((name,i)=>'const int sv_'+name+' = '+(i+1)+';').join('\n');
  function make(windowPane,baked=false){
    const m=new T.MeshLambertMaterial({
      flatShading:true,vertexColors:true,side:T.DoubleSide,
      transparent:windowPane,depthWrite:!windowPane
    });
    m.forceSinglePass=true;
    m.customProgramCacheKey=()=>windowPane?'shopfront-glass':baked?'shopfront-wood':'street-colour';
    m.onBeforeCompile=shader=>{
      Object.assign(shader.uniforms,uniforms,lights,{grain:{value:noise}});
      const vars='varying vec3 worldPositionSV; varying vec2 mapSV, bakedSV; varying float intensitySV; flat varying int idSV;\n';
      shader.vertexShader=vars+(baked?'attribute vec2 localLight;\n':'')+
        'attribute float lightSize, finish; attribute vec2 surfaceUV;\n'+shader.vertexShader
        .replace('#include <project_vertex>',`
          idSV=int(finish+.5);
          mapSV=surfaceUV;intensitySV=lightSize;
          bakedSV=${baked?'localLight':'vec2(1.,0.)'};
          worldPositionSV=(modelMatrix*vec4(transformed,1.)).xyz;
          #include <project_vertex>
        `);
      shader.fragmentShader=constants+'\n'+vars+`
        uniform highp sampler2DArray pigment,detail;
        uniform sampler2D rooms,press,streetLamps,grain,roadMirror;
        uniform vec4 properties[${names.length}],tints[${names.length}];
        uniform vec3 solar,shadowTint;
        uniform float illumination,roadMix,streetQuality;
        uniform mat4 roadMatrix;
        float irregular(vec2 st){
          return .56*texture2D(grain,st*.0033).r+.27*texture2D(grain,st*.0082).r
            +.17*texture2D(grain,st*.0231).r;
        }
      `+shader.fragmentShader
        .replace('#include <normal_fragment_maps>',`
          #include <normal_fragment_maps>
          vec3 raw=diffuseColor.rgb;
          vec3 worldSV=worldPositionSV;
          vec3 toEye=cameraPosition-worldSV;
          float distSV=length(toEye);
          vec3 eyeSV=toEye/max(distSV,.001);
          vec3 surfaceN=inverseTransformDirection(normal,viewMatrix);
          vec4 prop=properties[idSV];
          vec4 tint=tints[idSV];
          bool pane=(idSV==sv_window || idSV==sv_room);
          bool glassSV=pane||idSV==sv_glass||idSV==sv_glazing;
          bool waterFilm=idSV==sv_road||idSV==sv_pavement||idSV==sv_granite||idSV==sv_stripe||idSV==sv_slate;
          float floorSV=smoothstep(.78,.995,surfaceN.y);
          float glossSV=.45,film=0.;
          vec2 rippleSV=vec2(0.);
          vec2 uvSV=mapSV/1024.;
          vec2 plan=worldSV.xz+worldSV.y*vec2(.61,.72);
          vec2 poolsUV=worldSV.xz;
          vec2 streetUV=worldSV.xz/1536.+.5;
          vec2 lightSV=texture2D(streetLamps,streetUV).rg;
          float glowSV=mix(lightSV.x,lightSV.y,smoothstep(.3,1.86,worldSV.y))
            *(1.-smoothstep(2.9,6.6,worldSV.y));
          float nearSV=1.-smoothstep(76.,233.,distSV);
          vec3 lampColorSV=vec3(1.,.516,.216);
          if(pane || idSV==sv_ink)uvSV=mapSV/32767.;
          else if(uvSV.x<-.9)uvSV=abs(surfaceN.y)>.7 ? vec2(worldSV.x,-worldSV.z)/prop.x :
            vec2(dot(worldSV.xz,normalize(vec2(-surfaceN.z,surfaceN.x))),worldSV.y)/prop.x;
          vec3 indoorSV=vec3(0.);
          if(pane){
            vec3 room=texture2D(rooms,uvSV).rgb;
            indoorSV=room*mix(raw,vec3(1.),.37);
            diffuseColor.rgb=vec3(.04,.08,.104)*(.49+room*.71);
          }else if(idSV==sv_ink){
            diffuseColor.rgb=texture2D(press,uvSV).rgb;
          }else if(prop.z>.0){
            vec3 coords=vec3(uvSV,prop.y);
            vec3 albedo=pow(texture(pigment,coords).rgb,vec3(2.2));
            vec4 normalMapSV=texture(detail,coords);
            float variation=irregular(plan*.52);
            vec3 colorSV=raw*mix(vec3(1.),min(albedo/tint.rgb,vec3(3.5)),prop.z);
            if(idSV==sv_joinery){
              colorSV=mix(colorSV,vec3(.31,.125,.059),.46*smoothstep(.109,.25,albedo.g));
            }
            colorSV*=mix(.69,1.07,smoothstep(.15,.83,variation));
            float matte=clamp(tint.a+(normalMapSV.a-.72)*.47,.13,.96);
            if(waterFilm){
              float puddles=irregular(poolsUV*.67);
              film=(1.-smoothstep(.391,.536,puddles))*floorSV;
              matte=mix(matte,.055,film);
              colorSV*=mix(vec3(1.),vec3(.49,.54,.61),film);
            }else if(idSV!=sv_grass){
              colorSV*=mix(.66,1.,smoothstep(.13,1.16,worldSV.y));
            }
            diffuseColor.rgb=colorSV;
            glossSV=1.-matte;
            vec2 slope=(normalMapSV.rg*2.-1.)*prop.w;
            rippleSV=slope*mix(.013,.0011,film);
            if(nearSV>0. && streetQuality>.5){
              vec3 dp1=dFdx(worldSV),dp2=dFdy(worldSV);
              vec2 dt1=dFdx(uvSV),dt2=dFdy(uvSV);
              vec3 c1=cross(dp2,surfaceN),c2=cross(surfaceN,dp1);
              vec3 U=c1*dt1.x+c2*dt2.x,V=c1*dt1.y+c2*dt2.y;
              float lenInv=inversesqrt(max(max(dot(U,U),dot(V,V)),1e-12));
              surfaceN=normalize(surfaceN+(slope.x*U+slope.y*V)*lenInv*nearSV*(1.-film*.97));
              normal=normalize(mat3(viewMatrix)*surfaceN);
            }
          }
        `)
        .replace('#include <opaque_fragment>',`
          float facingSV=clamp(abs(dot(eyeSV,surfaceN)),0.,1.);
          float fresnelSV=pow(1.-facingSV,4.);
          vec3 reflectionSV=reflect(-eyeSV,surfaceN);
          float sunSV=max(dot(reflectionSV,solar),0.);
          vec3 horizonSV=mix(shadowTint, vec3(.117,.24,.41),smoothstep(.04,.66,reflectionSV.y));
          float duskSV=smoothstep(.05,.86,illumination);
          float nightSV=smoothstep(.88,1.02,illumination);
          horizonSV*=mix(1.,.37,nightSV);
          if(glassSV){
            vec3 mirrored=horizonSV*(.23+.68*smoothstep(-.18,.39,reflectionSV.y))+
              vec3(1.,.624,.28)*pow(sunSV,27.)*.29;
            if(idSV==sv_glazing){
              outgoingLight=mirrored*.34+lampColorSV*glowSV*.085;
              diffuseColor.a=.084+.51*fresnelSV;
            }else{
              outgoingLight=outgoingLight*.65+mirrored*(.105+.34*fresnelSV);
              outgoingLight+=indoorSV*(idSV==sv_room ? (illumination*1.57+.052) : .07)*(1.-.57*fresnelSV);
            }
          }else{
            float bounceSV=max(0.,dot(surfaceN,normalize(vec3(.7,.53,-.51))));
            float pocket=.36+.64*smoothstep(0.,1.57,worldSV.y);
            outgoingLight*=mix(1.,.6,duskSV)*mix(1.,pocket,(1.-floorSV)*.53);
            ${baked?`
              float lampSV=pow(bakedSV.y*2.18,2.);
              float indirectSV=.25*glowSV*bakedSV.x;
              float metallicSV=idSV==sv_copper ? .49 : idSV==sv_joinery ? .72 : 1.;
              float floorFade=1.-smoothstep(2.6,4.2,worldSV.y);
              outgoingLight*=bakedSV.x*mix(1.,.49+.24*(1.-floorFade),duskSV);
              outgoingLight+=vec3(1.,.51,.217)*diffuseColor.rgb*metallicSV*
                (.18+1.06*illumination)*(lampSV+indirectSV);
            `:`
              outgoingLight+=lampColorSV*diffuseColor.rgb*glowSV*(.2+2.66*illumination)*
                (.66+.49*bounceSV);
            `}
            outgoingLight+=raw*min(intensitySV,3.6)*illumination;
            outgoingLight+=vec3(.99,.71,.45)*pow(sunSV,48.)*glossSV*.32;
            if(waterFilm && floorSV>0.){
              vec3 streetSky=mix(horizonSV*.46,horizonSV*.78,reflectionSV.y);
              vec4 mirrorSV=roadMatrix*vec4(worldSV,1.);
              vec2 st=mirrorSV.xy/max(.0001,mirrorSV.w)*.5+.5+rippleSV;
              float edge=max(abs(st.x-.5),abs(st.y-.5));
              float weight=roadMix*(1.-smoothstep(.463,.5,edge))*nearSV;
              vec3 roadLight=streetSky;
              if(weight>0.){
                vec3 sampleSV=textureLod(roadMirror,clamp(st,.001,.999),mix(2.4,.18,film)).rgb;
                roadLight=mix(streetSky,sampleSV,weight);
              }
              float wetnessSV=mix(.026+.045*fresnelSV,.117+.67*fresnelSV,film);
              outgoingLight=mix(outgoingLight,roadLight,wetnessSV*floorSV);
              outgoingLight+=lampColorSV*glowSV*.12*glossSV*illumination;
            }
          }
          #include <opaque_fragment>
        `);
    };
    return m;
  }
  return {facade:make(false),glass:make(true),shop:make(false,true)};
}

// A low-resolution mirror just above the paving. Disable the sampler while
// rendering into the target to avoid a texture/framebuffer feedback loop.
export function wetStreet(scene,renderer,data){
  const target=new T.WebGLRenderTarget(1,1,{
    minFilter:T.LinearMipmapLinearFilter,generateMipmaps:true,depthBuffer:true
  });
  const size=new T.Vector2(),mirror=new T.PerspectiveCamera(),view=horizontalMirror();
  const lastVP=new T.Matrix4(),vp=new T.Matrix4(),u=data.uniforms;
  let valid=false,lastLight=-1,lastTime=-1;
  function resize(){
    renderer.getDrawingBufferSize(size);
    const scale=Math.min(.67,960/Math.max(size.x,size.y));
    target.setSize(Math.max(2,Math.round(size.x*scale)),Math.max(2,Math.round(size.y*scale)));
    valid=false;
  }
  function update(time,camera,mode,tier,enabled){
    u.streetQuality.value=tier;
    const y=camera.position.y;
    u.roadMix.value=0;
    if(!enabled||tier===0||y>32||y<=.19)return;
    vp.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
    if(!valid||!lastVP.equals(vp)||mode!==lastLight||Math.abs(time-lastTime)>(tier===2 ? .05 : .28)){
      valid=false;
      if(!view(camera,camera.matrixWorld,mirror,.146,u.roadMatrix.value))return;
      const before=renderer.getRenderTarget(),pending=renderer.shadowMap.needsUpdate;
      u.roadMirror.value=null;
      try{
        renderer.shadowMap.needsUpdate=false;
        renderer.setRenderTarget(target);
        renderer.render(scene,mirror);
        lastVP.copy(vp);lastTime=time;lastLight=mode;
        valid=true;
      }finally{
        renderer.shadowMap.needsUpdate=pending;
        renderer.setRenderTarget(before);
        u.roadMirror.value=target.texture;
      }
    }
    u.roadMix.value=1-T.MathUtils.smoothstep(y,15,32);
  }
  return {resize,update};
}
