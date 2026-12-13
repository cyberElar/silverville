"""Split the creek into water liners and removable cardstock bridges.

The water and the surrounding land both rest on a common paper + clear-film bed
at the river edge. The step is therefore set by the dry land backing, not by the
film or by changing the grade of the printed roads.
"""
import math
from functools import lru_cache

import shapely as sh
from reportlab.lib.units import mm

from art import (Book,INK,TEAL,BLUE,RUST,ORANGE,LINE,WHITE,MUTE,WASH,SAND,PAPER,
                 arrow,fit,mix,paragraph,tw,ruler,paper)
from parts import ZONES,SIZES,PARTS,polygon,fmt,SIZE_NAME
from terrain import WATER,area

# All four are traces of actual crossings. Centre on each wetted span except
# the removable pedestrian spine, which also runs over the two island halves.
SPECS=[("T6","城铁",62,5),("T2","北桥",64,9.2),("T3","步行桥",104,5.2),("T5","南桥",68,9.2)]


def bridge_axes():
    for i,name,L,w in SPECS:
        route=sh.LineString(ZONES[i]["lines"][0])
        cross=route.intersection(WATER)
        endpts=route if i=="T3" else cross
        p,q=endpts.coords[0],endpts.coords[-1]
        x,y=(p[0]+q[0])/2,(p[1]+q[1])/2
        a=math.atan2(q[1]-p[1],q[0]-p[0])
        deck=dict(x=x,y=y,w=L,d=w,a=-a)
        yield i,name,deck


def check_river():
    for s in SIZES.values():
        count=2 if s<1 else 3
        parts=[sh.box(x,12+570*k/count,x+84,12+570*(k+1)/count)
               for x in (336,420) for k in range(count)]
        assert sh.union_all(parts).covers(WATER)
        assert all(not (p.bounds[0]<420<p.bounds[2]) for p in parts)
    for i,name,b in bridge_axes():
        poly=polygon(b)
        assert (poly.bounds[0]<420<poly.bounds[2])==(i=="T3")
        assert all(not polygon(m).intersects(poly) for m in PARTS.values())
        # At least 2.5 mm (1.5 mm on S) bearing along the entire width, both ends.
        for end in (-1,1):
            a=-b["a"]
            d=end*(b["w"]-2.5)/2
            endcap=polygon(b|dict(x=b["x"]+math.cos(a)*d,y=b["y"]+math.sin(a)*d,w=2.5))
            assert not endcap.intersects(WATER),(i,end,endcap.intersection(WATER).area)
        assert sh.LineString(ZONES[i]["lines"][0]).intersection(WATER).difference(poly).length<.01
        if i=="T3":
            assert poly.intersection(area("P1")).area>100
    print("River liners and bridge bearings OK")


def deck(p,x,y,i,length,width,s):
    w=length*s
    h=width*s
    p.rect(x,y,w,h,{"T6":"#485B68","T2":"#869397","T5":"#889A9B","T3":"#DDB979"}[i],INK,.13)
    if i=="T6":
        for j in range(1,round(length/2)):
            p.line([(x+j*2*s,y+.6*s),(x+j*2*s,y+h-.6*s)],"#D7C0A7",.68*s)
        for k in (.25,.75):
            p.line([(x,y+k*h),(x+w,y+k*h)],WHITE,.43*s)
    elif i=="T3":
        for j in range(1,52):
            p.line([(x+j*2*s,y),(x+j*2*s,y+h)],"#A37C48",.18*s)
        for k in (.14,.86):
            p.line([(x,y+k*h),(x+w,y+k*h)],"#FAF7D9",.47*s)
    else:
        for k in (.1,.9):
            p.line([(x,y+k*h),(x+w,y+k*h)],WHITE,.54*s)
        if i=="T2":
            p.line([(x,y+.35*h),(x+w,y+.35*h)],"#00786E",1.45*s)
            p.line([(x,y+.65*h),(x+w,y+.65*h)],"#FFF3E1",1.6*s)
            p.line([(x,y+.65*h),(x+w,y+.65*h)],"#D55A14",1.14*s,[2*s,1.4*s])
        else:
            p.line([(x,y+h/2),(x+w,y+h/2)],WHITE,.53*s,[2.6*s,1.8*s])


