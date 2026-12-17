"""The printed workshop manual. All measurements refer to the effective map."""
from drawing import *
from plan import *
from maps import PDF, raster, RIVER, GRASS
from supplies import ITEMS, board_summary, part_name, bridge_pads
from rampsheet import upper_bus

def steps(p,y,items,start=1):
    for j,(title,line) in enumerate(items,start):
        p.rect(12,y,8,8,TEAL,r=1)
        p.text(16,y+5.55,str(j),4,'num',WHITE,'center')
        p.text(24,y+3.5,title,3.8,'bold',INK)
        lines=line.splitlines()
        assert len(lines)<=2,title
        for n,row in enumerate(lines):
            paragraph(p,24,y+9.5+n*5.4,row,173,3.3,5.4,limit=2 if len(lines)==1 else 1)
        y+=22

def intro(p):
    p.head('银溪两岸，先建好第一期','两张 40 × 60 cm 底板    /    比例 1∶1200    /    住宅 600 户    /    两人手工搭建','WORKSHOP','现场指南')
    p.c.saveState()
    p.c.translate(12,42+186*1322/2052);p.c.scale(1,-1)
    p.c.drawImage(str(OUT/'images/Silverville-Desk.jpg'),0,0,186,186*1322/2052)
    p.c.restoreState()
    p.text(12,167,'桌面图只作大小参照。按定位图摆楼，桥和引道分别用 Water 第 5 页与 Ramps 原大放样。',3,'cn',MUTE)
    p.section(181,'先做能讲清全城的部分','先一起试摆，再各自领料')
    steps(p,188,[
        ('试印和试切','先校准一张图，试切一栋独栋、一段联排和一段河岸。合板试拼岛和两岸，再分工贴楼。'),
        ('按板领料，另做 5 组桥和 4 条引道，共 11 片、12 块垫','\n'.join(map(board_summary,('左','右')))),
        ('最后布置展示','补齐四种立体发电设施、交通线和标牌，摆上图例。时间紧就先用印刷草色和简洁白模，留到下一轮再种树和做细屋顶。')])
    p.note(256,'本周课上优先试切和定位','课后 2–3 小时留给分批粘贴和复核。按实测切割速度调整装饰量。全套可手工完成。学校打印小件另见 Park 图纸。')
    p.foot('SILVERVILLE    /    从银溪站沿主街走到河心公园，再到东岸市政广场')

def supply(p):
    p.head('出门前核对材料','以下为两人合用量。采购表浅黄格可改，已有库存会从备量扣除。美工刀、直尺、剪刀和两块底板已备。','MATERIALS','先查现有材料')
    p.section(49,'手工基础用料','含立体河岸')
    p.table(55,[35,61,17,73],['材料','可搜索规格','备量','用途'],[(a,b,str(d)+c,h) for a,b,c,d,*_,h in ITEMS[:9]],h=10.7,fs=3.1)
    p.section(175,'可以买，也可以用手边的材料','材料名可直接用于搜索')
    p.table(181,[39,67,80],['项目','购买关键词','更省事的做法'],[
        ('白色模型板','方正白芯泡沫板、白色 KT 板','先量厚度。缺 2.5 mm 用 2 mm EVA 加 0.5 mm 白卡'),
        ('草坪','沙盘植绒草皮纸，浅绿短绒 A4 一张',f"用纸样第 8 页直接剪出 {len(DATA['grass'])} 块，或留底图草色"),
        ('树丛','建筑模型树粉、碎海绵，约 10 g 一袋',f"碎海绵捏 {len(DATA['trees'])} 团，直径 3–5 mm，少量点胶"),
        ('地形','纸板边角、少量老师提供的黏土','中心区为平原。黏土仅点缀绿地，房屋切直角'),
        ('工具','切割垫、铅笔、备用刀片两片','借垫板，用削尖铅笔标线。换刀请老师协助')],h=11.2,fs=3.16)
    p.note(253,'先试胶，留好 5 mm 泡沫板余料','桥垫切 8 块 4 × 1.5 × 5 mm，也可用 4 × 1.5 mm 方条切 8 段各长 5 mm。引道另切 4 块 13 × 2 mm 底垫，每块用 5 mm 泡沫叠 0.8 mm 卡片。',True)
    p.foot('底图打印、纸样与标牌的页数见下一页。备用料按实际试切结果增补。')

