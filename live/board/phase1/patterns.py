"""Full size cutting masters and bench labels. Page coordinates are mm."""
from collections import Counter
from pathlib import Path
import math
from shapely.geometry import Polygon,box
from plan import (PARTS, FOOT, STRIPS, W, H, BRIDGES, DATA, OUT, TEMP, SEAM, CAT, layers,
                  ISLAND, CHANNEL, RIVER_HOMES, fmt, prepare, side, outline, savecsv)
from drawing import Book, INK, TEAL, MUTE, LINE, WHITE, BLUE, RUST, WASH, fit, arrow, mix
from maps import PDF, deck, directions, pv, ground, cross
from supplies import board_counts, part_name, bridge_pads
from rampsheet import upper_bus
from reportlab.lib.units import mm

LAYERS=Counter(t for b in PARTS.values() if b['key'] not in ['D','R'] for t in layers(b))
CUT=PDF/'Silverville-Patterns.pdf'
KEY=PDF/'Silverville-Key.pdf'
BANK=PDF/'Silverville-Water.pdf'

def arrange(pieces,gap=1.2,height=222):
    # First fit in rows. Never scale an object to fill a page.
    pages=[]
    for code,w,h,*meta in sorted(pieces,key=lambda o:(-o[2],-o[1],o[0])):
        assert w<=186 and h<=height
        found=None
        for page in pages:
            for row in page:
                if h<=row[1] and row[2]+w<=198:
                    found=row
                    break
            if found:break
            y=page[-1][0]+page[-1][1]+gap
            if y+h<=45+height:
                found=[y,h,12,[]];page.append(found);break
        if found is None:
            found=[45,h,12,[]];pages.append([found])
        found[3].append((code,found[2],found[0],w,h,*meta))
        found[2]+=w+gap
    return [[item for row in page for item in row[3]]for page in pages]

def blanks(t):
    return arrange([(b['id'],b['w'],b['d']) for b in PARTS.values()
                    if b['key'] not in ('D','R') for k in layers(b) if k==t])

def turf_pages():
    items=[]
    for patch in DATA['grass']:
        x,y,u,v=Polygon(patch['points']).bounds
        items.append((patch['id'],u-x,v-y,patch,x,y))
    return arrange(items,2)

def cutlabel(p,i,x,y,w,h):
    p.rect(x,y,w,h,None,INK,.15)
    fit(p,x+w/2,y+h/2+.8,i,w-1,2.5,'num',INK,'center',.6)
    if w>16 and h>=13:
        fit(p,x+w/2,y+h/2+4,fmt(w)+' × '+fmt(h),w-1,2,'cn',MUTE,'center')

def residential(p):
    p.head('住宅切尺','用两块 180 × 90 mm 的白板料叠成 7.5 mm 厚，沿长边切成 12 根宽 7.5 mm 的长条。','01   /   HOUSING','两人各 6 根')
    assigned=set()
    for bank in (0,1):
        y=50+bank*109
        panel=('左','右')[bank]
        counts=board_counts(panel)
        p.section(y,['西岸','东岸'][bank],
                  '独栋 {houses} 栋，每条 25 栋    /    联排 {strips} 段，共 {townhomes} 户'.format(**counts))
        homes=sorted(i for i,b in PARTS.items() if i.startswith('D') and side(b)==panel)
        strips=sorted(b['id'] for b in STRIPS if side(b)==panel)
        assert len(homes)==100 and len(strips)==12
        for row in range(6):
            v=y+7+row*14
            x=14
            p.rect(x,v,180,7.5,'#EEF1E9',LINE,.15)
            for code in (homes[row*25:row*25+25] if row<4 else
                         strips[(row-4)*6:(row-3)*6]):
                b=PARTS[code];w=b['w'];assigned.add(code)
                p.rect(x,v,w,7.5,WHITE,INK,.15)
                fit(p,x+w/2,v+4.4,code,w-.55,1.95 if row<4 else 2.2,'num',INK,'center',.65)
                if row>=4:
                    p.dot(x+.55,v+.72,.35,TEAL)
                    for j in range(1,b['units']):p.line([(x+j*4.5,v),(x+j*4.5,v+1.75)],TEAL,.18)
                    p.text(x,v+10.5,fmt(w),2,'num',MUTE)
                x+=w
            assert x<=194
            p.text(192,v+4.65,'余料',2.4,'cn',MUTE,'right')
        p.text(14,y+102,'沿黑线切断。绿色短线只画分户缝，圆点对准起始户。数字为整段长度（mm）。',2.95,'cn',TEAL)
    assert len(assigned)==224
    p.foot('横向量 180 mm，竖向量 7.5 mm。切之前先试一根。',True)