def cross_section(p,x,y):
    """An enlarged, buildable cross-section at a near-bank location."""
    p.c.saveState()
    p.c.translate(x,y)
    p.rect(0,0,186,65,PAPER,r=1.7)
    p.rect(8,46,170,7,"#C7B291")
    p.rect(8,43.5,170,2.5,"#57B8C4")
    p.rect(8,42.2,170,1.3,"#A3E0E5")
    p.rect(8,33.5,59,8.7,"#C9C5B2")
    p.rect(119,33.5,59,8.7,"#C9C5B2")
    p.rect(8,32.4,59,1.1,"#7FAF60")
    p.rect(119,32.4,59,1.1,"#7FAF60")
    for a in (8,119):
        p.rect(a+1,30.5,52,1.9,"#689C56")
    p.rect(26,30.5,13,3,"#F1D69E")
    p.rect(146,30.5,13,3,"#F1D69E")
    for u in (20,45,50,135,142,168):
        p.dot(u,27.4,3.5,"#588A46")
        p.dot(u-1.7,26.2,2.9,"#7EAD51")
    for a in (67,119):
        p.line([(a,33.5),(a,42.2)],"#A68961",.8)
    for a in (70,81,97,108):
        p.line([(a,42.75),(a+6,42.75)],WHITE,.32)
    p.line([(67,32.5),(85,32.5)],RUST,.25,[1,.8])
    p.line([(67,42.2),(85,42.2)],RUST,.25,[1,.8])
    arrow(p,79,37.25,79,32.65,RUST,.3,1.6)
    arrow(p,79,37.25,79,42.1,RUST,.3,1.6)
    p.text(83,38.5,"岸水高差",3.1,"bold",RUST)
    p.text(37,39.4,"垫高卡纸",3.25,"bold",INK,"center")
    p.text(149,39.4,"垫高卡纸",3.25,"bold",INK,"center")
    p.text(93,51,"原有底板",3.22,"bold",INK,"center")
    p.text(93,61,"从透明片顶面量到裸岸，草绒与树冠不计入。剖面为放大示意。",3.05,"cn",MUTE,"center")
    for a,b,t,tx,ty in [(10,11,"步道与草带",32,29),(50,16,"陆地定位纸",62,32),
                        (93,10,"透明 PET",103,42.2),(135,11,"河心岛同高",128,30)]:
        p.text(a,b,t,3.25,"bold",INK)
        arrow(p,a+6,b+2,tx,ty,MUTE,.27,1.6)
    p.text(84,23,"下衬蓝绿纸",2.88,"cn",BLUE,"center")
    p.c.restoreState()


def instructions(p):
    p.head("河面比岸边低多少","两种做法选一种。有时间做立体河岸就用 05 号纸样，想快速完工就用 04 号纸样的透明贴片。","RIVER DETAIL","银溪剖面")
    cross_section(p,12,42)
    p.table(111,[32,44,49,61],["图幅","垫高层参考厚度","裸岸高于水面约","材料按两块板合计"],[
        ("S  小板","0.4–0.5 mm","0.5–0.7 mm","A3 卡纸 2 张，A4 透明片 1 张"),
        ("A2  大板","0.9–1.0 mm","1.0–1.2 mm","A2 灰卡 2 张，A4 透明片 2 张")],h=8.55,fs=3.03)
    p.text(12,143,"建议值包含定位纸与少量胶。先拿边角料试叠，以实测为准。透明片延伸到岸下，水面和岸底共用同一层。",3.13,"cn",MUTE)
    for n,(title,txt) in enumerate([
        ("01  先做水","把 05 后面的蓝绿衬条按左、右板分开，从北到南对接。用 0.1–0.2 mm 透明 PET 覆在衬条上，光滑面朝上。点胶处藏在陆地或岛下，避免在亮面上留下白点。"),
        ("02  抬高陆地","先将 01 定位图贴在整张垫高卡纸上。沿水边切出开口，留下两岸、河心岛的左右两半和弯道处靠缝的小片。遇到桥位，沿两侧河岸顺势接线。底板保持完整。"),
        ("03  对齐河岸","在底板上试摆。岛和两岸用同厚卡纸，朝水一面涂浅沙色或灰绿。若衬条边缘让陆地跷起，在远岸垫等厚废纸找平。先把岸对齐再压实，草皮退开水边 1–2 mm。"),
        ("04  最后搭桥","用硬卡纸做四段跨水桥面，桥头搭在同高的陆地上。T3 步行桥刚好跨中缝，中央由岛托住，临时点粘一端或直接架上。搬运前取下桥。")]):
        y=154+n*21.7
        p.text(12,y,title,3.44,"bold",TEAL)
        paragraph(p,43,y,txt,155,3.14,4.8,INK,limit=3)
    p.note(241,"先在纸上试一小段，避免一次性粘死",
           "把废卡、打印纸、胶和透明片按上图叠好，侧光下能看到岸线即可。整座城处在平原，岸边只做浅落差。无需挖底板，也无需灌树脂。",height=21)
    p.text(12,271,"快速做法    直接在 01 底图上贴 W1–W7，绿岸略高即可。此时没有连续的河槽，桥沿用印刷图案。",3.15,"cn",TEAL)
    p.foot("05 号衬条和 W1–W7 二选一。这里的高差是手工作法，不代表实测水位或防洪标准。")


