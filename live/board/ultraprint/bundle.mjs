import {build} from 'esbuild'
import {readFile,writeFile} from 'node:fs/promises'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'

const src=fileURLToPath(new URL('.',import.meta.url))
const out='output/Silverville-Ultra-Print'
const temp='tmp/scratch/ultraprint'
const read=f=>readFile(f,'utf8')
const data=JSON.parse(await read(join(temp,'view.json')))
const input=JSON.parse(await read(join(out,'Checks.json')))
data.offices=input.waterfront.office
assert.equal(Object.keys(data.offices).length,16)
data.nodes=JSON.parse(await read(join(temp,'junctions.json')))
data.tiles=JSON.parse(await read(join(temp,'tiles.json')))
data.contacts=JSON.parse(await read(join(temp,'contact.json')))
assert.equal(data.tiles.length,48)
data.map=await readFile(join(out,'Maps/Ground.png'),'base64')
data.docs={}
for(const id of ['Banks_A2_x3.pdf','Board_A2_x2.pdf','Junctions.csv']){
  data.docs[id]=await readFile(join(out,'Maps',id),'base64')
}
assert.equal(data.rows.length,input.totalPieces)
assert.equal(data.nodes.length,116)
assert.equal(data.rows.reduce((acc,r)=>acc+r.units,0),600)
assert.deepEqual(data.rows.find(r=>r.id==='C3').dims,[7.2,7.2,3.8])
assert.equal(data.rows.filter(r=>r.pier).length,30)
for(const r of data.rows){
  assert(data.meshes[r.id].length&&data.files[r.id].stl&&data.files[r.id]['3mf'])
}
const result=await build({entryPoints:[join(src,'viewer.js')],bundle:true,minify:true,write:false,
  format:'iife',target:'es2020',legalComments:'none'})
const license=await read('node_modules/three/LICENSE')
const html=(await read(join(src,'index.html')))
  .replace('__PAYLOAD__',()=>JSON.stringify(data).replaceAll('<','\\u003c'))
  .replace('/* SCRIPT */',()=>result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
  .replace('</html>',()=>'<!-- Three.js\n'+license+'--></html>')
assert(!html.includes('__PAYLOAD__'))
await writeFile(join(out,'Silverville-Print-Studio.html'),html)
console.log('Offline print studio',data.rows.length,'parts,',data.nodes.length,'junctions,',Buffer.byteLength(html),'bytes')
