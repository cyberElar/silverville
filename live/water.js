import * as T from 'three';

const LEVEL = -2.6, WIDTH = 1024, CAP = 840;

// A one-dimensional lookup of both shorelines, sampled at sub-metre intervals.
// Channel order: left bank, right bank, island left, island right.
function shoreTexture(river,island) {
  const count=8192, data=new Uint16Array(count*4);
  const sampler=edges=>{
    let k=0;
    return y=>{
      while(k<edges.length-2 && y>edges[k+1][1])k++;
      const a=edges[k],b=edges[k+1];
      const u=T.MathUtils.clamp((y-a[1])/Math.max(.00001,b[1]-a[1]),0,1);
      return [T.MathUtils.lerp(a[0],b[0],u),T.MathUtils.lerp(a[2],b[2],u)];
    };
  };
  const outer=sampler(river),inner=sampler(island);
  for(let i=0;i<count;i++){
    const y=T.MathUtils.lerp(river[0][1],river.at(-1)[1],(i+.5)/count);
    const values=[...outer(y),...inner(y)];
    for(let c=0;c<4;c++)data[4*i+c]=T.DataUtils.toHalfFloat(values[c]);
  }
  const tex=new T.DataTexture(data,count,1,T.RGBAFormat,T.HalfFloatType);
  tex.minFilter=tex.magFilter=T.LinearFilter;
  tex.needsUpdate=true;
  return tex;
}

// Periodic slopes generated from a directional wave spectrum. Mipmaps keep
// distant waves from turning into distracting specular noise in aerial views.
function flowTexture(){
  const n=256, slopes=new Float32Array(n*n*3),rgba=new Uint8Array(n*n*4);
  let seed=211;
  const random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);
  const wave=new Float32Array(n);
  for(let i=0;i<52;i++){
    const phase=random()*Math.PI*2, k=2+Math.pow(random(),1.6)*39;
    const angle=(random()-.5)*2.7;
    const dx=Math.round(k*Math.sin(angle)),dy=Math.round(k*Math.cos(angle));
    for(let j=0;j<n;j++)wave[j]=Math.cos(phase+j*2*Math.PI/n);
    const amplitude=.16/(1+.024*k);
    for(let j=0,p=0;j<n;j++)for(let x=0;x<n;x++,p+=3){
      const a=amplitude*wave[(x*dx+j*dy)&255];
      slopes[p]+=a*dx/k;slopes[p+1]+=a*dy/k;slopes[p+2]+=a;
    }
  }
  for(let i=0;i<n*n;i++){
    for(let c=0;c<3;c++)rgba[i*4+c]=T.MathUtils.clamp(128+slopes[i*3+c]*96,0,255);
    rgba[i*4+3]=255;
  }
  const tex=new T.DataTexture(rgba,n,n);
  tex.wrapS=tex.wrapT=T.RepeatWrapping;
  tex.generateMipmaps=true;
  tex.minFilter=T.LinearMipmapLinearFilter;tex.magFilter=T.LinearFilter;
  tex.needsUpdate=true;
  return tex;
}

const vertexShader=/* glsl */ `
  #include <common>
  #include <fog_pars_vertex>
  #include <shadowmap_pars_vertex>
  #include <logdepthbuf_pars_vertex>
  uniform mat4 mirrorVP;
  varying vec3 riverPos;
  varying vec4 mirrorCoord;
  void main(){
    vec4 worldPosition=modelMatrix*vec4(position,1.);
    vec4 mvPosition=viewMatrix*worldPosition;
    vec3 transformedNormal=normalMatrix*normal;
    riverPos=worldPosition.xyz;
    mirrorCoord=mirrorVP*worldPosition;
    gl_Position=projectionMatrix*mvPosition;
    #include <shadowmap_vertex>
    #include <logdepthbuf_vertex>
    #include <fog_vertex>
  }
`;

