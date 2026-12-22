// Run via the project build script in the bundled Node runtime.
import {Workbook,SpreadsheetFile,FileBlob} from '@oai/artifact-tool'
import fs from 'node:fs/promises'
import path from 'node:path'
import assert from 'node:assert/strict'
const tmp=path.resolve('tmp/scratch/print1600')
const folder=path.resolve('output/Silverville-Print-1600')
const out=path.join(tmp,'outputs',process.env.SILVERVILLE_EXPORT_ID || 'materials-1600')
await fs.mkdir(out,{recursive:true})
const read=async f=>JSON.parse(await fs.readFile(path.join(tmp,f),'utf8'))
const rows=await read('rows.json')
const stats=await read('orders.json')
const jobs=[]
for(const [nozzle,ns]of Object.entries(stats.recommended.byNozzle)){
  const files=await fs.readdir(path.join(tmp,'production',nozzle))
  for(const n of ns){
    const key=files.find(f=>f.startsWith(String(n).padStart(2,'0')+'_'))
    const row=await read('production/'+nozzle+'/'+key+'/review.json')
    assert.equal(n,row.number)
    jobs.push(row)
  }
}
jobs.sort((a,b)=>a.number-b.number)
const wb=Workbook.create({defaultFont:'Helvetica Neue'})
const shopping=wb.worksheets.add('材料预算')
const receiving=wb.worksheets.add('分盘收货')
const build=wb.worksheets.add('上板清点')
const dark='#153D41',soft='#E6F2ED',paper='#F3F6F3',muted='#526768',accent='#166657',input='#FFF2C8',gold='#85541A'
const fmt='"¥"#,##0.00;[Red]("¥"#,##0.00);"¥"0.00'
const rr=(s,address)=>s.getRange(address)
function value(s,cell,v){rr(s,cell).values=[[v]]}
function formula(s,cell,v){rr(s,cell).formulas=[[v]]}
function init(s,title,last,widths,rows){
 s.showGridLines=false
 const region=rr(s,'A1:'+last+rows)
 region.format.font={name:'Helvetica Neue',size:10,color:dark}
 region.format.rowHeight=20
 region.format.verticalAlignment='center'
 rr(s,'A1:A'+rows).format.columnWidth=2
 widths.forEach((v,i)=>{s.getRangeByIndexes(0,i+1,rows,1).format.columnWidthPx=v})
 rr(s,'A1:'+last+'1').format.rowHeight=10
 value(s,'B2',title)
 const text=rr(s,'B2:'+last+2)
 text.format.rowHeight=27
 text.format.font={name:'Helvetica Neue',size:14,bold:true,color:accent}
 text.format.borders={bottom:{style:'thin',color:'#95C0B0'}}
 value(s,'B3',s.name);rr(s,'B3').format.font.color=muted
 rr(s,'B4').format.rowHeight=8
}
function band(s,row,last,label){
 value(s,'A'+row,'x');rr(s,'A'+row).format.font.color='#C7D9CF'
 value(s,'B'+row,label)
 const r=rr(s,'B'+row+':'+last+row)
 r.format.fill=soft;r.format.font.bold=true;r.format.rowHeight=23
 r.format.borders={preset:'outside',style:'thin',color:'#BAD9CC'}
}
function header(s,row,headers){
 const r=s.getRangeByIndexes(row-1,1,1,headers.length)
 r.values=[headers]
 r.format.fill=dark;r.format.font.color='#FFFFFF';r.format.font.bold=true
 r.format.horizontalAlignment='center';r.format.rowHeight=24
 r.format.borders={insideVertical:{style:'thin',color:'#F6FCF4'}}
}
function right(s,addr,format){let r=rr(s,addr);r.format.horizontalAlignment='right';if(format)r.setNumberFormat(format)}
function edit(s,addr){let r=rr(s,addr);r.format.fill=input;r.format.font.color='#174E87'}
function total(s,row,last){const r=rr(s,'B'+row+':'+last+row);r.format.fill=soft;r.format.font.bold=true;r.format.borders={top:{style:'thin',color:'#8DAFA3'}}}
function note(s,addr,txt){value(s,addr,txt);let r=rr(s,addr);r.format.font.italic=true;r.format.font.color=muted}
function whole(s,addr){s.dataValidations.add({range:addr,rule:{type:'whole',operator:'between',formula1:0,formula2:9999}})}
function select(s,addr,options){rr(s,addr).dataValidation={rule:{type:'list',values:options}}}
function alert(s,addr,f){rr(s,addr).conditionalFormats.addCustom(f,{fill:'#FCE8DC',font:{bold:true,color:'#963A20'}})}
function times(s,where,v){let row=rr(s,where);row.format.rowHeight=v}
init(shopping,'银溪长边版 R3 1∶1600','J',[181,366,66,72,75,89,110,116,94],31)
band(shopping,5,'J','本轮采购')
value(shopping,'B6','待补报价的项目')