def rotor(p,cx,y):
    # Full silhouette, 30.83 mm hub height. Paper foot folds behind the mast.
    h=30.83;cy=y-h;r=8.625
    p.rect(cx-1.18,cy,2.36,h,'#FAF8F3',INK,.19)
    p.rect(cx-4,y,8,3.5,WASH,TEAL,.16)
    p.line([(cx-4,y),(cx+4,y)],TEAL,.25,[.7,.5])
    for j in range(3):
        a=math.tau*j/3-math.pi/2
        def pos(t,k):return (cx+t*math.cos(a)-k*math.sin(a),cy+t*math.sin(a)+k*math.cos(a))
        p.polygon([pos(0,-1.25),pos(r,-.36),pos(r,.36),pos(2,1.1),pos(0,1.15)],WHITE,INK,.18)
        p.line([pos(r-1.5,0),pos(r,0)],RUST,.6)
    p.dot(cx,cy,1.38,TEAL)

def patterns():
    p=Book(CUT,'白模下料纸样')
    residential(p)
    counts=Counter()
    for t in (5,2.5,1):
        packed=blanks(t)
        for j,page in enumerate(packed):
            p.head('白模板料   /   '+fmt(t)+' mm 厚', '每个框切一片，同编号按下料表叠齐。同一栋可能还要加其他厚度。浅色尺寸字在废纸上，不粘到楼面。','02   /   LAYERS',f'{j+1} / {len(packed)}     本页 {len(page)} 片')
            for i,x,y,w,h in page:
                assert x+w<=198.001 and y+h<=267.001
                cutlabel(p,i,x,y,w,h)
                counts[i,t]+=1
            if t==2.5:
                p.section(96,'住宅整片叠料','下框在 5 mm 和 2.5 mm 板上各描一次')
                p.rect(14,104,180,90,None,INK,.22)
                for k in range(1,12):p.line([(14,104+7.5*k),(194,104+7.5*k)],TEAL,.14,[2,1])
                p.note(210,'先粘整片，再分条','取 5 mm、2.5 mm 各一块，薄涂胶叠合压平。胶干后沿虚线切成 12 条，用第 1 页切尺定长。')
                p.note(238,'买不到 2.5 mm 板','用 2 mm 白色 EVA 加 0.5 mm 白卡整片叠合，先用直尺核对总厚。不要把 3 mm 板当作 2.5 mm 板。',True)
            p.foot('纸样按 100% 单面打印。编号相同的片件勿漏切。',True)
    assert counts==Counter((i,t)for i,b in PARTS.items()if b['key']not in ('D','R')for t in layers(b))
    p.head('五块光伏阵列   /   西南与东南','按外框剪成整块，不要逐格剪。用薄白卡印，沿北边加 1.5 mm 垫条。','03   /   SOLAR','1 / 2')
    for i,x,y in [('E2',14,48),('E2B',14,110),('E2C',97,110)]:
        b=PARTS[i];pv(p,x,y,b['w'],b['d'])
        p.text(x,y-1.5,i+'   '+fmt(b['w'])+' × '+fmt(b['d'])+' mm',2.6,'num')
    p.note(212,'西南两块','E2 和 E2B 合计 130 cm²。阵列在风机北边，沿检修路留出通道，不把光伏贴在风机脚下。')
    p.note(238,'东南三块','E2C 与下一页的 E2D、E2E 合计 245 cm²。S3 屋顶的小片是补充，不计入五块地面阵列。')
    p.foot('本页剪 E2、E2B、E2C。薄卡纸约 0.2 mm。',True)
    p.head('东南阵列与南端风机','两块光伏用地合计 180 × 87.5 mm。剪纸风机只做三套，其余备用。','03   /   SOLAR + WIND','2 / 2')
    for i,x in [('E2D',13),('E2E',116)]:
        b=PARTS[i];pv(p,x,49,b['w'],b['d']);p.text(x,47,i+'   '+fmt(b['w'])+' × 87.5 mm',2.8,'num')
    p.section(151,'白卡风机','塔脚沿青色虚线向后折，贴在对应的矩形底座上')
    for j,i in enumerate(['E1','E1B','E1C','备用','备用']):
        x=29+j*37
        rotor(p,x,204)
        p.rect(x-8.625,211,17.25,8,WHITE,INK,.16)
        p.text(x,216.3,i,2.7,'bold',INK,'center')
    p.note(230,'先剪直线，再修风叶','薄白卡对折贴合加硬，先剪塔身再剪叶片。太细时，保留风轮外圆的透明背衬，用白漆笔勾三叶。')
    cross(p,23,264,12,'#C84A32')
    pv(p,48,260,26,8)
    p.text(78,265,'左为医院屋面十字，右为 S3 屋顶光伏。',3,'cn',MUTE)
    p.foot('风机轮心高约 30.8 mm，风轮直径约 17.3 mm。',True)
    for n,page in enumerate(turf_pages()):
        p.head('草地剪贴   /   '+str(n+1),'先对齐 V 号，纸样放在草皮绒面朝上的一侧，沿外轮廓裁。若在背面描线，先把纸样翻面。','04   /   GREEN','V 号对应底图')
        for i,x,y,w,d,q,x0,y0 in page:
            p.polygon([(x+u-x0,y+v-y0)for u,v in q['points']],'#DAE9C7',INK,.18)
            cx,cy=Polygon(q['points']).representative_point().coords[0]
            p.c.saveState();p.c.translate(x+cx-x0,y+cy-y0)
            if w<10:p.c.rotate(-90)
            p.text(0,.8,i,2.5,'num',INK,'center');p.c.restoreState()
            for a,b,r in q['trees']:p.dot(x+a-x0,y+b-y0,.48,TEAL)
        p.foot('圆点放碎海绵，细边难剪可直接保留印刷草色。',True)
    p.c.save()
    return p.c.getPageNumber()-1

