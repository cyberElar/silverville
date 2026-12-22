import * as T from 'three';
import {initial,slots,valid,banks,island} from '../src/data.js';
import {makeModel} from '../src/blocks.js';
import {exportGLB} from '../src/glb.js';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
const layout=process.argv[2]?JSON.parse(readFileSync(process.argv[2])).ids:initial;
if(!valid(layout))throw Error('Invalid layout');
const collect=[];
const {world,groups}=makeModel({collect});
function move(groups,world){
  layout.forEach((name,i)=>groups[name].position.set(slots[i].x,0,slots[i].z));
  world.updateMatrixWorld(true);
}
move(groups,world);
const trees=collect.map(([name,x,z,...rest])=>[x+groups[name].position.x,z+groups[name].position.z,...rest]);
const meshes=[];
for(let group of world.children){
  const vertices=[],faces=[],colors=[];
  const transform=new T.Matrix4(),color=new T.Color(),point=new T.Vector3();
  group.traverse(m=>{
    if(!m.isMesh)return;
    const g=m.geometry, idx=g.index, p=g.attributes.position, vcount=idx?idx.count:p.count;
    for(let i=0;i<(m.isInstancedMesh?m.count:1);i++){
      if(m.isInstancedMesh){
        m.getMatrixAt(i,transform);transform.premultiply(m.matrixWorld);m.getColorAt(i,color);
      }else{transform.copy(m.matrixWorld);color.copy(m.material.color)}
      if(group.name==='river' && g.type==='BoxGeometry')continue;
      const hex=color.getHexString(),indices=new Map();
      for(let j=0;j<vcount;j+=3){
        const face=[];
        for(let k=0;k<3;k++){
          point.fromBufferAttribute(p,idx?idx.getX(j+k):j+k);
          const hash=point.toArray().map(v=>v.toFixed(5)).join('/');
          if(!indices.has(hash)){
            point.applyMatrix4(transform);
            indices.set(hash,vertices.length);
            vertices.push([point.x,-point.z,point.y].map(t=>+t.toFixed(5)));
          }
          face.push(indices.get(hash));
        }
        if(new Set(face).size<3)continue;
        faces.push(face);colors.push(hex);
      }
    }
  });
  meshes.push({name:group.name,vertices,faces,colors,center:[group.position.x,-group.position.z,0]})
}
mkdirSync('tmp',{recursive:true});
writeFileSync('tmp/geometry.json',JSON.stringify({meshes,trees,banks,island}));
const base=makeModel();move(base.groups,base.world);
writeFileSync('output/models/Silverville.glb',new Uint8Array(await exportGLB(base.world)));
console.log(meshes.length,'district pieces',trees.length,'trees',meshes.reduce((n,m)=>n+m.faces.length,0),'triangles before trees');
