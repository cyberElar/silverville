"""Cutting plates and reusable references. All sheets here print at 100% on A4."""
import math

from shapely import maximum_inscribed_circle
from art import (Book,INK,TEAL,BLUE,RUST,LINE,WHITE,MUTE,WASH,SAND,PAPER,
                 arrow,fit,mix,mini,ruler)
from parts import (DATA,PARTS,CAT,ROWS,SIZES,SIZE_NAME,LEFT_ROWS,stack_groups,side,
                   cut,dims,fmt,shape,title)
from maps import render_map
from terrain import INLAYS, stencils


def faces(s):
    # Shelf packing with shared cut lines. Preserve front-face orientation and IDs.
    needed=[(st.width,st.depth,i) for st,codes in stack_groups().items()
            for i in codes for _ in range(st.count)]
    shelves=[]
    result=[]
    for w,h,i in sorted(needed,key=lambda e:(-e[1],-e[0],e[2])):
        for row in shelves:
            if row[0]+w<=186:
                break
        else:
            row=[0,sum(r[2] for r in shelves),h]
            shelves.append(row)
        result.append((row[0]*s,row[1]*s,w*s,h*s,i))
        row[0]+=w
    assert sum(r[2] for r in shelves)<=233
    assert len(result)==100
    return result


def foam(p,s,tag):
    p.head("模型板下料图",f"板厚 {fmt(s*5)} mm，按实线切成 100 片，叠成 47 件。浅色面是下料形状，白色空隙为余料。","CUT   /   01",tag)
    x0=105-93*s
    for x,y,w,h,i in faces(s):
        b=PARTS[i]
        fill=mix(CAT[b["key"]]["color"],WHITE,.82)
        p.rect(x+x0,y+41,w,h,fill,INK,.14)
        t=min(3.1, .42*h)
        cx=x+x0+w/2
        cy=y+41+h/2
        if h>=16 and w>=9:
            p.text(cx,cy-.1,i,2.96,"num",INK,"center")
            p.text(cx,cy+3.1,{"沿深":"竖放","沿宽":"竖放","叠高":"平放","底座":"平放"}[cut(b).axis],
                   2.06,"cn",MUTE,"center")
        elif w<h:
            p.c.saveState()
            p.c.translate(cx,cy)
            p.c.rotate(-90)
            fit(p,0,t*.34,i,h-.45,t,"num",INK,"center",min_ratio=.45)
            p.c.restoreState()
        else:
            fit(p,cx,cy+t*.34,i,w-.45,t,"num",INK,"center",min_ratio=.48)
    if s<1:
        p.section(198,"把 100 片变成 47 件","同号小片放在一起，再看粘合方向")
        for k,(code,txt,t) in enumerate([
            ("A01","竖放 · 两片叠厚","A、O、C1、G1 的两片沿深度贴，H 沿宽度贴。"),
            ("B2","竖放 · 六片并排","六片 14.4 × 24 mm 沿宽度粘合，得到 18 × 14.4 × 24 mm。"),
            ("C4","平放 · 叠层加高","其余按同号平叠。E1 是风机底座，E2 用卡纸，不占模型板。")]):
            y=204+k*24
            mini(p,code,13,y+1,21,18.5)
            p.text(41,y+6,txt,3.72,"bold")
            p.text(41,y+13,t,3.03,"cn",MUTE)
            if k<2:
                p.line([(41,y+20),(198,y+20)],LINE,.24)
    p.foot("裁前量 50 mm。小片保留件号，粘合方向见下一页。",True)


def stack_table(p,s,tag):
    p.head("公共建筑与公寓拼合表","宽 × 深 × 高均为毫米。竖粘先把大片面贴在一起，再把楼立起来。平叠直接按底面向上加层。","CUT   /   02",tag)
    items=[]
    colors=[]
    for st,ids in stack_groups().items():
        for sub in ([["C2"],["C3"]] if ids==["C2","C3"] else [ids]):
            b=PARTS[sub[0]]
            id_text=", ".join(j[1:] for j in sub)
            name=sub[0] if len(sub)==1 else sub[0][0]+" "+id_text
            if len(sub)==6 and sub[0][0]=="A": name="A01–A06"
            if sub[0]=="M01": name="M01–M04"
            method={"沿宽":"竖粘加宽","沿深":"竖粘加深","叠高":"平叠","底座":"另加风机"}[st.axis]
            items.append([name,title(b),str(len(sub)),dims((st.width,st.depth),s),
                          f"{st.count} 片 {method}",dims((b["w"],b["d"],st.height),s)])
            colors.append(CAT[b["key"]]["color"])
    items.append(["E2","屋顶光伏","1",dims((25,15),s),"卡纸垫高",dims((25,15,2),s)])
    colors.append(CAT["E2"]["color"])
    y=p.table(42,[45,31,12,28,31,39],["编号","类型","件数","每片尺寸","每件用料","手工成品约"],items,
              h=8.15,fs=2.95,colors=colors)
    assert y<=247,y
    p.note(251,"同样的底面，屋顶负责传达功能",
           "C2 法院画三角门楣，C3 监狱画方格，C4 医院画白色十字。学校 S1、S2、S3 写小、初、高。手工高度按板厚简化，底面与定位图一致。")
    p.foot("表内 48 件，加上 200 栋独栋和 24 段联排，共 272 件。",True)


