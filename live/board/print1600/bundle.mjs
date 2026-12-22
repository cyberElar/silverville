// Run from the repository root after producing the 1:1600 solids and maps.
import {build} from 'esbuild'
import {readFile,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {gunzipSync} from 'node:zlib'

const root=fileURLToPath(new URL('.',import.meta.url))
const out='output/Silverville-Print-1600'
const input='tmp/scratch/print1600'
const data=JSON.parse(await readFile(join(input,'view.json'),'utf8'))
const {rows,files,meshes,palette}=data
const byID=new Map(rows.map(r=>[r.id,r]))
assert.equal(rows.length,337)
assert.equal(byID.size,337)
assert.equal(rows.reduce((n,r)=>n+r.units,0),600)
assert.equal(rows.filter(r=>r.pier).length,15)
assert.equal(rows.filter(r=>r.roadPier).length,8)
assert.equal(rows.filter(r=>r.railDeck).length,5)
assert.equal(rows.filter(r=>r.group==='Buildings'||r.group==='Houses').length,273)
assert.deepEqual(rows.filter(r=>r.side==='合板').map(r=>r.id).sort(),['B2','P1-A','P1-B','P1-C'])
const addresses=new Set()
for(const r of rows){
  assert(['上游','下游','合板'].includes(r.side),r.id)
  assert([r.x,r.y,r.angle,r.elevation,...r.dims].every(Number.isFinite),r.id)
  assert(r.x>=0&&r.x<=760&&r.y>=0&&r.y<=570&&r.dims.length===3&&r.dims.every(d=>d>0),r.id)
  if(r.group==='Buildings'||r.group==='Houses'){
    for(const address of r.members||[r.id]){
      assert(!addresses.has(address),address)
      addresses.add(address)
    }
  }
  if(r.railDeck)assert(r.supports?.length&&r.supports.every(n=>byID.get('T6P'+String(n).padStart(2,'0'))?.pier===n),r.id)
  assert(meshes[r.id]?.length&&files[r.id]?.stl&&files[r.id]['3mf'],r.id)
  assert.equal(Buffer.from(files[r.id]['3mf'],'base64').toString('ascii',0,2),'PK')
  const stl=Buffer.from(files[r.id].stl,'base64')
  assert.equal(stl.length,84+50*stl.readUInt32LE(80))
  for(const {shade,xyz,tri}of meshes[r.id]){
    assert(palette[shade]&&r.shades.includes(shade),r.id)
    const vertices=Buffer.from(xyz,'base64'),indices=Buffer.from(tri,'base64')
    assert(vertices.length%12===0&&indices.length%6===0&&indices.length>0,r.id)
    for(let i=0;i<indices.length;i+=2)assert(indices.readUInt16LE(i)<vertices.length/12,r.id)
  }
}
assert.equal(addresses.size,348)
// Optional handoff diagram for locating very small parts on a supplier's
// unsorted tray photograph. Spare copies are not extra buildings or tasks.
const trayList=await readFile(join(out,'Bambu-Items.csv'),'utf8').catch(e=>{
  if(e.code!=='ENOENT')throw e
  return null
})
if(trayList){
  const primary=new Set(),spares=[]
  for(const line of trayList.trim().split(/\r?\n/).slice(1)){
    const fields=line.split(',')
    assert.equal(fields.length,14,'Review the 1:1600 inventory column format')
    const id=fields[2],source=fields[5]||id,part=byID.get(source)
    assert(part&&part.job===Number(fields[0])&&part.plate===fields[1],id)
    const x=Number(fields[11]),y=Number(fields[12])
    assert(part.dims.every((d,i)=>Math.abs(d-Number(fields[8+i]))<.001))
    if(fields[5]){
      assert(id.startsWith('Spare_'))
      spares.push({source,id,x,y})
    }else{
      assert(Math.hypot(part.bedX-x,part.bedY-y)<.001,id)
      primary.add(id)
    }
  }
  assert.equal(primary.size,rows.length);assert.equal(spares.length,28)
  data.spares=spares
}
assert.equal(Object.keys(data.contacts).length,47)
for(const [id,points]of Object.entries(data.contacts)){
  assert.equal(byID.get(id).elevation,0,id)
  assert(points.length&&points.every(([x,y])=>x>=0&&x<=760&&y>=0&&y<=570),id)
}
for(const r of rows.filter(r=>r.pier||r.railDeck||r.deck==='upper')){
  if(r.pier)assert.equal(r.dims[2],9)
  else if(r.railDeck){
    // The blue noise screens project above the railhead on three beams.
    const rail=Buffer.from(meshes[r.id].find(g=>g.shade==='Slate').xyz,'base64')
    let highest=0
    for(let j=8;j<rail.length;j+=12)highest=Math.max(highest,rail.readFloatLE(j))
    assert(Math.abs(r.elevation+highest-11.05)<.0001,r.id)
  }else assert(Math.abs(r.elevation+r.dims[2]-6.75)<.0001,r.id)
}
// The removable paper island is part of the ground, not a 338th print.
// Reuse the same three witness points as assembly.py to register its outline.
const archive=gunzipSync(await readFile('assets/closeup/studio-board.gz')).toString('utf8')
const atlas=JSON.parse(archive.match(/<script id="data"[^>]*>([^<]+)/)[1])
const island=atlas.zones.find(b=>b.id==='P1').lines[0]
const start=byID.get('P1-A'),old=start.sourcePose,turn=start.angle-old.angle
const c=1.25*Math.cos(turn),s=1.25*Math.sin(turn)
const fit=(x,y)=>[start.x+(x-old.x)*c+(y-old.y)*s,start.y-(x-old.x)*s+(y-old.y)*c]
for(const id of ['P1-B','P1-C']){
  const r=byID.get(id),[x,y]=fit(r.sourcePose.x,r.sourcePose.y)
  assert(Math.hypot(x-r.x,y-r.y)<.00005)
}
data.island=island.map(([x,y])=>fit(380+.9*(x-420),285+.9*(y-297)))
data.map=await readFile(join(out,'Maps/Ground.png'),'base64')
data.studies={}
for(const key of ['Mobility','Energy']){
  const src=await readFile(join(out,'Planning',key+'.html'),'utf8')
  if(key==='Mobility')assert(src.includes(data.map),'Run mobility.py after the final paper export')
  assert(!/<script[^>]+src=|<link[^>]*https?:/i.test(src))
  data.studies[key]=src.replace(data.map,'__STUDY_GROUND__')
}
for(const source of [data.terrain,data.map]){
  const png=Buffer.from(source,'base64')
  assert.equal(png.toString('ascii',1,4),'PNG')
  assert(Math.abs(png.readUInt32BE(16)/png.readUInt32BE(20)-760/570)<.002)
}
data.docs={}
for(const name of ['Banks_A2_x3.pdf','Board_A2_x2.pdf']){
  const pdf=await readFile(join(out,'Maps',name))
  assert.equal(pdf.toString('ascii',0,5),'%PDF-')
  data.docs[name]=pdf.toString('base64')
}
const result=await build({entryPoints:[join(root,'viewer.js')],bundle:true,write:false,minify:true,
  format:'iife',target:'es2020',legalComments:'none'})
const license=await readFile('node_modules/three/LICENSE','utf8')
const html=(await readFile(join(root,'index.html'),'utf8'))
  .replace('__PAYLOAD__',()=>JSON.stringify(data).replaceAll('<','\\u003c'))
  .replace('/* SCRIPT */',()=>result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
  .replace('</html>',()=>'<!-- Three.js\n'+license+'-->\n</html>')
assert(!html.includes('__PAYLOAD__')&&!/<script[^>]+src=|<link[^>]*https?:/i.test(html))
const target=join(out,'Silverville-Print-1600.html')
await writeFile(target,html)
console.log(target,'•',rows.length,'parts /',addresses.size,'addresses /',Buffer.byteLength(html),'bytes')
