// Offline interaction regression, optionally run against a copy extracted from the workshop archive.
const fs=require('node:fs'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url')
const {chromium}=require('playwright')
const shots='tmp/scratch/print1600/web-release/'
fs.mkdirSync(shots,{recursive:true})
const root='output/Silverville-Print-1600/'
const rows=JSON.parse(fs.readFileSync('tmp/scratch/print1600/rows.json','utf8'))
const file=pathToFileURL(process.argv[2] || root+'Silverville-Print-1600.html').href
async function run(){
 const browser=await chromium.launch({headless:true,args:['--enable-gpu','--ignore-gpu-blocklist','--use-angle=d3d11','--enable-unsafe-swiftshader']})
 const page=await browser.newPage({offline:true,viewport:{width:1300,height:840}})
 page.setDefaultTimeout(10000)
 page.setDefaultNavigationTimeout(60000)
 const errors=[]
 page.on('pageerror',e=>{errors.push(e);console.log('PAGEERROR',e.message.slice(0,250))})
 page.on('request',r=>{if(r.url().startsWith('http'))errors.push(r.url())})
 page.on('console',msg=>{if(msg.type()==='error'){errors.push(msg.text());console.log('CONSOLE',msg.text().slice(0,200))}})
 const snap=async(name,wait=150)=>{await page.waitForTimeout(wait);await page.screenshot({path:shots+name+'.png'});console.log(name,await page.locator('#title').textContent())}
 const click=s=>page.locator(s).click(),mode=name=>click('[data-mode="'+name+'"]'),search=t=>page.locator('#query').fill(t)
 const press=async(s)=>page.locator(s).getAttribute('aria-pressed')
 const count=async()=>page.locator('#list .item').count()
 const load=async()=>{await page.waitForSelector('#loading',{state:'hidden',timeout:30000});assert(await page.locator('#fallback').isHidden())}
 const select=async id=>click('#list [data-id="'+id+'"] .item')
 const download=async(s,src)=>{
   const action=page.waitForEvent('download')
   await click(s);const result=await action
   const data=fs.readFileSync(await result.path())
   if(src)assert(data.equals(fs.readFileSync(root+src)),src+' mismatch')
   return data
 }
 const fit=async()=>{
   const rects=await page.evaluate(()=>Object.fromEntries(['header','main','article','aside','footer','#viewport','.controls','.tools','#modes','#assemblyBar'].map(k=>{
     const el=document.querySelector(k),b=el.getBoundingClientRect()
     return [k,[b.x,b.y,b.right,b.bottom,el.scrollWidth,el.clientWidth]]
   })))
   const {width,height}=page.viewportSize()
   for(const [name,[x,y,right,bottom,sw,cw]]of Object.entries(rects)){
     assert(x>=-1&&right<=width+1&&bottom<=height+1&&sw<=cw+2,name+JSON.stringify(rects))
   }
   if(rects['#assemblyBar'][2])assert(rects['#assemblyBar'][2]<rects['.controls'][0],JSON.stringify(rects))
 }
 try{
   await page.goto(file);await load();assert.equal(await count(),337);await snap('board');await fit()
   await click('#top');await snap('top')
   await click('[data-side="合板"]');assert.equal(await count(),4);await snap('join')
   await select('B2');await snap('office')
   await mode('single');await snap('part')
   {
     await click('#onTray')
     await snap('tray03')
     let total=0,spares=0
     for(let i=1;i<=11;i++){
       await page.locator('#trayNo').selectOption(String(i))
       total+=await page.locator('#trayGrid button').count()
       spares+=await page.locator('#trayGrid .spare').count()
       if([1,4,8,10].includes(i))await snap('tray'+i)
     }
     assert.equal(total,365);assert.equal(spares,28)
     await click('#trayGrid .spare >> nth=0');assert(await page.locator('#markTray').isHidden())
     await page.locator('#trayNo').selectOption('3');await click('[data-tray-part=B2]')
     await click('#markTray');assert.equal(await press('#markTray'),'true')
     await click('#markTray');assert.equal(await press('#markTray'),'false')
     await click('#findTray');await mode('single')
   }
   await download('#primary','Single_3MF/A_Buildings/B2.3mf')
   await download('#secondary','Single_STL/A_Buildings/B2.stl')
   await click('#check');assert.equal(await press('#check'),'true')
   await click('#lang');assert((await page.locator('#title').textContent()).includes('Office park'))
   await page.reload();await load()
   assert.equal(await page.locator('html').getAttribute('lang'),'en')
   assert.equal(await page.locator('#tally b').textContent(),'1 / 337')
   await search('R073')
   const row=rows.find(q=>q.members?.includes('R073'))
   assert((await page.locator('#title').textContent()).includes(row.id))
   await search('Apartments');assert.equal(await count(),6);await snap('apartments')
   await search('');await mode('bridge');await snap('bridge');await fit()
   await click('#piers');await select('T2P1');await snap('pillars')
   await click('#explode');await snap('joined',600)
   await click('[data-assembly=T6]');await snap('rail')
   assert.equal(await count(),21);await select('T6D');await snap('railD')
   await mode('map');await snap('railMap')
   await mode('single');await snap('railPart')
   await mode('bridge');await click('#piers');await snap('railPiers')
   await click('[data-assembly=T3]');await snap('island')
   await click('[data-assembly=T5]');await snap('south')
   await mode('city');await click('#fit');await click('#tally');await snap('checklist')
   const all=await download('#accept')
   assert.equal(all.toString().trim().split('\n').length,338)
   const json=await download('#backup')
   await page.locator('#upload').setInputFiles({name:'test.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({...JSON.parse(json),done:['A01','A02']}))})
   await page.waitForFunction(()=>document.querySelector('#tally b').textContent==='3 / 337')
   await click('#close');await click('#pending');assert.equal(await count(),334)
   await page.keyboard.press('Escape')
   await page.locator('#type').selectOption('piers')
   assert.equal(await count(),23)
   await click('#piers');await snap('everyPier')
   await page.keyboard.press('Escape')
   await mode('map');await snap('map')
   {
     await download('#primary','Maps/Banks_A2_x3.pdf');await download('#secondary','Maps/Board_A2_x2.pdf')
   }
   await page.locator('#type').selectOption('all')
   await mode('city')
   for(const [width,height]of [[1010,720],[765,900],[390,844],[360,720],[320,640],[667,375]]){
     await page.setViewportSize({width,height})
     await mode('bridge');await click('[data-assembly=T6]')
     await snap('mobile'+width);await fit()
     await mode('single');await snap('part'+width);await fit()
     await mode('city');await click('#fit');await snap('city'+width);await fit()
   }
   assert.deepEqual(errors,[])
   console.log('PASS offline')
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
