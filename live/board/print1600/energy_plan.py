"""Build the 1:1600 classroom energy audit from printed geometry and existing load curves.

Run from the repository root with Python 3.10+ and Node. No external package or
network request is required. Only Planning/Energy* and temp QA data are written.
"""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import csv
import hashlib
import io
import json
import math
import re
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
KIT=ROOT/'output/Silverville-Print-1600'
OUT=KIT/'Planning'
TMP=ROOT/'tmp/scratch/river-fix/energy'
MODEL=HERE/'energy_scenarios.mjs'
ARCHIVE=ROOT/'output/Silverville-Planning-Review-1600.zip'
UNIT=1.6
DENSITY=.20
TOL=1e-6


def close(a,b,tol=TOL):
    if not math.isclose(a,b,rel_tol=0,abs_tol=tol):
        raise AssertionError((a,b,tol))


def data_csv(file):
    with file.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))


def measure(code):
    path=KIT/'Single_3MF/A_Buildings'/(code+'.3mf')
    with ZipFile(path)as z:
        root=ET.fromstring(z.read('3D/3dmodel.model'))
    assert root.get('unit')=='millimeter'
    # Parts here are individual coloured 3MF volumes in their own print frames.
    # No non-rigid transform may be silently dropped when measuring top projections.
    for e in [*root.findall('.//{*}item'),*root.findall('.//{*}component')]:
        if e.get('transform'):
            assert [float(x)for x in e.get('transform').split()[:9]]==[1,0,0,0,1,0,0,0,1]
    colors=[b.get('name')for b in root.findall('.//{*}base')]
    blue=0
    xyz=[]
    for shape in root.findall('.//{*}object'):
        mesh=shape.find('{*}mesh')
        if mesh is None:continue
        v=[[float(p.get(i))for i in 'xyz']for p in mesh.findall('.//{*}vertex')]
        xyz.extend(v)
        if colors[int(shape.get('pindex','0'))]!='Solar':continue
        # Only upward-facing triangles of the blue, non-overlapping panel solids.
        for f in mesh.findall('.//{*}triangle'):
            a,b,c=(v[int(f.get(i))]for i in ('v1','v2','v3'))
            blue+=max(0,(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*.5
    w,d,h=[max(col)-min(col) for col in zip(*xyz)]
    return {'sizeMm':[w,d,h],'blueProjectionM2':round(blue*UNIT**2,5),
            'baseM2':round(w*d*UNIT**2,5),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def inputs():
    parts=data_csv(KIT/'Parts.csv')
    counts={prefix:sum(int(r['户数'])for r in parts if r['件号'][0]==prefix)for prefix in 'DLA'}
    assert counts==dict(D=200,L=100,A=300)
    primary={q['件号']:q for q in parts}
    assert all(k in primary for k in ['E1','E2','E3','E4','G1','C4','S2','S3'])
    assert '三机'in primary['E1']['用途']
    locations={k:{'xMm':float(primary[k]['整图Xmm']),'yMm':float(primary[k]['整图Ymm']),
                  'ccwDeg':float(primary[k]['逆时针角度'])}
               for k in ('E1','E2','E3','E4','G1','C4','S2')}
    # wind.py and solar.py define local -Y as the nose and low edge.
    # This edition rotates the original north-up board counterclockwise by 94.5 degrees.
    for k in ('E1','E2'):close(locations[k]['ccwDeg'],94.5,.0001)
    dims={key:measure(key)for key in ['E2','S2','S3']}
    for k,m in dims.items():
        for name,t in zip(['宽mm','深mm','高mm'],m['sizeMm']):
            close(float(primary[k][name]),t,.00001)
    # Fail closed on a new panel arrangement until the represented surface is reviewed.
    close(dims['E2']['baseM2'],1215)
    close(dims['S2']['blueProjectionM2'],144)
    close(dims['S3']['blueProjectionM2'],0)
    close(dims['E2']['blueProjectionM2'],784.08)
    # Import only the documented project assumptions. Never import the old layout's
    # S3 roof lookup, count of wind objects, or ground farm inventory.
    js="""import {hours} from './live/board/phase1/power.mjs';
import {base} from './live/board/phase1/living.mjs';
console.log(JSON.stringify({hours,base}))"""
    previous=json.loads(subprocess.check_output(['node','--input-type=module','-e',js],cwd=ROOT))
    load={k:previous['base'][k]for k in ('fixed','personLoad','business','nuclear','gas','g1','critical','cover','D','R','A','wind','sun')}
    assert [load[k]for k in ('fixed','personLoad','business','nuclear','gas','g1','critical','cover')]==[.85,.4,830,800,950,2500,60,28]
    people=counts['D']*load['D']+counts['L']*load['R']+counts['A']*load['A']
    close(people,1650)
    assert all(len(q)==24 for q in previous['hours'].values())
    references=json.loads((HERE.parent/'phase1/sources.json').read_text(encoding='utf8'))
    prompts=[{'topic':r['preset'],'cite':r['cite'],'url':r['url']}for r in references
             if r.get('preset')in {'storage','shift','hospital','trade'}]
    assert len(prompts)==4 and all(t['url'].startswith('https://')for t in prompts)
    return {**previous['hours'],'load':load,'eta':math.sqrt(.9),'population':int(people),'references':prompts,
            'ground':round(dims['E2']['baseM2']*load['cover']/100*DENSITY,6),
            'roof':round(dims['S2']['blueProjectionM2']*DENSITY,6),
            'groundBlue':round(dims['E2']['blueProjectionM2']*DENSITY,6),
            'dwellings':sum(counts.values()),'turbines':3,'measurements':dims,'positions':locations,
            'housing':counts,'densityKWpPerM2':DENSITY,'scale':1600}


def cases(inp):
    raw=dict(people=inp['population'],other=inp['load']['business'],shift=0,shared=0,reserve=0,
             wind=100/3,sun=100,fault='none',switchOk=True,tie=0,tieStart=17,roofOn=True,blue=False,recover=False)
    plan=dict(raw,shift=100,shared=300,reserve=300)
    def rec(k,zh,en,params=plan,source=None,**changes):
        return dict(key=k,label=[zh,en],params=dict(params,**changes),review=source)
    return [
        rec('plan','移峰与双储能','Shift + two stores',source='S2-normal-backup'),
        rec('base','原始负荷','Unmodified demand',raw,'E2 & S2'),
        rec('shift','仅移峰','Shift only',raw,'S2-shed',shift=100),
        rec('shared','仅共享储能','Shared storage only',raw,shared=300),
        rec('outage','G1 停运','G1 outage',fault='grid'),
        rec('transfer','C4 切换失败','C4 transfer fails',fault='grid',switchOk=False),
        rec('lossE3','E3 晚间停供','Evening E3 outage',fault='nuclear'),
        rec('noE3','E3 尚未核准','No E3 allocation',fault='unlicensed'),
        rec('weather','无风低光','Calm, low sun',wind=0,sun=20),
        rec('growth','增至 2,050 人','2,050 residents',people=2050),
        rec('busy','商业负荷增加','Higher business load',other=1150),
        rec('combined','低光、无风及 G1 停运','Calm, low sun + G1 out',wind=0,sun=20,fault='grid'),
        rec('recovery','复合停电后补足 C4','Restore C4 after compound outage',wind=0,sun=20,fault='grid',recover=True),
        rec('late','增员与 18 时互济','Growth + imports from 18:00',people=2050,tie=220,tieStart=18),
        rec('contract','增员与假设互济','Growth + possible import',people=2050,tie=220),
        rec('winterTie','低光、无风与假设互济','Calm, low sun + possible import',wind=0,sun=20,tie=220),
        rec('nightTie','E3 停供与假设互济','E3 outage + possible import',fault='nuclear',tie=220),
        rec('rawGrid','原负荷与 G1 停运','Original demand, G1 out',raw,'S2-grid',fault='grid'),
        rec('rawNuclear','原负荷与 E3 停供','Original demand, E3 out',raw,'S2-nuclear',fault='nuclear'),
        rec('rawReserve','专储 50%，未移峰','Half reserved, no shift',raw,'S2-backup',fault='grid',shared=300,reserve=300),
        rec('weak','专储 25%，未移峰','Quarter reserved, no shift',raw,'S2-grid25',fault='grid',shared=450,reserve=150),
        rec('rawGrowth','增员，未干预','Growth alone',raw,'S2-growth',people=2050),
        rec('rawWeather','无风低光，未干预','Weather alone',raw,'S2-still',wind=0,sun=20),
        rec('low','低商业负荷，未干预','Lower business load alone',raw,'S2-low',other=600),
        rec('high','高商业负荷，未干预','Higher business load alone',raw,'S2-high',other=1150),
        rec('noRoof','只计地面光伏','Ground PV only',raw,'literal E2',roofOn=False),
        rec('color','按蓝色投影试算','Blue projection sensitivity',raw,'E2 & S2 colors',blue=True)
    ]


def calculations(inputs,presets):
    # Run the very same offline model in Node. Python subsequently tests each
    # hour independently, along with all comparable hours from the review.
    js="""import {trial} from './live/board/print1600/energy_scenarios.mjs'
import fs from 'node:fs'
const payload=JSON.parse(fs.readFileSync(0,'utf8'))
const out={}
for(const row of payload.presets)out[row.key]=trial(payload.input,row.params,3)
process.stdout.write(JSON.stringify(out))"""
    supply=json.dumps(dict(input=inputs,presets=presets)).encode()
    return json.loads(subprocess.check_output(['node','--input-type=module','-e',js],cwd=ROOT,input=supply))


def verify(inp,preset,rows):
    u=preset['params'];eta=math.sqrt(.9);shared=0;reserve=u['reserve']
    assert len(rows)==72
    results=[]
    for d in range(3):
        day=rows[d*24:(d+1)*24]
        totals={k:sum(r[k]for r in day) for k in ('missing','served','baseline','need','moved','charge','discharge','refill','hospital','criticalGap','spill','gas','gasRefill','buy','loss')}
        close(totals['moved'],0)
        close(totals['baseline'],totals['need'])
        for h,r in enumerate(day):
            x=r['need']
            close(r['baseline'],(600*.85+u['people']*.4)*inp['home'][h]+u['other']*inp['civic'][h])
            close(x,r['baseline']+r['moved'])
            close(r['start'],shared);close(r['cStart'],reserve)
            assert all(t>=-TOL for k,t in r.items()if k not in ('moved','residual'))
            assert 0<=r['stored']<=u['shared'] and 0<=r['protectedStore']<=u['reserve']
            assert max(r['charge'],r['discharge'])<=u['shared']/2+TOL
            assert max(r['refill'],r['hospital'])<=u['reserve']/2+TOL
            close(r['stored'],shared+r['charge']*eta-r['discharge']/eta)
            close(r['protectedStore'],reserve+r['refill']*eta-r['hospital']/eta)
            a=r['atomic']+r['wind']+r['pv']
            close(a+r['gasRefill'],r['clean']+r['spill']+r['charge']+r['refill'])
            close(r['clean'],r['atomicLoad']+r['windLoad']+r['pvLoad'])
            close(r['served'],r['clean']+r['gas']+r['discharge']+r['hospital']+r['buy'])
            close(r['critical'],r['directC4']+r['hospital']+r['criticalGap'])
            close(x,r['served']+r['missing'])
            close(a+r['gas']+r['gasRefill']+r['buy']+r['missing']+shared+reserve,
                  x+r['stored']+r['protectedStore']+r['spill']+r['loss'])
            assert r['served']-r['hospital']+r['charge']+r['refill']<=r['g1']+TOL
            assert r['gas']+r['gasRefill']<=950+TOL and r['buy']<=u['tie'] and r['criticalGap']<=r['missing']+TOL
            if not u['tieStart']<=h<22:close(r['buy'],0)
            if h>=6 or not u['recover']:close(r['gasRefill'],0)
            if not r['g1']:
                close(r['served'],r['hospital'])
                close(r['clean']+r['gas']+r['discharge']+r['buy']+r['charge']+r['refill'],0)
            if not u['switchOk'] or r['g1']:close(r['hospital'],0)
            if h==19:close(r['pv'],0)
            if u['fault']=='unlicensed':close(r['atomic'],0)
            shared=r['stored'];reserve=r['protectedStore']
        results.append({**{k:round(v,6)for k,v in totals.items()},
             'endSharedKWh':round(shared,6),'endReserveKWh':round(reserve,6),
             'reserveAt18KWh':round(day[18]['cStart'],6),
             'peakGapKW':round(max(r['missing']for r in day),6),
             'gapAt19KW':round(day[19]['missing'],6),
             'peakDemandKW':round(max(r['need']for r in day),6),
             'shortHours':[r['hour']for r in day if r['missing']>TOL]})
    return results


def reference(presets,runs):
    if not ARCHIVE.is_file():
        return {'status':'review archive unavailable, hourly comparison skipped'}
    with ZipFile(ARCHIVE)as z:
        content=z.read(next(f for f in z.namelist()if f.startswith('evidence/06-')and f.endswith('.csv')))
    raw=list(csv.reader(io.StringIO(content.decode('utf-8-sig'))))[1:]
    table={(k,int(h)):values for k,h,*values in raw}
    fields='need pv wind atomic clean gas g1 charge discharge stored hospital protectedStore spill missing'.split()
    maxerr=0;names=[]
    for p in presets:
        key=p['review']
        if not key:continue
        names.append(key)
        for h,r in enumerate(runs[p['key']][:24]):
            original=table[key,h]
            assert len(original)==len(fields)
            for value,field in zip(original,fields):
                delta=abs(r[field]-float(value))
                maxerr=max(maxerr,delta)
                assert delta<.0000051,(key,h,field,r[field],value)
    assert len(names)==13
    return {'hours':len(names)*24,'fields':fields,'cases':names,'maxAbsoluteError':round(maxerr,9),
            'reviewCSVsha256':hashlib.sha256(content).hexdigest(),
            'excluded':'1:1200 legacy row group uses different sites and a different roof.'}


CSV_FIELDS=[
 ('day','日'),('hour','小时'),('baseline','原需求'),('moved','移峰增减'),('need','需求'),
 ('pv','光伏可用'),('wind','风电可用'),('atomic','E3分配'),('pvLoad','光伏直供'),
 ('windLoad','风电直供'),('atomicLoad','E3直供'),('gas','E4直供'),('gasRefill','E4补C4'),
 ('buy','假设购入'),('g1','G1上限'),('charge','共享充电'),('discharge','共享放电'),
 ('start','共享初始'),('stored','共享期末'),('refill','专储补电'),('hospital','专储放电'),
 ('cStart','专储初始'),('protectedStore','专储期末'),('critical','关键需求'),
 ('directC4','G1保供关键负荷'),('criticalGap','关键缺口'),('spill','弃电'),('served','实供负荷'),
 ('missing','缺口'),('loss','储能损耗'),('residual','平衡残差')
]


def export(inputs,presets,runs):
    OUT.mkdir(exist_ok=True,parents=True);TMP.mkdir(exist_ok=True,parents=True)
    summary={p['key']:verify(inputs,p,runs[p['key']])for p in presets}
    close(summary['base'][0]['missing'],318.5844);close(summary['base'][0]['gapAt19KW'],150)
    close(summary['shift'][0]['missing'],118.5844)
    close(summary['rawGrid'][0]['missing'],7467.2844);close(summary['rawNuclear'][0]['missing'],3267.2844)
    close(summary['late'][0]['missing'],4.8844)
    for i in range(3):
        for key in ['plan','contract','winterTie']:
            close(summary[key][i]['missing'],0)
        for key in ['outage','recovery']:
            close(summary[key][i]['criticalGap'],0)
            close(summary[key][i]['hospital'],240)
            close(summary[key][i]['reserveAt18KWh'],300)
        close(summary['transfer'][i]['criticalGap'],240)
        assert summary['outage'][i]['missing']>7000
    close(summary['plan'][0]['endSharedKWh'],summary['plan'][1]['endSharedKWh'])
    close(summary['plan'][1]['charge']*.90,118.5844)
    assert summary['combined'][1]['criticalGap']>112 and summary['combined'][2]['criticalGap']>156
    close(summary['recovery'][1]['gasRefill'],240/.90)
    diff=reference(presets,runs)
    energy={'start','stored','cStart','protectedStore','loss','residual'}
    csvpath=OUT/'Energy-Hourly.csv'
    with csvpath.open('w',encoding='utf-8-sig',newline='')as f:
        writer=csv.writer(f)
        writer.writerow(['scenario','情景','Scenario name']+[
             zh+' / '+en+(''if en in ['day','hour']else ' (kWh)'if en in energy else ' (kW)') for en,zh in CSV_FIELDS])
        for p in presets:
            for r in runs[p['key']]:
                writer.writerow([p['key'],*p['label']]+[round(r[k],9)for k,_ in CSV_FIELDS])
    with csvpath.open('r',encoding='utf-8-sig',newline='')as f:
        saved=list(csv.reader(f))[1:]
    assert len(saved)==len(presets)*72
    for row in saved:
        key=row[0];i=(int(row[3])-1)*24+int(row[4]);orig=runs[key][i]
        for val,(k,_)in zip(row[3:],CSV_FIELDS):close(float(val),orig[k],1e-8)
    checks=dict(edition='Silverville 1:1600 · hourly planning experiment',scale=1600,
      caveat='Classroom assumptions only. No power purchase contract, metered capacity, engineering design, site permit or utility reliability is implied.',
      files={'inputModule':'live/board/phase1/power.mjs; live/board/phase1/living.mjs','csv':csvpath.name,
             'hourlyCsvSHA256':hashlib.sha256(csvpath.read_bytes()).hexdigest(),
             'modelSHA256':hashlib.sha256(MODEL.read_bytes()).hexdigest()},
      inputs=inputs,cases=presets,summary=summary,validation=dict(
        cases=len(presets),hoursPerCase=72,hoursChecked=len(saved),stepHours=1,
        storageCarryOver=True,energyUnits='kWh for daily totals, kW for mean power, kWp for PV rated capacity',
        maxHourlyResidualKWh=max(abs(r['residual'])for case in runs.values()for r in case),review=diff))
    f=OUT/'Energy-Checks.json'
    f.write_text(json.dumps(checks,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
    assert checks==json.loads(f.read_text(encoding='utf8'))
    return checks


PAGE=r"""<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>Silverville · 银溪供电核算</title>
<style>
:root{--ink:#143837;--sub:#496465;--line:#d4dfd8;--green:#006b5a;--dark:#103e39;--pale:#e5f1e9;--warn:#a93d25;--blue:#295879;--white:#fffefa;--mono:ui-monospace,Consolas,monospace}
*{box-sizing:border-box}
body{margin:0;background:#f4f6f0;color:var(--ink);font:14px/1.55 "Segoe UI","Microsoft YaHei",system-ui,sans-serif;font-variant-numeric:tabular-nums}
button,input,select{font:inherit;color:inherit;max-width:100%;cursor:pointer}button,select{border:1px solid #c6d6ce;border-radius:7px;padding:7px 11px;background:#fff;line-height:1.35}
button:hover,select:hover{border-color:#6b948c;background:#eef6ee}button[aria-pressed=true]{background:var(--dark);color:white;border-color:var(--dark)}
button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #cc700a;outline-offset:2px}
input{accent-color:var(--green)}input[type=range]{width:100%;margin:0;min-height:20px}
header{background:var(--white);border-bottom:1px solid var(--line)}
.wrap{max-width:1360px;margin:0 auto;padding:0 34px}.row,.titlebar,.brand,.tools,.legend,.toggles{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.row,.titlebar{justify-content:space-between}.titlebar{min-height:72px}.brand{gap:12px;font-size:22px;font-weight:700}.brand small{font:600 11px/1.4 var(--mono);display:block;color:var(--green);letter-spacing:1.1px}
.brand>span{font-family:Georgia,serif;line-height:1.1}.tools{gap:8px}.tools button{font-weight:600}.tools #get{background:var(--dark);color:white}
h1,h2,h3,p{margin:0}h1{font-size:clamp(28px,3.1vw,40px);line-height:1.23;letter-spacing:-.8px}h2{font-size:19px;line-height:1.3}h3{font-size:16px}
p,.sub{color:var(--sub)}p+p{margin-top:7px}.hero{margin:29px 0 21px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:16px}
.hero p{margin-top:8px;max-width:760px}.hero select{min-width:232px;max-width:100%}.hero label{display:grid;gap:4px;max-width:100%;font-weight:600}.hero label span{color:var(--sub);font-size:12px}
.toggles{gap:6px}.toggles button{font-size:13px;padding:7px 10px}.metrics{display:grid;grid-template-columns:1fr 1fr 1fr 1fr;margin:17px 0 18px;background:var(--dark);color:white;border-radius:12px;padding:18px 5px}
.metric{padding:0 21px;border-left:1px solid #36655e}.metric:first-child{border-left:0}.metric strong{display:block;font-size:clamp(22px,2.4vw,31px);line-height:1.26;margin:5px 0;white-space:nowrap;letter-spacing:-.7px}.metric strong small{font-size:14px;font-weight:500;letter-spacing:0}.metric .caption{font-size:12px;color:#b9dbcf}.metric .alert{color:#ffbf9f}
.grid{display:grid;grid-template-columns:minmax(0,1fr) 302px;gap:18px}.grid>*{min-width:0}
.panel{background:var(--white);border:1px solid var(--line);border-radius:12px;padding:19px 21px;min-width:0}
.eyebrow{font:600 12px/1.4 var(--mono);color:var(--green);letter-spacing:1.15px;margin-bottom:6px}
#story{border-left:3px solid var(--green);padding:8px 12px;background:#edf5ee;margin-top:13px;min-height:40px}
#story.warn{border-color:#bb532f;background:#fff1e9;color:#813119}
.legend{gap:6px 16px;font-size:12px;color:var(--sub);margin:14px 0 5px}.legend span{display:inline-flex;gap:6px;align-items:center}
.legend i{width:11px;height:11px;display:inline-block;border-radius:2px}
#chart{display:block;width:100%;min-height:180px;cursor:crosshair;touch-action:pan-y}
.scrub{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center;color:var(--sub);font-size:13px}
#selected{color:var(--ink);font:bold 17px/1 var(--mono)}
.detail{background:#f1f5f0;border-radius:8px;padding:12px 15px;margin-top:12px}
#ledger{display:grid;grid-template-columns:1fr 1fr;gap:4px 22px;font-size:13px;margin:10px 0}
#ledger div{display:flex;gap:7px;justify-content:space-between;align-items:baseline;min-width:0}#ledger b{white-space:nowrap}
#ledger span{color:var(--sub)}#snapshot{border-top:1px solid var(--line);padding-top:9px;font-size:13px}
#critical{margin-top:13px;border-top:1px solid var(--line);padding-top:11px}
#critical p{margin-top:4px}#critical b{font-size:14.5px}#critical a,.references a{color:var(--green);text-underline-offset:3px}
.references{overflow-wrap:anywhere}.references li+li{margin-top:10px}.references ol{padding-left:1.3em;margin-bottom:0}
#hourly{font-weight:700}.bad{color:var(--warn)}.ok{color:var(--green)}
.settings{align-self:start}.settings .row{margin-bottom:7px}.settings label{display:block}
.settings .slider{margin-top:11px}.settings .slider>span{display:flex;justify-content:space-between;gap:6px;font-size:13px}
.settings output{color:var(--green);white-space:nowrap;font-weight:700}.settings .opt{margin:11px 0 0;display:flex;align-items:center;gap:8px;font-size:13px}
.settings .opt input{flex-shrink:0;width:16px;height:16px}.settings .choice{margin-top:10px;font-size:13px}.choice select{width:100%;margin-top:4px}
.divider{border-top:1px solid var(--line);margin-top:14px;padding-top:11px}.small{font-size:12.5px;color:var(--sub)}
.addendum{margin-top:18px}.addendum p{margin-top:9px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:18px}
.scroll{overflow:auto;margin-top:12px}table{width:100%;border-spacing:0;font-size:13px;text-align:left;line-height:1.5}td,th{border-bottom:1px solid var(--line);padding:9px}
th{color:var(--sub);background:#eaf0ea;font-weight:600}.num th,.num td{text-align:right;white-space:nowrap}.num th:first-child,.num td:first-child{text-align:left}
tbody tr.active{background:#eef6ee;color:var(--green)}td:first-child{font-weight:600}tfoot td{font-weight:700}
.evidence{display:grid;grid-template-columns:1fr 1fr;gap:15px 30px;margin-top:17px}.evidence>div{border-top:1px solid var(--line);padding-top:12px}
.evidence h3{color:var(--green)}.evidence p{font-size:14px}
summary{font-size:16px;font-weight:700;cursor:pointer}.notes{display:grid;gap:8px;margin-top:12px}.notes p{margin:0}
footer{padding:21px 0 30px;color:var(--sub);font-size:12px;overflow-wrap:anywhere}footer p{margin:5px 0}
#result{min-height:22px}.footnotes{overflow-wrap:anywhere}
@media(max-width:1020px){.wrap{padding:0 20px}.grid{grid-template-columns:minmax(0,1fr) 265px;gap:12px}.metric{padding:0 15px}.panel{padding:16px}.legend{gap:5px 10px}}
@media(max-width:830px){.grid,.pair{grid-template-columns:1fr}.settings #ranges{display:grid;grid-template-columns:1fr 1fr;gap:2px 22px}.metric{padding:0 10px}.panel{padding:15px}}
@media(max-width:680px){.wrap{padding:0 13px}.titlebar{padding:12px 0;gap:8px}.hero{margin:18px 0 14px}.hero label,.hero select{width:100%;min-width:0}.tools button{font-size:12px;padding:7px 9px}.metrics{grid-template-columns:1fr 1fr;gap:15px 0;padding:15px 4px}.metric:nth-child(3){border-left:0}.metric .caption{font-size:11.5px}.metric{font-size:12px}.metric strong{font-size:24px}.metric strong small{font-size:12px}.evidence{grid-template-columns:1fr}#ledger{grid-template-columns:1fr}.scrub{grid-template-columns:auto 1fr}.scrub>.hint{display:none}.toggles button{font-size:12px}.legend{gap:3px 9px}.row{gap:8px}.brand{font-size:20px}.brand svg{width:35px;height:35px}.brand small{font-size:10px}.panel{padding:13px}.addendum{margin-top:13px}}
@media(max-width:450px){.settings #ranges{grid-template-columns:1fr}.tools{gap:5px}.tools #get{padding-inline:7px}.metric strong{font-size:20px}.brand{gap:7px}.metric{padding:0 8px}.panel{padding:12px}}
@media print{.wrap{max-width:none;padding:0}.tools,.hero label,#presets,.settings,.scrub,.toggles{display:none}.grid,.pair{display:block}.metrics{background:white;color:var(--ink);border:1px solid var(--line)}.metric .caption,.metric .alert{color:var(--ink)}.panel{break-inside:avoid}.hero{margin:12px 0}.panel,.addendum{margin-bottom:10px}.metric{padding:0 9px}.legend{font-size:10px}*{print-color-adjust:exact}.scroll{overflow:visible}.num{font-size:10px}td,th{padding:4px}}
</style></head>
<body>
<header><div class="wrap"><div class="titlebar">
<div class="brand"><svg width="43" height="43" viewBox="0 0 44 44" aria-hidden="true"><rect width="44" height="44" rx="10" fill="#0c5148"/>
<path fill="#e3ad50" d="M9 25V13h6v12zm10 0V8h6v17zm10 0V16h6v9z"/>
<path fill="none" stroke="#e2f5ed" stroke-width="2.1" stroke-linecap="round" d="M7 30q4-3 10 0t10 0 10 0M7 35q4-3 10 0t10 0 10 0"/></svg>
<span>Silverville<small id="tag"></small></span></div>
<div class="tools"><button id="lang">English</button><button id="get"></button></div>
</div></div></header>
<main class="wrap">
<div class="hero"><div><h1 id="headline"></h1><p id="deck"></p></div>
<label><span id="selectLabel"></span><select id="scenarios"></select></label></div>
<div id="presets" class="toggles"></div>
<div class="metrics" id="metrics" aria-live="polite"></div>
<div class="grid"><section class="panel">
<div class="row"><div><div class="eyebrow" id="powerTitle"></div><h2 id="caseName"></h2></div><div id="days" class="toggles"></div></div>
<div id="story"></div><div class="legend" id="legend"></div>
<svg id="chart" role="img"></svg>
<label class="scrub"><output id="selected" for="hour"></output><input id="hour" type="range" min="0" max="23" step="1" value="19"><span class="hint" id="hourHint"></span></label>
<div class="detail"><div class="row"><span id="hourly"></span><span id="status"></span></div><div id="ledger"></div><p id="snapshot"></p></div>
<div id="critical"><b id="boundary"></b><p id="storage"></p><p id="fallback"></p></div>
</section>
<aside class="panel settings">
<div class="row"><h2 id="adjust"></h2><button id="reset"></button></div>
<div id="ranges"></div><div class="divider" id="options"></div><p id="limits" class="small divider"></p>
</aside></div>
<section class="panel addendum">
<div class="row"><h2 id="balanceTitle"></h2><span class="small" id="balanceHint"></span></div>
<div class="scroll"><table class="num" id="endings"></table></div><p id="rollover"></p>
</section>
<div class="pair">
<section class="panel"><h2 id="proofTitle"></h2><p id="proof"></p><div class="scroll"><table id="coverage" class="num"></table></div></section>
<section class="panel"><h2 id="reserveTitle"></h2><div class="notes" id="reserveNote"></div></section>
</div>
<section class="panel addendum"><h2 id="boardTitle"></h2><p id="mix"></p><div class="evidence" id="sites"></div>
<div class="scroll"><table id="positions" class="num"></table></div><p id="origin" class="small"></p></section>
<details class="panel addendum"><summary id="method"></summary><div class="notes" id="math"></div></details>
<details class="panel addendum"><summary id="hourTitle"></summary><div class="scroll"><table class="num" id="data"></table></div></details>
<details class="panel addendum references"><summary id="sourceTitle"></summary><p id="sourceCaution"></p><ol id="sources"></ol></details>
<footer id="refs"></footer></main>
<script type="application/json" id="inputs">__DATA__</script>
<script>
__SIM__
const payload=JSON.parse(document.getElementById('inputs').textContent)
const {input:I,presets:P}=payload
const $=id=>document.getElementById(id), L=(zh,en)=>english?en:zh, put=(id,s)=>$(id).textContent=s
const byId=k=>P.find(p=>p.key===k)
const sum=(rows,k)=>rows.reduce((a,r)=>a+r[k],0)
const fmt=(v,n=1)=>Number(v.toFixed(n)).toLocaleString('en-US',{maximumFractionDigits:n})
const hh=h=>String(h).padStart(2,'0')+':00'
const gap=v=>v>1e-6
let english=new URLSearchParams(location.search).get('lang')==='en'
const requested=new URLSearchParams(location.search).get('case')
let key=byId(requested)?requested:'plan',u={...byId(key).params},day=1,hour=19,custom=false,hours,rows,days
const bars=[
  ['atomicLoad','#315571','微堆配额','E3 share'],['windLoad','#428c75','风电','Wind'],['pvLoad','#e8b248','光伏','Solar'],
  ['gas','#b67548','燃气','Gas'],['discharge','#037886','共享放电','Shared'],['hospital','#8b5da2','医院放电','Hospital'],
  ['buy','#8ba449','购入','Import'],['missing','#cc422e','缺电','Unserved']]
function pressed(id,value){$(id).querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.k===String(value))))}
function buttons(id,values,onClick){
  $(id).replaceChildren()
  for(const [k,txt] of values){
    const b=document.createElement('button');b.type='button';b.textContent=txt;b.dataset.k=k
    b.onclick=()=>onClick(k);$(id).appendChild(b)
  }
}
function choose(k){if(!byId(k))return;key=k;u={...byId(k).params};custom=false;day=['recovery','combined'].includes(k)?2:1;hour=k==='late'?17:k==='recovery'?0:19;sync();refresh()}
function optionList(sel,choices){sel.replaceChildren();for(const [v,t]of choices){const el=document.createElement('option');el.value=String(v);el.textContent=t;sel.appendChild(el)}}
function changes(){custom=Object.keys(u).some(k=>u[k]!==byId(key).params[k]);refresh()}
function controls(){
  const sliders=[
   ['people',L('人口','Residents'),1000,2300,50,''],
   ['other',L('非住宅负荷基数','Non-residential base'),500,1300,10,' kW'],
   ['shift',L('两档各提前用电','Shift per hour'),0,200,10,' kWh'],
   ['shared',L('G1 共享储能','G1 shared storage'),0,600,50,' kWh'],
   ['reserve',L('C4 医院专储','C4 hospital storage'),0,600,50,' kWh'],
   ['wind',L('三台风机合计出力','Combined wind output'),0,300,10,' kW'],
   ['sun',L('光照系数','Solar multiplier'),0,110,5,'%']
  ]
  $('ranges').replaceChildren()
  for(const [id,name,min,max,step,suffix]of sliders){
    const label=document.createElement('label')
    label.className='slider'
    label.innerHTML='<span>'+name+'<output id="v_'+id+'" for="i_'+id+'"></output></span><input type="range" id="i_'+id+'" min="'+min+'" max="'+max+'" step="'+step+'">'
    $('ranges').appendChild(label)
    const el=$('i_'+id);el.setAttribute('aria-label',name)
    el.oninput=()=>{u[id]=id==='wind'?Number(el.value)/3:Number(el.value);put('v_'+id,fmt(Number(el.value),0)+suffix);changes()}
    el.dataset.suffix=suffix
  }
  $('options').replaceChildren()
  const selects=[
    ['fault',L('故障设定','Outage'),[
      ['none',L('无故障','No outage')],['grid',L('G1 停运 18–22 时','G1 down 18:00–22:00')],
      ['nuclear',L('E3 停供 18–22 时','E3 off 18:00–22:00')],['unlicensed',L('E3 全天无配额','No E3 share all day')]]],
    ['tie',L('假设购电上限','Hypothetical import'),[[0,L('无协议，不购电','No agreement')],[100,'100 kW'],[220,'220 kW'],[350,'350 kW'],[500,'500 kW']]],
    ['tieStart',L('互济开始时间','Import window'),[[17,'17:00–22:00'],[18,'18:00–22:00']]]
  ]
  for(const [id,name,opts]of selects){
    const label=document.createElement('label');label.className='choice'
    label.innerHTML=name+'<select id="i_'+id+'"></select>';$('options').appendChild(label)
    const el=$('i_'+id);optionList(el,opts);el.onchange=()=>{u[id]=id==='fault'?el.value:Number(el.value);changes()}
  }
  const opts=[['switchOk',L('C4 可独立切换','C4 transfer works')],['recover',L('凌晨可用 E4 补医院专储','Gas may refill C4 before 06:00')],
    ['roofOn',L('计入 S2 屋顶','Include the S2 roof')],['blue',L('改按 E2 蓝色投影估算','Use blue E2 area as a test')]]
  for(const [id,name]of opts){
    const label=document.createElement('label');label.className='opt'
    label.innerHTML='<input type="checkbox" id="i_'+id+'">'+name;$('options').appendChild(label)
    const el=$('i_'+id);el.onchange=()=>{u[id]=el.checked;changes()}
  }
}
function sync(){
  $('scenarios').value=key
  for(const [k,v]of Object.entries(u)){
    const el=$('i_'+k)
    if(el.type==='checkbox'){el.checked=v;continue}
    if(el.type==='range'){const n=k==='wind'?v*3:v;el.value=n;put('v_'+k,fmt(n,0)+el.dataset.suffix)}
    else el.value=String(v)
  }
}
function cards(values){$('metrics').innerHTML=values.map(([name,val,unit,cap,bad])=>'<div class="metric"><div>'+name+'</div><strong class="'+(bad?'alert':'')+'">'+val+' <small>'+unit+'</small></strong><div class="caption">'+cap+'</div></div>').join('')}
function grid(id,cols,body){$(id).innerHTML='<thead><tr>'+cols.map(c=>'<th>'+c+'</th>').join('')+'</tr></thead><tbody>'+body.map(([cells,sel])=>'<tr class="'+(sel?'active':'')+'">'+cells.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody>'}
function alertNum(n,d=1){return '<b class="'+(gap(n)?'bad':'ok')+'">'+fmt(n,d)+'</b>'}
function note(id,paragraphs){$(id).innerHTML=paragraphs.map(t=>'<p>'+t+'</p>').join('')}
function chart(){
  const svg=$('chart'),w=Math.max(275,Math.round(svg.clientWidth)),h=w<420?228:w<740?248:290
  const left=w<420?39:47,right=9,top=22,y0=h-25,span=w-left-right,step=span/24
  const ceiling=Math.ceil(Math.max(2100,...rows.map(x=>Math.max(x.need,x.baseline)))/500)*500
  const yy=x=>y0-x/ceiling*(y0-top),xx=i=>left+(i+.5)*step
  const pts=[]
  svg.setAttribute('viewBox','0 0 '+w+' '+h)
  svg.setAttribute('height',h)
  svg.setAttribute('aria-label',L('按时段查看供电与缺口。下方滑块可切换小时。','Hourly supply and shortfall. Use the slider under the chart to change hour.'))
  pts.push('<defs><pattern id="stripe" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><rect width="5" height="5" fill="#cc422e"/><rect width="1.35" height="5" fill="#e98870"/></pattern></defs>')
  pts.push('<rect x="'+(xx(hour)-step/2)+'" y="4" width="'+step+'" height="'+(y0-4)+'" fill="#d6e7dc" rx="4"/>')
  for(let n=0;n<=ceiling;n+=500){
    pts.push('<path stroke="#d8e0db" d="M'+left+' '+yy(n)+'h'+span+'"/><text fill="#54706d" font-size="11" x="'+(left-6)+'" y="'+(yy(n)+4)+'" text-anchor="end">'+n+'</text>')
  }
  pts.push('<text fill="#54706d" font-size="11" x="'+(left-6)+'" y="10" text-anchor="end">kW</text>')
  const before=[],after=[]
  for(let i=0;i<24;i++){
    const r=rows[i],cx=xx(i),bw=step*.75
    let low=0
    for(const [k,color]of bars){
      if(r[k]<1e-7)continue
      pts.push('<rect x="'+(cx-bw/2)+'" y="'+yy(low+r[k])+'" width="'+bw+'" height="'+(yy(low)-yy(low+r[k]))+'" fill="'+(k==='missing'?'url(#stripe)':color)+'"/>')
      low+=r[k]
    }
    if(gap(r.missing))pts.push('<circle cx="'+cx+'" cy="'+(yy(r.need)-4)+'" r="2.8" stroke="white" stroke-width=".7" fill="#ae341c"/>')
    if(i%(w<480?4:2)===0)pts.push('<text x="'+cx+'" y="'+(y0+17)+'" text-anchor="middle" font-size="11" fill="#54706d">'+String(i).padStart(2,'0')+'</text>')
    before.push(cx+','+yy(r.baseline));after.push(cx+','+yy(r.need))
  }
  if(u.shift>0)pts.push('<polyline points="'+before.join(' ')+'" fill="none" stroke="#67746d" stroke-width="1.5" stroke-dasharray="4 3"/>')
  pts.push('<polyline points="'+after.join(' ')+'" fill="none" stroke="#122e32" stroke-width="1.65" stroke-linejoin="round"/>')
  pts.push('<circle r="4" cx="'+xx(hour)+'" cy="'+yy(rows[hour].need)+'" fill="#fffefa" stroke="#173939" stroke-width="2"/>')
  svg.innerHTML=pts.join('')
  svg.onclick=e=>{
    const box=svg.getBoundingClientRect()
    hour=Math.min(23,Math.max(0,Math.floor(((e.clientX-box.left)*w/box.width-left)/step)));inspect()
  }
}
function inspect(){
  $('hour').value=hour;put('selected',hh(hour));chart()
  const r=rows[hour],ok=!gap(r.missing)
  put('hourly',hh(hour)+' – '+hh(hour+1)+L(' 供电明细',' • dispatch'))
  $('status').className=ok?'ok':'bad'
  put('status',ok?L('本小时电力平衡','Hour balanced'):L('未供 ','Unserved ')+fmt(r.missing,2)+' kW')
  const lines=[
    [L('原始负荷','Original load'),r.baseline],[L('移峰后需求','Adjusted load'),r.need],
    [L('风电直供','Wind to load'),r.windLoad],[L('光伏直供','PV to load'),r.pvLoad],
    [L('微堆分配直供','E3 to load'),r.atomicLoad],[L('燃气直供','Gas to load'),r.gas],
    [L('共享储能放电','Shared discharge'),r.discharge],[L('医院专储放电','C4 discharge'),r.hospital],
    [L('互济输入','Imports'),r.buy],[L('已供负荷','Served load'),r.served],
    [L('共享储能充电','Shared charge'),r.charge],[L('医院专储补电','C4 recharge'),r.refill],
    [L('G1 通过量','G1 flow'),r.served-r.hospital+r.charge+r.refill],
    [L('未利用出力','Curtailed power'),r.spill]]
  $('ledger').innerHTML=lines.map(([name,n])=>'<div><span>'+name+'</span><b>'+fmt(n,2)+' kW</b></div>').join('')
  put('snapshot',L('时段末，G1 共享余电 ','End of hour • Shared ')+fmt(r.stored,2)+' / '+u.shared+' kWh'+L('，C4 专储余电 ',' • C4 ')+fmt(r.protectedStore,2)+' / '+u.reserve+' kWh'+L('。其中 E4 补专储 ',' • Gas for C4 refill ')+fmt(r.gasRefill,2)+' kW'+L('。此时光伏可用 ',' • Available PV ')+fmt(r.pv,2)+' kW'+L('。','.') )
  grid('data',[L('小时','Hour'),L('需求','Load'),L('三源直供','PV, wind, E3'),L('燃气直供','Gas'),L('购入','Imports'),L('共享放电','Shared out'),L('C4 放电','C4 out'),L('总缺口','Gap'),L('关键缺口','C4 gap')],
    rows.map(r=>[[hh(r.hour),...[r.need,r.clean,r.gas,r.buy,r.discharge,r.hospital].map(n=>fmt(n,2)),alertNum(r.missing,2),alertNum(r.criticalGap,2)],r.hour===hour]))
}
function refresh(){
  hours=trial(I,u,3)
  days=[hours.slice(0,24),hours.slice(24,48),hours.slice(48,72)]
  rows=days[day-1]
  pressed('days',day);pressed('presets',custom?'':key)
  $('i_tieStart').disabled=u.tie===0
  put('caseName',(custom?L('自定 · ','Custom · '):'')+byId(key).label[Number(english)]+L(' · 第 ',' · Day ')+day+L(' 天',''))
  const need=sum(rows,'need'),lost=sum(rows,'missing'),critical=sum(rows,'criticalGap')
  const peak=rows.reduce((x,r)=>x.need>=r.need?x:r),bad=rows.filter(r=>gap(r.missing)),pv=(u.blue?I.groundBlue:I.ground)+(u.roofOn?I.roof:0)
  const worst=Math.max(...rows.map(r=>r.missing))
  cards([
    [L('峰值需求','Peak load'),fmt(peak.need),'kW',hh(peak.hour)+L(' 起的一小时',' hourly mean')],
    [L('19 时缺口','Gap at 19:00'),fmt(rows[19].missing,2),'kW',L('当日最大缺口 ','Worst gap ')+fmt(worst,2)+' kW',gap(rows[19].missing)],
    [L('全城全天缺电','City energy gap'),fmt(lost,2),'kWh',bad.length+L(' 个时段供电不足',' hours short'),gap(lost)],
    [L('C4 关键负荷缺电','Critical C4 gap'),fmt(critical,2),'kWh',L('已计入全城缺口','Included in city gap'),gap(critical)]])
  $('story').className=gap(lost)?'warn':''
  let msg=L('当日需求 ','Daily load ')+fmt(need,1)+' kWh'+L('，实供 ',' • served ')+fmt(need-lost,1)+' kWh'+L('。','.')
  if(u.fault==='grid'){
    msg+=L(' G1 每天 18–22 时中断。',' G1 trips daily from 18:00 to 22:00.')
    if(!u.switchOk)msg+=L(' C4 切换失败，电池仍有电也无法送给医院。',' C4 cannot use its reserve when transfer fails.')
    else msg+=L(' C4 专储交付 ',' C4 reserve delivers ')+fmt(sum(rows,'hospital'),2)+L(' / 240 kWh。仅保护关键负荷。',' / 240 kWh for essential loads only.')
  } else if(u.fault==='unlicensed')msg+=L(' E3 全天按零计，未获批的场址不能当成稳定供电。',' No E3 output is assumed without a confirmed allocation.')
  else if(gap(lost))msg+=L(' 首次缺电为 ',' First shortfall at ')+hh(bad[0].hour)+L('。光伏在 19 时出力为零。','. PV is zero at 19:00.')
  else msg+=L(' 当日平衡取决于当前假设，仍需核对次日补能和故障。',' Balanced under these inputs. Test recharge and outages too.')
  if(u.tie)msg+=L(' 购电仅为假设，今天需 ',' Hypothetical imports today total ')+fmt(sum(rows,'buy'),2)+' kWh.'
  put('story',msg)
  const usable=u.switchOk?Math.min(4*u.reserve/2,rows[18].cStart*I.eta,240):0
  put('boundary',L('如果今天 18 时起断电 4 小时','If power fails for four hours at 18:00'))
  put('storage',L('按 18 时实际余量和切换条件，医院专储可交付 ','Given the simulated reserve at 18:00 and the transfer setting, C4 could deliver ')+fmt(usable,2)+L(' / 240 kWh。专储起始满电需事先提供 ',' / 240 kWh. Precharging the initial reserve requires ')+fmt(u.reserve/I.eta,2)+L(' kWh，单列在试算开始前。',' kWh before this trial starts.'))
  const backup=Math.max(0,worst)
  put('fallback',u.fault==='grid'?L('G1 中断时，增加经 G1 购电的上限不能保供。要保障其他用户，须另核独立配电、关键负荷顺序及撤离预案。','Imports via G1 cannot bypass its failure. Other users need a separately verified feeder, load priorities and evacuation plans.'):
    gap(backup)?L('若其余调度不变，还需最多 ','Keeping this dispatch unchanged would require up to ')+fmt(backup,2)+L(' kW 的可靠补给或相应限载。当天缺电合计 ',' kW of reliable additional supply or equivalent load cuts. Daily unserved energy totals ')+fmt(lost,2)+' kWh.':
    u.fault==='none'?L('当前供电假设包括可用的 E3 配额。选择“E3 全天无配额”可测试项目尚未核准时的缺口。','The normal case assumes an E3 allocation. Choose “No E3 share all day” to test an unapproved project.'):
    L('当前情景有余量时，仍须核实备用供应的合同和接入能力。','Verify reserve contracts and interconnection limits even when this case has spare capacity.'))
  $('legend').innerHTML=bars.filter(([k])=>sum(rows,k)>1e-5||k==='missing').map(([,col,zh,en])=>'<span><i style="background:'+col+'"></i>'+L(zh,en)+'</span>').join('')+
    '<span><i style="height:0;border-top:2px solid #122e32"></i>'+L('需求','Demand')+'</span>'+
    (u.shift?'<span><i style="height:0;border-top:2px dashed #67746d"></i>'+L('移峰前','Before shift')+'</span>':'')
  put('limits',L('光伏按 ','PV ')+fmt(pv,2)+' kWp'+L(' 计。共享和专储逆变功率分别为 ',' • Shared and C4 inverter limits ')+fmt(u.shared/2)+' / '+fmt(u.reserve/2)+L(' kW。互济也需经过 G1，尚无供电承诺。',' kW. Hypothetical imports also go through G1.'))
  const compare=days.map((v,k)=>[[L('第 ','Day ')+(k+1)+L(' 天',''),fmt(sum(v,'need')),alertNum(sum(v,'missing'),2),
    fmt(sum(v,'charge'),2),fmt(sum(v,'discharge'),2),fmt(v[23].stored,2),
    fmt(v[18].cStart,2),fmt(sum(v,'refill'),2),fmt(v[23].protectedStore,2),alertNum(sum(v,'criticalGap'),2),fmt(sum(v,'loss'),2)],k===day-1])
  grid('endings',[L('日','Day'),L('需求','Load'),L('缺口','Gap'),L('共享充入','Shared in'),L('共享放出','Shared out'),L('共享日末','Shared end'),L('C4 晚峰前','C4 at 18:00'),L('C4 补电','C4 in'),L('C4 日末','C4 end'),L('关键缺口','Critical gap'),L('充放损耗','Losses')],compare)
  const steady=['stored','protectedStore'].every(k=>Math.abs(days[1][23][k]-days[2][23][k])<1e-5)
  const shortage=sum(hours,'missing'),cr=sum(hours,'criticalGap')
  let explanation=gap(cr)?L('三天内关键负荷供电不足。先查 G1、中断切换和专储补能。','C4 falls short over the three days. Check G1, transfer and recovery.'):
     gap(shortage)?L('三天内医院关键负荷有保障，城市其他负荷仍有缺口。','Critical hospital loads are covered in this trial, but other loads are short.'):
     L('三天内每小时都满足当前假设负荷。','Every hour of the three-day trial is served.')
  explanation+=steady?L(' 第 2 天和第 3 天日末余电一致。',' Both stores end days 2 and 3 at the same levels.'):
     L(' 第 2 天和第 3 天日末余电有变化，不能据此推定长期平衡。',' Storage levels still change between days 2 and 3. A lasting balance is unproven.')
  if(u.recover)explanation+=L(' 三天内为专储额外使用 E4 电量 ',' Extra E4 electricity to recharge C4 over the trial totals ')+fmt(sum(hours,'gasRefill'),2)+' kWh.'
  put('rollover',explanation)
  inspect()
}
function language(){
  document.documentElement.lang=english?'en':'zh-CN'
  document.title='Silverville · '+L('银溪供电核算','Power balance')
  put('tag',L('银溪平原  /  长边版   1∶1600','LONG RIVER  /  1:1600'))
  put('get',L('下载当前 72 小时 CSV','Export 72 h CSV'))
  put('lang',L('English','中文'))
  put('headline',L('晚高峰的电从哪里来？','What powers the evening peak?'))
  put('deck',L('600 户的课堂试算。对照 19 时的供需，再看连续三天后电池还剩多少电。','A classroom model for 600 homes. Compare supply and demand at 19:00, then check the batteries after three days.'))
  put('selectLabel',L('载入完整情景','Load a scenario'))
  optionList($('scenarios'),P.map(p=>[p.key,p.label[Number(english)]]))
  buttons('presets',[['base',L('原始负荷','Initial load')],['shift',L('只移峰','Shift only')],['plan',L('建议方案','Proposed plan')],['outage',L('G1 停运','G1 outage')],['combined',L('停电叠加低风光','Outage + low renewables')],['recovery',L('补足医院专储','Refill hospital reserve')]],choose)
  buttons('days',[1,2,3].map(d=>[d,L('第 ','Day ')+d+L(' 天','')]),n=>{day=n;refresh()})
  put('powerTitle',L('小时平均功率   /   kW','HOURLY MEAN POWER   /   kW'))
  put('hourHint',L('点柱形或拖动看数值','Select a bar or drag'))
  $('hour').setAttribute('aria-label',L('查看小时','Hour of day'))
  put('adjust',L('调整假设','Test inputs'))
  put('reset',L('恢复此情景','Reset case'))
  put('balanceTitle',L('电池每天不清零','Batteries carry over overnight'))
  put('balanceHint',L('电量单位 kWh，余电为电池内部存量','kWh • end values are energy inside the stores'))
  put('proofTitle',L('为什么要同时移峰和储能？','Why shift load and store energy?'))
  put('proof',L('以下采用固定假设。19 时原需求为 600 × 0.85 + 1,650 × 0.4 + 830 = 2,000 kW。风电 100 + 光伏 0 + 微堆 800 + 燃气 950 = 1,850 kW，差 150 kW。建议 B1 市集与办公园区先核实能否把 18、19 时各 100 kWh 的冷负荷提前到 12、13 时。','Fixed trial at 19:00. Demand is 600 × 0.85 + 1,650 × 0.4 + 830 = 2,000 kW. Wind 100 + PV 0 + E3 800 + gas 950 = 1,850 kW, leaving 150 kW unmet. B1 and office operators should verify whether 100 kWh of cooling per hour can shift from 18:00 and 19:00 to noon and 13:00.'))
  grid('coverage',[L('固定试算','Fixed case'),L('19 时缺 kW','19:00 gap kW'),L('日缺 kWh','Daily gap kWh')],
      ['base','shift','shared','plan'].map(k=>{const t=trial(I,byId(k).params,1);return [[byId(k).label[Number(english)],alertNum(t[19].missing,2),alertNum(sum(t,'missing'),2)],k==='plan']}))
  put('reserveTitle',L('连续停电时，医院能撑多久？','Can C4 survive repeated outages?'))
  note('reserveNote',[
    L('医院关键回路假设为 60 kW，已计入总需求。连续 4 小时需交付 240 kWh，考虑放电损耗后，至少要预存 253 kWh。','A 60 kW essential circuit is already part of demand. Four hours need 240 kWh delivered, or at least 253 kWh stored after allowing for discharge losses.'),
    L('若无风、光照只有 20% 且 G1 每晚中断，满电 300 kWh 专储能保首夜。仅靠剩余出力回充，第二夜关键负荷缺 112.15 kWh。','With calm air, 20% sun and G1 down each evening, a full 300 kWh reserve covers night one. Recharging from surplus alone leaves 112.15 kWh of essential demand unmet on night two.'),
    L('在此情景下让 G1 修复后于凌晨 0–6 时用 E4 的空余电功率补电，第二天需额外 266.67 kWh 燃气发电。只保护关键回路，仍需核实独立切换、消防、燃料和检修。','In that trial, use spare E4 generation from midnight to 06:00 after G1 recovers. Day two takes 266.67 kWh of extra gas generation. Only essential circuits are protected. Verify switching, fire safety, fuel and maintenance.'),
    L('以上比较为固定试算，切换上方情景可复核。','These are fixed trials. Load the scenarios above to reproduce them.')])
  put('boardTitle',L('对照沙盘上的四类能源','Four energy sources on the board'))
  put('mix',L('取项目书列出的太阳能、核能和天然气，加上风能。S2 屋顶与 E2 同属太阳能。G1 只承担配电，电池只转移电量。','Three sources from the assignment list are solar, nuclear and natural gas. Wind is the additional renewable source. S2 and E2 both use solar. G1 distributes power and batteries shift delivery in time.'))
  const sites=[
   [L('E1 · 三台风机','E1 · Three turbines'),
    L('一件底座承载三台风机。模型设定为南风，机头朝南。假设每台额定 100 kW，通常情景合计取 100 kW。实际出力要看测风、叶轮、尾流和检修条件。','One base carries three turbines facing the assumed southerly wind. The model assigns 100 kW rated per unit and 100 kW combined in the reference day. Wind records, rotors, wake and maintenance remain unverified.')],
   [L('E2 与 S2 · 地面和屋顶光伏','E2 and S2 · Ground and rooftop PV'),
    L('E2 底座 28.125 × 16.875 mm，按比例为 1,215 m²。按假设覆盖率 28% 和 0.20 kWp/m² 得 68.04 kWp。S2 初中三排蓝色顶面水平投影为 144 m²，再计 28.8 kWp。合计 96.84 kWp。','E2 measures 28.125 × 16.875 mm, equivalent to 1,215 m². At 28% coverage and 0.20 kWp/m², that gives 68.04 kWp. Three blue roof rows at middle school S2 project to 144 m², adding 28.8 kWp for a total of 96.84 kWp.')],
   [L('E3 · 微型核电候选点','E3 · Candidate microreactor site'),
    L('800 kW 是假设分配给城区的净电功率。未核准时选“E3 全天无配额”。仅凭靠水的位置无法核定冷却、洪水风险、应急规划或许可。','The 800 kW share is hypothetical net power. Choose “No E3 share all day” if unapproved. Proximity to water does not establish adequate cooling, flood safety, emergency planning or licensing.')],
   [L('E4 · 天然气热电联产','E4 · Gas combined heat and power'),
    L('假设净电上限 950 kW，补足其他电源不足。E4 的余热单列，B3、医院的供回水、热需求和损失尚未核实，不在电量里另计。增加燃气发电需要另核燃料、排放和费用。','A net 950 kW electrical ceiling covers residual demand. Recovered heat is separate. B3 and hospital heat demand, return lines and losses remain unverified. Any extra gas generation requires fuel, emissions and cost checks.')],
   [L('G1 与 C4 · 供电和隔离','G1 and C4 · Delivery and isolation'),
    L('四类电源通过 G1 的假设 2,500 kW 配电上限供给负荷。G1 共享储能与 C4 专储各按 300 kWh、150 kW 预留，分开计量。仅 C4 关键回路允许在 G1 断电时独立切换。设备位置和消防间距须另核。','All four sources use a 2,500 kW G1 delivery limit. G1 and C4 each have a proposed 300 kWh, 150 kW store with separate accounts. Only the C4 essential circuit may transfer independently during a G1 outage. Siting and fire clearances need review.')],
   [L('扩建条件 · 先核峰值，再签互济','Before expansion · Test the timing of imports'),
    L('按建议方案增至 2,050 人，全天还缺 494.21 kWh。若互济上限 220 kW，只从 18 时开始仍缺 4.88 kWh。提前至 17 时且持续至 22 时才可补足这一情景。无已签协议，不能按现有可靠容量计入。','At 2,050 residents the proposed plan still lacks 494.21 kWh. A hypothetical 220 kW import limit starting at 18:00 leaves 4.88 kWh unmet. Starting at 17:00 and continuing until 22:00 covers this case. There is no signed agreement.')]
  ]
  $('sites').innerHTML=sites.map(([title,s])=>'<div><h3>'+title+'</h3><p>'+s+'</p></div>').join('')
  const role={E1:L('风机机头朝南','Wind turbines facing south'),E2:L('光伏低边朝南','Ground PV sloping south'),E3:L('候选场址','Candidate site'),E4:L('燃气热电联产','Gas CHP'),G1:L('配电与共用储能预留','Distribution and proposed shared store'),C4:L('医院专用储能预留','Proposed hospital reserve'),S2:L('初中屋顶','Middle school roof')}
  grid('positions',[L('件号','ID'),L('定位','Feature'),'X (mm)','Y (mm)',L('摆位角度','Rotation')],Object.entries(I.positions).map(([k,v])=>[[k,role[k],fmt(v.xMm,2),fmt(v.yMm,2),fmt(v.ccwDeg,2)+'°'],false]))
  put('origin',L('从 760 × 570 mm 有效图幅左上角量到印件中心。X 向右，Y 向下，摆位角从图右逆时针量。正南在图右略偏上。','Measure from the top left of the 760 × 570 mm drawing to each model centre. X points right and Y down. Rotation is counterclockwise from right. South points slightly above the right edge.'))
  put('method',L('核对公式、假设和限制','Equations, assumptions and limitations'))
  note('math',[
   L('图上可核查的量为 200 户独栋、100 户联排、300 户公寓和各件尺寸。1 mm 相当于 1.6 m。按每户 4、2.5、2 人假设，共 1,650 人。','The board shows 200 detached homes, 100 row homes, 300 apartments and the measured part dimensions. One millimetre represents 1.6 m. Assuming 4, 2.5 and 2 people per unit gives 1,650 residents.'),
   L('每小时原负荷 = (600 × 0.85 + 人数 × 0.4) × 住宅系数 + 非住宅基数 × 公共系数。基准非住宅为 830 kW。可调额度限制在原 18 时、19 时各档需求的 25% 以内。','Original hourly load = (600 × 0.85 + people × 0.4) × home factor + other base × civic factor. Other demand starts at 830 kW. Each shifted amount is capped at 25% of each donor hour.'),
   L('E2 的低边朝南。主算例按场地覆盖率计算。“蓝色投影”测试改用 784.08 m² × 0.20 kWp/m²。两种口径互斥。S3 高中与旧版五片光伏地不计，公交亭光伏仅作自用。无逐时遮挡、气象和逆变器实测，不能年化。','E2 slopes south. The main estimate uses site coverage. The alternative uses 784.08 m² of blue projection × 0.20 kWp/m² instead. S3 and older ground arrays are excluded. Shelters serve themselves. No hourly shading, weather or inverter measurements support annual extrapolation.'),
   L('供电次序为可用光伏、风电、微堆配额、燃气、共享放电、假设互济。G1 中断时，上述通路全部停用。图中柱形为实际送到负荷的功率和未供部分，充电、弃电与未利用的发电能力单列。','Order of supply is PV, wind, E3, gas, shared discharge, then possible imports. G1 failure interrupts all those paths. Bars stack delivery to loads plus unserved demand. Charging and unused output are tracked separately.'),
   L('单程效率 η = √0.90。下一时段余电 = 上时段余电 + 充电 × η − 放电 ÷ η。共享从空开始，专储预充满。每组逆变器功率上限为容量除以 2 小时。优先用余电补专储，再补共享。停运时段每天重复，跨日保持余电。','Each direction uses η = √0.90. Next stored energy = previous energy + charge × η − discharge ÷ η. Shared storage starts empty. C4 starts full. Each inverter limit is capacity divided by two hours. Surplus charges C4 first. Outages repeat daily and stored energy carries over.'),
   L('模型按一小时平均交流功率试算。没有模拟线路潮流、爬坡、备用切换时延、老化、热网损耗或真实场址审批。结果可用于课堂比较，不可直接据此建设。','This is an hourly AC balance. It omits feeder flows, ramp rates, transfer delays, ageing, heat network losses and site approvals. Use it for classroom comparisons only.')])
  put('hourTitle',L('逐小时查看所选日的供电账，单位 kW','Selected-day hourly dispatch in kW'))
  put('sourceTitle',L('现实案例与查证入口','Real-world examples to check'))
  put('sourceCaution',L('取自项目原有文献表。案例只用于查证思路，不能证明本站功率、储能时长或购电额度。点击原始文献时需联网。','From the project bibliography. These examples illustrate methods. Local capacity, backup time and contracts require separate verification. Opening a source requires a connection.'))
  const topics={storage:L('核对功率与容量','Power and capacity'),shift:L('制冷移峰','Shifting cooling loads'),hospital:L('应急微电网','Emergency microgrids'),trade:L('互济合同','Purchase agreements')}
  $('sources').replaceChildren()
  for(const r of I.references){
    const li=document.createElement('li'),a=document.createElement('a')
    li.append(topics[r.topic]+' · ');a.href=r.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=r.cite
    li.append(a);$('sources').appendChild(li)
  }
  note('refs',[
    L('核算来源与适用范围','Sources and scope'),
    L('银溪平原项目组（2026）。1∶1600 长边版模型与件号表 [3D 打印模型及数据]。Parts.csv 与 E2、S2、S3 的 3MF 分色面。','Silverville project team. (2026). Long River 1:1600 parts and model [3D files and inventory]. Parts.csv and E2, S2, S3 material volumes.'),
    L('银溪平原项目组（2026）。负荷与电力试算 [课堂假设]。live/board/phase1/living.mjs 与 power.mjs。仅沿用曲线及负荷假设。','Silverville project team. (2026). Demand and dispatch trials [Classroom assumptions]. live/board/phase1/living.mjs and power.mjs. Only assumptions and profiles carry over.'),
    L('银溪平原项目组（2026）。1∶1600 规划审查，表 06 [情景数据]。本页用于核算与复述练习。正式展示须另核科学资料及 APA 引用。','Silverville project team. (2026). Planning review, Table 06 [Scenario data]. This tool supports calculations and practice. Check scientific claims and APA references before presenting.')])
  controls();sync();refresh()
}
$('lang').onclick=()=>{english=!english;language()}
$('scenarios').onchange=e=>choose(e.target.value)
$('reset').onclick=()=>choose(key)
$('hour').oninput=e=>{hour=+e.target.value;inspect()}
$('get').onclick=()=>{
   const keys=Object.keys(hours[0])
   const metadata=Object.keys(u)
   const titles=keys.map(k=>['day','hour'].includes(k)?k:k+(['start','stored','cStart','protectedStore','loss','residual'].includes(k)?'_kWh':'_kW'))
   const csv=[['case',...metadata.map(k=>'setting_'+k),...titles].join(','),...hours.map(r=>[custom?'custom':key,...metadata.map(k=>u[k]),...keys.map(k=>+r[k].toFixed(8))].join(','))].join('\r\n')
   const url=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}))
   const a=document.createElement('a');a.href=url;a.download='Silverville-1600-'+(custom?'custom':key)+'-72h.csv';a.click()
   setTimeout(()=>URL.revokeObjectURL(url),6000)
}
window.addEventListener('resize',()=>requestAnimationFrame(chart))
language()
</script></body></html>"""


def run():
    inputs0=inputs()
    presets=cases(inputs0)
    runs=calculations(inputs0,presets)
    checks=export(inputs0,presets,runs)
    payload=json.dumps(dict(input=inputs0,presets=presets),ensure_ascii=False,separators=(',',':'))
    model=MODEL.read_text(encoding='utf8').replace('export function trial','function trial')
    html=PAGE.replace('__DATA__',payload.replace('<','\\u003c')).replace('__SIM__',model)
    assert '__DATA__'not in html and '__SIM__'not in html
    assert not re.search(r'<script[^>]+src=|<link[^>]+href=|<img[^>]+src=|fetch\(',html,re.IGNORECASE)
    file=OUT/'Energy.html'
    file.write_text(html,encoding='utf8')
    assert file.read_text(encoding='utf8')==html
    print('Energy audit',checks['validation'])
    print('Output',OUT)


if __name__=='__main__':run()