def row_sheet(p,s,tag):
    p.head("住宅切尺与分户线","所有色块均为实物大小。橙条竖线是切口，绿条内的白线只画分户线。按纸上从左到右的编号找朝向。","CUT   /   03",tag)
    p.section(47,"独栋住宅    /    200 栋",f"{dims((5,5),s)} mm 方条，每隔 {fmt(4*s)} mm 取一栋")
    # Mark the ruler at 5-house intervals, with a darker line at each tenth.
    n=40
    for j in range(n):
        x=13+4*s*j
        p.rect(x,54,4*s,5*s,("#F69652" if j%10<5 else "#FBC893"),INK,.115)
        if j%5==0:
            p.line([(x,54),(x,52.7)],INK,.15)
            p.text(x,51.9,str(j),2.25,"num",INK,"center")
    p.text(13+4*s*n,51.9,"40",2.25,"num",INK,"center")
    p.text(13,65.1,"40 栋为一批，做 5 批。每批核数，最后按左 94、右 106 装袋。",3.15,"cn",MUTE)
    p.section(76,"联排住宅    /    24 段，100 户",f"每户宽 {fmt(3*s)} mm，甲做 L01–L12，乙做 L13–L24")
    for j,b in enumerate(ROWS.values()):
        i=b["id"]
        left=j<12
        x,y=12+(0 if left else 95),82+(j%12)*12.6
        k=b["units"]
        p.line([(x,y+11.5),(x+90,y+11.5)],LINE,.2)
        p.text(x,y+4.8,i,3.5,"num",TEAL)
        p.text(x,y+9.2,side(b)+"板",2.65,"cn",MUTE)
        p.rect(x+10,y+3,b["w"]*s,b["d"]*s,CAT["R"]["color"],INK,.13)
        for r in range(1,k):
            px=x+10+r*3*s
            p.line([(px,y+3),(px,y+3+5*s)],WHITE,.21)
        p.text(x+28,y+4.75,f"{fmt(b['w']*s)} mm    /    {k} 户    /    "+("双坡" if j%2==0 else "单坡"),2.87,"bold")
        p.text(x+28,y+9.2,"  ".join(b["members"]),2.74,"num",MUTE)
    p.note(239,"单户段 L18 仍按联排计数",
           "保留 R073 的位置，涂同样的青绿色。屋顶单坡或双坡可以画出来。不要按连续编号猜邻居，L08、L14 和 L21 等段的户号有跳号或逆序。",height=21)
    p.text(12,270.9,"甲把 L03–L12 共 10 段交给乙。总数核对    14 × 5 户 ＋ 2 × 4 户 ＋ 7 × 3 户 ＋ 1 × 1 户 ＝ 100 户。",3.07,"bold",TEAL)
    p.foot("用所选尺寸的本页标尺，不再缩放。住宅的手工高度按方条厚度。",True)


def scenery(p,s,tag,kind):
    water=kind=="水"
    tip=("透明包装片盖在纸上描边，剪下后平贴在蓝色河面。箭头指向北，W2 与 W6 要转回去。"
         if water else "把纸样放在草皮正面再裁，按箭头朝北贴。V1、V2 先做，其他窄片可留底色。")
    p.head("水面透明片" if water else "草地与河岸贴片",tip,"CUT   /   "+("05" if water else "04"),tag)
    shapes=stencils(kind,s)
    for i,poly in shapes.items():
        ox,oy=12,41
        p.polygon([(x+ox,y+oy) for x,y in poly.exterior.coords],
                  "#C7E9F4" if water else "#D8E8BD",INK,.18)
        (u,v),(tx,ty)=list(maximum_inscribed_circle(poly,tolerance=.075).coords)
        rr=math.hypot(u-tx,v-ty)
        size=min(3.9,rr*.85)
        cx,cy=ox+u,oy+v
        if rr<2.85:
            p.c.saveState()
            p.c.translate(cx,cy)
            p.c.rotate(-90)
            p.text(0,.55,i,1.8,"num",INK,"center")
            p.c.restoreState()
            continue
        p.text(cx,cy+size*.62,i,size,"num",INK,"center")
        if i in ("W2","W6"):
            arrow(p,cx-size*.61,cy-size*.77,cx+size*.61,cy-size*.77,BLUE,.3,1.2)
        else:
            arrow(p,cx,cy-size*.3,cx,cy-size*1.14,INK,.28,min(1,size*.52))
    p.foot("贴片位置见下一页的总图。透明片只点胶在边缘。" if water else
           "V 是植被贴片号。具体位置见第 6 页。每块的上方都是北。",True)