def printmap(p):
    p.head('打印和拼板','只选一种定位图。关闭适应页面、缩小超大页面、无边距放大和双面打印。全部选实际大小 100%。','PRINT + ALIGN','北向上')
    p.table(44,[41,43,102],['文件后缀','打印设置','用途'],[
        ('A2 或 Tiles','2 张 A2 或 12 张 A4','定位图二选一。Master 是整幅核对图，不要再缩到一张 A2'),
        ('Patterns','8 张 A4','1–5 普通纸，6–7 彩色白卡，8 草地。套在材料上描切'),
        ('Key','2 张 A4 彩色','第 1 页放旁边，第 2 页剪标牌，重叠处用纸脚外移'),
        ('Water','4 张或 1 张 A4 彩色','立体岸印第 1–3、5 页。第 4 页备用。平贴只印第 5 页'),
        ('Ramps','1 张 A4 彩色普通纸','平贴和立体岸均印。四条直引道各折一次，免 3D 打印'),
        ('NoiseScreen','选印 1 张 A4 普通纸','T6 声屏障可保留底图紫线。立体做法见第 6 页，采购表 G36 选“是”')],h=8.2)
    p.section(108,'沿 60 cm 长边拼起两板','下图为拼贴方向，示意不按原大')
    for j in range(2):
        p.rect(42+j*63,115,63,94.5,'#D8CEB7',INK,.32)
        for row in range(3):
            for col in range(2):
                x=45.2+j*59.8+29.9*col;y=117.4+29.9*row
                p.rect(x,y,29.9,29.9,WASH if j==0 else '#E0EFF4',WHITE,.4)
                p.text(x+15,y+16.5,'WE'[j]+str(row+1)+'AB'[col],4.8,'num',TEAL if not j else BLUE,'center')
    p.line([(105,114),(105,211)],RUST,.55)
    for j in range(2):
        x=25 if j==0 else 185
        p.text(x,156,'西岸' if j==0 else '东岸',4,'bold',INK,'center')
        p.text(x,163,'380 mm',3.1,'num',TEAL,'center')
        arrow(p,98+j*14,214,45+j*120,214)
    p.text(105,220,'从缝向外铺图，两张 A2 也按此方向对齐',3.4,'bold',INK,'center')
    steps(p,229,[('先划同一条顶线','两板顶边齐平，以较短板高度减 570 mm 后取一半作上留白。半幅内边贴缝，余量全留外侧。板小至 390 × 590 mm 仍可用。'),
                 ('沿角标裁纸，再量一次','A2 每张裁成 380 × 570 mm。A4 每张裁成 190 mm 正方形，边碰边，不叠纸。最靠缝的是 W 的 B 列与 E 的 A 列。')])
    p.foot('实量黑白尺应为 50 mm。差超过 0.5 mm 时检查缩放，重新试印。',True)

