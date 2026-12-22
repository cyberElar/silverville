import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {readModels} from '../webmotion.js';
import {landSurvey} from '../firstperson.js';
import {readDetails} from './detail.js';
import {assignBuildingUses} from './uses.js';
import {civicProject,civicSources,sha} from './civic-package.mjs';
import {turn} from './civic.js';
import {revisedPaper} from './civic-paper.mjs';

const read=path=>readFileSync(new URL('../../'+path,import.meta.url));
const inflate=name=>gunzipSync(read('assets/closeup/'+name+'.gz'));
const unpack=bytes=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
const content=(html,id)=>html.match(new RegExp('<script id="'+id+'"[^>]*>([^<]+)'))[1];
const routes=gunzipSync(Buffer.from(content(read('output/live/Silverville-Live.html').toString(),'routes'),'base64'));
const board=inflate('studio-board').toString(),district=inflate('district');
const atlas=JSON.parse(content(board,'data')),raw=inflate('studio-detail');
const source=await civicSources();
const project=civicProject({routes,district,raw,board,atlas,...source});
const model=JSON.parse(project.routes),{world,origin}=project.civic;

test('C3 separates working gate and plaza without renumbering homes',()=>{
  const prior=JSON.parse(routes);
  assert.deepEqual(model.study.homes,prior.study.homes);
  for(const {index}of model.study.homes)assert.deepEqual(model.lots[index],prior.lots[index]);
  assert.equal(model.study.homes.reduce((s,h)=>s+h.units,0),600);
  assert.equal(model.trees.length,prior.trees.length-2);
  const marker=model.study.sites.find(s=>s.id==='C3');
  assert.deepEqual([marker.x,marker.y,marker.a,marker.tile],[352,-63.2,-1.66822,'B3']);
  const {x,y,a}=atlas.blocks.find(s=>s.id==='C3');
  assert(Math.abs((x-420)*.9+380-556)<.0001&&Math.abs((y-297)*.9+285-340)<.0001);
  assert.equal(a,world.a);
  const survey=landSurvey(model);
  const floor=({x,y,a},u,v)=>survey.floor(x+Math.cos(a)*u-Math.sin(a)*v,y+Math.sin(a)*u+Math.cos(a)*v);
  assert.equal(floor(world,0,0),null);
  assert.equal(floor(world,7,-16.5),null);
  for(const u of [-4.12,.35])for(let v=-22;v<=-11;v+=.25)assert.notEqual(floor(world,u,v),null);
  for(let v=-7;v<=7;v+=.25)assert.notEqual(floor(origin,0,v),null);
  for(const tag of ['C1','C2']){
    const m=model.study.sites.find(s=>s.id===tag);
    assert.equal(survey.floor(m.x,m.y),null);
  }
});

test('Only the 228 C3 primary triangles move and their outline follows',()=>{
  const districtMeshes=readModels(unpack(district)),city=districtMeshes.find(q=>q.name==='city');
  const {batches}=JSON.parse(inflate('use-faces.json'));
  const old=city.geo;
  const {geometry,ranges}=assignBuildingUses(districtMeshes,model,{...atlas,civic:project.civic},batches);
  assert.deepEqual(city.geo.index.array,old.index.array);
  for(const [key,attribute] of Object.entries(old.attributes)){
    if(key!=='position')assert.deepEqual(city.geo.attributes[key].array,attribute.array);
  }
  const selected=new Set(old.index.array.slice(288*3,516*3));
  const p=city.geo.attributes.position,o=old.attributes.position;
  for(let i=0;i<o.count;i++){
    const target=selected.has(i)?turn(o.getX(i),-o.getZ(i),project.civic):[o.getX(i),-o.getZ(i)];
    assert(Math.hypot(p.getX(i)-target[0],-p.getZ(i)-target[1])<.00005);
    assert.equal(p.getY(i),o.getY(i));
  }
  const [start,n]=ranges.get('id:C3'),mask=geometry.attributes.position;
  assert(n>0);
  for(let i=start;i<start+n;i++)assert(Math.hypot(mask.getX(i)-world.x,-mask.getZ(i)-world.y)<12);
  const plaza=districtMeshes.find(q=>q.name==='Civic plaza • C3 courtyard');
  assert.equal(plaza.geo.index.count,project.civic.objects.reduce((a,b)=>a+b.faces.length*3,0));
});

