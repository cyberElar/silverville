// Use the installed @oai/artifact-tool from the isolated authoring runtime.
// Run from the repository root, after supplies.py. Never encode store quotes.
import fs from 'node:fs/promises';
import {strict as assert} from 'node:assert';
import {Workbook, SpreadsheetFile, FileBlob} from '@oai/artifact-tool';

const work = process.argv[3] || 'tmp/live/phase1'; // optional isolated items.json and preview directory
const inputs = JSON.parse(await fs.readFile(work+'/items.json', 'utf8'));
const out = process.argv[2] || 'output/Silverville-Supplies.xlsx';
const wb = Workbook.create();
const ws = wb.worksheets.add('采购');
const cell = a=>ws.getRange(a);
const value = (a,t)=>{cell(a).values=[[t]]};
const formula = (a,t)=>{cell(a).formulas=[[t]]};
const blue='#113C3C', accent='#00766C', amber='#FFF1CB', light='#E8F3ED';
const font='Helvetica Neue';
const widths=[2.83203125,19,37,7.5,10,10,10,10,13,14,10,34];
ws.showGridLines=false;
ws.tabColor=blue;
cell('A2:L46').format.font={name:font,size:10,color:'#182C37'};
cell('A2:L46').format.verticalAlignment='center';
cell('A5:L46').format.rowHeight=14;
widths.forEach((w,i)=>ws.getCell(1,i).format.columnWidth=w);
function header(row){
  const band=cell('B'+row+':L'+row);
  band.format.fill='#F2F2F2';band.format.font.bold=true;band.format.font.color=blue;
  band.format.horizontalAlignment='center';
}
function input(a,choices){
  const field=cell(a);
  field.format.fill=amber;
  field.format.font.color='#0000FF';
  if(choices)field.dataValidation={rule:{type:'list',values:choices}};
}
function section(row,name){
  value('A'+row,'x');
  cell('A'+row).format.font.color='#BDCFD6';
  value('B'+row,name);
  const field=cell('B'+row+':L'+row);
  field.format.fill=light;
  field.format.font.color=blue;field.format.font.bold=true;
  field.format.borders={preset:'outside',style:'thin',color:'#CDDDE5'};
  cell('B'+(row+1)).format.rowHeight=6;
}
value('B2','Silverville 沙盘采购与核价    /    双层桥与四条落地引道');
cell('B2:L2').format.borders={bottom:{style:'thin',color:accent}};
cell('B2').format.rowHeight=23;
cell('B2').format.font={name:font,size:14,bold:true,color:blue};
value('B3','采购');
value('C3','两人合用一份。底板、直尺、美工刀和剪刀已备好。');
cell('C3').format.font.italic=true;
value('B5','底板规格');value('C5','两张 40 × 60 cm，1∶1200');
value('E5','底图');value('F5','整张');
value('H5','总计');value('K5','缺报价');
value('B6','待买品项');value('E6','已购');value('H6','已报价');
value('K6','币种');value('L6','人民币，按所列单位填单价');
input('F5',['整张','拼贴']);
for (const dest of ['F5']){
  cell(dest).format.horizontalAlignment='center';
  cell(dest).format.borders={preset:'outside',style:'dashed',color:accent};
  cell(dest).format.font.bold=true;
}
for(const r of ['B5:B6','E5:E6','H5:H6','K5:K6'])cell(r).format.font.bold=true;
value('B7','操作');
value('C7','整张用 A2，拼贴用 A4。按选定做法，在浅黄色单元格填库存和单价。已有量只填开工前库存，买完用“已购”标记。');
cell('C7').format.font.italic=true;
value('B8','河岸');value('C8','立体岸');
input('C8',['立体岸','平贴']);cell('C8').format.horizontalAlignment='center';
value('E8','立体岸加衬板和水面衬纸。平贴保留图上水色。两种都印 Water 第 5 页和 Ramps 各 1 页。');
section(9,'材料与纸样');
cell('B11:L11').values=[['物品','规格或服务','单位','备量','已有量','纳入','需补','单价（元）','小计（元）','已购','用途或替代品']];
header(11);
const start=12, last=start+inputs.length-1;
for (let idx=0;idx<inputs.length;idx++){
  const [label,spec,unit,qty,use,size,mode,note]=inputs[idx];
  const n=start+idx;
  cell('B'+n+':G'+n).values=[[(size?size+' ':'')+label,spec,unit,qty,0,use?'是':'否']];
  value('K'+n,'否');value('L'+n,note);
  const clauses=['G'+n+'="是"'];

  if(mode==='立体岸')clauses.push('$C$8="立体岸"');
  else if(mode)clauses.push('$F$5="'+mode+'"');
  const active=clauses.length===1?clauses[0]:'AND('+clauses.join(',')+')';
  formula('H'+n,'=IF('+active+',MAX(0,E'+n+'-F'+n+'),0)');
  formula('J'+n,'=IF(H'+n+'=0,0,IF(COUNT(I'+n+')=0,"待报价",H'+n+'*I'+n+'))');
}
assert.equal(last,36);

