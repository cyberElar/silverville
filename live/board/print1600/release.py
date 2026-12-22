"""Cross-check each deliverable against the finished kit. Publish a handoff for classmates."""
from longboard import *
from fabricate import write,read
from manufacture import archive
from inspect_kit import load,geometry_digest
from fit import master
from pypdf import PdfReader
from reportlab.lib.units import mm
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from base64 import b64decode
import hashlib,io,csv,re

BAMBU='Silverville-Bambu-1600.zip'
BACKUP='Alternatives/Silverville-Bambu-1600-Only04.zip'
PAPER='Silverville-Paper-1600.zip'
WORKSHOP='Silverville-Workshop-1600.zip'
HTML='Silverville-Print-1600.html'
BOOK='Materials-1600.xlsx'
BLEND='Silverville-Assembly-1600.blend'
REPAIR='Silverville-R3-Only-08.zip'
PLANNING=['Planning/'+name for name in [
    'R3-Field-Notes.pdf','Change-List.csv','Access.json','RoadCheck.json','Crossings.csv',
    'Movements.csv','Gates.csv','KeepClear.csv','StreetVectors.json','Stops.csv','Journeys.csv',
    'Mobility.html','Mobility.json','Energy.html','Energy-Hourly.csv','Energy-Checks.json',
    'Sunlight.csv','Sunlight.json']]
GUIDE='Assembly-Guide-1600.pdf'
ROWS=read(TMP/'rows.json')
BY={r['id']:r for r in ROWS}
TEAMS={'上游':'01-Upstream','下游':'02-Downstream','合板':'03-Joint'}
BOARD=(760,570)
A2=(420,594);A4=(210,297);A3=(420,297)

def sha(src):
    return hashlib.sha256(src if isinstance(src,bytes)else src.read_bytes()).hexdigest()


def tab(path):
    with (OUT/path).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))


def audit_lists():
    part=tab('Parts.csv')
    assert len(part)==len(ROWS)==len(BY)==337 and {p['件号']for p in part}==set(BY)
    for data in part:
        k=data['件号'];r=BY[k]
        assert r['job']==int(data['商家盘']) and r['units']==int(data['户数'])
        assert np.allclose([float(data[t])for t in ['宽mm','深mm','高mm']],r['dims'],atol=1.e-5)
        assert r['side']==data['分工']
        assert abs(float(data['整图Xmm'])-r['x'])<.000055 and abs(float(data['整图Ymm'])-r['y'])<.000055
        assert abs(float(data['逆时针角度'])-degrees(r['angle']))<.000055
        assert abs(float(data['安装底高mm'])-r['elevation'])<.00001
        if r['side']=='合板':
            assert k in JOIN_IDS
        else:
            assert abs(float(data['本板Xmm'])+(380 if r['side']=='下游'else 0)-r['x'])<.000055
    details={}
    for board,name in TEAMS.items():
        group=tab('Teams/'+name+'.csv')
        assert group==[p for p in part if p['分工']==board]
        details[board]={'parts':len(group),'dwellings':sum(int(t['户数'])for t in group),
                         'primary':sum(t['件号']in MAIN for t in group)}
    assert [(v['parts'],v['dwellings'],v['primary'])for v in details.values()]==[(195,366,150),(138,234,122),(4,0,1)]
    addresses=tab('Addresses.csv')
    assert len(addresses)==348 and {a['地址号']for a in addresses}==set(ADDR)
    assert {a['件号']for a in addresses}==set(MAIN)
    for a in addresses:
        k=a['地址号'];v=a['件号'];g=ADDR[k]
        homes={'D':1,'R':1,'A':50}.get(k[0],0)
        assert k in BY[v].get('members',[v]) and int(a['户数'])==g.get('units',0)==homes
        assert abs(float(a['板面Xmm'])-g['x'])<.00001 and abs(float(a['板面Ymm'])-g['y'])<.00001
    assert sum(int(v['户数'])for v in addresses)==600
    peers=tab('Teams/Matching.csv')
    assert Counter(k for v in peers for k in v['相同模型的全部件号'].split())==Counter(BY.keys())
    for v in peers:
        members=v['相同模型的全部件号'].split()
        assert len(members)==int(v['正式数量'])
        assert all(geometry_digest(master(k))==geometry_digest(master(v['代表件']))for k in members)
    assert len(peers)==96 and sum(int(r['已排备用'])for r in peers)==28
    return details