def road_templates(p,b,x):
    pads=bridge_pads(b)
    length,width,height=b['padSize']
    w,d=b['w'],b['d']
    cx=x+w/2
    seam=cx+SEAM-b['x']
    name='T2   北桥' if b['id']=='T2' else 'T5   南桥'
    p.text(x,46,name,4.2,'bold',INK)
    p.text(x+w,46,f"中心 X {fmt(b['x'])}    /    {fmt(w)} × {fmt(d)} mm 各两片",3,'cn',TEAL,'right')
    for lower,y in [(False,61),(True,88)]:
        bus=upper_bus(b)
        p.text(x,y-9.4,'下层  ·  转入滨河路' if lower else f"上层  ·  {bus} 直行，左接 {b['id']}W，右接 {b['id']}E",2.9,'bold',TEAL)
        piece=dict(b,x=cx,y=y)
        deck(p,piece)
        for u in [cx-19,cx+19]:directions(p,piece,u)
        if lower:
            for dx,dy in pads:
                p.rect(cx+dx-length/2,y+dy-width/2,length,width,'#F7C194',RUST,.14)
        p.rect(x,y-d/2,w,d,None,INK,.16)
        p.polygon([(seam,y+d/2+.35),(seam-1.05,y+d/2+2),(seam+1.05,y+d/2+2)],TEAL)
        p.text(seam+2,y+d/2+3,'中缝对位',2.5,'cn',TEAL)
    # Transfer the eight pad footprints to scrap, split the long strips last.
    for j in range(len(pads)):
        p.rect(x+length*j,105,length,width,WHITE,INK,.13)
    p.text(x+19,107,f"{b['id']} 垫块  × {len(pads)}     每块 {fmt(length)} × {fmt(width)} mm，厚 {fmt(height)} mm",2.85,'cn',INK)

