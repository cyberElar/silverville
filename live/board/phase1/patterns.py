"""Full size cutting masters and bench labels. Page coordinates are mm."""
from collections import Counter
from pathlib import Path
import math
from shapely.geometry import Polygon,box
from plan import (PARTS, FOOT, STRIPS, W, H, BRIDGES, DATA, OUT, TEMP, SEAM, CAT, layers,
                  ISLAND, CHANNEL, RIVER_HOMES, fmt, prepare, side, outline, savecsv)
from drawing import Book, INK, TEAL, MUTE, LINE, WHITE, BLUE, RUST, WASH, fit, arrow, mix
from maps import PDF, deck, pv, ground, cross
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
        p.section(y,['西岸','东岸'][bank],'4 条独栋，每条 25 栋    /    2 条联排，每条 6 段')
        homes=sorted(i for i,b in PARTS.items() if i.startswith('D') and (b['x']>=380)==bool(bank))
        assert len(homes)==100
        for row in range(6):
            v=y+7+row*14
            x=14
            p.rect(x,v,180,7.5,'#EEF1E9',LINE,.15)
            for code in (homes[row*25:row*25+25] if row<4 else
                         [b['id']for b in STRIPS[bank*12+(row-4)*6:bank*12+(row-3)*6]]):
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
        p.text(75,49,'西岸 W'+str(row+1),3.2,'bold',TEAL,'center');p.text(135,49,'东岸 E'+str(row+1),3.2,'bold',TEAL,'center')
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
    p.head('桥面   /   共五件','沿外框剪下，贴到约 0.8 mm 厚卡纸上。T2、T5、T6 只固定一端，便于拆开。','05   /   BRIDGES','实际尺寸')
    for j,b in enumerate(BRIDGES):
        y=59+j*33
        p.text(13,y-10.5,b['id']+'    '+fmt(b['w'])+' × '+fmt(b['d'])+' mm',3.3,'num',INK)
        deck(p,dict(b,x=13+b['w']/2,y=y))
        p.text(151,y+1,'无车木桥 · 17 × 4.8' if j in (2,3) else ['铁路桥','北桥 · 双向四车道','','','南桥 · 双向四车道'][j],3,'bold',TEAL)
    p.note(214,'对齐桥头','T2、T5 各 78 × 15 mm。对准四条车道，北桥中心在中缝东 2 mm，南桥在中缝西 6 mm。T3W、T3E 仅供步行。')
    p.note(241,'若采用平贴','直接保留印在底图上的河水和岛，只剪本页桥面叠贴即可。不要把两张底板粘死。',True)
    p.foot('先试拼，跨缝桥收纳时取下或单侧掀起。',True)
    p.c.save()

def key():
    p=Book(KEY,'展板图例与标牌')
    p.head('银溪平原   /   Silverville','首期 600 户    1∶1200    1 cm = 12 m    北向上    站前斜街与公共滨水步道','DISPLAY KEY','展示时放在板旁')
    rows=[]
    for c in CAT.values():
        k=c['key']
        group=[b for b in PARTS.values() if b['key']==k]
        ids=[b['id'] for b in group]
        code={'D':'D001–D200','A':'A01–A06','R':'R001–R100','B1':'B1 / M','B2':'B2 / O','H':'H04 / H05',
              'E1':'E1 / E1B / E1C','E2':'E2 至 E2E','park':'P1 / P4 / P5 / P7','field':'P2 / P2E',
              'river':'P3','bridge':'T2 / T3 / T5','trail':'T4 / E / I / C / A','eco':'RP1–8 / BK1–2 / RG1–2','grid':'G','bus':'U1–U3','rail':'T6','reserve':'P6'}.get(k,' / '.join(ids))
        description={'D':'200 户独栋','A':'6 栋，每栋 50 套','R':'100 户，24 条整段','S':'小学、初中、高中',
        'E1':'西南三台，迎南风','E2':'西南两块，东南三块','E3':'北段临水工业区','E4':'铁路旁的燃气厂','G1':'向两岸分配电力',
        'park':'河心公园及绿地','reserve':'首期草地，约 0.93 公顷','field':'学校旁各一座','river':'向南流经中心区','bridge':'上岛桥步行，南北桥各四车道',
        'eco':'石脚、树荫座椅和雨水花园','trail':'两岸公开通行，河心岛禁车','bus':'青色实线与圆点','rail':'东西向，连接银溪站','grid':'橙色虚线，供电示意'}.get(k,str(len(ids))+' 处')
        rows.append([code,c['cn'],c['en'],description])
    p.table(44,[47,33,48,58],['定位编号','类别','English','如何辨认'],rows,7.85,3.04,[c['color']for c in CAT.values()])
    p.foot('主动线   银溪站 / 商业街 / 河心公园 / 市政广场     •     西北草地留作未来发展')
    labels=[(i,b['cn'])for i,b in PARTS.items() if b['key']not in ('D','R')]+[(z['id'],z['cn']) for z in DATA['zones']]
    labels += [('L%02d'%j,'联排 '+str(STRIPS[j-1]['units'])+' 户')for j in range(1,25)]
    labels += [('D%03d–%03d'%(i,i+9),'独栋 10 户')for i in range(1,201,10)]
    labels += [('K1','西校区落客'),('K2','东校区落客')]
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