def bridge_profile(p,b,cx):
    # Show each bank at the bridge centreline. Horizontal dimensions are full
    # size, elevations exaggerated four times, relative to the printed road.
    x=cx-b['w']/2
    west,east=[cx+bank(b['y'],s)[0]-b['x'] for s in (-1,1)]
    seam=cx+SEAM-b['x']
    assert x<west<seam<east<x+b['w']
    p.rect(cx-45,161,90,51,WASH,r=1.4)
    p.text(cx,167,b['id']+'    /    桥心 X '+fmt(b['x'])+' mm',3.35,'bold',INK,'center')
    base=201
    p.rect(cx-44,base,west-cx+44,9,'#D4BE98')
    p.rect(east,base,cx+44-east,9,'#D4BE98')
    p.rect(west,base+3.4,east-west,5.6,RIVER)
    p.line([(seam,base),(seam,210)],INK,.25,[1,.7])
    p.text(seam+1.5,208.7,'板缝',2.6,'bold',INK)
    for sy in (0,b['deckRise']):
        p.rect(x,base-4*(sy+b['deckThickness']),b['w'],4*b['deckThickness'],INK)
    length,_,height=b['padSize']
    for dx,dy in bridge_pads(b):
        if dy>0:p.rect(cx+dx-length/2,base-4*b['deckRise'],length,4*height,'#F7C194',RUST,.2)
    p.text(cx,173,f"{b['id']}W     /     上层顶 +6.6     /     {b['id']}E",3,'bold',TEAL,'center')
    p.text(cx,184,'垫块高 5    /    两层顶面相差 5.8',2.92,'cn',MUTE,'center')
    p.text(cx,194.5,'下层顶 +0.8    /    桥头转入滨河路',3,'bold',TEAL,'center')
    p.text(cx-43,207,'西岸 0',2.85,'bold',INK)
    p.text(cx+43,207,'东岸 0',2.85,'bold',INK,'right')

def river(p):
    p.head('水面比河岸低约 1 毫米','先做 5 cm 的试样。水色用印刷衬纸，反光靠薄透明片，岸线用卡纸切出来。底板保持完整。','WATER + BRIDGES','横剖面放大示意')
    p.c.saveState()
    p.c.translate(21,6);p.c.scale(.8,.8)
    p.rect(12,44,186,65,'#EFF6F2',r=2)
    p.rect(20,90,170,11,'#DFCCAB')
    p.rect(43,85,124,5,RIVER)
    p.rect(43,82,124,3,'#BEE6EF',BLUE,.15)
    for x in [20,142]:
        p.rect(x,64,48,26,'#D4BE98')
        p.rect(x,61,48,3,GRASS)
    p.text(44,55,'定位图 + 1 mm 衬板',3.5,'bold',INK,'center')
    p.text(165,55,'河心岛同高',3.5,'bold',INK,'center')
    p.text(105,97.3,'原底板不挖槽',3.25,'bold',INK,'center')
    for y,t in [(62,'0.1–0.2 mm PET'),(69,'蓝色衬纸')]:p.text(111,y,t,3.25,'bold',BLUE,'center')
    arrow(p,111,72,111,81,BLUE)
    p.line([(68,61),(82,61)],TEAL,.3)
    arrow(p,76,71,76,61);arrow(p,76,71,76,82)
    p.text(79,76,'约 1 mm',3.2,'bold',TEAL)
    p.c.restoreState()
    steps(p,100,[
        ('沿岸开槽，岛分两半','定位图贴 1 mm 衬板压平，沿蓝色外缘切开。桥下顺岸线连切。岛与岸顶齐平，外侧可用薄卡找平。'),
        ('立体岸铺水，平贴保留底图水色','Water 第 1–3 页沿缝分开，每岸依次铺三条 60 × 190 mm 衬纸，盖同尺寸 PET，外沿贴胶。水面约低 0.8–0.9 mm。')])
    p.section(154,'两座车桥的东西向剖面','岸上路面为 0，竖向放大 4 倍，单位 mm')
    for b in ARTERIALS:bridge_profile(p,b,57 if b['id']=='T2' else 153)
    services='，'.join(upper_bus(b)+' 走 '+b['id'] for b in ARTERIALS)
    steps(p,217,[
        ('按 Water 第 5 页做双层桥，每座叠两片 78 × 15 mm 桥面',f'每层双向各 2 车道。下层在丁字口左右转入滨河路。上层直行，公交 {services}。'),
        ('按 Ramps 做四条直引道，折线下各加一个底垫','桥端平挑 15 mm 跨过滨河路，再沿 6% 直坡落地接外侧路。用可移胶带接桥，收板时揭下，四条引道各留本板。')],start=3)
    p.text(12,267,'T6 长 134、宽 9，中心 X 380。两座木桥各长 17、宽 4.8，净宽 3.2，两侧矮栏各宽 0.8。',3.2,'cn',MUTE)
    p.foot('T2、T5、T6 仅单侧固定，拆板前取下。两座木桥只供步行。',True)