def workbook():
    with ZipFile(OUT/BOOK)as z:
        assert z.testzip()is None
        assert not any('externalLink'in k or 'vba' in k.lower()for k in z.namelist())
        doc=ET.fromstring(z.read('xl/workbook.xml'))
        titles=[a.get('name')for a in doc.findall('.//{*}sheet')]
        assert titles==['材料预算','分盘收货','上板清点']
        data=[]
        for i in range(1,4):
            g=ET.fromstring(z.read('xl/worksheets/sheet%d.xml'%i))
            cells=g.findall('.//{*}c')
            assert not any(t.get('t')=='e'for t in cells)
            data.append({t.get('r'):t.findtext('{*}v')for t in cells})
        a,b,c=data
    assert a['H6']=='待补全' and all(not a.get('H'+str(j))for j in range(11,26))
    assert int(b['D19'])==337 and int(b['E19'])==28 and int(b['F19'])==365 and int(c['G5'])==600
    assert {c[f'B{i}']for i in range(9,346)}==set(BY)
    for i in range(9,346):
        r=BY[c[f'B{i}']]
        assert c[f'D{i}']==r['side']and int(c[f'E{i}'])==r['job']and int(c[f'I{i}'])==r['units']
        assert c[f'J{i}']=='待装'
    return {'tabs':titles,'quoted':False,'countedParts':337}


def models(orders):
    for k,f in [('recommended',BAMBU),('only04',BACKUP)]:
        check=orders[k]
        assert sha(OUT/f)==check['sha256']
        with ZipFile(OUT/f)as z:
            assert z.testzip()is None and len(z.namelist())==14
            items=list(csv.reader(io.StringIO(z.read('Items.csv').decode('utf-8-sig'))))[1:]
            plates=list(csv.reader(io.StringIO(z.read('Plates.csv').decode('utf-8-sig'))))[1:]
            assert len(items)==check['objects']==check['checkedToolpaths']==365
            assert len(plates)==check['projects']==11
            assert Counter(r[2]for r in items if not r[5])==Counter(BY.keys())
            assert sum(bool(r[5])for r in items)==28
            assert len(set(r[2]for r in items))==365
            if k=='recommended':
                assert (OUT/'Bambu-Items.csv').read_bytes()==z.read('Items.csv')
                assert (OUT/'Bambu-Plates.csv').read_bytes()==z.read('Plates.csv')
            for j in plates:
                data=z.read('3MF/'+j[1])
                assert sha(data)==j[-1]
                assert int(j[0]) in check['byNozzle'][j[2]]
                assert sum(r[1]==j[1]for r in items)==int(j[7])
                with ZipFile(io.BytesIO(data))as plate:
                    assert plate.testzip()is None
                    assert not any('.gcode'in n for n in plate.namelist())
                    assert ET.fromstring(plate.read('3D/3dmodel.model')).get('unit')=='millimeter'
                    for name in ('Metadata/project_settings.config','Metadata/model_settings.config','3D/3dmodel.model'):
                        raw=plate.read(name).lower()
                        assert not any(marker in raw for marker in (b':/projects/',b'\\projects\\',b'users\\',b'/users/',b'@gmail.'))
        print('Shop package OK',k,flush=True)
    standard=sorted((OUT/'Standard_3MF').glob('*.3mf'))
    assert len(standard)==12
    keys=[]
    for f in standard:
        for k,mesh in load(f.read_bytes()).items():
            assert BY[k]['standard']==f.name and geometry_digest(mesh)==geometry_digest(master(k))
            keys.append(k)
    assert Counter(keys)==Counter(BY.keys())
    return {'genericPlates':len(standard),'genericObjects':len(keys),'machineGcodeIncluded':False}