def locator(p,s,tag):
    p.head("把贴片放回城区","下图是位置索引。两座公园先铺，窄绿带可以只加零星树冠。所有贴片避开了主要线路和两板中缝。","CUT   /   06",tag)
    # A full route plan, and a second large detail of the river on the right.
    p.c.saveState()
    p.c.translate(10,41)
    p.c.scale(190/840,190/840)
    render_map(p,False)
    for pch in INLAYS:
        p.polygon(list(pch.poly.exterior.coords),"#14738F" if pch.kind=="水" else "#497837",WHITE,1.1)
    p.line([(420,12),(420,582)],INK,.75,[5,4])
    p.c.restoreState()
    # Spread leaders to four well-separated banks so that they can be read on A4.
    for group,x in [(["V1","W1","V7","V8","V4","W5","V5","V6","V9","W6","V12","W7"],79),
                    (["V2","W2","V10","W3","V11","V3","W4"],134)]:
        group=sorted([q for q in INLAYS if q.id in group],key=lambda q:q.poly.centroid.y)
        Y=45
        for a in group:
            px,py=maximum_inscribed_circle(a.poly,.1).coords[0]
            tx,ty=10+px*190/840,41+py*190/840
            r=1 if x>100 else -1
            if a.id in ("V1","V2"):
                cx=26 if a.id=="V1" else 186
                cy=71 if a.id=="V1" else 74
            else:
                cy=max(Y,min(ty,169))
                cx=x
                if a.id in ("W5","V4","V5","V6","V9","W6","V12","W7"):
                    cy={"V4":103,"W5":112,"V5":120,"V6":128,"V9":136,"W6":144,"V12":152,"W7":163}[a.id]
                Y=cy+8
            col=BLUE if a.kind=="水" else "#35602C"
            for ink,stroke in [(WHITE,1.16),(col,.38)]:
                p.line([(cx,cy),(tx,ty)],ink,stroke)
            p.dot(tx,ty,.82,col,WHITE,.29)
            p.rect(cx-5.5,cy-2.6,11,5.2,WHITE,col,.28,.7)
            p.text(cx,cy+1.1,a.id,3.12,"num",col,"center")
    p.section(186,"拼缝怎么处理","先干放对齐，再固定两侧")
    p.table(191,[28,58,100],["贴片","位置","做法"],[
        ("V1 / V2","西北公园 / 东北缓冲带","保留白色环道，树冠沿外缘疏密相间。"),
        ("V3–V6","河心岛","两边留缝，步行桥经过的位置不加厚。"),
        ("V7–V9","西岸绿带","沿浅绿底色找相同弧线。短片也可用绿笔替代。"),
        ("V10–V12","东岸绿带","球场及交通线留在底图上。"),
        ("W1–W7","银溪水面","蓝底上覆透明片即可，河流向下游南方流动。")],h=8.45,fs=3.07)
    p.note(248,"不必逐片贴满",
           "贴片覆盖的是主要可见区域。保留底图上的浅滩、桥面和步道。若透明片反光过强，撤掉部分贴片，保留印刷的蓝色和水流箭头。")
    p.foot("这页仅供定位，不能用来量取建筑尺寸。")