def homes(p):
    p.head('把 300 户低层住宅切成 224 件','按纸样第 4 页做一张母板，再用第 1 页定长。住宅不必一栋栋搭墙和贴窗。','CUTTING','先试 D110')
    p.section(50,'一整片叠好，切十二条','5 mm ＋ 2.5 mm ＝ 7.5 mm')
    for j in range(12):
        p.rect(15,57+j*7.5,180,7.5,WASH if j%6<4 else SAND,WHITE,.16)
        p.text(17,62.2+j*7.5,('西' if j<6 else '东')+str(j%6+1),3,'bold',TEAL)
        p.text(103,62.2+j*7.5,'25 栋独栋，净长 150 mm' if j%6<4 else f'联排 L{j//6*12+j%6*6-23:02} 至 L{j//6*12+j%6*6-18:02}，按纸尺的圆点端起读',3,'cn',INK,'center')
    p.line([(15,102),(195,102)],TEAL,.44)
    p.text(105,154,'180 × 90 mm 母板示意      /      每条宽 7.5 mm，长 180 mm',3.2,'bold',TEAL,'center')
    steps(p,162,[('每人四条做独栋，另两条做联排','用刀垂直多次轻划，保留线内尺寸。独栋每 6 mm 切断一栋，底面 6 × 7.5 mm。余下的 30 mm 可补切。'),
        ('联排按 L 号整段切，按 R 号分户','先找底图圆点，按 Parts 表中顺序每 4.5 mm 画一条浅灰线。三户长 13.5 mm，四户 18 mm，五户 22.5 mm。L18 仅 R073 一户。'),
        ('沿街试摆',f"D110 离路面约 {FOOT['D110'].distance(ROAD):.1f} mm。切好一栋先对照底图，连摆三栋看是否侵入道路。切歪就修边，沿斜街按底面方向摆。"),
        ('按街段收好','在废纸盘写板别和编号，每 25 栋一组。薄胶点在底面中心，用平头工具轻推到位。先查数量再粘。')])
    p.note(252,'住宅怎样保持整齐','手工版用直角白块，联排画分户线。若有余力，参考打印版只做两类屋面变化，保持外边界和总高度。')
    p.foot('住宅合计 200 栋独栋、24 段联排、6 栋公寓。每段联排的住户顺序见 Parts 或互动沙盘。')

def public(p):
    p.head('叠出公寓、车站和公共服务','住宅条以外，再切 156 片拼成 35 件。5 mm 厚 134 片，2.5 mm 厚 2 片，1 mm 厚 20 片。','STACKING','单位均为毫米')
    p.section(47,'先数片，后粘合','纸样第 2–5 页，叠层顺序以 Parts 为准')
    def row(b):
        counts=Counter(layers(b))
        return [b['id'],part_name(b),fmt(b['w'])+' × '+fmt(round(b['d'],2)),fmt(b['h']),*[counts.get(k,'–') for k in (5,2.5,1)]]
    examples=['A02','T1','S1','S2','S3','C1','C2','C3','C4','B1','B2','B3','O01','H04','E3','E4','G1','P8']
    p.table(52,[17,37,40,20,24,24,24],['示例','用途','底面宽 × 深','总高','5 mm 片','2.5 mm 片','1 mm 片'],[row(PARTS[i]) for i in examples],h=8.3,fs=3.2)
    steps(p,218,[('对角齐平，留出胶干时间','把同编号的片放在一起，两边抵直角尺，薄胶叠齐。公寓每 3 mm 标一层。C4 顶面贴十字，S3 贴屋顶光伏。'),
        ('检查分期','B2 在银溪站以西，8 栋 O 号办公楼在城区东西外围。酒店仅 H04、H05。按底图找编号，不补跳号。')])
    fit(p,12,261,'T6 声屏障可直接描紫线。要立起来，按 NoiseScreen 剪 5 条宽 5 mm 的直条，长 25 mm 三条、105 和 45 mm 各一条。',186,3.2,'bold',TEAL)
    fit(p,12,267,'沿虚线折起 3 mm，余下 2 mm 朝住宅点胶。QW1、QW2 在轨北，QW3、QE1、QE2 在轨南。避开站台、道口和铁路桥。',186,3.2,'cn',INK)
    fit(p,12,274,f"T1 站楼中心 X {fmt(PARTS['T1']['x'])} mm，公交站点 X {fmt(STATIONS['T1'][1])} mm。站楼对准建筑底框，勿盖住站点。",186,3.35,'bold',RUST)
    p.foot('E1 风机、E2 光伏另做 8 件。224 件低层住宅 + 35 件叠板主体 + 8 件风光设施 = 267 件。')

