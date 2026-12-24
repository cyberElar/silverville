// Exercise the packed app offline, along with its independent two simulation pages.
const {chromium}=require('playwright')
const fs=require('node:fs'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url')
const root='output/Silverville-Print-1600/'
const results=JSON.parse(fs.readFileSync(root+'Planning/Mobility.json','utf8'))
const shots='tmp/scratch/river-fix/studies/'
fs.mkdirSync(shots,{recursive:true})
async function run(){
 const browser=await chromium.launch({headless:true,args:['--enable-gpu','--ignore-gpu-blocklist','--use-angle=d3d11','--enable-unsafe-swiftshader']})
 const errors=[]
 try {
 const p=await browser.newPage({offline:true,viewport:{width:1320,height:850}})
 p.setDefaultTimeout(13000)
 p.on('pageerror',e=>errors.push(e.stack));p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())})
 const url=f=>pathToFileURL(f).href
 const snap=async n=>{await p.waitForTimeout(130);await p.screenshot({path:shots+n+'.png'})}
 await p.goto(url(root+'Planning/Mobility.html'))
 await p.waitForFunction(()=>document.querySelector('#length').textContent.length>1)
 await p.locator('#scene').waitFor()
 await p.waitForFunction(()=>document.querySelector('#scene').width>500)
 await snap('detour')
 const match=async name=>{const each=results.cases[name];let display=await p.locator('#length').innerText()
 if(each.meters==null)assert(display.includes('图内不通')||display.includes('No route'),display)
 else assert(display.includes(each.meters.toFixed(1)),display)
 console.log('Scenario',name,display.replace(/\s/g,''))}
 await match('C4b')
 await p.locator('#clear').click();await match('C4')
 await p.locator('[data-k=cut]').click();await match('C4c');await snap('blocked')
 await p.locator('#recovery').click();await match('W1')
 await p.locator('[data-k=school]').click();await match('S1')
 await p.locator('[data-gate=T3]').click();await match('S1b')
 await p.locator('#lang').click();await snap('school')
 await p.locator('[data-k=transit]').click();await snap('transit')
 await p.locator('[data-k=flood]').click();await match('east')
 const checks=await p.evaluate(()=>{
  const d=JSON.parse(document.querySelector('#routing').textContent)
  const scenarios=[['car','open',[]],['car','north',['T2']],['car','south',['T5']],['car','both',['T2','T5']],
    ['s1','walk-S1',[]],['s2','walk-S2',[]],['s3','walk-S3',[]],['s1','noIsland-S1',['T3']],['market','noIsland-B1',['T3']],
    ['shuttle','withShuttle',[]],['limited','localTransit',['T2','T3','T5']],['bus','shelters',[]],['evac','assembly',['T2','T3','T5']]]
  return scenarios.map(([k,s,z])=>{
    const g=k==='car'?d.car:d.walk,g2=k==='car'?data.car:data.walk
    const result=find(g2,options[k][2],new Set(z))
    let longest=0
    for(const h of Object.keys(d.homes)){
       const val=result.costs[g.anchors[h]]
       if(Number.isFinite(val))longest=Math.max(longest,val)
    }
    return [s,result.reach,result.near,longest]
  })
 })
 for(const [s,n,m,max]of checks){const q=results.stats[s];assert.equal(n,q.reachable,s);assert.equal(m,q.within400,s);assert(Math.abs(q.longest-max)<.052,s)}
 for(const [width,height]of [[1280,800],[900,680],[755,850],[390,785],[320,658],[680,370]]){
   await p.setViewportSize({width,height});await p.locator('[data-k=med]').click()
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),String(width))
   if(width===390)await snap('mobile')
 }
 await p.setViewportSize({width:1360,height:880})
 await p.goto(url(process.argv[2]||root+'Silverville-Print-1600.html'))
 await p.waitForSelector('#loading',{state:'hidden',timeout:45000})
 await p.evaluate(()=>localStorage.setItem('silverville.assembly.1600.v1',JSON.stringify({lang:'en',done:['B2','T2W','U09','T5E']})))
 await p.reload();await p.waitForSelector('#loading',{state:'hidden',timeout:45000})
 assert.equal(await p.locator('#tally b').textContent(),'2 / 337')
 await p.locator('#studies').click()
 const lab=p.frameLocator('#labMobility')
 await lab.locator('[data-k=school]').click()
 assert((await lab.locator('#length').innerText()).includes(results.cases.S1.meters.toFixed(1)))
 assert((await lab.locator('#title').innerText()).includes('Cross-river'))
 await snap('inside')
 await p.locator('#Energy').click()
 const energy=p.frameLocator('#labEnergy')
 await energy.locator('#lang').waitFor()
 assert.equal(await energy.locator('html').getAttribute('lang'),'en')
 await energy.locator('#hour').fill('19');await snap('power')
 await p.locator('#Mobility').click()
 assert((await lab.locator('#length').innerText()).includes(results.cases.S1.meters.toFixed(1)))
 await p.locator('#backCity').click()
 assert.equal(await p.locator('#tally b').textContent(),'2 / 337')
 assert.equal(await p.locator('#lab').isVisible(),false)
 assert.deepEqual(errors,[])
 console.log('PASS offline packaged studies and 13 graph comparisons')
 } finally {if(errors.length)console.log(errors);await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
