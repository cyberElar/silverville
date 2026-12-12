import * as T from 'three';

// Ten degrees east of -Z, elevation 13.35°. Keep water glints and shadows in
// step with the disk by reusing this direction (from the viewer to the sun).
export const duskSun=new T.Vector3(.1689558125,.2308989083,-.9581960277).normalize();

// A single seeded, repeatable noise tile supplies both the clouds and the
// crag/treeline detail. No imagery or network dependencies.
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
          vec3 horizon=mix(vec3(.38,.32,.455),vec3(1.,.443,.183),glow);
          vec3 middle=mix(vec3(.115,.179,.35),vec3(.29,.226,.378),glow);
          vec3 zenith=vec3(.012,.05,.148);
          col=mix(horizon,middle,smoothstep(.095,.356,y));
          col=mix(col,zenith,smoothstep(.247,.62,y));
          // Thin wisps sit higher than the heavier, purple-bottomed clouds.
          float under=smoothstep(.54,.707,mass);
          float rim=1.-smoothstep(.49,.60,mass);
          float facing=smoothstep(.19,.85,billow);
          float warmth=(1.-smoothstep(.20,.65,y))*(.54+.46*glow);
          vec3 pink=mix(vec3(.545,.216,.286),vec3(1.,.541,.27),glow*glow);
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
    `+output
  });
  // Rendering at the far depth keeps the expensive parts of the sky shader
  // behind the buildings and mountain geometry, including in mirror passes.
  const dome=new T.Mesh(new T.BoxGeometry(2,2,2),material);
  dome.frustumCulled=false;
  dome.renderOrder=11;
  return dome;
}

function landscape({noise,uniforms,random}){
  // Interpolate out from the exact board perimeter to a full circle. The
  // dense first rings cover the foothills. Angular seams share indices.
  const N=512,M=85;
  const positions=[],faces=[],saplings=[];
  const soft=(a,b,x)=>T.MathUtils.smoothstep(x,a,b);
  function height(x,z,dist){
    // Carry the stream across the edge of the board into the wooded valley.
    const up=z<0;
    const along=Math.abs(z)-225;
    const riverX=(up?-11:14)+Math.sin(along*.013)*(up?34:-37)+.084*along;
    const stream=along>-.1?Math.abs(x-riverX):1000;
    const bank=soft(19,52,stream);
    const valley=soft(24,220,stream);
    const a=noise(x/365+33.9,z/336-5);
    const b=noise(x/162-28,z/185+18);
    const c=noise(x/57,z/46-78);
    const angle=Math.atan2(x,-z);
    const foot=6+dist*(.037+.155*a+.078*b)+11*c;
    const close=foot*(.43+.57*valley)*soft(0,104,dist)*bank;
    const middle=dist*(.032+.052*a+.12*b+.023*c)*(.76+.24*valley);
    let u=x*.00195+12.91,v=z*.0022-4.71;
    let ridge=0,amp=.64;
    for(let k=0;k<6;k++){
      const h=1-Math.abs(2*noise(u,v)-1);
      ridge+=amp*h*h;
      const old=u;
      u=1.68*u-1.3*v+12.7; v=1.3*old+1.68*v+4.9;
      amp*=.46;
    }
    // Group crags into massifs with valleys between them. Peak elevations
    // vary around the horizon, with a pass above the central river.
    const spine=.5+.5*Math.cos(10*angle-2.27);
    const slope=.59+.34*spine+.145*Math.cos(4*angle+1.59)+.07*Math.sin(21*angle);
    const far=(.069+.235*ridge+.032*a)*slope*Math.min(2580,dist);
    let y=T.MathUtils.lerp(close,middle,soft(200,490,dist));
    y=T.MathUtils.lerp(y,far,soft(730,1380,dist));
    const urban=Math.max(Math.abs(x)/1420,-z/1300,z/1380);
    return T.MathUtils.lerp(-7,y-1.75-5*(1-bank),soft(.80,1.19,urban));
  }
  const directions=[];
  for(let i=0;i<N;i++){
    const q=i*4/N, a=q%1;
    const x=q<1?-300+600*a:q<2?300:q<3?300-600*a:-300;
    const z=q<1?-225:q<2?-225+450*a:q<3?225:225-450*a;
    const r=Math.hypot(x,z);
    directions.push([x,z,x/r,z/r]);
  }
  for(let j=0;j<=M;j++){
    const dist=2800*(j/M)**2.14+3*j;
    for(let i=0;i<N;i++){
      const [bx,bz,dx,dz]=directions[i];
      const x=bx+dx*dist,z=bz+dz*dist;
      const y=height(x,z,dist);
      positions.push(x,y,z);
      if(j>0){
        const k=(j-1)*N+i,r=(j-1)*N+(i+1)%N;
        faces.push(k,r,k+N,r,r+N,k+N);
      }
      if(dist>670&&dist<1530&&y>1&&
         random()<.26*(.35+noise(x*.023,z*.024))){
        const h=8+random()*14;
        saplings.push([x+random()*5-2.5,y-2.8,z+random()*6-3,h]);
      }
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));
  geo.setIndex(faces);
  geo.computeVertexNormals();
  const vertexShader=`
    varying vec3 svPosition;
    varying vec3 svNormal;
    varying float variation;
    void main(){
      #ifdef USE_INSTANCING
        svPosition=(instanceMatrix*vec4(position,1.)).xyz;
        svNormal=normalize(mat3(instanceMatrix)*normal);
        variation=instanceColor.r*.65+position.y*.35;
      #else
        svPosition=position;svNormal=normal;variation=0.;
      #endif
      gl_Position=projectionMatrix*viewMatrix*vec4(svPosition,1.);
    }`;
  function surface(isTrees){
    return new T.ShaderMaterial({
      uniforms,vertexShader,side:T.DoubleSide,
      fragmentShader:shared+`
        varying vec3 svNormal;
        varying float variation;
        void main(){
          vec3 P=svPosition;
          float dist=length(P-cameraPosition);
          vec3 normalV=normalize(svNormal);
          float lit=max(.0,dot(normalV,dusk?sunsetDirection:lightDir));
          float light=.47+.78*lit;
          vec3 col;
          `+(isTrees?`
            col=mix(vec3(.018,.068,.055),vec3(.144,.31,.092),variation)*light;
          `:`
            vec2 p=P.xz+P.y*vec2(.48,.63);
            float grass=fBm(p*.032);
            float stone=fBm(p*vec2(.126,.036));
            float slope=1.-max(0.,normalV.y);
            float snowline=P.y+62.*grass-185.*slope+stone*71.;
            float rock=smoothstep(.105,.5,slope+stone*.24+P.y*.00057);
            vec3 tree=mix(vec3(.028,.115,.086),vec3(.165,.284,.102),grass);
            vec3 meadow=mix(vec3(.14,.32,.08),vec3(.39,.54,.176),grass);
            vec3 forest=mix(meadow,tree,smoothstep(0.,82.,P.y+grass*38.));
            vec3 cliff=mix(vec3(.133,.175,.213),vec3(.47,.456,.385),stone);
            col=mix(forest,cliff,rock);
            col=mix(col,vec3(.887,.92,.976),smoothstep(405.,496.,snowline));
            col*=light*(.77+.42*grass);
            col=mix(vec3(.063,.384,.48),col,smoothstep(-4.4,-2.3,P.y));
          `)+`
          float mist=1.-exp(-dist*(.000355+.00014*exp(-max(0.,P.y)*.011)));
          vec3 air=mix(vec3(.44,.659,.833),haze,smoothstep(750.,3000.,dist));
          if(dusk){
            vec3 viewRay=normalize(P-cameraPosition);
            float facing=pow(max(.0,dot(viewRay,sunsetDirection)),6.);
            float crest=smoothstep(240.,620.,P.y);
            vec3 ambient=vec3(.188,.256,.464);
            // Warm, high-angle ridgelines above cool forest silhouettes.
            vec3 tint=ambient+vec3(.996,.378,.083)*lit*(.49+.81*crest);
            col*=tint;
            float valleyFog=exp(-max(P.y,0.)*.011);
            float hazeDepth=1.-exp(-dist*(.00025+.00052*valleyFog));
            vec3 duskAir=mix(vec3(.077,.114,.223),vec3(.326,.178,.228),facing);
            duskAir+=vec3(.34,.162,.061)*facing*valleyFog;
            col=mix(col,duskAir,hazeDepth);
            col+=vec3(.44,.182,.055)*pow(facing,8.)*smoothstep(580.,2600.,dist);
          }else{
            col=mix(col,air,mist);if(night)col*=vec3(.055,.074,.133);
          }
        `+output
    });
  }
  const ground=new T.Mesh(geo,surface(false));
  // A broken forest silhouette at the foot of the nearest ridge.
  const pine=new T.ConeGeometry(.225,1.,5,1,true);
  pine.translate(0,.5,0);
  const trees=new T.InstancedMesh(pine,surface(true),saplings.length);
  const tr=new T.Object3D(),tint=new T.Color();
  saplings.forEach(([x,y,z,h],i)=>{
    tr.position.set(x,y,z);
    tr.scale.set(h*(.7+.45*random()),h,h);
    tr.rotation.y=random()*6.28;tr.updateMatrix();
    trees.setMatrixAt(i,tr.matrix);
    trees.setColorAt(i,tint.setScalar(random()));
  });
  return [ground,trees];
}

export function makeSky(scene){
  const context=new T.Group();
  let uniforms;
  context.name='Silverville valley';
  context.visible=false;scene.add(context);
  return function updateSky(camera,isFlying,dusk=true,night=false,t=0){
    context.visible=Boolean(isFlying&&camera.isPerspectiveCamera);
    if(context.visible&&!context.children.length){
      const params=textures();
      uniforms=params.uniforms;
      context.add(skyDome(uniforms),...landscape(params));
    }
    if(uniforms){uniforms.dusk.value=Boolean(dusk);uniforms.night.value=night;uniforms.elapsed.value=t;}
  };
}


