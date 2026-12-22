import {BufferAttribute,BufferGeometry} from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

export function relocateEntranceLights(lights,moves){
  const source=lights.filter(l=>l[2]===3.44&&l[3]===161);
  // Resolve all original instances before moving any of them.
  const matched=moves.map(([x,z])=>{
    const found=source.filter(([u,v])=>Math.hypot(x-u,z-v)<.002);
    if(found.length!==1)throw Error('Ambiguous waterfront entry lamp');
    return found[0];
  });
  if(new Set(matched).size!==moves.length)throw Error('Duplicate waterfront lamp');
  matched.forEach((lamp,i)=>{lamp[0]=moves[i][2];lamp[1]=moves[i][3]});
}

// A cell can contain both sides of a parcel boundary. Split along the exact
// source triangles, keeping every UV, lamp, tint, finish and index winding.
function partition(g,runs,byLot){
  const points=g.attributes.position;
  const owner=new Int32Array(points.count).fill(-1);
  const index=g.index.array;
  const groups=new Map();
  let cursor=0;
  const keys=Object.keys(g.attributes);
  function segment(start,n,lot){
    if(!n)return;
    const first=start*3,last=(start+n)*3;
    if(first<0||last>index.length||n<=0)throw Error('Office mesh range outside cell');
    let group=groups.get(lot);
    if(!group){
      group={runs:[],v:0,f:0};groups.set(lot,group);
    }
    group.runs.push([first,last]);group.f+=n;
    for(let i=first;i<last;i++){
      const j=index[i];
      if(owner[j]===-1){owner[j]=lot;group.v++}
      if(owner[j]!==lot)throw Error('Shared vertex at office boundary');
    }
  }
  for(const [start,n,lot] of runs){
    if(!byLot.has(lot)||start<cursor)throw Error('Unknown or overlapping office ownership');
    segment(cursor,start-cursor,0);
    segment(start,n,lot);
    cursor=start+n;
  }
  segment(cursor,index.length/3-cursor,0);
  if(owner.includes(-1))throw Error('Unreferenced office mesh vertex');
  const lookup=new Uint32Array(points.count);
  for(const [lot,group] of groups){
    const h=new BufferGeometry();
    for(const [key,attr] of Object.entries(g.attributes)){
      const w=attr.itemSize;
      h.setAttribute(key,new BufferAttribute(new attr.array.constructor(group.v*w),w,attr.normalized));
    }
    let k=0;
    for(let i=0;i<owner.length;i++){
      if(owner[i]!==lot)continue;
      lookup[i]=k;
      for(const key of keys)h.attributes[key].copyAt(k,g.attributes[key],i);
      k++;
    }
    const out=group.v<65536?new Uint16Array(group.f*3):new Uint32Array(group.f*3);
    k=0;
    for(const [first,last]of group.runs)for(let i=first;i<last;i++)out[k++]=lookup[index[i]];
    h.setIndex(new BufferAttribute(out,1));
    group.geometry=h;
  }
  return groups;
}

function transform(p,i,move){
  // Source +Y is north. Three.js uses -Z for north, +Y for height.
  const x=p.getX(i)-move.old.x,y=-p.getZ(i)-move.old.y;
  const a=move.new.a-move.old.a,c=Math.cos(a),s=Math.sin(a);
  p.setX(i,move.new.x+x*c-y*s);p.setZ(i,-move.new.y-x*s-y*c);
}

function bounds(g){
  g.computeBoundingBox();g.computeBoundingSphere();
  return g;
}

function fuse(list){
  const geometry=list.length===1?list[0]:mergeGeometries(list);
  if(!geometry)throw Error('Office fragments have incompatible attributes');
  return bounds(geometry);
}

// During shell registration keep the original index order for the mask. Split
// afterwards to avoid giant bounding boxes across the abandoned and new lots.
export function relocateFacades(objects,batches,{moves,groups}){
  const byLot=new Map(moves.map(m=>[m.source,m]));
  const update=[];
  for(const [name,triangles,runs] of groups){
    const object=objects.find(o=>o.kind===0&&o.street&&!o.glass&&o.name===name);
    if(!object||object.geo.index.count!==triangles*3||batches[name]?.triangles!==triangles)
      throw Error('Review original urban mesh '+name);
    const g=object.geo.clone();
    const p=g.attributes.position,seen=new Int32Array(p.count);
    const ix=g.index.array;
    for(const [begin,n,lot] of runs){
      const move=byLot.get(lot);
      if(!move)throw Error('No waterfront target for '+lot);
      for(let i=3*begin;i<3*(begin+n);i++){
        const v=ix[i];
        if(seen[v]===lot)continue;
        if(seen[v])throw Error('Mismatched office vertex ownership');
        seen[v]=lot;
        transform(p,v,move);
      }
    }
    for(const [begin,n,lot]of batches[name].runs){
      if(!byLot.has(lot))continue;
      for(let i=begin*3;i<(begin+n)*3;i++)if(seen[ix[i]]!==lot)
        throw Error('Outline detached from its office facade');
    }
    object.geo=g;
    update.push({object,runs});
  }
  return ()=>{
    const fragments=new Map();
    for(const {object,runs} of update){
      const groups=partition(object.geo,runs,byLot);
      const keep=groups.get(0);
      if(keep)object.geo=bounds(keep.geometry);
      else objects.splice(objects.indexOf(object),1);
      for(const [lot,group] of groups){
        if(!lot)continue;
        if(!fragments.has(lot))fragments.set(lot,{object,list:[]});
        fragments.get(lot).list.push(group.geometry);
      }
    }
    if(fragments.size!==moves.length)throw Error('Missing office facade');
    for(const [lot,{object,list}]of fragments){
      const parcel=byLot.get(lot).id;
      objects.push({...object,name:'Waterfront | '+parcel,parcel,geo:fuse(list)});
    }
  };
}

export function relocateOfficeDetails(batches,{moves,rows}){
  const byLot=new Map(moves.map(m=>[m.source,m]));
  const changes=new Map(),fragments=new Map();
  for(const [level,x,y,first,n,start,count,lot] of rows){
    const batch=batches.find(b=>b.level===level&&b.gx===x&&b.gy===y&&!b.site);
    if(!batch)throw Error('Missing source detail cell');
    const array=batch.geometry.index.array;
    for(let j=start*3;j<(start+count)*3;j++){
      if(array[j]<first||array[j]>=first+n)throw Error('Foreign detail vertices');
    }
    if(!changes.has(batch))changes.set(batch,[]);
    changes.get(batch).push([start,count,lot]);
  }
  for(const [batch,runs]of changes){
    const groups=partition(batch.geometry,runs,byLot);
    const keep=groups.get(0);
    if(keep){
      batch.geometry=bounds(keep.geometry);
      batch.faces=keep.f;
    }else batches.splice(batches.indexOf(batch),1);
    for(const [lot,group]of groups){
      if(!lot)continue;
      const move=byLot.get(lot),key=lot+':'+batch.level;
      const p=group.geometry.attributes.position;
      for(let i=0;i<p.count;i++)transform(p,i,move);
      if(!fragments.has(key))fragments.set(key,{list:[],level:batch.level,move});
      fragments.get(key).list.push(group.geometry);
    }
  }
  if(fragments.size!==moves.length*3)throw Error('Missing office detail tier');
  for(const {list,level,move}of fragments.values()){
    const geometry=fuse(list);
    batches.push({geometry,level,gx:Math.round(move.new.x/128),gy:Math.round(move.new.y/128),
      site:move.id,faces:geometry.index.count/3});
  }
}