def bridge_sheet(p):
    by_id={b['id']:b for b in BRIDGES}
    p.head('双层车桥与单层桥   /   5 组','7 片桥面均按外框裁，含贴纸厚约 0.8 mm。三角尖对板缝，只定位，不切断桥面。橙框为垫块粘贴位。','05   /   BRIDGES','原大下料    1∶1200')
    road_templates(p,by_id['T2'],15)
    road_templates(p,by_id['T5'],117)
    p.section(119,'从桥头看双层车桥','放大 5 倍，勿剪    /    单位 mm')
    p.rect(12,123,186,53,WASH,r=1.3)
    # 5:1 transverse section at a support. Feet sit entirely outside the road.
    for y in [133,162]:
        p.rect(21,y,75,4,INK)
        for j in range(4):
            x=31+13.75*j
            p.rect(x,y,13.75,4,'#536F76',WHITE,.17)
            p.text(x+6.875,y+3.1,'车道 '+str(j+1),2.55,'bold',WHITE,'center')
    for x in (21,88.5):
        p.rect(x,137,7.5,25,'#F7C194',RUST,.23)
        p.text(x+3.75,150.5,'垫',3,'bold',RUST,'center')
    p.text(58.5,130,'上层   /   每向 2 车道',3.1,'bold',INK,'center')
    p.text(58.5,172,'下层   /   每向 2 车道',3.1,'bold',INK,'center')
    arrow(p,58.5,146,31,146);arrow(p,58.5,146,86,146)
    p.text(58.5,144,'车行净宽 11',3.1,'bold',TEAL,'center')
    p.text(58.5,155,'净高 5',3.2,'bold',TEAL,'center')
    arrow(p,38,153,38,137);arrow(p,38,153,38,162)
    for j,(title,line) in enumerate([
        ('01   切两根垫条','用 5 mm 泡沫余料切两条 16 × 1.5，每 4 mm 切断。'),
        ('02   下层四角点胶','垫块长边顺车道，贴外沿，离桥端 0.5，不占车道。'),
        ('03   盖上层，四边对齐','两片车道都朝上。胶干后量总高 6.6，面高差 5.8。')]):
        p.text(104,131+j*16,title,3.45,'bold',TEAL)
        fit(p,104,137+j*16,line,90,3.08)
    p.text(12,183,'垫块中心相对桥心为 (±36.5, ±6.75)。每层 4 条车道各宽 2.75，两侧各留 0.5 隔离带和 1.5 步道。',3,'cn',MUTE)
    p.section(195,'铁路与上岛步行桥','以下三片原大    /    贴到同厚背卡')
    for i,x,y in [('T6',15,207),('T3W',15,225),('T3E',117,225)]:
        b=by_id[i]
        deck(p,dict(b,x=x+b['w']/2,y=y))
        p.text(x+b['w']+4,y+1,i+'   '+fmt(b['w'])+' × '+fmt(b['d'])+('   铁路' if i=='T6' else '   仅步行'),3.2,'bold',INK)
    p.text(12,236,'T3W、T3E 各留在本板，净宽 3.2 mm，两侧各 0.8 mm 矮栏。T6 中心对准板缝。',3.12,'cn',MUTE)
    p.note(243,'合板后再装桥   /   标高见 Workshop 第 4 页，四条引道另印 Ramps 一页','T2 桥心在缝东 2 mm，T5 在缝西 6 mm。每桥共 8 车道。上层两端用可移胶带接直坡，下层在桥头转入滨河路。平贴也做双层。跨缝三桥仅单侧固定，收板前整桥取下，引道各留本板。',height=24)
    p.foot('先量左侧校准尺，再核对任一车桥长 78 mm。',True)

def water():
    p=Book(BANK,'水面与桥面纸样')
    for row in range(3):
        p.head('水面衬纸   /   '+['北段','中段','南段'][row],'先沿中缝分成左右片。河道底下的矩形留作搭接，压在陆地下面。每片 60 × 190 mm。','05   /   RIVER',str(row+1)+' / 3')
        x,y=45,52
        p.rect(x,y,120,190,'#53A9BB')
        for i in range(30):
            u=x+3+(i*17)%107;v=y+3+i*6.22
            p.line([(u,v),(u+5,v-.65),(u+10,v)],'#91D7D7',.23)
        p.line([(105,y),(105,y+190)],INK,.16,[2,1])
        p.rect(x,y,120,190,None,INK,.17)
        p.text(75,49,'西岸  /  '+['北','中','南'][row],3.2,'bold',TEAL,'center');p.text(135,49,'东岸  /  '+['北','中','南'][row],3.2,'bold',TEAL,'center')
        p.note(252,'仅立体河岸用','每张底板的中缝一侧依次贴北、中、南三条，每条宽 60 mm。透明片同样分开，不跨底板粘贴。')
        p.foot('水面衬纸所在的图幅 X 范围为 320–440 mm。',True)
    p.head('陆地和河心岛','这是水道边界的核对图。用已经铺好的定位图裁河槽。下方公园是原大备用件。','05   /   ISLAND','两半分开')
    p.section(49,'沿岸分层','从上到下')
    for k,(title,description) in enumerate([
        ('1  陆地和岛','定位图贴在 1 mm 卡纸上，裁出河槽。岛沿中缝分开。'),
        ('2  水面','衬纸上覆 0.1–0.2 mm PET，只在两侧搭接处点胶。'),
        ('3  底座','保留老师发的板，不挖槽、不灌树脂。')]):
        p.text(13,60+k*8,title,3.1,'bold');p.text(53,60+k*8,description,3.05)
    p.section(92,'原大备用岛','中缝左右分别贴，在白色环路和广场上不要铺草')
    p.c.saveState();p.c.translate(105-380,101-ISLAND.bounds[1])
    p.c.clipPath(p.path(outline(ISLAND)+[outline(ISLAND)[0]]),stroke=0,fill=0)
    ground(p,True);p.c.restoreState()
    p.text(105,248,'剪下后，沿中缝切成两半。',3,'cn',TEAL,'center')
    p.note(255,'岛可直接从原定位图取下','同一处只贴一套岛。备用岛仅在切坏或需要重印时使用。')
    p.foot('主街两座上岛桥各在本板内。',True)
    bridge_sheet(p)
    assert p.c.getPageNumber()==6
    p.c.save()

