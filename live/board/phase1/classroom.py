"""Make and verify the small, offline laptop handoff after building the HTML."""
from pathlib import Path
from zipfile import ZipFile
from base64 import b64decode
from hashlib import sha256
from xml.etree import ElementTree
from pypdf import PdfReader
import re
import gzip
import json
from plan import ROOT,OUT,DATA,PARTS
from build import pack

def handoff():
    board=ROOT/'Silverville-A2.html'
    html=board.read_text(encoding='utf8')
    layout=json.loads(re.search(r'<script id="data"[^>]*>([^<]+)</script>',html)[1])
    for field in ('stations','bays','approaches','bridges','farms','noiseScreens'):
        assert layout[field]==json.loads(json.dumps(DATA[field])),field
    def asset(name):
        return b64decode(re.search('<script id="'+name+'"[^>]*>([^<]+)</script>',html)[1])
    assert gzip.decompress(asset('capData'))==(ROOT/'Silverville-Capacity.html').read_bytes()
    assert asset('bridgePackData')==(OUT/'Silverville-Bridges-3D.zip').read_bytes()
    assert asset('bridgeSheets')==(OUT/'pdf/Silverville-Bridges.pdf').read_bytes()
    assert asset('downloadSchoolData')==(OUT/'Silverville-School.zip').read_bytes()
    demo=OUT/'pdf/Silverville-Demo.pdf'
    screen=OUT/'pdf/Silverville-NoiseScreen.pdf'
    assert asset('noiseSheet')==screen.read_bytes()
    assert 'id="downloadNoiseScreen"' in html
    ramps=OUT/'pdf/Silverville-Ramps.pdf'
    if not ramps.is_file():
        import rampsheet
        rampsheet.generate()
    assert asset('downloadDemoData')==demo.read_bytes()
    assert asset('archive')==(OUT/'Silverville-Workshop.zip').read_bytes()
    with ZipFile(OUT/'Silverville-Workshop.zip') as kit:
        assert kit.read(demo.name)==demo.read_bytes()
        for name in ('Silverville-Plan.json','Silverville-Bridges.csv','Silverville-Supplies.xlsx','Silverville-Ramps.pdf',screen.name):
            entry,=(item for item in kit.namelist() if item.endswith(name))
            src=OUT/'pdf'/name if name.endswith('.pdf') else OUT/name
            assert kit.read(entry)==src.read_bytes(),name
        ramp_files=[name for name in kit.namelist() if Path(name).name==ramps.name]
        assert all(kit.read(name)==ramps.read_bytes() for name in ramp_files)
    sheets=PdfReader(ramps).pages
    assert len(sheets)==1
    sheet=sheets[0]
    assert abs(float(sheet.mediabox.width)*25.4/72-210)<.1
    assert abs(float(sheet.mediabox.height)*25.4/72-297)<.1
    pattern=sheet.extract_text()
    ramp=DATA['approaches'][0]
    cut=round(ramp['sheetLength'],1)
    slope=round(ramp['sheetLength']-ramp['flat'],1)
    along,across,height=ramp['padSize']
    for a in DATA['approaches']:
        assert all(a[key]==ramp[key] for key in ('width','flat','run','sheetLength','padSize','grade'))
        assert len(a['supports'])==1 and a['supports'][0]['width']==across
        assert abs(a['supports'][0]['x']-a['points'][0][0])==a['flat']-along/2
    for label in ('T2W','T2E','T5W','T5E',str(cut),str(slope),str(height)):
        assert label in pattern,label
    assert '@@'+'GUIDE@@' not in html
    pages=PdfReader(demo).pages
    assert len(pages)==3
    cues=pages[1].extract_text()
    assert all(name in pages[0].extract_text() for name in (ramps.name,screen.name,'T6 noise barriers','声屏障'))
    for label in ('F1','F2','T2','T5','W0','W1','E3','W2','four lanes per deck','下游水质','板内市政路','U1','U3'):
        assert label in cues,label
    area=sum(f['areaM2'] for f in DATA['farms'])
    west=sum(b['x']<DATA['seam'] for b in PARTS.values())
    east=len(PARTS)-west
    assert west+east==267 and len(DATA['blocks'])==343 and sum(b.get('units',0) for b in DATA['blocks'])==600
    assert sorted(a['id'] for a in DATA['approaches'])==['T2E','T2W','T5E','T5W']
    bridges=DATA['bridges']
    assert len(bridges)==5 and sum(b.get('levels',1) for b in bridges)==7
    assert sum(len(b.get('pads',[])) for b in bridges)==8
    for b in bridges:
        if b['id'] in ('T2','T5'):
            assert (b['w'],b['d'],b['deckThickness'])==(78,15,.8)
            assert len(b['pads'])==4 and b['padSize']==[4,1.5,5]
    with ZipFile(OUT/'Silverville-Scratch.docx') as doc:
        assert not doc.testzip()
        xml=doc.read('word/document.xml')
        assert b'1,650' in xml
        draft=''.join(ElementTree.fromstring(xml).itertext())
        for label in ('21%', 'nine office buildings', 'double-decker', 'W2', 'southeast', 'F1', 'F2', f'{area:,.1f} m²',
                      'T2W','T2E','T5W','T5E','U1','U3','125.2',ramps.name,screen.name,'T6 noise barriers','声屏障',f'{west} west, {east} east'):
            assert label in draft,label
    arches=OUT/'pdf/Silverville-T2-Arches.pdf'
    with ZipFile(OUT/'Silverville-Bridges-3D.zip') as bridge_pack:
        assert bridge_pack.read(arches.name)==arches.read_bytes()
        assert bridge_pack.read('Silverville-Bridges.pdf')==(OUT/'pdf/Silverville-Bridges.pdf').read_bytes()
        assert '06_T2_Arches.3mf' in bridge_pack.namelist()
    files={p.name:p for p in [board,OUT/'Silverville-Scratch.docx',demo,ramps,screen,arches,
        OUT/'images/Silverville-Island.png',OUT/'images/Silverville-Desk.jpg']}
    files['START-HERE.txt']=f"""Silverville   /   Teacher check-in

Extract the folder first. Open Silverville-A2.html in Chrome or Edge.
Optional T2 arches can be traced from Silverville-T2-Arches.pdf. Align the four ends over the four piers. Keep the north arch higher.
Place the five T6 barrier strips only on the marked residential stretches. The project does not claim a measured noise reduction.
Press L for English, then T to start the eight-stop tour.
N and P go forward and back. Esc returns from a study or exits the tour.
Try stop 4 for the trip to City Hall. In a short meeting go to stops 1, 4 and 7.
At stop 2, find six riverside apartment buildings. Four have direct paths to the bank.
Find the outer offices, then compare B2 with the T1 station building. The bus stop
also uses T1 and sits farther west. The nine offices share 21% of work trips
in proportion to footprint area times height in this scenario.
At stop 4, compare T2 and T5. Each double-decker has four lanes per deck, two each way.
Below, local traffic turns left or right onto a riverside road at each T-junction.
Above, through traffic and buses cross over the riverside roads. Follow U1 from T1 to A5
on T2 and U3 from S1 to S3 on T5. These are bus stops. K1 and K2 are school drop-off bays.
Trace T2W, T2E, T5W and T5E along the same axis to the outer streets on the board.
Each ramp has four lanes. Check junctions and exits in the planning simulation.
Two decks do not guarantee twice the traffic flow.
At stop 5, follow the river south. W0 points to an upstream supply study beyond the map.
F1 and F2 cover {area:,.1f} m² including working space. Check fertilizer runoff after rain.
We assume no local harvest. P6 stays open. W1 is below the northern industrial area.
The proposed nuclear site E3 is in the southeast. Downstream users may still be at risk.
At stop 8, propose joint water quality checks with neighbors at W2, south of E3.

Count 600 homes, 343 numbered addresses and 267 main pieces ({west} west, {east} east).
The five bridge groups use seven handmade decks and eight spacers. For each of T2 and T5,
use two 78 × 15 × 0.8 mm decks and four 4 × 1.5 × 5 mm spacers. For 3D printing, each
road bridge prints as one piece (43 templates for main pieces and bridges). T3W and T3E
are footbridges. Attach T2, T5 and rail bridge T6 on one bank only.

Find the five purple T6 noise barriers beside homes. Keep the lines or print
{screen.name} on one A4 sheet at 100%. Check the 50 mm bar.
Cut three 25 mm strips, one 105 mm strip and one 45 mm strip, all 5 mm wide.
Fold each once. Face the 3 mm wall toward the track and glue the 2 mm tab toward the homes.
QW1 and QW2 go north of the tracks. QW3, QE1 and QE2 go south.
Keep the station, crossings, rail bridge and board seam clear. These strips are optional
and separate from the main pieces and bridges. Noise reduction has yet to be measured.

Print Silverville-Ramps.pdf once on A4 at 100%. Check the 50 mm scale before cutting.
The four ramps add four strips and four pads to the seven decks and eight spacers.
Cut each strip to {cut} × {ramp['width']} mm. Fold once, {ramp['flat']} mm from the bridge end. Keep this first
section level above the riverside road. The {slope} mm slope drops 6.6 mm over {ramp['run']} mm
horizontally (6% grade). The whole ramp covers 125 × 15 mm on the map.
Center a pad 14 mm from the bridge end under the last 2 mm of the level section.
It measures {across} mm across, {along} mm along and {height} mm high (5 mm foam + 0.8 mm card).
Keep the road below clear. Rest the high end on the upper deck by the bridge spacers.
Fix the low end to the map. Leave the bridge joint free so the bridge lifts off for packing.

Silverville-Demo.pdf has the controls, eight prompts and a page to record feedback.
Silverville-Scratch.docx is an editable planning draft. The estimates are classroom scenarios.
If the browser cannot load, use the two pictures and the guide. Web references need internet.

请先解压。双击 Silverville-A2.html，按 L 切英文，按 T 进入讲解。
N 下一站，P 上一站，Esc 返回。时间紧选第 1、4、7 站。
第 2 站对照六栋临河公寓和外围办公楼。四栋公寓有专用小路，另两栋从邻街接入。
找外围办公楼，再对照 B2 和 T1 站楼。公交站牌也叫 T1，位置更靠西。
九栋办公楼按底面积乘高度分摊全城 21% 的通勤，属于课堂假设。
北桥可选 Silverville-T2-Arches.pdf，拱脚要对齐桥墩，北高南低，别粘死板缝。
第 4 站比较 T2 和 T5。每桥上下两层，每层四车道，双向各两条，每桥共八条。
下层只走沿河和跨岸本地车流，到桥头丁字路口左转或右转接滨河路。
上层走直行车和公交。U1 从 T1 到 A5 经 T2，U3 从 S1 到 S3 经 T5。校门落客点 K1、K2 另计。
沿 T2W、T2E、T5W、T5E 指到板内外侧市政路。
四条引道各有四车道，沿桥轴线先平挑跨过滨河路，再直坡落地。
用规划模拟检查路口和出口是否限流，不能直接把通行能力翻倍。
第 5 站沿河从北往南看。W0 指向板外上游供水调查方向，取水点未定。
上游 F1、F2 共 {area:,.1f} 平方米，含田间作业面，印在底图上。查雨后面源污染，供货按零计。
P6 仍留作公共草地。W1 在北部工业区下游。E3 是东南下游微型核电候选地，图框仅示占地。
南移仍有下游风险。第 8 站提议在 E3 下游的南界 W2 与邻城联测水质，核对取水点和通报办法。

600 户、343 个编号、267 件主体（西 {west}、东 {east}）。桥另计 5 组，手工共 7 片桥面和 8 个支垫。
T2、T5 各用两片 78 × 15 × 0.8 mm 桥面和四个 4 × 1.5 × 5 mm 支垫。打印版各为一件，主体和桥共 43 个模板。
T2、T5 和铁路桥 T6 只固定一侧，拆板前先拿下整桥。T3W、T3E 各留在本板，仅供步行。

T6 住宅侧的五段紫线代表声屏障，降噪效果待测。可直接留线，也可按 100% 选印一张 A4 的 {screen.name}。
先量 50 mm 校准尺。剪宽 5 mm 的直条，长 25 mm 三条、105 和 45 mm 各一条。折起 3 mm 朝轨道，余下 2 mm 朝住宅点胶。
QW1、QW2 放轨北，QW3、QE1、QE2 放轨南。站台、道口、桥面和中缝留空。纸条不计入主体或桥梁。

Silverville-Ramps.pdf 按 100% 印一张 A4，先量 50 mm 校准尺。引道另计 4 片、4 个底垫，合计 7＋4 片、8＋4 垫。
每条直裁 {cut} × {ramp['width']} mm，距桥端 {ramp['flat']} mm 处折一次。前 {ramp['flat']} mm 平挑，余下约 {slope} mm 做直坡。
直坡水平投影 110 mm，高差 6.6 mm，坡度 6%。整条在底图上占 125 × 15 mm。
平挑段最后 {along} mm 下方放一个底垫，中心距桥端 14 mm。横向 {across}、纵向 {along}、高 {height} mm。
可用 5 mm 泡沫余料上贴 0.8 mm 卡片。避开下方滨河路。上端搭在靠桥垫一侧的上层桥面，
下端贴底图。桥端留活口，方便拆板。

核对稿第 1 页列出四个决定。演示指南第 3 页可记录老师反馈。
图纸、采购表和打印件可从网页右上角“打印底图”入口取出。
两人共同研究、搭建和讲解。三个职业只用于组织视角，还需问老师怎样签合约。
"""
    filename=OUT/'Silverville-Teacher.zip'
    pack(filename,files)
    with ZipFile(filename)as z:
        for n,p in files.items():
            assert z.read(n)==(p.read_bytes() if isinstance(p,Path) else p.encode('utf8')),n
    print(filename,len(files),'files',sha256(filename.read_bytes()).hexdigest())

if __name__=='__main__':handoff()
