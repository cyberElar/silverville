import * as T from 'three';

// One transparent spray of real-sized leaves is instanced on many different
// three-dimensional branches. The mask also cuts out the directional shadow.
function spray(rng,pine=false){
  const canvas=document.createElement('canvas');
  canvas.width=canvas.height=512;
  const ctx=canvas.getContext('2d');
  ctx.lineCap='round';
  function shoot(x,y,angle,length,depth){
    const a=angle+.22*(rng()-.5);
    const u=x+Math.sin(a)*length,v=y-Math.cos(a)*length;
    ctx.strokeStyle=depth>1?'#6d5844':'#8e8355';
    ctx.lineWidth=depth*depth*.31+.8;
    ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke();
    if(depth>0){
      for(let j=0;j<4;j++){
        const t=.36+j*.21;
        const turn=(j%2?1:-1)*(.5+rng()*.67);
        shoot(x+t*(u-x),y+t*(v-y),a+turn,length*(.56+rng()*.23),depth-1);
      }
    }
    if(depth>1)return;
    const count=pine?19:9;
    for(let i=0;i<count;i++){
      const t=(i+1)/count, sign=i%2?1:-1;
      const s=pine?2+rng()*2:5+rng()*7;
      ctx.save();
      ctx.translate(x+(u-x)*t,y+(v-y)*t);
      ctx.rotate(a+sign*(.26+rng()*1.26));
      const val=Math.floor(114+rng()*141);
      ctx.fillStyle='rgb('+val+','+Math.min(val+10,255)+','+Math.round(val*.85)+')';
      ctx.beginPath();
      ctx.ellipse(0,pine?-s*2.8:-s, s*.77,pine?s*3.3:1.6*s,0,0,Math.PI*2);
      ctx.fill();
      ctx.restore();
    }
  }
  for(let i=0;i<7;i++)shoot(256,503,(i-3)*.237,116+rng()*29,3);
  const texture=new T.CanvasTexture(canvas);
  texture.colorSpace=T.SRGBColorSpace;
  return texture;
}

function crown(rng,pine){
  const xyz=[],uv=[],shades=[],index=[];
  const branches=pine?28:21;
  for(let i=0;i<branches;i++){
    const f=i/(branches-1),a=i*2.39996+rng()*.31;
    const radius=pine?.26*(1-f*.77):.286*Math.sqrt(1-(f-.38)**2*1.8);
    const s=Math.sin(a),c=Math.cos(a);
    const centerY=(pine?.19:.29)+f*(pine?.69:.47);
    const rise=pine?.036+f*.085:.12+.126*rng();
    const w=(pine?.135:.162)*(.7+.45*rng())*(1-f*.28);
    for(let j=0;j<2;j++){
      const q=xyz.length/3;
      // Two inclined sprays per branch retain volume from above and below.
      const roll=(j===0?.22:1.24)+rng()*.73;
      for(const [t,side] of [[0,-1],[0,1],[1,1],[1,-1]]){
        const l=radius*(.17+.97*t),k=side*w*Math.cos(roll);
        xyz.push(s*l+c*k,centerY+t*rise+side*w*Math.sin(roll),c*l-s*k);
        uv.push(.5+.5*side,t);
        const light=.65+f*.26+t*.17;
        shades.push(light,light,light);
      }
      index.push(q,q+1,q+2,q,q+2,q+3);
    }
  }
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(xyz,3));
  g.setAttribute('color',new T.Float32BufferAttribute(shades,3));
  g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
  g.setIndex(index);g.computeVertexNormals();
  return g;
}

export function grove(scene,trees){
  let seed=589321;
  const rng=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  const t=new T.Object3D();
  function plant(geo,mat,rows,bark=false){
    const mesh=new T.InstancedMesh(geo,mat,rows.length);
    rows.forEach(([x,z,h,a,color],i)=>{
      t.position.set(x,.015,z);t.scale.setScalar(h);t.rotation.y=a;t.updateMatrix();
      mesh.setMatrixAt(i,t.matrix);
      if(!bark)mesh.setColorAt(i,new T.Color(color));
    });
    mesh.name=bark?'Street trunks':'Street canopy';
    mesh.castShadow=mesh.receiveShadow=true;
    mesh.computeBoundingSphere();
    scene.add(mesh);
  }
  const stems=new T.CylinderGeometry(.008,.025,.78,7);
  stems.translate(0,.39,0);
  const trunk=new T.MeshLambertMaterial({color:0x624638});
  for(const pine of [false,true]){
    const palette=pine?[0x3e614d,0x506e49,0x42684e]:
      [0x678441,0x657c3f,0x547742,0x818c3a,0x606e32,0x48784a];
    const rows=trees.filter(p=>(p[3]===1)===pine)
      .map(([x,y,h])=>[x,-y,h,rng()*6.283,palette[Math.floor(rng()*palette.length)]]);
    if(!rows.length)continue;
    plant(stems,trunk,rows,true);
    const leaves=new T.MeshLambertMaterial({map:spray(rng,pine),alphaTest:.31,
      side:T.DoubleSide,vertexColors:true});
    plant(crown(rng,pine),leaves,rows);
  }
}