def energy(p):
    site=PARTS['E3']
    farms=sum(f['areaM2'] for f in DATA['farms'])
    p.head('让四种电源都能被指出来','给风电、光伏、微型核电和天然气各竖一块牌。顺着橙色虚线找到 G1，再指向住宅、车站和学校。','POWER + LAND','南风由下向上')
    p.section(47,'南端的风电、光伏与微型核电','图示按同一比例缩小')
    p.c.saveState()
    p.c.translate(12,53);p.c.scale(186/760,186/760);p.c.translate(0,-452)
    p.c.clipPath(p.path([(0,452),(760,452),(760,570),(0,570),(0,452)]),stroke=0,fill=0)
    from maps import ground
    ground(p,True)
    p.c.restoreState()
    p.text(51,89,'西南  ·  三台风机和两片光伏',3.4,'bold',TEAL,'center')
    p.text(151,89,'东南  ·  E3 下游概念场址与三片光伏',3.4,'bold',TEAL,'center')
    steps(p,98,[('E1、E1B、E1C   /   西南迎风排开','纸样第 7 页取三套。塔脚折向北，风叶面朝南。中心距约 104.2 mm，折合 125 m。不要在南缘另加高楼。'),
        ('E2 至 E2E   /   贴成五片立体阵列','北边垫约 1.5 mm 卡条，南边压低，蓝色朝上。五块共 375 cm²，折合 5.4 公顷，含行距。S3 屋顶为补充。'),
        ('E3   /   东南下游微型核电',f"按第 6 页叠白块，在东岸服务路旁单独挂牌。E3 中心在整图 ({fmt(site['x'])}, {fmt(site['y'])}) mm。场址仅作课堂示意，外框不表示安全范围。"),
        ('E4 和 G1   /   铁路北侧','用不同高度和两张标牌区分燃气电厂与变电站。G1 连接电源和负荷。用底图配电线说明联网。工业雨水需与清洁雨水分开。')])
    p.section(194,'沿河从北向南找','上游 F1 西北、F2 东北，农田随底图印，不另下料')
    paragraph(p,12,203,f'两块农田共 {farms:,.1f} m²，含田间作业面，产量待核实。W0 指向板外上游的公共供水调查方向，需查农田径流。W1 在北岸工业区下游。W2 在南界，拟与邻城联测水质，涵盖 E3 下游。公共供水和下游影响需共同核实。',184,3.35,5.6,INK)
    p.note(225,'课堂要说明的限制','未核实真实防洪、环境影响、退距、风况、尾流、光伏遮阴或供电能力。需用各电源出力和负荷数据另算供需。',True)
    p.text(12,255,'参考入口   /   可点击打开，答辩时按老师要求列 APA 引用',3.45,'bold',INK)
    from plan import LINKS
    for j,(text,url) in enumerate(LINKS[:2]):
        y=262+7*j
        p.text(12,y,text,3.17,'cn',BLUE)
        p.c.linkURL(url,(12,y-4,190,y+1),relative=1,thickness=0)
    p.foot('地面光伏西南 1.872 公顷，东南 3.528 公顷。图上四种电源在首期全部建成。')

