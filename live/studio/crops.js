import * as T from 'three';

// Same millimetres, Y-up basis and palette as the standalone Live mesh.
// Add directly to the scene so crops remain visible outside fly mode.
export function installCrops(scene,farms=[]){
  for(const {name,positions,colors,indices} of farms){
    const geometry=new T.BufferGeometry();
    geometry.setAttribute('position',new T.Float32BufferAttribute(positions.map(v=>v*.001),3));
    geometry.setAttribute('color',new T.Float32BufferAttribute(colors.map(v=>(v/255)**2.2),3));
    geometry.setIndex(indices);
    const mesh=new T.Mesh(geometry,new T.MeshLambertMaterial({flatShading:true,vertexColors:true}));
    mesh.name=name;
    mesh.castShadow=mesh.receiveShadow=true;
    scene.add(mesh);
  }
}