const fragmentShader=/* glsl */ `
  #include <common>
  #include <packing>
  #include <lights_pars_begin>
  #include <shadowmap_pars_fragment>
  #include <shadowmask_pars_fragment>
  #include <fog_pars_fragment>
  #include <logdepthbuf_pars_fragment>
  varying vec3 riverPos;
  varying vec4 mirrorCoord;
  uniform vec4 extents;
  uniform sampler2D shores, ripples, reflected;
  uniform float seconds, daylight, mirrorWeight;
  uniform vec3 sunDir;
  uniform vec4 boats[5];
  uniform vec2 heading[5];
  void main(){
    #include <logdepthbuf_fragment>
    vec2 pos=vec2(riverPos.x,-riverPos.z);
    vec4 edges=texture2D(shores,vec2((pos.y-extents.x)/(extents.y-extents.x),.5));
    float nearBank=min(pos.x-edges.x,edges.y-pos.x);
    float nearIsland=length(max(vec2(max(edges.z-pos.x,pos.x-edges.w),
      max(extents.z-pos.y,pos.y-extents.w)),vec2(0.)));
    float dist=max(0.,min(nearBank,nearIsland));
    float deep=smoothstep(.1,16.,dist);
    vec2 flow=pos+vec2(0.,seconds*.42);
    vec3 rolling=texture2D(ripples,flow/100.+vec2(seconds*.002,0.)).rgb-.5;
    vec3 chop=texture2D(ripples,(flow+rolling.xy*.92)/27.+vec2(.0,seconds*.015)).rgb-.5;
    vec3 detail=texture2D(ripples,mat2(.92,.39,-.39,.92)*flow/5.1+vec2(-.022,.018)*seconds).rgb-.5;
    vec2 slope=rolling.xy*.078+chop.xy*.15+detail.xy*.125;
    float rough=rolling.z*.27+chop.z*.47+detail.z*.26;
    float pixel=clamp(length(fwidth(pos)),.01,6.);
    float wake=0.;
    // Position, heading and scalar intensity are provided by the ferry simulation.
    // The propeller wash and the diverging arms converge at the stern.
    for(int i=0;i<5;i++){
      if(boats[i].w<=.001)continue;
      vec2 f=heading[i],q=boats[i].xy-pos;
      float aft=dot(q,f);
      if(aft<0.||aft>105.)continue;
      float crossTrack=dot(q,vec2(-f.y,f.x));
      float x=abs(crossTrack);
      float weight=boats[i].w*smoothstep(1.,7.,aft)*(1.-smoothstep(22.,104.,aft));
      float width=1.3+.325*aft;
      float distanceToArm=x-width+rough*(2.+.07*aft);
      float white=1.-smoothstep(.15,1.25+.023*aft+pixel*.42,abs(distanceToArm));
      float wash=(1.-smoothstep(0.,2.6+.065*aft+pixel*.35,x))*exp(-.033*aft);
      float crest=sin(3.1*distanceToArm-seconds*2.+rough*3.);
      slope+=vec2(-f.y,-f.x)*crest*weight*sign(crossTrack)*.116*exp(-.17*abs(distanceToArm));
      wake+=weight*(white*.77+wash*.91)*clamp(.71+rough*.95+.15*crest,0.,1.);
    }
    vec3 v=normalize(cameraPosition-riverPos);
    vec3 n=normalize(vec3(slope.x,1.,-slope.y));
    vec3 skyRay=reflect(-v,n);
    float fresnel=pow(1.-clamp(dot(n,v),0.,1.),4.);
    float light=getShadowMask();
    float sunUp=daylight*smoothstep(-.025,.1,sunDir.y);
    vec3 sky=mix(vec3(.009,.017,.044),
      mix(vec3(.72,.86,.94),vec3(.125,.33,.58),smoothstep(0.,.92,skyRay.y)),daylight);
    // Disturb projected reflections in screen space; preserve tower alignment
    // on the still sections of the creek.
    vec2 projected=mirrorCoord.xy/max(.0001,mirrorCoord.w)*.5+.5;
    vec2 scatter=(viewMatrix*vec4(slope.x,0.,-slope.y,0.)).xy;
    vec2 uv=projected+(scatter*vec2(.047,.076)+vec2(0.,rough*.028))*(.5+.62*fresnel);
    float edge=max(abs(uv.x-.5),abs(uv.y-.5));
    vec4 sampleColor=texture2D(reflected,clamp(uv,.001,.999));
    vec3 mirror=mix(sky,sampleColor.rgb+sky*(1.-sampleColor.a),
       (1.-smoothstep(.48,.5,edge))*mirrorWeight);
    vec3 shallow=vec3(.071,.334,.274), dark=vec3(.009,.118,.144);
    float caustic=pow(max(0.,1.-abs(chop.z+rolling.z*.39+detail.z*.21)*5.),3.);
    vec3 body=mix(shallow,dark,deep);
    body*=.96+.135*rolling.z+.21*rough+.09*caustic*(1.-deep);
    body*=mix(vec3(.045,.077,.132),vec3(1.),daylight)*mix(.39,1.,light);
    float glitter=clamp(dot(skyRay,sunDir),.0,1.);
    vec3 solar=mix(vec3(1.,.49,.21),vec3(1.,.95,.82),smoothstep(0.,.58,sunDir.y));
    float sheen=min(.95,.146+.073*deep+.696*fresnel+.052*rough);
    vec3 water=mix(body,mirror,sheen);
    water+=solar*light*sunUp*(.21*pow(glitter,74.)+3.7*pow(glitter,1550.));
    float wrack=1.-smoothstep(.015,.45+pixel*.14,abs(dist-.38-.36*rough));
    float foam=clamp(wake+wrack*clamp(.16+.52*rough,.0,.55),.0,.88);
    water=mix(water,mix(vec3(.012,.023,.039),vec3(.73,.85,.81),daylight)*(.6+.4*light),foam);
    gl_FragColor=vec4(water,1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    #include <fog_fragment>
  }
`;

