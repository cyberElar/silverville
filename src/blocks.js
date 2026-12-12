import * as T from 'three';
import {buildHomes} from './homes.js';
import {buildCivic} from './civic.js';
import {buildEnergy} from './energy.js';
import {buildRoads} from './roads.js';
import {buildTerrain} from './terrain.js';

function roofShape(){
  const s=new T.Shape();
  s.moveTo(-.5,0); s.lineTo(.5,0);s.lineTo(0,1);s.closePath();
  return new T.ExtrudeGeometry(s,{depth:1,bevelEnabled:false}).translate(0,0,-.5);
}
export function makeModel(options={}){
  const world=new T.Group(), groups={}, rotors=[];
  const cube=new T.BoxGeometry(), ballGeo=new T.IcosahedronGeometry(1,0),roof=roofShape();
  const cylinders=new Map(),paint=new T.MeshLambertMaterial({flatShading:true});
  const up=new T.Vector3(0,1,0), tmp=new T.Object3D();
  let batch, parent, randomKey=471;
  const rand=()=>((randomKey=(Math.imul(randomKey,1664525)+1013904223)>>>0)/4294967296);
  function deposit(geo,c){
    tmp.updateMatrix();
    if(!batch.has(geo))batch.set(geo,[]);
    batch.get(geo).push([tmp.matrix.clone(),c]);
  }
  function add(geo,x,y,z,w,h,d,c,ry=0,rx=0,rz=0){
    tmp.position.set(x,y,z);tmp.scale.set(w,h,d);tmp.rotation.set(rx,ry,rz,'YXZ');
    deposit(geo,c);
  }
  function tube(t,b,s){
    let r=Math.max(t,b), k=[t/r,b/r,s].join(',');
    if(!cylinders.has(k))cylinders.set(k,new T.CylinderGeometry(t/r,b/r,1,s));
    return cylinders.get(k);
  }
  function cyl(x,y,z,t,b,h,c,s=12,rz=0,rx=0){
    let r=Math.max(t,b);
    add(tube(t,b,s),x,y,z,r,h,r,c,0,rx,rz)
  }
  function beam(a,b,r,c,s=8){
    let v=new T.Vector3(...a),w=new T.Vector3(...b);
    tmp.position.lerpVectors(v,w,.5);tmp.scale.set(r,v.distanceTo(w),r);
    tmp.quaternion.setFromUnitVectors(up,w.sub(v).normalize());
    deposit(tube(1,1,s),c);
  }
  function flush(){
    for(const [geometry,items] of batch){
      const mesh=new T.InstancedMesh(geometry,paint,items.length);
      const color=new T.Color();
      items.forEach(([m,c],i)=>{mesh.setMatrixAt(i,m);mesh.setColorAt(i,color.set(c))});
      mesh.castShadow=mesh.receiveShadow=true;mesh.computeBoundingSphere();
      parent.add(mesh);
    }
    batch=new Map();
  }
  function plot(id,fn){
    if(groups[id])throw Error('Duplicate '+id);
    batch=new Map();parent=groups[id]=new T.Group();
    parent.name=id;world.add(parent);fn();flush();
  }
  function rotor(x,y,z,fn){
    flush();let base=parent;
    parent=new T.Group();parent.position.set(x,y,z);base.add(parent);rotors.push(parent);
    fn();flush();parent=base;
  }
  const broad=['#5a9949','#71a943','#8dbd4a','#437f4e','#78ad44','#adc852','#50945e','#a9c946','#3f9471'];
  const conifer=['#2c765c','#38886a','#276950','#4e9864','#407e48','#2a7964','#61964d'];
  function tree(x,z,h,g=0,style=0){
    const pine=style===1,pal=pine?conifer:broad,c=pal[Math.floor(rand()*pal.length)];
    cyl(x,g+h*.205,z,.042*h,.052*h,.41*h,'#875e3d',5);
    if(pine){
      cyl(x,g+h*.48,z,0,h*.238,.58*h,c,7);
      cyl(x,g+h*.70,z,0,h*.19,.60*h,c,7);
    }else{
      let r=h*(.26+.075*rand());
      add(ballGeo,x,g+.64*h,z,r,h*.41,r,c,rand()*6,.2,.12);
      if(h>8.3)add(ballGeo,x+r*.54,g+.59*h,z+.14*r,r*.75,h*.27,r*.71,c,.3,.17);
    }
  }
  const api={box:(...a)=>add(cube,...a),ball:(...a)=>add(ballGeo,...a),gable:(...a)=>add(roof,...a),
    cyl,tree,rand,beam,plot,rotor,object(obj){parent.add(obj)}};
  const drawTree=options.treeFactory?.({add,deposit,api});
  if(options.collect||drawTree)api.tree=(x,z,h,g=0,style=0)=>{
    options.collect?.push([parent.name,x,z,h,g,style]);
    // Match the random stream of the lightweight canopy.
    rand();if(style!==1){rand();rand()}
    drawTree?.(x,z,h,g,style);
  };
  buildTerrain(api);
  const count=buildHomes(api);
  buildRoads(api);buildCivic(api);buildEnergy(api);
  return {world,groups,rotors,count};
}