def bridge_sheet(p,label):
    s=SIZES[label]
    small=s<1
    p.head("银溪的四处跨水桥面","立体河岸才需要本页。沿外框剪下四条桥面，背面加一层薄卡。河面和岸的叠法见制作指南第 10 页。","RIVER   /   01",SIZE_NAME[label]+"   /   100%")
    p.section(47,"从上游到下游","按实物尺寸绘制，长度已经包含两端落脚处")
    for n,(i,name,L,w) in enumerate(SPECS):
        y=55+19*n
        deck(p,12,y,i,L,w,s)
        p.text(123,y+3,i+"   "+name,3.6,"bold",INK)
        p.text(198,y+3,f"{fmt(L*s)} × {fmt(w*s)} mm",3.15,"num",TEAL,"right")
        p.text(123,y+9,["右板，沿轨道放置","右板，保留公交及配电","跨中缝，由河心岛托住","左板，顺着街道放置"][n],3.09,"cn",MUTE)
        p.line([(12,y+13),(198,y+13)],LINE,.18)
    p.section(139,"衬条按字母分板、按数字从北向南接好","下方只看位置，不用来裁剪")
    p.c.saveState()
    p.c.translate(18,146)
    u=93/570
    p.c.scale(u,u)
    p.c.translate(-295,-12)
    p.rect(295,12,250,570,WASH)
    p.polygon(list(area("P3").exterior.coords),"#64BDD1")
    p.polygon(list(area("P1").exterior.coords),"#7EB265")
    for i,name,geom in bridge_axes():
        p.polygon(list(polygon(geom).exterior.coords),INK)
        p.text(555,geom["y"]+5,i,15,"num",INK)
    for k,mark in enumerate(("L","R")):
        m=2 if small else 3
        for j in range(m):
            p.rect(336+k*84,12+j*570/m,84,570/m,None,TEAL,1.8)
            p.text(305 if k==0 else 506,35+j*570/m,f"{mark}{j+1}",14,"num",TEAL)
    p.line([(420,12),(420,582)],RUST,2.7,[9,6])
    p.c.restoreState()
    number=2 if small else 3
    length=570*s/number
    p.text(79,153,"下页每条均对齐中间板缝",3.7,"bold",TEAL)
    paragraphs=[
        f"每条裁为 {fmt(84*s)} × {fmt(length)} mm。L 右边靠缝，R 左边靠缝，按序平接。先用铅笔在底座上标位置。",
        f"从图幅顶边向下量 {fmt(12*s)} mm 放第一条。上下衬条拼好共 {fmt(570*s)} mm。若小板留了白边，先加上方的留白。",
        "在衬纸上覆平整透明片，胶藏在岸下。蓝绿色外的浅灰区与淡绿岛都要盖上垫高的陆地。水边有少量浅蓝出血，防止切边露白。",
        "先把切好的陆地临时摆到衬纸上，逐一找回中缝附近的小片。纸上的桥直接切掉，再把上方四条桥面架在干岸上。"]
    for j,t in enumerate(paragraphs):
        paragraph(p,79,163+j*20,t,119,3.25,5.05,INK,limit=3)
    p.note(249,"避免缝上积胶",
           "桥面先不粘，沿印刷线路找准角度。三座在单板上的桥可以点粘两头，T3 留作活动桥。若桥面下垂，用白卡余料在下面叠一条加强筋。")
    p.foot("L、R 是本页衬条的左右标记，和住宅编号无关。单面 100% 打印。",True)