// Precompute a conservative frustum test per bend. Street views looking
// away from the river can skip the entire reflection pass.
function riverBounds(river){
  const boxes=[];
  for(let k=0;k<river.length-1;k+=12){
    const box=new T.Box3();
    for(let j=k;j<river.length && j<=k+12;j++){
      const [x,y,r]=river[j];
      box.expandByPoint(new T.Vector3(x-3,LEVEL-1,-y));
      box.expandByPoint(new T.Vector3(r+3,LEVEL+1,-y));
    }
    boxes.push(box);
  }
  return boxes;
}

// Reflect the camera and clip geometry below the requested horizontal plane.
export function horizontalMirror(){
  const clip=new T.Vector4(),corner=new T.Vector4(),plane=new T.Plane();
  const up=new T.Vector3(0,1,0),look=new T.Vector3();
  return function project(camera,world,mirror,level,matrix){
    mirror.position.setFromMatrixPosition(world);
    if(mirror.position.y<=level+.001)return;
    mirror.position.y=2*level-mirror.position.y;
    mirror.up.setFromMatrixColumn(world,1).reflect(up);
    look.setFromMatrixColumn(world,2).negate().reflect(up);
    mirror.lookAt(look.add(mirror.position));
    mirror.updateMatrixWorld();
    mirror.layers.mask=camera.layers.mask;
    mirror.near=camera.near;mirror.far=camera.far;
    const projection=mirror.projectionMatrix.copy(camera.projectionMatrix);
    // Change only the mirror near plane. Reject geometry beneath the surface and the
    // underside of the terrain without modifying any world materials.
    plane.set(up,-level-.004).applyMatrix4(mirror.matrixWorldInverse);
    clip.set(plane.normal.x,plane.normal.y,plane.normal.z,plane.constant);
    corner.set(Math.sign(clip.x),Math.sign(clip.y),1,1).applyMatrix4(camera.projectionMatrixInverse);
    const distance=clip.dot(corner);
    if(distance<=.00001)return;
    clip.multiplyScalar(2/distance);
    const e=projection.elements;
    for(let i=0;i<4;i++)e[4*i+2]=clip.getComponent(i)-e[4*i+3];
    mirror.projectionMatrixInverse.copy(projection).invert();
    matrix.multiplyMatrices(projection,mirror.matrixWorldInverse);
    return true;
  };
}

