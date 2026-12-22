import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';

// Both views share the 1:2000 print-kit coordinate transform. The archived
// projection and picking code retain their original coordinates internally.
async function physicalAssets(board,atlas,parts) {
  const assembly=structuredClone(atlas);
  const items=new Map(assembly.blocks.map(b=>[b.id,b]));
  for(const row of parts.trim().split(/\r?\n/).slice(1)){
    const cols=row.split(','),id=cols[0],entry=items.get(id);
    if(entry)[entry.w,entry.d,entry.h]=cols.slice(4,7).map(x=>Number(x)/.9);
    if(/^U\d\d$/.test(id)){
      const index=Number(id.slice(1))-1;
      const x=420+(Number(cols[12])-380)/.9,y=297+(Number(cols[13])-285)/.9;
      assert(Math.hypot(x-assembly.stops[index][0],y-assembly.stops[index][1])<11);
      assembly.stops[index]=[x,y];
    }
  }
  assert.equal(assembly.blocks.length,348);
  assert.equal(items.get('C3').x,420+352/1.8);
  assert(Math.abs(items.get('C3').h*.9-3.8)<.0001);
  for(const key of ['drawing','landscape']){
    const re=new RegExp('(<img id="'+key+'"[^>]*?src=")data:image/[^"]+(")');
    assert(re.test(board),'Check atlas image '+key);
    const encoded=await readFile('assets/closeup/print-'+key+'.webp','base64');
    board=board.replace(re,(_,start,end)=>start+'data:image/webp;base64,'+encoded+end);
  }
  return {assembly,html:board};
}

// The original view uses a centred 1:1800 grid internally. Expose only
// 1:2000 coordinates and actual kit sizes to its HUD, list and CSV. Keep
// the projected view and picking geometry in the original coordinate system.
function printDimensions(source,parts,atlas){
  const ids=new Map([...atlas.blocks.filter(b=>!b.row),...atlas.strips].map(b=>[b.id,b]));
  const spec={};
  for(const line of parts.trim().split(/\r?\n/).slice(1)){
    const cols=line.split(',');
    const b=ids.get(cols[0]);
    if(!b)continue;
    const dims=cols.slice(4,7).map(Number);
    assert(dims.length===3&&dims.every(d=>Number.isFinite(d)&&d>0),b.id);
    assert(Math.abs((b.x-420)*.9+380-Number(cols[12]))<.001&&
           Math.abs((b.y-297)*.9+285-Number(cols[13]))<.001,'Rebuild print placement for '+b.id);
    spec[b.id]=dims;
  }
  assert.equal(Object.keys(spec).length,273);
  const precision=x=>Number(x.toFixed(5));
  for(const b of atlas.blocks.filter(b=>b.row))spec[b.id]=[b.w,b.d,b.h].map(d=>precision(d*.9));
  const api='const dimensions='+JSON.stringify(spec)+',mmX=b=>380+.9*(b.x-420),mmY=b=>285+.9*(b.y-297);';
  // The source archive is pinned by SHA-256 in civic-package.mjs. Fail if a
  // future export changes any of these readout hooks.
  for(const [from,to]of [
    ['Ji=i=>[i.w,i.d,i.h].join','Ji=i=>dimensions[i.id].join'],
    ['i.x.toFixed(1)','mmX(i).toFixed(1)'],['i.y.toFixed(1)','mmY(i).toFixed(1)'],
    ['u.x.toFixed(1)','mmX(u).toFixed(1)'],['u.y.toFixed(1)','mmY(u).toFixed(1)'],
    ['s.w,s.d,s.h,s.x.toFixed(2),s.y.toFixed(2),(s.x%420).toFixed(2),s.y.toFixed(2)',
     '...dimensions[s.id],mmX(s).toFixed(2),mmY(s).toFixed(2),(mmX(s)%380).toFixed(2),mmY(s).toFixed(2)'],
    ['+L.w+" mm"','+dimensions[L.id][0]+" mm"'],['+o.w+" mm','+dimensions[o.id][0]+" mm'],
    ['e*i.k<(i.width<480','e*i.k/.9<(i.width<480'],['style.width=t*i.k+"px"','style.width=t*i.k/.9+"px"']
  ]){
    assert(source.includes(from),'Review board dimensions hook '+from);
    source=source.replaceAll(from,to);
  }
  return api+source;
}