@lru_cache(None)
def contours():
    # A shallow colour ramp along the actual meanders. The first fills extend
    # under the raised banks so a slightly imperfect cut won't show white.
    beds=[]
    for margin,col in [(3.2,"#A9D9CA"),(1.6,"#95D3CE"),(0,"#81C9C4"),(-1.7,"#6BC1C4"),
                       (-3.6,"#57B5C1"),(-6,"#42A9BA"),(-10,"#329EB3"),(-16,"#2893AC")]:
        for poly in sh.get_parts(WATER.buffer(margin,quad_segs=5)):
            beds.append((list(poly.exterior.coords),[list(r.coords) for r in poly.interiors],col))
    return beds


def print_water(p):
    p.rect(336,12,168,570,"#EDF0DD")
    p.polygon(list(area("P1").exterior.coords),"#D6E6C2")
    for pts,holes,col in contours():
        p.polygon(pts,col)
        for hole in holes:
            p.polygon(hole,"#D6E6C2")
    for name in ("P1","P3"):
        p.line(list(area(name).exterior.coords),"#508D89",.26)
    # Restrained ripples; avoid the bridges and the joint.
    for x,y in [(410,25),(432,39),(450,77),(463,127),(474,163),(447,211),(454,244),
                (445,283),(449,311),(399,320),(385,360),(425,360),(368,419),(373,473),
                (380,533),(391,567)]:
        for j,(dx,dy,a) in enumerate([(-3,-1,5),(-7,1,7),(3,1,3),(-1,3,4)]):
            streak=[(x+dx,y+dy),(x+dx+a*.5,y+dy-.38),(x+dx+a,y+dy)]
            if WATER.covers(sh.LineString(streak)):
                p.line(streak,"#B1E6E1",.39)
    for x,y in [(457,109),(455,219),(372,445),(391,544)]:
        arrow(p,x,y-5,x,y+5,"#E3FAF5",.84,3.5)


def water_sheets(p,label):
    s=SIZES[label]
    small=s<1
    count=2 if small else 3
    H=570*s/count
    W=84*s
    for halves in ([(0,1)] if small else [(0,),(1,)]):
        p.c.setPageSize((297*mm,210*mm))
        p.width,p.height=297,210
        p.begin()
        dx=61 if small else 91
        left=(297-(len(halves)*count-1)*dx-W)/2
        top=(210-H)/2
        for pos,k in enumerate(halves):
            for j in range(count):
                x=left+(pos*count+j)*dx
                p.c.saveState()
                clip=p.c.beginPath()
                clip.rect(x,top,W,H)
                p.c.clipPath(clip,stroke=0)
                p.c.translate(x-(336+k*84)*s,top-12*s-j*H)
                p.c.scale(s,s)
                print_water(p)
                p.c.restoreState()
                p.rect(x,top,W,H,None,MUTE,.14)
                t="L" if not k else "R"
                p.text(x+W/2,top-1.65,f"{t}{j+1}   "+("左板，右边靠缝" if not k else "右板，左边靠缝"),
                       2.84,"bold",INK,"center")
                p.text(x+W/2,top+H+3.8,f"{label}    /    {fmt(W)} × {fmt(H)} mm    /    100%",2.58,"bold",TEAL,"center")
        p.c.saveState()
        p.c.translate(10.3,170)
        p.c.rotate(-90)
        ruler(p,0,0)
        p.text(56,1,"银溪水面    /    北在上，沿灰线裁开",2.72,"bold",TEAL)
        p.c.restoreState()
        p.c.showPage()


def export(path,label):
    p=Book(path,"Silver Creek / "+label)
    bridge_sheet(p,label)
    water_sheets(p,label)
    p.c.save()


if __name__=="__main__":
    from parts import TEMP
    check_river()
    for k in SIZES:
        export(TEMP/("river-"+k+".pdf"),k)
    p=Book(TEMP/"profile.pdf","Water level")
    instructions(p)
    p.c.save()