for(const r of ['B24:L24','B28:L28','B32:L32'])cell(r).format.borders={top:{style:'thin',color:'#ACBFCC'}};
for(const dest of ['G12:G36','K12:K36']){
  input(dest,['是','否']);cell(dest).format.horizontalAlignment='center';
}
for(const dest of ['F12:F36','I12:I36']){
  input(dest);
  ws.dataValidations.add({range:dest,rule:{type:dest.startsWith('F')?'whole':'decimal',operator:'greaterThanOrEqual',formula1:0}});
}
cell('D12:D36').format.horizontalAlignment='center';
for(const dest of ['E12:F36','H12:J36','I5:I6','L5','C6','F6'])cell(dest).format.horizontalAlignment='right';
cell('H12:H36').format.font.bold=true;
cell('J12:J36').conditionalFormats.addCustom('=J12="待报价"',{fill:'#FAE9D7',font:{color:'#944217'}});
cell('B12:C36').conditionalFormats.addCustom('=$H12=0',{font:{color:'#697B82'}});
cell('K12:K36').conditionalFormats.addCustom('=AND($K12="是",$H12>0)',{fill:'#DCF4EB',font:{color:'#155447'}});
cell('I12:J36').setNumberFormat('#,##0.00;[Red](#,##0.00);0.00;@');
cell('E12:F36').setNumberFormat('0');cell('H12:H36').setNumberFormat('0');
value('B37','已报价小计');
formula('J37','=SUM(J12:J36)');
cell('B37:L37').format.borders={top:{style:'thin',color:blue}};
cell('B37:L37').format.font.bold=true;
cell('J37').setNumberFormat('"¥"#,##0.00');
formula('I6','=J37');
formula('L5','=COUNTIFS(J12:J36,"待报价")');
formula('I5','=IF(OR(F5="",C8=""),"待选做法",IF(L5>0,"待补价",J37))');
formula('C6','=COUNTIFS(H12:H36,">0",K12:K36,"否")');
formula('F6','=COUNTIFS(H12:H36,">0",K12:K36,"是")');
cell('I5:I6').setNumberFormat('"¥"#,##0.00');
cell('I5').format.font.bold=true;
section(38,'尺寸、拼版与替代品');
const tips=[
 ['尺寸','两板沿长边拼接，每板贴图 38 × 57 cm，留白在外侧和上下。纸张一律按实际大小单面打印，先量 50 mm 校准线。'],
 ['打印','定位图选整张或拼贴。5 mm 模型板两张做叠片，一张做住宅。Ramps 与桥面共用背卡，含纸厚约 0.8 mm。'],
 ['共用材料','包装片、碎海绵和纸盒可计入库存。备量为两人合计。东南下游 E3 已含在叠片里，北部农地不另备料。'],
 ['报价','报价为零表示免费，未填表示待询价。总计含已购物品，不含运费。成包出售时，单价按整包价除以实际需补数量折算。'],
 ['用量依据','纸样第 1 至 5 页。12 根住宅条共长 2160 mm，净用 1650 mm。另切 134 片厚 5 mm、2 片厚 2.5 mm 和 20 片厚 1 mm。'],
 ['桥梁另计','5 组共 7 片桥面，桥垫用 5 mm 泡沫余料或 4 × 1.5 mm 方条。另做 4 条引道、4 块 13 × 2 mm 底垫，用 5 mm 泡沫叠 0.8 mm 卡片。'],
 ['T6 声屏障','底图已有紫线。选做立体纸条时，G36 选“是”。宽 5 mm，长 25 mm 三条、105 和 45 mm 各一条。折起 3 mm，留 2 mm 粘脚。']
];
cell('B40:C46').values=tips;
cell('B40:B46').format.font.bold=true;
cell('C40:C46').format.font.color=blue;
ws.freezePanes.freezeRows(11);
wb.recalculate();
console.log((await wb.inspect({kind:'table',range:'采购!B5:L6',include:'values,formulas',tableMaxRows:2,tableMaxCols:11,maxChars:720})).ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME[?]|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:8},summary:'formula errors'})).ndjson);
await (await SpreadsheetFile.exportXlsx(wb)).save(out);
const view=await wb.render({sheetName:ws.name,range:'A1:L46',scale:1.05,format:'png'});
await fs.writeFile(work+'/procurement.png',new Uint8Array(await view.arrayBuffer()));
// Change a disposable in-memory copy of the exported file, leaving the deliverable untouched.
const again=await SpreadsheetFile.importXlsx(await FileBlob.load(out));
const s=again.worksheets.getItem('采购');
const get=addr=>s.getRange(addr).values[0][0];
const set=(a,v)=>{s.getRange(a).values=[[v]];again.recalculate()};
again.recalculate();
assert.match(get('C5'),/1∶1200/);
assert.match(get('L12'),/桥垫 8 块/);
assert.match(get('L17'),/5 组共 7 片/);
assert.match(get('C45'),/4 × 1.5 mm/);
assert.match(get('B2'),/四条落地引道/);
assert.match(get('L31'),/Ramps 1 页/);
assert.match(get('C45'),/4 块 13 × 2 mm/);
assert.equal(get('H27'),2);
assert.equal(get('H17'),1);assert.equal(get('H31'),2);
assert.equal(get('I5'),'待补价');
assert.equal(get('C6'),inputs.filter(a=>a[4]&&a[6]!=='拼贴').length);
assert.equal(get('H24'),2);assert.equal(get('H25'),0);
set('F5','拼贴');assert.equal(get('H25'),12);assert.equal(get('H24'),0);
set('C8','平贴');assert.equal(get('H15'),0);assert.equal(get('H30'),0);
assert.equal(get('H27'),2);
assert.equal(get('H17'),1);assert.equal(get('H31'),2);
assert.match(get('L36'),/NoiseScreen/);
assert.equal(get('G36'),'否');assert.equal(get('H36'),0);
const missing=get('L5'),pending=get('C6');
set('G36','是');assert.equal(get('H36'),1);
assert.equal(get('L5'),missing+1);assert.equal(get('C6'),pending+1);
set('F36',1);assert.equal(get('H36'),0);assert.equal(get('L5'),missing);
set('F36',0);set('G36','否');
set('C8','立体岸');assert.equal(get('H15'),2);assert.equal(get('H30'),3);
set('F12',1);assert.equal(get('H12'),2);
set('K12','是');assert.equal(get('F6'),1);
s.getRange('I12:I36').values=Array.from({length:inputs.length},()=>[1]);
again.recalculate();
const units=inputs.reduce((sum,[,,,q,on,k,m])=>sum+(on&&m!=='整张'?q:0),-1);
assert.equal(get('I5'),units);
set('G36','是');assert.equal(get('I5'),units+1);
set('G36','否');assert.equal(get('I5'),units);
set('I12',0);assert.equal(get('I5'),units-2);
set('I12',null);assert.equal(get('L5'),1);assert.equal(get('I5'),'待补价');
set('G12','否');assert.equal(get('I5'),units-2);
set('F13',9);assert.equal(get('H13'),0);
set('G32','是');assert.equal(get('H32'),1);
set('F5',null);assert.equal(get('I5'),'待选做法');
console.log('Verified stock, prices, optional materials, both banks and both print routes.');