test('All 16,088 close-up triangles relocate into separate LOD batches',()=>{
  const detail=gunzipSync(project.detail);
  const doc=JSON.parse(detail.toString('utf8',4,4+detail.readUInt32LE(0)));
  assert.equal(doc.routes,sha(project.routes));
  assert.equal(doc.sourceRoutes,sha(routes));
  const {batches,stats}=readDetails(unpack(detail));
  const moved=batches.filter(b=>b.site==='C3');
  assert.deepEqual(moved.map(b=>b.faces),[2664,8648,4776]);
  assert.equal(batches.reduce((n,b)=>n+b.faces,0),stats.triangles);
  assert.equal(batches.reduce((n,b)=>n+b.geometry.attributes.position.count,0),stats.vertices);
  for(const {geometry:g} of moved){
    const p=g.attributes.position;
    assert(g.index.array.every(k=>k>=0&&k<p.count));
    for(let i=0;i<p.count;i++)assert(Math.hypot(p.getX(i)-world.x,-p.getZ(i)-world.y)<12);
  }
});

test('The embedded guide uses the physical PDFs, C3 coordinates and moved finish mesh',async()=>{
  const paper=await revisedPaper(board,atlas);
  assert.equal(JSON.parse(content(paper,'data')).blocks.length,348);
  for(const [tag,name]of [['sheetA2','Banks_A2_x3'],['sheetA4','Ground']]){
    assert(Buffer.from(content(paper,tag),'base64').equals(read('output/Silverville-Ultra-Print/Maps/'+name+'.pdf')));
  }
  const items=readModels(unpack(gunzipSync(Buffer.from(content(paper,'models'),'base64'))));
  const p=items.find(o=>o.name.startsWith('C3 ')).geo.attributes.position;
  assert.equal(new Set(items.map(o=>o.printID)).size,356);
  assert.equal(items.filter(o=>o.name.startsWith('@rail ')).length,39);
  assert.equal(items.filter(o=>o.name.startsWith('@bridge ')).length,20);
  assert.equal(items.filter(o=>o.name.startsWith('@bus ')).length,20);
  assert.equal(items.filter(o=>o.name.startsWith('@park ')).length,4);
  assert.equal(items.filter(o=>!o.name.startsWith('@')).length,348);
  assert.equal(new Set(items.filter(o=>!o.name.startsWith('@')).map(o=>o.printID)).size,273);
  for(const move of source.waterfront.moves.filter(m=>m.id.startsWith('O'))){
    const office=items.find(o=>o.printID===move.id);
    assert(office,move.id);
    const {x,y,a}=move.new,c=Math.cos(a),s=Math.sin(a);
    const p=office.geo.attributes.position;
    const u=[],v=[];
    for(let i=0;i<p.count;i++){
      const dx=p.getX(i)*1.8-x,dy=46.8-p.getZ(i)*1.8-y;
      u.push(dx*c+dy*s);v.push(dy*c-dx*s);
    }
    for(const [row,r]of [[u,10.8],[v,9]]){
      assert(Math.abs(Math.min(...row)+r)<.003&&Math.abs(Math.max(...row)-r)<.003,
        'Regenerate print-finish.gz for '+move.id);
    }
  }
  assert.equal((paper.match(/src="data:image\/webp;base64,/g)||[]).length,2);
  assert(Math.abs(Math.max(...Array.from({length:p.count},(_,i)=>p.getY(i)))*.9-3.8)<.001);
  for(let i=0;i<p.count;i++){
    assert(Math.hypot(p.getX(i)*1.8-world.x,46.8-p.getZ(i)*1.8-world.y)<12);
  }
});
