import * as T from 'three';

// Off-screen mask of the registered buildings. The composite only draws
// *outside* that mask. Neighbour depth is tested against the original scene
// so a building behind a foreground wall does not bleed through the wall.
export function createOutlinePass(renderer,camera,{geometry,ranges,count}){
  const mask=new T.WebGLRenderTarget(1,1,{
    minFilter:T.NearestFilter,magFilter:T.NearestFilter,
    depthTexture:new T.DepthTexture(1,1,T.UnsignedIntType)
  });
  const silhouettes=new T.Scene();
  const flat=new T.ShaderMaterial({
    side:T.DoubleSide,
    vertexShader:`
      attribute vec3 swatch;
      varying vec3 vSwatch;
      void main(){
        vSwatch=swatch;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`varying vec3 vSwatch;
      void main(){gl_FragColor=vec4(vSwatch,1.);}`
  });
  silhouettes.add(new T.Mesh(geometry,flat));

  const quadScene=new T.Scene(), ortho=new T.OrthographicCamera(-1,1,1,-1,0,2);
  const edge=new T.ShaderMaterial({
    transparent:true,depthWrite:false,depthTest:true,toneMapped:false,
    uniforms:{
      mask:{value:mask.texture},depth:{value:mask.depthTexture},
      stepUV:{value:new T.Vector2()},strength:{value:1},streetView:{value:0},clipRange:{value:new T.Vector2()}
    },
    vertexShader:`varying vec2 st;
      void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`
      varying vec2 st;
      uniform sampler2D mask,depth;
      uniform vec2 stepUV,clipRange;
      uniform float strength,streetView;
      const vec2 along[8]=vec2[8](
        vec2(1.,0.), vec2(0.,1.), vec2(-1.,0.), vec2(0.,-1.),
        vec2(.707,.707),vec2(-.707,.707),vec2(-.707,-.707),vec2(.707,-.707)
      );
      void main(){
        if(texture2D(mask,st).a>.5)discard;
        vec2 hit=st;
        float coverage=0.,z=1.;
        for(int i=0;i<8;i++){
          vec2 uv=st+along[i]*stepUV;
          float a=texture2D(mask,uv).a;
          if(a>.5){
            float d=texture2D(depth,uv).r;
            if(d<z){z=d;hit=uv;}
          }
          coverage+=a;
        }
        if(coverage>=5.)discard;
        float opacity=.98;
        if(coverage==0.){
          for(int i=0;i<8;i++){
            vec2 uv=st+along[i]*stepUV*1.85;
            float a=texture2D(mask,uv).a;
            if(a>.5){
              float d=texture2D(depth,uv).r;
              if(d<z){z=d;hit=uv;}
            }
            coverage+=a;
          }
          if(coverage==0.)discard;
          opacity=.29;
        }
        // Leave visible trim, inset windows and surface seams unmarked:
        // a silhouette must be in front of the receiving background.
        float nearZ=clipRange.x,farZ=clipRange.y;
        float eye=nearZ*farZ/(farZ+z*(nearZ-farZ));
        // Ignore thin reveals inside a street facade: if the same shell
        // continues just across a crack or mullion it is not a silhouette.
        vec3 ink=texture2D(mask,hit).rgb;
        if(streetView>.5){
          vec2 outward=normalize((st-hit)/stepUV)*stepUV;
          for(int j=1;j<=3;j++){
            vec2 other=st+outward*float(j);
            vec4 sampleInk=texture2D(mask,other);
            if(sampleInk.a<.5||distance(ink,sampleInk.rgb)>.01)continue;
            float opposite=texture2D(depth,other).r;
            float there=nearZ*farZ/(farZ+opposite*(nearZ-farZ));
            if(abs(there-eye)<max(2.,eye*.042))discard;
          }
        }
        float gap=mix(mix(.78,.055,smoothstep(80.,480.,eye)),
                      mix(1.12,3.4,smoothstep(45.,480.,eye)),streetView);
        gl_FragDepth=z+nearZ*farZ*gap/((farZ-nearZ)*eye*(eye+gap));
        gl_FragColor=vec4(mix(ink,vec3(1.),.08),opacity*strength*min(1.,.55+.22*coverage));
      }`
  });
  const quad=new T.Mesh(new T.PlaneGeometry(2,2),edge);
  quad.frustumCulled=false;
  quadScene.add(quad);
  const view=new T.Matrix4(),projection=new T.Matrix4(),size=new T.Vector2();
  const clearColor=new T.Color();
  let mode=0,focus,stale=true;
  function set(next,key){
    if(mode===next&&focus===key)return;
    mode=next;focus=key;stale=true;
    const range=key?ranges.get(key):[0,count];
    geometry.setDrawRange(...(range||[0,0]));
  }
  function draw(){
    if(!mode||!geometry.drawRange.count)return;
    renderer.getDrawingBufferSize(size);
    const previous=renderer.getRenderTarget(),auto=renderer.autoClear;
    const dpr=renderer.getPixelRatio();
    const width=Math.max(1,dpr*(focus?2.4:mode===2?1.75:1.4));
    edge.uniforms.clipRange.value.set(camera.near,camera.far);
    edge.uniforms.stepUV.value.set(width/size.x,width/size.y);
    edge.uniforms.strength.value=mode===2||focus?1:.92;
    edge.uniforms.streetView.value=mode===1?1:0;
    try{
      if(stale||mask.width!==size.x||mask.height!==size.y||
          !view.equals(camera.matrixWorld)||!projection.equals(camera.projectionMatrix)){
        mask.setSize(size.x,size.y);
        renderer.getClearColor(clearColor);
        const alpha=renderer.getClearAlpha();
        try{
          renderer.setRenderTarget(mask);
          renderer.setClearColor(0,0);renderer.clear();
          renderer.render(silhouettes,camera);
        }finally{
          renderer.setRenderTarget(previous);renderer.setClearColor(clearColor,alpha);
        }
        view.copy(camera.matrixWorld);projection.copy(camera.projectionMatrix);stale=false;
      }
      renderer.autoClear=false;
      renderer.render(quadScene,ortho);
    }finally{renderer.autoClear=auto}
  }
  return {set,draw};
}