def digital():
    page=(OUT/HTML).read_text('utf8')
    assert not re.search(r'<script[^>]+src=|<link[^>]*https?:',page,re.I)
    s=page.split('<script id="payload" type="application/json">')[1].split('</script>')[0]
    data=json.loads(s)
    assert data['rows']==ROWS and len(data['spares'])==28 and len(data['contacts'])==47
    for ext in ['stl','3mf']:
        place=OUT/('Single_'+ext.upper())
        actual=list(place.rglob('*.'+ext))
        assert len(actual)==337
        for path in actual:
            k=path.stem
            assert path.parent.name==BY[k]['fileGroup']
            assert b64decode(data['files'][k][ext])==path.read_bytes()
    for pdf in ['Banks_A2_x3.pdf','Board_A2_x2.pdf']:
        assert b64decode(data['docs'][pdf])==(MAP/pdf).read_bytes()
    assert b64decode(data['map'])==(MAP/'Ground.png').read_bytes()
    for name in ['Mobility','Energy']:
        study=data['studies'][name].replace('__STUDY_GROUND__',data['map'])
        expected=(OUT/'Planning'/(name+'.html')).read_text(encoding='utf8')
        assert study.replace('\r\n','\n')==expected
    b=read(TMP/'blender/audit.json')
    assert sha(OUT/BLEND)==b['blendSHA256'] and b['reopened'] and b['objects']==b['verified3MF']==337
    assert sha(b64decode(data['terrain']))==b['groundSHA256']
    assert len(b['frames'])==10 and b['scale']==1600 and b['homes']==600 and b['addresses']==348
    for key,v in b['frames'].items():
        assert sha(OUT/'Preview'/(key+'.jpg'))==v['sha256']
    for k in ['devices','samples','engine']:b.pop(k,None)
    return dict(html=HTML,offline=True,stlFiles=337,colour3mfFiles=337,embeddedMaps=2,blender=b)


def printed(report):
    checks={MAP/'Ground.pdf':(1,BOARD),MAP/'Board_A2_x2.pdf':(2,A2),MAP/'Banks_A2_x3.pdf':(3,A2),
            OUT/GUIDE:(8,A4),OUT/'Sorting-1600.pdf':(11,A4[::-1]),MAP/'Alignment-A4.pdf':(4,A4),
            OUT/'Teams/Workcards-A4.pdf':(8,A4),OUT/'Teams/Display-A4.pdf':(4,A4[::-1]),MAP/'Junctions.pdf':(2,A3),
            OUT/'Planning/R3-Field-Notes.pdf':(8,A4),MAP/'Road-Proof.pdf':(1,A3)}
    separate=list((MAP/'Separate').glob('*.pdf'))
    assert len(separate)==3
    checks.update({f:(1,A2)for f in separate})
    for f,(n,sz)in checks.items():
        pdf=PdfReader(str(f))
        assert n==len(pdf.pages),f
        for p in pdf.pages:
            assert abs(float(p.mediabox.width)/mm-sz[0])<.002
            assert abs(float(p.mediabox.height)/mm-sz[1])<.002
    assert len(list((MAP/'Cutlines').glob('*.svg')))==5
    with ZipFile(OUT/PAPER)as z:
        assert z.testzip()is None and len(z.namelist())==2
        assert z.read('Banks_A2_x3_1600_R3.pdf')==(MAP/'Banks_A2_x3.pdf').read_bytes()
    assert sha(OUT/PAPER)==report['packageSHA256']
    assert max(abs(v-50)for v in report['rasterRulerMm'])<.12
    return {f.relative_to(OUT).as_posix():dict(pages=n,sheetMm=sz) for f,(n,sz)in checks.items()}