export async function revisedPaper(board,atlas){
  const parts=await readFile('output/Silverville-Ultra-Print/Parts.csv','utf8');
  const {assembly,html}=await physicalAssets(board,atlas,parts);
  board=html;
  const data=JSON.stringify(assembly).replaceAll('<','\\u003c');
  const mapFolder='output/Silverville-Ultra-Print/Maps/';
  const [banks,ground]=await Promise.all(['Banks_A2_x3.pdf','Ground.pdf'].map(async file=>{
    const bytes=await readFile(mapFolder+file);
    assert.equal(bytes.toString('ascii',0,5),'%PDF-');
    return bytes.toString('base64');
  }));
  const replace=(key,fn)=>{
    const pattern=new RegExp('(<script id="'+key+'"[^>]*>)([^<]+)(</script>)');
    assert(pattern.test(board));
    board=board.replace(pattern,(_,open,old,close)=>open+fn(old)+close);
  };
  replace('data',()=>data);
  const models=await readFile('assets/closeup/print-finish.gz','base64');
  replace('models',()=>models);
  replace('sheetA2',()=>banks);
  replace('sheetA4',()=>ground);
  const start=board.indexOf('<script>'),end=board.lastIndexOf('</script>');
  assert(start>0&&end>start);
  const original=printDimensions(board.slice(start+8,end),parts,atlas);
  const uses='for(let F of["park","bridge","rail"])';
  assert(original.includes(uses),'Check atlas assembly categories');
  const code=original.replace(uses,'for(let F of["park","bridge","rail","bus"])');
  board=board.slice(0,start)+'<script>'+code+board.slice(end);
  return board
    .replace('双 A2 底板</strong><span>840 × 594 mm','1∶2000 定位参考</strong><span>760 × 570 mm')
    .replaceAll('打印底图与图例','打印底图 · 1∶2000')
    .replace(/<div class="layout">[\s\S]*?(?=<button class="file" id="downloadMap")/,()=>
      '<p>打印版与参考模型使用相同位置。纸样已换算为 760 × 570 mm，请用 100% 实际大小单面彩印，先量 50 mm 标尺。</p>'+
      '<p>两岸分别制作时选三张 A2。第一张西岸，第二张东岸，第三张河面与岛。整板图供大幅面打印，两种方案任选一套。</p>')
    .replace('A2 定位底图 <span>2 页 PDF','沿岸裁切 <span>3 页 A2')
    .replace('A4 图例、下料表与标牌 <span>2 页 PDF','整板底图 <span>760 × 570 mm')
    .replace('["downloadMap","sheetA2","A2"],["downloadKey","sheetA4","Key"]',
             '["downloadMap","sheetA2","Banks_A2_x3"],["downloadKey","sheetA4","Ground-2000"]')
    .replace('搭建清单</h2>','主体尺寸 · 1∶2000</h2>')
    .replace('单位 mm。中心坐标从整板左上角量起。点击编号定位，联排同一排号可合切一条。',
      '主体尺寸按打印件换算。坐标从 760 × 570 mm 图幅左上角量起。装配件另见 Parts.csv。')
    .replace(/<p id="riverfront-guide">[^<]+<\/p>/,
      '<p id="riverfront-guide">C3 在医院以东，入口接支路 33。原址扩为市政广场。</p>')
    .replace('两张板沿长边拼合。坐标从整板左上角量起，向右为 X，向下为 Y。底图比例 1∶1800，楼体宽深和高度按手工材料简化。',
      '主体尺寸按打印件换算。坐标从 760 × 570 mm 图幅左上角量起。装配件另见 Parts.csv。');
}
