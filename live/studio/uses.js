import {BufferAttribute,BufferGeometry} from 'three';
import {prepareCivicGeometry,addSiteGeometry} from './civic.js';
import {relocateFacades} from './waterfront.js';

// Build a separate, position-only copy of registered shell faces.
// The optional C3 revision preserves material, colour, UV and lighting data.
export function assignBuildingUses(objects,model,table,batches) {
  // Apply the optional 1:2000 placement before sampling the outline mask.
  if(table.civic)prepareCivicGeometry(objects,batches,table.civic);
  const finish=model.waterfront?relocateFacades(objects,batches,model.waterfront):null;
  const lots=new Map(),sites=new Map(),faces=new Map(),ranges=new Map();
  const palette=new Map(table.categories.map(c=>[c.key,parseInt(c.color.slice(1),16)]));
  for(const b of table.blocks){
    const lookup=Number.isInteger(b.source)?lots:sites;
    const key=lookup===lots?b.source:b.id;
    if(!palette.has(b.key)||lookup.has(key))throw Error('Ambiguous studio category: '+b.id);
    lookup.set(key,b);
    faces.set(b.id,[]);
  }
  for(const b of model.study.homes){
    if(lots.get(b.index)?.id!==b.id)throw Error('Atlas and street address differ: '+b.id);
  }
  const found=new Set();
  let count=0;
  for(const item of objects){
    if(!item.street||item.glass||item.surface||item.kind!==0)continue;
    const batch=batches[item.name];
    if(!batch)continue;
    const {index,attributes}=item.geo;
    if(index.count!==batch.triangles*3||found.has(item.name))throw Error('Unexpected mesh: '+item.name);
    found.add(item.name);
    for(const [start,n,owner] of batch.runs){
      const b=typeof owner==='number'?lots.get(owner):sites.get(owner);
      if(!b)continue;
      const end=(start+n)*3;
      if(start<0||n<1||end>index.count)throw Error('Invalid building faces: '+item.name);
      faces.get(b.id).push([attributes.position.array,index.array,start*3,end]);
      count+=n*3;
    }
  }
  if(found.size!==Object.keys(batches).length)throw Error('Missing district batches');
  const positions=new Float32Array(count*3),colors=new Uint8Array(count*3);
  let i=0;
  // Contiguous groups let a filtered map draw just one category, while
  // entering the street for an address can pick out that single building.
  for(const [key,rgb]of palette){
    const start=i;
    for(const b of table.blocks){
      if(b.key!==key)continue;
      const first=i;
      for(const [points,index,begin,end] of faces.get(b.id)){
        for(let j=begin;j<end;j++,i++){
          const p=index[j]*3;
          positions[3*i]=points[p];positions[3*i+1]=points[p+1];positions[3*i+2]=points[p+2];
          colors[3*i]=rgb>>16;colors[3*i+1]=(rgb>>8)&255;colors[3*i+2]=rgb&255;
        }
      }
      if(first===i)throw Error('Missing shell: '+b.id);
      ranges.set('id:'+b.id,[first,i-first]);
    }
    if(i>start)ranges.set(key,[start,i-start]);
  }
  const geometry=new BufferGeometry();
  geometry.setAttribute('position',new BufferAttribute(positions,3));
  geometry.setAttribute('swatch',new BufferAttribute(colors,3,true));
  if(finish){
    finish();
    if(model.waterfront.objects?.length)
      addSiteGeometry(objects,model.waterfront.objects,'Waterfront • parcel paving');
  }
  return {geometry,ranges,count};
}