def checks_r3():
    access=read(OUT/'Planning/Access.json')
    proof=read(OUT/'Planning/RoadCheck.json')
    power=read(OUT/'Planning/Energy-Checks.json')
    trips=read(OUT/'Planning/Mobility.json')
    sun=read(OUT/'Planning/Sunlight.json')
    assert access['changes']['replace08']==sha(OUT/REPAIR)
    assert access['changes']['unchangedPrintGeometry']==333
    assert access['bus']['sections']==3420 and access['walking']['connectedAddresses']==348
    assert all(t['dryFootings']==2 and t['actualContactAreaOnAsphaltMm2']==0
               for t in access['publicSpace']['footbridge'].values())
    assert proof['source']=='export'and proof['crossings']==235 and proof['stripesCoveredMm2']==0
    assert proof['rampMoves']+proof['lowerMoves']==72 and proof['offsetCenterlineOverlapMm']==0
    assert len(tab('Planning/Journeys.csv'))==306 and len(tab('Planning/Change-List.csv'))==29
    assert len(tab('Planning/Energy-Hourly.csv'))==1944
    assert power['files']['hourlyCsvSHA256']==sha(OUT/'Planning/Energy-Hourly.csv')
    assert power['summary']['base'][0]['gapAt19KW']==150 and all(t['missing']<.001 for t in power['summary']['plan'])
    assert trips['sides']=={'E':242,'W':358} and trips['stats']['both']['reachable']==242
    assert trips['stats']['north']['over300']==209 and trips['stats']['withShuttle']['within400']==600
    assert trips['cases']['S1']['via']==['T3']and trips['cases']['S1b']['via']==['T5']
    assert sun['E2']['meanPct']<sun['former-E2']['meanPct'] and len(tab('Planning/Sunlight.csv'))==105
    return dict(access=access,roadUnderpass=proof,scenarioTrips=trips['stats'],siteBankHomes=trips['sides'],
                solar={k:{t:v for t,v in sun[k].items() if t!='samples'}for k in ['E2','former-E2','S2']},
                hourlyScenarios=len(power['summary']),sitesApproved=False,energyCapacityMeasured=False)