export function makeWater(scene,renderer,river,island) {
  const low=river[0][1],high=river.at(-1)[1];
  const rt=new T.WebGLRenderTarget(1,1,{
    type:renderer.extensions?.has('EXT_color_buffer_float') ? T.HalfFloatType : T.UnsignedByteType,
    depthBuffer:true,stencilBuffer:false
  });
  rt.texture.name='Creek reflection';
  const u=T.UniformsUtils.merge([T.UniformsLib.lights,T.UniformsLib.fog]);
  Object.assign(u,{
    shores:{value:shoreTexture(river,island)},ripples:{value:flowTexture()},
    extents:{value:new T.Vector4(low,high,island[0][1],island.at(-1)[1])},
    reflected:{value:rt.texture},mirrorVP:{value:new T.Matrix4()},
    seconds:{value:0},daylight:{value:1},mirrorWeight:{value:0},
    sunDir:{value:new T.Vector3(0,1,0)},
    boats:{value:Array.from({length:5},()=>new T.Vector4(0,0,0,0))},
    heading:{value:Array.from({length:5},()=>new T.Vector2(1,0))}
  });
  const material=new T.ShaderMaterial({name:'Silverville river',uniforms:u,vertexShader,fragmentShader,lights:true,fog:true});
  const surface=new T.Mesh(new T.PlaneGeometry(WIDTH,high-low),material);
  surface.name='Silverville river';
  surface.layers.set(1);
  surface.receiveShadow=true;
  surface.renderOrder=1;
  surface.rotation.x=-Math.PI/2;
  surface.position.set(0,LEVEL,-(low+high)*.5);
  surface.userData.skipExport=true;
  scene.add(surface);
  const size=new T.Vector2(), mirror=new T.PerspectiveCamera();
  const world=new T.Matrix4(),projView=new T.Matrix4(),previous=new T.Matrix4();
  const reflectView=horizontalMirror(),volumes=riverBounds(river);
  const frustum=new T.Frustum();
  let dirty=true,last=-Infinity,lastDay=-1;
  function resize(){
    renderer.getDrawingBufferSize(size);
    const factor=Math.min(.67,CAP/Math.max(1,size.x,size.y));
    rt.setSize(Math.max(1,Math.round(size.x*factor)),Math.max(1,Math.round(size.y*factor)));
    dirty=true;
  }
  resize();

  function update(t,camera,sunDirection,day,wakes=[],enable=true,refresh=true){
    u.seconds.value=t;u.sunDir.value.copy(sunDirection);u.daylight.value=day;
    for(let i=0;i<5;i++){
      const boat=wakes[i],p=u.boats.value[i];
      if(!boat){p.w=0;continue}
      p.set(boat[0],boat[1],0,boat[3]);
      u.heading.value[i].set(Math.cos(boat[2]),Math.sin(boat[2]));
    }
    if(!enable){u.mirrorWeight.value=0;dirty=true;return}
    if(!refresh&&!dirty&&previous.equals(projView)&&camera.matrixWorld.equals(world))return;
    if(camera.matrixAutoUpdate){
      world.compose(camera.position,camera.quaternion,camera.scale);
      if(camera.parent)world.premultiply(camera.parent.matrixWorld);
    }else world.copy(camera.matrixWorld);
    projView.copy(world).invert().premultiply(camera.projectionMatrix);
    if(!dirty&&previous.equals(projView)&&Math.abs(t-last)<1/24&&Math.abs(day-lastDay)<.001)return;
    dirty=false;last=t;lastDay=day;previous.copy(projView);
    u.mirrorWeight.value=0;
    frustum.setFromProjectionMatrix(projView);
    if(!volumes.some(box=>frustum.intersectsBox(box)))return;
    if(!reflectView(camera,world,mirror,LEVEL,u.mirrorVP.value))return;
    const pending=renderer.shadowMap.needsUpdate,auto=renderer.shadowMap.autoUpdate;
    const target=renderer.getRenderTarget(),wasVisible=surface.visible;
    try{
      renderer.shadowMap.needsUpdate=renderer.shadowMap.autoUpdate=false;
      surface.visible=false;
      renderer.setRenderTarget(rt);
      if(!renderer.autoClear)renderer.clear();
      renderer.render(scene,mirror);
      u.mirrorWeight.value=1;
    }finally{
      renderer.shadowMap.needsUpdate=pending;
      renderer.shadowMap.autoUpdate=auto;
      surface.visible=wasVisible;
      renderer.setRenderTarget(target);
    }
  }
  function dispose(){
    scene.remove(surface);surface.geometry.dispose();material.dispose();
    u.shores.value.dispose();u.ripples.value.dispose();rt.dispose();
  }
  return {update,resize,dispose};
}