def key():
    p=Book(KEY,'展板图例与标牌')
    p.head('银溪平原   /   Silverville','首期 600 户    1∶1200    1 cm = 12 m    北向上    两座双层车桥与四条落地引道','DISPLAY KEY','展示时放在板旁')
    rows=[]
    for c in CAT.values():
        k=c['key']
        group=[b for b in PARTS.values() if b['key']==k]
        ids=[b['id'] for b in group]
        code={'D':'D001–D200','A':'A01–A06','R':'R001–R100','B1':'B1 / M','B2':'B2 / O','H':'H04 / H05',
              'E1':'E1 / E1B / E1C','E2':'E2 至 E2E','park':'P1 / P4 / P5 / P7','field':'P2 / P2E','farm':'F1 / F2',
              'river':'P3','bridge':'T2 / T3 / T5','trail':'T4 / E / I / C / A','eco':'RP1–8 / BK1–2 / RG1–2','grid':'G','bus':'U1–U3','rail':'T6','reserve':'P6'}.get(k,' / '.join(ids))
        description={'D':'200 户独栋','A':'6 栋临河，每栋 50 套','R':'100 户，24 段，集中在两岸','S':'小学、初中、高中',
        'B2':'9 栋，8 栋 O 号楼在东西外围',
        'E1':'西南三台，迎南风','E2':'西南两块，东南三块','E3':'东南下游，课堂概念选址','E4':'铁路旁的燃气厂','G1':'向两岸分配电力',
        'park':'河心公园及绿地','reserve':'首期草地，约 0.93 公顷','field':'学校旁各一座','farm':'北部上游，两片均印在底图','river':'向南流经中心区','bridge':'上岛步行，南北桥双层各层 4 车道',
        'eco':'石脚、树荫座椅和雨水花园','trail':'两岸公开通行，河心岛禁车','bus':'青色实线与圆点','rail':'东西向，连接银溪站','grid':'橙色虚线，供电示意'}.get(k,str(len(ids))+' 处')
        rows.append([code,c['cn'],c['en'],description])
    end=p.table(44,[47,33,48,58],['定位编号','类别','English','如何辨认'],rows,7.4,3.04,[c['color']for c in CAT.values()])
    assert end<=277 and 'farm' in CAT
    p.foot('四栋公寓有小路直通滨河步道，A01 和 A04 从邻街接入。上层引道编号末尾 W 为西板，E 为东板。')
    labels=[(i,part_name(b))for i,b in PARTS.items() if b['key']not in ('D','R')]+[(z['id'],z['cn']) for z in DATA['zones']]
    labels += [(b['id'],b['cn']) for b in sorted(STRIPS,key=lambda b:b['id'])]
    labels += [('D%03d–%03d'%(i,i+9),'独栋 10 户')for i in range(1,201,10)]
    labels += [(bay['id'],bay['cn']) for bay in DATA['bays']]
    assert len(labels)<=126 and {'F1','F2'}<={i for i,_ in labels}
    for j in range(0,len(labels),126):
        p.head('剪贴标牌   /   选重点设施','沿框剪开，贴到细卡条或屋面旁。先标主要设施，重复住宅可只用底图和分区牌。','LABELS','六列排布')
        for n,(code,cn) in enumerate(labels[j:j+126]):
            x=12+n%6*31;y=44+n//6*11.14
            p.rect(x,y,30,10.45,WHITE,TEAL,.17,.55)
            fit(p,x+15,y+4.05,code,28,3.2,'num',TEAL,'center')
            fit(p,x+15,y+8.4,cn,28,2.85,'bold',INK,'center')
        p.foot('D 范围牌只用于编号连续的分组。立体标牌用细纸条折成 L 脚。',True)
    p.c.save()

if __name__=='__main__':
    prepare();print('pattern pages',patterns());water();key()