START="""Silverville 银溪平原    /    1∶1600 长边版 R3
先解压到同一文件夹。模型和图纸均已按毫米生成，输出一律 100% 实际大小。
手上若有 1∶2000 或 1∶1200 文件，请整套分开放。不要再放大 125%。

如果手上已有 1∶1600 的旧文件
  把三页 A2 全部换成带 R3 的图。车桥只替换第 08 盘，另外十盘和 28 件备件沿用。
  已经下单的组员可从项目原目录取 Silverville-R3-Only-08.zip，或从 R3 全包只取 08_Ramps_R3_1600_N04.3mf。
  这两种办法只选一种。已收到 R3 整套就不用再打第 08 盘。移位的 25 件见 Planning/Change-List.csv。
  上岛桥和 B2 留可拆，按新棕框试摆。L18 是门牌 R073，接 L19，留 0.45 mm 胶缝。

给模型店  ───────────────────
只发 Silverville-Bambu-1600.zip，询价消息.txt 可以直接复制。
11 盘各打印一次，共 365 件。内含 28 件备用，正式上板 337 件。
建议普通 PLA、AMS 多色、0.10 mm 常规层高。文件名 N02 用 0.2 mm 喷嘴，N04 用 0.4 mm 喷嘴。
先请商家按实际机型复切、报含换色废料和发货的到手价，确认后再生产。请他们按盘拍照、分袋，08 盘清支撑。
P1S 软件估算约 279.1 g，累计约 42 小时 25 分。未实机试印，工期取决于排单和并行台数。
若商家只有 0.4 mm 喷嘴，可改发项目原目录 Alternatives 里的 Only04 包。两套只选一套。
不要把整个团队资料包或单件目录交给商家重复打印。

给纸张店  ───────────────────
只发 Silverville-Paper-1600.zip。里面三页 A2 各印一张，彩色、单面、哑光，建议 140–180 g/m²。
关掉适应页面与无边距扩印。收件先量三页 50 mm 标尺、两幅 380 × 570 mm 外框和两个 356 × 170 mm 蓝框。
纸图按手册第 4 页裁。A、B 水面先贴，橙边靠中缝。岸线只剪纸，硬底板保持完整。
不用另印整板、直拼版或按页拆分的 PDF。其余说明与清点卡可以只在屏幕看。

给两位组员  ─────────────────
1　先看 Assembly-Guide-1600.pdf。第 3 页列工具和耗材，第 4 页裁纸，第 5–6 页装桥，第 7 页分组，第 8 页合板。
2　Materials-1600.xlsx 记录预算、实际收货与安装进度。默认两块底板已备好、费用两人均摊，可改。价格等询价后再填。
3　Sorting-1600.pdf 按取件前的照片核对 11 盘。Teams/Workcards-A4.pdf 按外形认件、清点和裁袋签。
   若想在桌面试拼桥，Maps/Alignment-A4.pdf 采用 A4 原大单面打印。上下页重复的 08 号墩是同一座。
4　双击 Silverville-Print-1600.html，离线按编号查位置、看朝向、核盘号、下载单件。分组清点后点右上角备份或合并进度。
   组员清单在 Teams。上游左板 195 件，下游右板 138 件，最后一起安装 B2 和岛上 3 件。
   全套 200 栋独栋、25 段联排共 100 户、6 栋公寓各 50 户，合计 600 户。无需另外购买独栋棋子。
5　仅 B2 的打印底座跨缝，岛纸也跨缝。B2、纸岛与两段上岛桥留可拆。先试放全套高架，再点胶，桥梁接缝约 1.25 mm。
   左板底图只有城铁墩脚和车站落位。铁路走向请看手册或网页。不要在底图补画高架桥身。
6　20 个站亭中 U09 较窄，请单独收好。先在余纸试胶，避免纸面起皱或被可移胶点撕坏。
7　Preview/01-Board.jpg 是装好后的参考图。Silverville-Assembly-1600.blend 使用毫米制，时间轴第 1–10 帧切换机位。
   展示用 Teams/Display-A4.pdf，前三页是图例，第 4 页可剪成标牌。路口见 Maps/Road-Proof.pdf。

演示时打开装配网页顶栏的“规划”
  两岸出行    先试 A02 至医院，关闭 T2、T5 后选择站前 W1 急救预留点。再试 A03 到 S1，切换 T3。
  能源调度    先看未干预基准情景的晚峰缺口，再试移峰和双储能。学校屋顶光伏在 S2。
  答辩核对    Planning/R3-Field-Notes.pdf 提供八页图解。出行、负荷和备用设置均为课堂情景，未获工程核准。
  合并旧清点备份时，R3 保留其余件的收货记录，旧版四条引道不自动计为已核收。

版本范围  ──────────────────
两块约 400 × 600 mm 底板竖放，长边相接，图幅 760 × 570 mm。左上游、右下游，上方东岸。北向略偏左下。
沿用组员记录中老师发放或明确认可的两张实板，每张约 60 × 40 cm，误差约 1 cm。按实板对缝，无需改比例。
保留 348 个地址和 600 户，地理东岸 242 户、西岸 358 户。制作分组按上游 366 户、下游 234 户。
这是独立的实体装配版。旧版 Ultra 漫游仍使用原视野。Checks.json 记录软件检验，不能代替实机试印。
"""

