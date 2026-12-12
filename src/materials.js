import * as T from 'three';
// Object-space detail scales with the buildings, and doesn't switch off when offline.
export function textures(world){
  const dusk={value:0};
  const material=new T.MeshLambertMaterial({flatShading:true});
  let seed=893;
  const noise=Uint8Array.from({length:65536},()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)>>>24));
  const tile=new T.DataTexture(noise,256,256,T.RedFormat);
  tile.wrapS=tile.wrapT=T.RepeatWrapping;tile.generateMipmaps=true;
  tile.minFilter=T.LinearMipmapLinearFilter;tile.magFilter=T.LinearFilter;tile.needsUpdate=true;
  material.onBeforeCompile=s=>{
    s.uniforms.uGrain={value:tile};
    s.uniforms.uEvening=dusk;
    s.vertexShader='varying vec3 blockP;\n'+s.vertexShader.replace('#include <project_vertex>',`
      vec4 wp=vec4(transformed,1.0);
      #ifdef USE_INSTANCING
        wp=instanceMatrix*wp;
      #endif
      blockP=(modelMatrix*wp).xyz;
      #include <project_vertex>
    `);
    s.fragmentShader='varying vec3 blockP;uniform sampler2D uGrain;uniform float uEvening;\n'+s.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec2 footprint=blockP.xz+blockP.y*vec2(.71,.34);
      vec3 albedo=diffuseColor.rgb;
      vec3 streetLights=vec3(0.);
      // The material belongs to an actual pane or luminaire; no spatial mask.
      bool warm=distance(albedo,vec3(1.,.617,.227))<.009;
      bool neutral=distance(albedo,vec3(1.,.708,.418))<.009;
      if(warm||neutral){
        streetLights=warm?vec3(.93,.484,.185):vec3(.61,.57,.42);
        diffuseColor.rgb=vec3(.048,.138,.17);
      }
      if(distance(albedo,vec3(1.,.0595,.0356))<.006)streetLights=vec3(1.25,.018,.006);
      float fine=texture2D(uGrain,footprint*.021).r-.5;
      float mottling=texture2D(uGrain,footprint*.0029).r-.5;
      if(albedo.g>albedo.r*1.16 && albedo.g>albedo.b*1.20){
        diffuseColor.rgb*=vec3(.77,.81,.76)*(1.+.46*fine+.37*mottling+.26*(texture2D(uGrain,footprint*.00044).r-.5));
      }else if(albedo.b>albedo.r*1.48 && albedo.g>albedo.r*1.18){
        diffuseColor.rgb*=.81+.17*mottling;
      }else if(albedo.r>albedo.g*2.1 && albedo.g>albedo.b){
        diffuseColor.rgb*=.92+fine*.31+mottling*.23;
      }else diffuseColor.rgb*=.96+fine*.15+mottling*.07;
    `).replace('#include <opaque_fragment>',`
      outgoingLight+=streetLights*uEvening;
      #include <opaque_fragment>
    `);
  };
  world.traverse(m=>{
    if(!m.isMesh)return;
    if(m.isInstancedMesh){m.material=material;return}
    const ground=material.clone();
    ground.color.copy(m.material.color);
    ground.onBeforeCompile=material.onBeforeCompile;
    m.material=ground;
  });
  return dusk;
}
