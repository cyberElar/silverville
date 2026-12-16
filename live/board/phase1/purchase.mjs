// Use the installed @oai/artifact-tool from the isolated authoring runtime.
// Run from the repository root, after supplies.py. Never encode store quotes.
import fs from 'node:fs/promises';
import {strict as assert} from 'node:assert';
import {Workbook, SpreadsheetFile, FileBlob} from '@oai/artifact-tool';

const work = 'tmp/live/phase1';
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
cell('A2:L45').format.font={name:font,size:10,color:'#182C37'};
cell('A2:L45').format.verticalAlignment='center';
cell('A5:L45').format.rowHeight=14;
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
value('B2','Silverville 沙盘采购与核价');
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
value('E8','立体岸用衬板和水面衬纸。平贴保留图上水色。');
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
assert.equal(last,35);

for(const r of ['B24:L24','B28:L28','B32:L32'])cell(r).format.borders={top:{style:'thin',color:'#ACBFCC'}};
for(const dest of ['G12:G35','K12:K35']){
  input(dest,['是','否']);cell(dest).format.horizontalAlignment='center';
}
for(const dest of ['F12:F35','I12:I35']){
  input(dest);
  ws.dataValidations.add({range:dest,rule:{type:dest.startsWith('F')?'whole':'decimal',operator:'greaterThanOrEqual',formula1:0}});
}
cell('D12:D35').format.horizontalAlignment='center';
for(const dest of ['E12:F35','H12:J35','I5:I6','L5','C6','F6'])cell(dest).format.horizontalAlignment='right';
cell('H12:H35').format.font.bold=true;
cell('J12:J35').conditionalFormats.addCustom('=J12="待报价"',{fill:'#FAE9D7',font:{color:'#944217'}});
cell('B12:C35').conditionalFormats.addCustom('=$H12=0',{font:{color:'#697B82'}});
cell('K12:K35').conditionalFormats.addCustom('=AND($K12="是",$H12>0)',{fill:'#DCF4EB',font:{color:'#155447'}});
cell('I12:J35').setNumberFormat('#,##0.00;[Red](#,##0.00);0.00;@');
cell('E12:F35').setNumberFormat('0');cell('H12:H35').setNumberFormat('0');
value('B36','已报价小计');
formula('J36','=SUM(J12:J35)');
cell('B36:L36').format.borders={top:{style:'thin',color:blue}};
cell('B36:L36').format.font.bold=true;
cell('J36').setNumberFormat('"¥"#,##0.00');
formula('I6','=J36');
formula('L5','=COUNTIFS(J12:J35,"待报价")');
formula('I5','=IF(OR(F5="",C8=""),"待选做法",IF(L5>0,"待补价",J36))');
formula('C6','=COUNTIFS(H12:H35,">0",K12:K35,"否")');
formula('F6','=COUNTIFS(H12:H35,">0",K12:K35,"是")');
cell('I5:I6').setNumberFormat('"¥"#,##0.00');
cell('I5').format.font.bold=true;
section(38,'尺寸、拼版与替代品');
const tips=[
 ['尺寸','两板沿长边拼接，每板贴图 38 × 57 cm，留白在外侧和上下。纸张一律按实际大小单面打印，先量 50 mm 校准线。'],
 ['打印','定位图选整张或拼贴其中一种。备量列显示每种方案的原始数量，实际采购按需补列。两种方案都要印下方的配件纸样。'],
 ['共用材料','有现成包装片、碎海绵和纸盒可先计入库存。备量是整组需要的数量，不用乘以人数。'],
 ['报价','报价为零表示免费，未填表示待询价。总计含已购物品，不含运费。成包出售时，单价按整包价除以实际需补数量折算。'],
 ['用量依据','纸样第 1 至 5 页。12 根住宅条共长 2160 mm，净用 1650 mm。另切 134 片厚 5 mm、2 片厚 2.5 mm 和 20 片厚 1 mm。']
];
cell('B40:C44').values=tips;
cell('B40:B44').format.font.bold=true;
cell('C40:C44').format.font.color=blue;
ws.freezePanes.freezeRows(11);
wb.recalculate();
console.log((await wb.inspect({kind:'table',range:'采购!B5:L6',include:'values,formulas',tableMaxRows:2,tableMaxCols:11,maxChars:720})).ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME[?]|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:8},summary:'formula errors'})).ndjson);
await (await SpreadsheetFile.exportXlsx(wb)).save(out);
const view=await wb.render({sheetName:ws.name,range:'A1:L45',scale:1.05,format:'png'});
await fs.writeFile(work+'/procurement.png',new Uint8Array(await view.arrayBuffer()));
// Change a disposable in-memory copy of the exported file, leaving the deliverable untouched.
const again=await SpreadsheetFile.importXlsx(await FileBlob.load(out));
const s=again.worksheets.getItem('采购');
const get=addr=>s.getRange(addr).values[0][0];
const set=(a,v)=>{s.getRange(a).values=[[v]];again.recalculate()};
again.recalculate();
assert.equal(get('I5'),'待补价');
assert.equal(get('C6'),inputs.filter(a=>a[4]&&a[6]!=='拼贴').length);
assert.equal(get('H24'),2);assert.equal(get('H25'),0);
set('F5','拼贴');assert.equal(get('H25'),12);assert.equal(get('H24'),0);
set('C8','平贴');assert.equal(get('H15'),0);assert.equal(get('H30'),0);
set('C8','立体岸');assert.equal(get('H15'),2);assert.equal(get('H30'),3);
set('F12',1);assert.equal(get('H12'),2);
set('K12','是');assert.equal(get('F6'),1);
s.getRange('I12:I35').values=Array.from({length:24},()=>[1]);
again.recalculate();
const units=inputs.reduce((sum,[,,,q,on,k,m])=>sum+(on&&m!=='整张'?q:0),-1);
assert.equal(get('I5'),units);
set('I12',0);assert.equal(get('I5'),units-2);
set('I12',null);assert.equal(get('L5'),1);assert.equal(get('I5'),'待补价');
set('G12','否');assert.equal(get('I5'),units-2);
set('F13',9);assert.equal(get('H13'),0);
set('G32','是');assert.equal(get('H32'),1);
set('F5',null);assert.equal(get('I5'),'待选做法');
console.log('Verified stock, prices, optional materials, both banks and both print routes.');