def workshop():
    # A single portable copy for the team. Avoid another raw set of 674 parts:
    # the offline viewer embeds both verified representations of every item.
    selected=['00-先看这里.txt','询价消息.txt',BAMBU,PAPER,GUIDE,BOOK,HTML,BLEND,
         'Maps/Alignment-A4.pdf','Maps/Junctions.pdf','Maps/Road-Proof.pdf','Maps/Junctions.csv','Sorting-1600.pdf',*PLANNING,
         'Parts.csv','Addresses.csv','Bambu-Items.csv','Bambu-Plates.csv','Checks.json',
         'Teams/Display-A4.pdf','Teams/Workcards-A4.pdf','Teams/Matching.csv',
         *['Teams/'+k+'.csv' for k in TEAMS.values()],
         *[f.relative_to(OUT).as_posix()for f in sorted((OUT/'Preview').glob('*.jpg'))]]
    assert len(selected)==len(set(selected))==34+len(PLANNING)
    files={key:(OUT/key).read_bytes()for key in selected}
    assert all(files.values()) and [k for k in files if k.endswith('.zip')]==[BAMBU,PAPER]
    blob=archive(files)
    target=OUT/WORKSHOP
    target.write_bytes(blob)
    with ZipFile(target)as z:
        assert set(z.namelist())==set(files)and z.testzip()is None
        assert all(z.read(k)==v for k,v in files.items())
    print('Class team folder',len(selected),'files',len(blob),'bytes',sha(blob),flush=True)


def run():
    products=read(TMP/'manufactured.json');orders=read(TMP/'orders.json')
    assembly=read(TMP/'fit.json');paper=read(TMP/'maps.json');traffic=read(TMP/'network.json')
    assert products['scale']==1600 and products['parts']==assembly['parts']==337
    assert assembly['crossSeam']==['B2']and assembly['maxInterferenceMm3']==0
    assert assembly['contact']['minimumRemainingMm']>.4 and len(assembly['contact']['gapsMm'])==9
    assert traffic['components']==[80]and traffic['crossings']==235 and traffic['landings']==4
    assert len(tab('Maps/Junctions.csv'))==traffic['nodes']
    notes=OUT/'00-先看这里.txt'
    notes.write_bytes(START.replace('\n','\r\n').encode('utf-8-sig'))
    result={
        'edition':'Long River R3 1:1600','boardMm':BOARD,'seamXmm':380,'mapCoordinates':'Upper left, X right, Y down. Angles CCW.',
        'R3':checks_r3(),
        'prints':products,'teams':audit_lists(),'partsVsGeneric3mf':models(orders),'bambu':orders,
        'interferenceAndJoints':assembly,'groundSheets':paper,'documents':printed(paper),
        'guide':read(TMP/'guide.json'),'alignment':read(TMP/'gauges.json'),'workbook':workbook(),
        'roadLayout':traffic,'digital':digital(),'physicalTestPrint':False,'vendorOrderPlaced':False,
        'shopPackages':[BAMBU,PAPER],
        'sha256':{f:sha(OUT/f) for f in [BAMBU,PAPER,HTML,BOOK,BLEND,GUIDE,'Parts.csv','Addresses.csv',
            'Sorting-1600.pdf','Maps/Alignment-A4.pdf','Teams/Workcards-A4.pdf','Teams/Display-A4.pdf',
            'Bambu-Items.csv','Bambu-Plates.csv','Maps/Junctions.csv','Maps/Junctions.pdf','Maps/Road-Proof.pdf',REPAIR,*PLANNING]}
    }
    write(OUT/'Checks.json',result)
    workshop()
    records={q.relative_to(OUT).as_posix():sha(q) for q in sorted(OUT.rglob('*'))if q.is_file()}
    assert not any(k.lower().endswith(('.lnk','.exe','.bak','.pyc','.blend1','.gcode'))for k in records)
    write(TMP/'release.json',records)
    print('Cross-check complete',len(records),'files in output.')


if __name__=='__main__':run()