value(shopping,'G6','预算合计')

value(shopping,'B7','分摊人数')
value(shopping,'C7',2);edit(shopping,'C7')
shopping.dataValidations.add({range:'C7',rule:{type:'whole',operator:'between',formula1:1,formula2:99}})
value(shopping,'G7','每人均摊')
formula(shopping,'H7','=IF(AND(COUNT(H6)=1,COUNT(C7)=1,C7>0),H6/C7,"待补全")')
right(shopping,'C6:C7','0');right(shopping,'H6:H7',fmt)
rr(shopping,'H6:H7').format.font.bold=true
note(shopping,'B9','数量来自长边版纸样及模型清单，工具和耗材为建议备量。已有数量可改，按商家含税到手价填写单价。')
header(shopping,10,['项目','用途或规格','单位','建议量','已有','需补','单价（元）','小计（元）','经手人'])
const kit=[
 ['3D 打印整套','R3 全套。旧版已印时此行只填第 08 盘换印价。','套',1,0],
 ['A2 哑面单面彩印','沿岸版 3 页。选择直拼版时改成 2 页，只印一套。','张',3,0],
 ['硬底板','两块约 400 × 600 mm，每块净面至少 380 × 570 mm','块',2,2],
 ['薄双面胶','10 mm 宽、20 m 长，贴底图与水面底纸','卷',1,0],
 ['可移胶点','B2、河心岛及步行桥活接，先试撕纸面','包',1,0],
 ['透明模型胶','约 20 ml，选适用 PLA 与纸面的产品，先试边角','支',1,0],
 ['低粘纸胶带','定位、背面拼板与部件分组，建议 1 卷','卷',1,0],
 ['分装袋','11 盘各 1 袋，另备 3 袋放小件和备用件','个',14,0],
 ['金属尺','建议 600 mm，量长边并辅助直切','把',1,0],
 ['切割垫','可借用，保护桌面','张',1,0],
 ['剪刀或美工刀','每人一把，刀具由熟悉操作的人使用','把',2,0],
 ['尖头镊子','摆放独栋、站亭和小桥墩','把',2,0],
 ['点胶工具','牙签或竹签，用于小面积点胶','包',1,0],
 ['硬盒与软垫','运输时平放轨道、拱肋和可拆小岛','套',1,0],
 ['可选小岛底衬','选薄卡纸，至少 120 × 65 mm。按需选用。','片',0,0]
]
rr(shopping,'B11:F25').values=kit
times(shopping,'B11:J25',26)
rr(shopping,'C11:C25').format.wrapText=true
edit(shopping,'E11:F25');edit(shopping,'H11:H25');edit(shopping,'J11:J25')
right(shopping,'E11:G25','0');right(shopping,'H11:I25',fmt)
whole(shopping,'E11:F25')
shopping.dataValidations.add({range:'H11:H25',rule:{type:'decimal',operator:'greaterThanOrEqual',formula1:0}})
for(let i=11;i<=25;i++){
 formula(shopping,'G'+i,'=IF(AND(COUNT(E'+i+':F'+i+')=2,MIN(E'+i+':F'+i+')>=0),MAX(0,E'+i+'-F'+i+'),"待填数")')
 formula(shopping,'I'+i,'=IF(COUNT(G'+i+')=0,"待填数",IF(G'+i+'=0,0,IF(AND(COUNT(H'+i+')=1,H'+i+'>=0),G'+i+'*H'+i+',"待报价")))')
}
formula(shopping,'C6','=COUNTIF(I11:I25,"待报价")')
formula(shopping,'H6','=IF(COUNT(I11:I25)=ROWS(I11:I25),SUM(I11:I25),"待补全")')
alert(shopping,'I11:I25','=OR(I11="待报价",I11="待填数")')
note(shopping,'B27','订单含备用件、换色、清支撑和运费。旧 1∶1600 若只换第 08 盘，其他十盘的已有件数照实填，底图仍换三张。')
note(shopping,'B28','来源为两块实测底板、三页 A2 纸样、分盘清单和一套长边装配方案。两人均摊为可调整的假设。')
init(receiving,'R3 收货与数量核对','L',[160,234,70,76,85,83,86,100,93,113,217],25)
note(receiving,'B5','来源为推荐组合的 Bambu Studio 切片结果和正式件号表。实收含备用件，负差额表示少件。')
header(receiving,7,['盘号','内容','正式件','备用件','应收合计','实收','差额','含辅助料 g','机时 min','喷嘴 mm','色槽顺序'])
const names=['独栋住宅','联排住宅','高楼、工业和独立墩','公寓、医院、风机和双拱','商业、学校和步行桥','银溪站','上下层车桥桥面','R3 贯通引道','轨道、地面光伏和羁押所','公交站亭和市政厅','河心岛和木码头']
const colours={Ivory:'暖白',Clay:'陶瓦红',Stone:'浅灰',Sand:'浅沙',Slate:'深灰',Solar:'深蓝',Red:'红色',Ochre:'黄色'}
jobs.forEach((job,j)=>{
 const i=j+8
 value(receiving,'B'+i,String(job.number).padStart(2,'0'));value(receiving,'C'+i,names[j])
 formula(receiving,'D'+i,'=COUNTIF(\'上板清点\'!$E$9:$E$345,B'+i+')')
 value(receiving,'E'+i,job.spares)
 formula(receiving,'F'+i,'=SUM(D'+i+':E'+i+')')
 formula(receiving,'H'+i,'=IF(COUNT(G'+i+')=0,"未点收",G'+i+'-F'+i+')')
 value(receiving,'I'+i,job.materialGrams);value(receiving,'J'+i,job.minutes)
 value(receiving,'K'+i,Number(job.nozzle));value(receiving,'L'+i,job.colors.map(k=>colours[k]).join('、'))
})
value(receiving,'B19','合计')
for(const c of 'DEF IJ'.replace(' ',''))formula(receiving,c+'19','=SUM('+c+'8:'+c+'18)')
formula(receiving,'G19','=IF(COUNT(G8:G18)=ROWS(G8:G18),SUM(G8:G18),"未点完")')
formula(receiving,'H19','=IF(COUNT(G19)=1,G19-F19,"未点完")')
right(receiving,'D8:H19','0');right(receiving,'I8:J19','#,##0.00');right(receiving,'K8:K18','0.0')
edit(receiving,'G8:G18');whole(receiving,'G8:G18');total(receiving,19,'L')
alert(receiving,'H8:H19','=AND(COUNT(H8)=1,H8<>0)')
value(receiving,'B21','累计机器小时');formula(receiving,'C21','=J19/60');right(receiving,'C21','0.0')
note(receiving,'B23','机时为各盘相加。商家多机并行时，以复切、排单和实际发货时间为准。')
init(build,'正式件安装进度','L',[153,233,112,78,91,91,93,73,101,109,314],345)
value(build,'B5','已就位');formula(build,'C5','=COUNTIFS(B9:B345,"<>",J9:J345,"已就位")')
value(build,'D5','尚未就位');formula(build,'E5','=COUNTA(B9:B345)-C5')
value(build,'F5','住宅户数');formula(build,'G5','=SUM(I9:I345)')
right(build,'C5','0');right(build,'E5','0');right(build,'G5','0')
note(build,'B6','来源为 Parts.csv。从整图左上角量取中心位置，X 向右，Y 向下。角度以向右为零，逆时针为正。')
const labels=['件号','用途','分工','盘号','X mm','Y mm','角度 °','户数','进度','经手人','安装提示']
const order={'上游':1,'下游':2,'合板':3}
rows.sort((a,b)=>order[a.side]-order[b.side]||a.job-b.job||a.id.localeCompare(b.id))
const mat=rows.map(q=>[
 q.id,q.name.replaceAll(' · ',' '),q.side,String(q.job).padStart(2,'0'),q.x,q.y,q.angle*180/Math.PI,q.units,'待装',null,
 q.id==='L18'?'R073 接 L19，留 0.45 mm':q.id==='E1'?'机头朝南，图右略偏上':q.id==='E2'?'低边朝南，图右略偏上':
 q.id==='T3W'||q.id==='T3E'?'按 R3 棕框摆，岛端可拆':q.id==='B2'?'跨缝放置，保留可拆':q.span==='P1'?'随河心岛收纳':q.arch?'竖起 90°':q.railDeck?'墩号 '+q.supports.join('、'):q.pier?'宽顶朝上，按棕框放置':q.roadPier?'置于下层桥面的白色定位块':q.members?q.members.join(' '):q.group==='Shelters'?'开口朝车道，保持绿色通道畅通':q.ramp?'仅用 R3，清桥洞，保留 T2E 加劲肋':''
])
assert.equal(mat.length,337)
rr(build,'B8:L345').values=[labels,...mat]
const table=build.tables.add('B8:L345',true,'AssemblyItems')
table.style='TableStyleLight9';table.showFilterButton=true;table.showBandedRows=false
header(build,8,labels);edit(build,'J9:K345');right(build,'F9:H345','0.00');right(build,'I9:I345','0')
select(build,'J9:J345',['待装','试摆','已就位','待补件'])
alert(build,'J9:J345','=J9="待补件"')
build.freezePanes.freezeRows(8)
wb.recalculate()
const checks=[['材料预算','B5:J16'],['分盘收货','B7:L19'],['上板清点','B5:L15']]
for(const [name,rng]of checks){
 const region=await wb.inspect({kind:'table',range:name+'!'+rng,include:'values,formulas',tableMaxRows:4,tableMaxCols:9})
 console.log(region.ndjson.slice(0,255))
}
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:30},summary:'Error scan'})
console.log(errors.ndjson.slice(0,230))
const file=path.join(out,'Materials-1600.xlsx')
await(await SpreadsheetFile.exportXlsx(wb)).save(file)
const opened=await SpreadsheetFile.importXlsx(await FileBlob.load(file))
const [shop,rec,task]=[0,1,2].map(i=>opened.worksheets.getItemAt(i))
const inspect=(sheet,cell)=>rr(sheet,cell).values[0][0]
console.log('Opening status',inspect(shop,'H6'),inspect(shop,'C6'),inspect(rec,'F19'),inspect(task,'G5'))
assert.equal(inspect(shop,'H6'),'待补全')
assert.equal(inspect(rec,'F19'),365);assert.equal(inspect(rec,'D19'),337);assert.equal(inspect(rec,'E19'),28)
assert.equal(inspect(task,'G5'),600);assert.equal(inspect(task,'E5'),337)
assert(Math.abs(inspect(rec,'I19')-stats.recommended.grams)<.001)
for(const [j,range]of ['A1:J28','A1:L23','A1:L21'].entries()){
 const img=await wb.render({sheetName:checks[j][0],range,scale:1.13,format:'png'})
 await fs.writeFile(path.join(tmp,'sheet'+j+'.png'),new Uint8Array(await img.arrayBuffer()))
}
value(task,'J9','已就位');value(rec,'G8',211)
rr(shop,'H11:H25').values=kit.map(()=>[0]);value(shop,'H11',100);value(shop,'H12',10);opened.recalculate()
assert.equal(inspect(task,'C5'),1);assert.equal(inspect(task,'E5'),336);assert.equal(inspect(rec,'H8'),-1)
assert.equal(inspect(shop,'H6'),130);assert.equal(inspect(shop,'H7'),65)
value(shop,'H11',-1);opened.recalculate();assert.equal(inspect(shop,'H6'),'待补全')
await fs.copyFile(file,path.join(folder,'Materials-1600.xlsx'))
console.log('Verified workbook and input tests',file)
