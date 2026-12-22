// The 348-address archive and the live edition share one immutable shell map.
// Opt in to the revised C3 site only in the integrated studio.
import {BufferGeometry, Float32BufferAttribute, Color} from 'three';

export function turn(x,y,{origin,world}){
  const d=world.a-origin.a,c=Math.cos(d),s=Math.sin(d);
  const u=x-origin.x,v=y-origin.y;
  return [world.x+c*u-s*v,world.y+s*u+c*v];
}

// The original source uses src/civic.js:133–139. The colour mask identifies
// the solid shell only. Include the unpainted windows and entrance as well.
export function prepareCivicGeometry(objects,batches,site){
  const city=objects.find(o=>o.kind===0&&o.street&&!o.glass&&o.name==='city');
  const {runs,triangles}=batches.city;
  const shell=runs.filter(row=>row[2]==='C3');
  const begin=shell[0][0],end=shell.at(-1)[0]+shell.at(-1)[1];
  if(begin!==288||end!==516||triangles!==2488||city.geo.index.count!==3*triangles||
    runs.some(([i,n,id])=>i<end&&i+n>begin&&id!=='C3'))throw Error('Audit the C3 shell mask');
  const index=city.geo.index.array;
  const ids=new Set(index.subarray(3*begin,3*end));
  if(ids.size!==476||index.some((v,i)=>(i<3*begin||i>=3*end)&&ids.has(v)))
    throw Error('The C3 facade shares vertices with another building');
  // Swap just this geometry. Preserve all UV, room, tint and finish buffers.
  const geometry=city.geo.clone(),p=geometry.attributes.position;
  for(const i of ids){
    const x=p.getX(i),y=-p.getZ(i);
    if(Math.hypot(x-site.origin.x,y-site.origin.y)>12)throw Error('C3 vertices outside their source lot');
    const [u,v]=turn(x,y,site);
    p.setXYZ(i,u,p.getY(i),-v);
  }
  geometry.computeBoundingBox();geometry.computeBoundingSphere();
  city.geo=geometry;

  // The Blender and paper editions use the same site. Keep the ground, fence
  // and plaza in the base pass even when architectural detail is switched off.
  addSiteGeometry(objects,site.objects,'Civic plaza • C3 courtyard');
}

export function addSiteGeometry(objects,items,title){
  const positions=[],colors=[],lights=[],indices=[];
  for(const {color,vertices,faces,name} of items){
    const c=new Color(color),offset=positions.length/3;
    for(const [x,y,z] of vertices){
      positions.push(x,z,-y);colors.push(c.r,c.g,c.b);lights.push(name.endsWith('Light')?1.2:0);
    }
    for(const [i,j,k] of faces)indices.push(offset+i,offset+j,offset+k);
  }
  const geo=new BufferGeometry();
  geo.setAttribute('position',new Float32BufferAttribute(positions,3));
  geo.setAttribute('color',new Float32BufferAttribute(colors,3));
  geo.setAttribute('lightSize',new Float32BufferAttribute(lights,1));
  geo.setIndex(indices);
  geo.computeBoundingBox();geo.computeBoundingSphere();
  objects.push({name:title,kind:0,geo});
}

// Each site occupies a contiguous set of vertices and triangles per cell and
// tier in live/detail/web.py. These offsets come from resolving sites/C3.npz
// against the audited manifest. The build verifies the complete source hash.
const siteRanges=[
  [10004,1680,15336,2664],
  [10834,4984,16828,8648],
  [7304,2824,12108,4776]
];

export function relocateDetailBatches(batches,site){
  for(const [level,[first,n,start,count]] of siteRanges.entries()){
    const batch=batches.find(b=>b.level===level&&b.gx===1&&b.gy===0);
    const g=batch.geometry,h=new BufferGeometry();
    const index=g.index.array;
    for(let i=0;i<index.length;i++){
      const selected=i>=start*3&&i<(start+count)*3;
      if(selected!==(index[i]>=first&&index[i]<first+n))throw Error('Detail site crosses another facade');
    }
    // Separate the moved components for distance culling. The neighbouring
    // city hall must not pull in 16,088 C3 detail faces when viewed up close.
    for(const [name,source] of Object.entries(g.attributes)){
      const {array,itemSize:w,normalized}=source;
      const a=first*w,b=(first+n)*w;
      const cut=new array.constructor(array.length-n*w);
      cut.set(array.subarray(0,a));cut.set(array.subarray(b),a);
      h.setAttribute(name,new source.constructor(array.slice(a,b),w,normalized));
      g.setAttribute(name,new source.constructor(cut,w,normalized));
    }
    const p=h.attributes.position;
    for(let i=0;i<p.count;i++){
      const [x,y]=turn(p.getX(i),-p.getZ(i),site);
      p.setXYZ(i,x,p.getY(i),-y);
    }
    const kept=new index.constructor(index.length-count*3);
    kept.set(index.subarray(0,start*3));kept.set(index.subarray((start+count)*3),start*3);
    for(let j=0;j<kept.length;j++)if(kept[j]>=first+n)kept[j]-=n;
    g.setIndex(new g.index.constructor(kept,1));
    h.setIndex(new g.index.constructor(index.slice(start*3,(start+count)*3).map(k=>k-first),1));
    for(const geometry of [g,h]){
      geometry.computeBoundingBox();geometry.computeBoundingSphere();
    }
    batch.faces-=count;
    batches.push({geometry:h,level,gx:Math.round(site.world.x/128),
      gy:Math.round(site.world.y/128),faces:count,site:'C3'});
  }
}