def audit(p):
    p.head('合板走一遍，再打包','以底图为准，图例放桌边，标牌不要盖住街道。可以让一位没参与制作的同学试找下面的地点。','HANDOVER','交付前核对')
    p.section(49,'课堂讲解顺序','先讲人怎么生活，再讲城市如何增长')
    steps(p,56,[('从银溪站走向河心公园',f"指 T1、站前斜街和桥头街铺。从斜街转主街，步行过 T3W，绕 P1 一圈，再经 T3E 到市政广场。岛约 {DATA['parkArea']:,} 平方米。"),
        ('沿河找六栋公寓，共 300 套','A02、A03、A05、A06 共 200 套，各有小路直通滨河步道。A01 靠车站，A04 靠学校，两栋从邻街接入。两岸步道向公众开放，公寓各户视野仍需核实。'),
        ('从住宅找工作地','从河边走向 B2 和外围的 8 栋写字楼，比较通勤路线。西北 P6 约 0.93 公顷先作公共草地，再按岗位、入住率和学位需求决定用途。')])
    p.table(126,[40,146],['逐项勾检','实物检查'],[
        ('01    住宅','200 户独栋 + 100 户联排 + 6 × 50 套公寓。R001 到 R100 均能对照到联排段'),
        ('02    公共设施','C1 市政厅、C2 法院、C3 监狱、C4 医院，S1 小学、S2 初中、S3 高中'),
        ('03    就业','B1 购物区、M 系列街铺、B2 和 8 栋 O 号办公楼、B3 工业区，能找到通勤路线'),
        ('04    交通自然','每层 4 车道。引道落地，桥下岸路通畅。步行上岛，公交、城铁、河流和球场可辨'),
        ('05    能源与农地','北有 F1、F2，南有 E3。四种电源立体立牌，G1 与配电线接入城区'),
        ('06    收纳','跨缝三桥可取下，两段上岛桥各留在本板，合板后岸线和道路连续')],h=10.7)
    p.section(212,'有打印机时任选几件','全部手工也可完成')
    paragraph(p,12,222,'Print 包有 43 款 STL 模板，或用已排盘的 3MF。按毫米原大导入，先试 00 盘，七件可抵正式件。正式盘含 267 件主体、5 组桥。T2、T5 各整桥打印一件，省去 8 个桥垫。引道和 4 个底垫仍按 Ramps 手做。',185,3.3,5.5,INK)
    paragraph(p,12,241,'按 200 × 200 mm 平台排盘，确认切片机可用边界。小平台可单独取件，最长光伏 181.5 mm，放不下直接剪纸。风叶悬空需检查支撑，学校小盘优先木桥与石脚。',185,3.3,5.5,INK)
    p.text(12,266,'切片前核对 D001 为 6 × 7.5 × 7.5 mm，A01 高 30 mm。打印件未做实机试印。',3.35,'bold',RUST)
    p.foot('展示时用自己的话说明分工、资料与 AI 使用，列 APA 引用，保留试切和调整记录。')

def generate():
    path=PDF/'Silverville-Workshop.pdf'
    p=Book(path,'Silverville 1∶1200 手工搭建指南')
    for f in (intro,supply,printmap,river,homes,public,energy,audit):f(p)
    assert p.c.getPageNumber()==9
    p.c.save()
    import pypdfium2 as pdfium
    doc=pdfium.PdfDocument(path)
    doc[3].render(scale=2.3).to_pil().convert('RGB').save(OUT/'Silverville-River.png')
    doc.close()

if __name__=='__main__':
    prepare();generate()