def cards(p,s,tag):
    p.head("屋顶色贴与能源标识","可选。沿细框剪开，白底标牌竖放在板边。彩色小片可贴屋顶，也可直接用笔画同样的图案。","CUT   /   07",tag)
    p.section(47,"联排整段屋顶贴","从左到右依次 L01–L24，白线分户")
    for n,(i,b) in enumerate(ROWS.items()):
        x=12+31*(n%6)
        y=52+10.5*(n//6)
        p.text(x,y+3.7,i,3.1,"num",INK)
        p.rect(x+8.7,y,b["w"]*s,5*s,("#07887B" if n%2 else "#1CAD97"),INK,.13)
        if n%2==0:
            p.line([(x+8.7,y+2.5*s),(x+8.7+b["w"]*s,y+2.5*s)],INK,.17)
        for j in range(1,b["units"]):
            u=x+8.7+3*s*j
            p.line([(u,y),(u,y+5*s)],WHITE,.21)
    p.section(101,"独栋连续色贴","五条，每条 40 个屋面。先贴整条，再沿线分切。")
    for r in range(5):
        for c in range(40):
            x,y=12+c*4*s,107+r*7
            p.rect(x,y,4*s,5*s,"#F59B47" if not c%2 else "#D87337",INK,.09)
            p.line([(x+2*s,y+c%2*s),(x+2*s,y+(5-c%2)*s)],WHITE,.14)
            if c%2:
                for dy in (0,5):
                    for dx in (0,4):
                        p.line([(x+dx*s,y+dy*s),(x+2*s,y+(1 if not dy else 4)*s)],WHITE,.12)
    p.section(150,"可剪的屋面与风机","实物太小时，直接画上同款符号即可")
    for i in range(6):
        x=12+17*i
        p.rect(x,156,13*s,10*s,CAT["A"]["color"],INK,.13)
        p.text(x+6.5*s,156+6*s,f"A0{i+1}",3*s,"num",INK,"center")
    p.rect(116,156,25*s,15*s,CAT["E2"]["color"],INK,.12)
    for n in range(1,5):
        p.line([(116+n*5*s,156),(116+n*5*s,156+15*s)],WHITE,.14)
    for n in range(1,3):
        p.line([(116,156+n*5*s),(116+25*s,156+n*5*s)],WHITE,.14)
    p.text(116,176,"E2 放大样片",2.68,"cn",MUTE)
    p.rect(12,171,35*s,26*s,CAT["C4"]["color"],INK,.12)
    p.rect(12+15*s,171+5.5*s,5*s,15*s,WHITE)
    p.rect(12+10*s,171+10.5*s,15*s,5*s,WHITE)
    for n in range(2):
        x=157+n*20
        p.rect(x,156,12*s,24*s,"#DFF1F6",INK,.14)
        p.line([(x,156+20*s),(x+12*s,156+20*s)],INK,.17,[.8,.5])
        p.line([(x+6*s,156+6*s),(x+6*s,156+20*s)],INK,1.15*s)
        for a in (0,120,240):
            p.line([(x+6*s,156+6*s),(x+(6+5*math.sin(math.radians(a)))*s,156+(6-5*math.cos(math.radians(a)))*s)],BLUE,1.26*s)
        p.dot(x+6*s,156+6*s,1*s,WHITE,BLUE,.23)
    p.text(156,186,"E1 折脚，另备 1 张",2.64,"cn",MUTE)
    for i in range(3):
        b=PARTS["S"+str(i+1)]
        x=52+i*20
        p.rect(x,173,b["w"]*s,b["d"]*s,CAT["S"]["color"],INK,.15)
        p.text(x+4*s,173+b["d"]*s*.5+1*s,b["id"],3*s,"num",WHITE,"center")
        if i==2:
            for n in range(3):
                p.rect(x+(8+3.5*n)*s,174,3*s,3*s,"#162D52",WHITE,.09)
    p.text(52,191,"S3 右侧小格代表本地屋顶光伏。",2.78,"cn",MUTE)
    p.section(208,"供电示意牌","立在板边或放在图例旁，保留厂区和道路的空间")
    for j,(i,txt) in enumerate([("E1","区域风电"),("E2","本地屋顶光伏"),("E3","区域核能"),("E4","区域天然气"),("G1","变电站")]):
        x=12+37.5*j
        p.rect(x,213,35.5,24,WHITE,LINE,.25)
        p.rect(x+2,215,8,8,CAT[i]["color"])
        p.text(x+6,228,i,3.5,"num",INK,"center")
        fit(p,x+12,220,txt,22,3.1,"bold")
        fit(p,x+12,226,CAT[i]["en"],22,2.85,"en",MUTE)
        p.line([(x,231),(x+35.5,231)],MUTE,.14,[1,1])
    p.note(248,"风、核、气分别标明来源，光伏另指向屋顶",
           "竖牌沿虚线折出底脚。E2 格片放在东北角展示细节，S3 小格才表示屋顶位置。区域电源采用示意模型，不代表厂址或实际供电比例。")
    p.foot("沿屋面剪贴请用薄纸，底脚标牌可另粘卡纸。实际大小 100%。",True)


def export(path,label):
    p=Book(path,"Cutting patterns / "+label)
    s=SIZES[label]
    tag=SIZE_NAME[label]+"     /     100%"
    foam(p,s,tag)
    stack_table(p,s,tag)
    row_sheet(p,s,tag)
    for k in ("草","水"):
        scenery(p,s,tag,k)
    locator(p,s,tag)
    cards(p,s,tag)
    p.c.save()


if __name__=="__main__":
    from parts import TEMP
    for label in SIZES:
        export(TEMP/("cut-"+label+".pdf"),label)
