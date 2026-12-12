import * as T from 'three';

// World layers. Static terrain, towers and trees are immutable while the camera
// rests. Retain the real depth buffer as well as color so moving people, water
// and trains can go behind a bridge, not just across a flat backdrop.
export function viewCache(renderer,scene,camera){
  const target=new T.WebGLRenderTarget(1,1,{depthBuffer:true,stencilBuffer:false});
  target.depthTexture=new T.DepthTexture(1,1,T.UnsignedIntType);
  target.texture.colorSpace=T.SRGBColorSpace;
  target.texture.generateMipmaps=false;
  const size=new T.Vector2(),view=new T.Matrix4(),projection=new T.Matrix4();
  const stage=new T.Scene(),ortho=new T.OrthographicCamera(-1,1,1,-1,0,2);
  const blit=new T.ShaderMaterial({
    vertexShader:`varying vec2 st;
      void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`varying vec2 st;
      uniform sampler2D original,depthBuffer;
      void main(){
        gl_FragDepth=texture2D(depthBuffer,st).r;
        gl_FragColor=texture2D(original,st);
        #include <colorspace_fragment>
      }`,
    uniforms:{original:{value:target.texture},depthBuffer:{value:target.depthTexture}},
    depthFunc:T.AlwaysDepth,depthWrite:true,depthTest:true,toneMapped:false
  });
  const quad=new T.Mesh(new T.PlaneGeometry(2,2),blit);quad.frustumCulled=false;stage.add(quad);
  let valid=false,stable=0;
  function clear(){valid=false;stable=0}
  function draw(tier){
    const fixed=view.equals(camera.matrixWorld)&&projection.equals(camera.projectionMatrix);
    if(!fixed){
      view.copy(camera.matrixWorld);projection.copy(camera.projectionMatrix);clear()
    }
    const mask=camera.layers.mask;
    if(!fixed||++stable<2||tier===2){
      renderer.render(scene,camera);
      return;
    }
    try{
      if(!valid){
        renderer.getDrawingBufferSize(size);
        target.setSize(size.x,size.y);
        target.samples=tier===1?2:0;
        camera.layers.set(0);
        renderer.setRenderTarget(target);renderer.render(scene,camera);renderer.setRenderTarget(null);
        valid=true
      }
      renderer.render(stage,ortho);
      renderer.autoClear=false;camera.layers.set(1);renderer.render(scene,camera);
    }finally{
      renderer.autoClear=true;camera.layers.mask=mask;
      if(renderer.getRenderTarget()===target)renderer.setRenderTarget(null)
    }
  }
  return {draw,clear}
}
