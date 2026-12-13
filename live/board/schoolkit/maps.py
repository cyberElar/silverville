"""Physical templates in actual millimetres, both full sheets and home-printer tiles."""
from functools import lru_cache
import math

import shapely as sh
from reportlab.lib.units import mm

from parts import DATA, PARTS, ROWS, ZONES, CAT, polygon, fmt, SIZES
from art import paper, INK, MUTE, WHITE, TEAL, BLUE, ruler, fit
from terrain import INLAYS, area, KEEP


@lru_cache(None)
def pins():
    # A roof hides its own address. Give each key location a readable second code
    # beyond the footprint, without putting its leader through another building.
    masks=sh.union_all([polygon(b) for b in PARTS.values()]).buffer(.42)
    obstacles=sh.union_all([sh.LineString(r["points"]).buffer(r["w"]/2) for r in DATA["streets"]]+
                           [sh.LineString(e).buffer(z["width"]/2) for z in ZONES.values()
                            if z["width"] for e in z["lines"]]+[v.poly for v in INLAYS])
    frame=sh.box(15,13,825,581).difference(sh.box(418,0,422,594))
    sh.prepare(masks)
    sh.prepare(frame)
    sh.prepare(obstacles)
    done=[]
    result=[]
    for b in [q for q in PARTS.values() if q["key"]=="A" or "cn" in q]+list(ROWS.values()):
        outline=polygon(b)
        x,y=b["x"],b["y"]
        row=b["key"]=="R"
        w,h=(9.3,4.85) if row else (12.4,6.4)
        valid=[]
        for n in range(16):
            u,v=math.cos(n*math.pi/8),math.sin(n*math.pi/8)
            edge=outline.intersection(sh.LineString([(x,y),(x+u*65,y+v*65)])).length
            start=x+u*edge,y+v*edge
            for gap in (2.6,4.8,7.5,11,16,22,30):
                X,Y=start[0]+u*(gap+w/2),start[1]+v*(gap+h/2)
                rect=sh.box(X-w/2,Y-h/2,X+w/2,Y+h/2)
                line=sh.LineString([start,(X,Y)])
                if not frame.covers(rect) or not frame.covers(line) or masks.intersects(rect):
                    continue
                if line.intersection(masks).length>1.25 or any(
                        rect.intersects(p) or line.intersects(p) for p in done):
                    continue
                score=gap+(1.2 if n%4 else 0)+(45 if obstacles.intersects(rect) else 0)
                valid.append((score,n,gap,X,Y,rect,line,start))
                if score==gap:
                    break
        assert valid,b["id"]
        _,_,_,X,Y,rect,line,start=min(valid,key=lambda a:a[:3])
        done.extend((rect.buffer(.32),line.buffer(.16)))
        result.append(dict(id=b["id"],key=b["key"],w=w,h=h,x=X,y=Y,start=start))
    assert len(result)==46
    return result


@lru_cache(None)
def zone_marks():
    """Place permanent short labels clear of parks, paths, buildings and appliqués."""
    ignored=[sh.box(417,0,423,594),KEEP]
    for z in pins():
        ignored.extend([sh.box(z["x"]-z["w"]/2,z["y"]-z["h"]/2,
                               z["x"]+z["w"]/2,z["y"]+z["h"]/2),
                        sh.LineString([z["start"],(z["x"],z["y"])])])
    mask=sh.union_all(ignored+[area(f"P{n}") for n in range(1,8)]).buffer(.7)
    frame=sh.box(16,14,824,580)
    sh.prepare(mask)
    labels=[]
    from shapely.ops import nearest_points
    for i,txt,x,y in [("P1","河心岛",388,341),("P2","球场",445,480),
                      ("P3","银溪",457,128),("P4","西岸",336,410),
                      ("P5","东岸",484,225),("P6","林地公园",132,114),
                      ("P7","缓冲带",763,122)]:
        w,h=11+4.2*len(txt),7.2
        zone=area(i)
        # Prefer the nearby bank, with enough breathing room for a leader.
        def choose():
            for radius in range(0,100,3):
                for k in range(20):
                    X=x+radius*math.cos(k*math.pi/10)
                    Y=y+radius*math.sin(k*math.pi/10)
                    rect=sh.box(X-w/2,Y-h/2,X+w/2,Y+h/2)
                    if not frame.contains(rect) or mask.intersects(rect):
                        continue
                    if any(rect.distance(old)<2 for old,*_ in labels):
                        continue
                    a,b=nearest_points(rect,zone)
                    lead=sh.LineString([a,b])
                    if lead.intersects(ignored[0]) or any(lead.intersects(v) for v in ignored[2:]):
                        continue
                    if any(lead.intersects(poly) for poly in OUTLINES):
                        continue
                    if any(lead.intersects(q.poly) for q in INLAYS if q.kind=="草"):
                        continue
                    return rect,lead,i,txt
            raise ValueError(i)
        labels.append(choose())
    return labels


OUTLINES=[polygon(b) for b in PARTS.values()]


def render_map(p,labels=True,bounds=None):
    paper.ground(p,printed=True)
    if labels:
        blocks=DATA["blocks"]
        marks=pins()
        if bounds is not None:
            # Limit searchable PDF text to this physical sheet, not all tiles.
            blocks=[b for b in blocks if bounds.intersects(polygon(b))]
            marks=[q for q in marks if bounds.intersects(sh.union_all([
                sh.LineString([q["start"],(q["x"],q["y"])]),
                sh.box(q["x"]-q["w"]/2,q["y"]-q["h"]/2,q["x"]+q["w"]/2,q["y"]+q["h"]/2)]))]
        for left in (True,False):
            paper.footprints(p,left,marks,blocks)
        for rect,lead,i,txt in zone_marks():
            if bounds is not None and not (bounds.intersects(rect) or bounds.intersects(lead)):
                continue
            color=BLUE if i=="P3" else "#397341"
            a,b,c,d=rect.bounds
            p.line(list(lead.coords),WHITE,1.1)
            p.line(list(lead.coords),color,.4)
            p.dot(*lead.coords[-1],.95,color,WHITE,.24)
            p.rect(a,b,c-a,d-b,WHITE,color,.24,1.2)
            p.text((a+c)/2,(b+d)/2+1.15,i+" "+txt,3.46,"bold",color,"center")
    else:
        for b in PARTS.values():
            p.polygon(polygon(b).exterior.coords[:],CAT[b["key"]]["color"],INK,.38)


def crop_marks(p,x,y,w,h,n=3):
    for dx,dy in [(0,0),(w,0),(0,h),(w,h)]:
        a=x+dx
        b=y+dy
        i,j=1 if dx else -1,1 if dy else -1
        p.line([(a+.35*i,b),(a+i*n,b)],INK,.18)
        p.line([(a,b+.35*j),(a,b+j*n)],INK,.18)


def artwork(p,s,x,y,w,h,ox,oy):
    p.c.saveState()
    clip=p.c.beginPath()
    clip.rect(x,y,w,h)
    p.c.clipPath(clip,stroke=0)
    p.c.translate(x-ox,y-oy)
    p.c.scale(s,s)
    render_map(p,bounds=sh.box(ox/s,oy/s,(ox+w)/s,(oy+h)/s))
    p.c.restoreState()


def transfers(path,label):
    s=SIZES[label]
    small=s<1
    pw,ph=(297,420) if small else (420,594)
    w,h=420*s,594*s
    x,y=(pw-w)/2,(ph-h)/2
    layout=paper.Sheet(path,pw,ph,f"{label} / actual size / 100%")
    for left in (True,False):
        p=layout
        p.begin()
        # Full-size A2 printers leave an unprintable border. Shift towards the
        # outside edge and trim only the inner margin. S has spare A3 margins.
        m=0 if small else 6
        a=x if left else x+m
        artwork(p,s,a,y,w-m,h,m if left else w,0)
        cut=x+w-m if left else x+m
        name="左板   WEST" if left else "右板   EAST"
        if small:
            crop_marks(p,x,y,w,h,5)
            p.line([(cut,y-2),(cut,y+h+2)],MUTE,.14,[1,2])
            p.text(x,16,"SILVERVILLE     /     S",5.1,"num",TEAL)
            p.text(x+62,16,name,4.1,"bold")
            p.text(x+w,16,"1 : 3000    /    100%    /    A3",4.2,"num",TEAL,"right")
            p.text(x,24,"按角线裁成 252 × 356.4 mm。两张内侧齐缝，顶边等高。板边余量留在外侧。",3.55,"cn")
            ruler(p,x,403)
            p.text(x+w,404,"楼号定位   /   蓝绿实线为公交，橙色虚线为配电，深灰为城铁。",3.45,"cn",MUTE,"right")
            p.text(x+10,y+4.85,"SILVERVILLE    /    "+name,2.9,"bold",INK)
            p.text(x+w-10,y+4.85,"1 : 3000    ·    E1 风   E2 光   E3 核   E4 气   G1 变电站",2.8,"bold",INK,"right")
            p.text(x+10,y+h-2.4,"↑ 北 / 风向     ↓ 水流         建筑与电源为简化示意",2.55,"cn",TEAL)
        else:
            p.line([(cut,7),(cut,587)],MUTE,.15,[2,2])
            off=11 if left else 17
            p.text(off,8.9,"SILVERVILLE     /     A2",3.85,"num",TEAL)
            p.text(off+58,8.9,name,3.56,"bold")
            p.text(off+99,8.9,"1 : 1800    /    100%     实际大小",3.2,"cn",MUTE)
            p.text(401,8.9,("右边" if left else "左边")+"沿虚线裁 6 mm，内侧靠缝，外侧留 6 mm",3.2,"bold",INK,"right")
            p.rect(off-1,582.6,63,6.6,WHITE)
            ruler(p,off,586.9)
            p.text(off+77,587.8,"↑ 北 / 风向     ↓ 水流      建筑与电源为简化示意",3.1,"cn",MUTE)
            p.text(402,587.8,"E1 风     E2 光     E3 核     E4 气     G1 变电站",3.1,"bold",TEAL,"right")
        p.c.showPage()
    p.c.save()


def tiles(path,label):
    s=SIZES[label]
    p=paper.Sheet(path,297,210,"A4 landscape / tiles / "+label)
    cols,rows=(1,2) if s<1 else (2,3)
    w,h=420*s/cols,594*s/rows
    x,y=(297-w)/2,(210-h)/2
    for panel in range(2):
        for j in range(rows):
            for i in range(cols):
                p.begin()
                artwork(p,s,x,y,w,h,(panel*cols+i)*w,j*h)
                crop_marks(p,x,y,w,h,3.5)
                for u in (x,x+w):
                    p.line([(u,y-2),(u,y+h+2)],MUTE,.12,[2,2])
                p.c.saveState()
                p.c.translate(x-8.5,193)
                p.c.rotate(-90)
                name="右板 EAST" if panel else "左板 WEST"
                p.text(0,0,f"SILVERVILLE   /   {label}     {name}",3.65,"bold",TEAL)
                p.text(75,0,f"从上到下第 {j+1}/{rows} 行      从左到右第 {i+1}/{cols} 列",3.3,"bold")
                p.c.restoreState()
                p.c.saveState()
                p.c.translate(x+w+12,193)
                p.c.rotate(-90)
                ruler(p,0,0)
                p.text(60,1,f"裁为 {fmt(w)} × {fmt(h)} mm，沿角线裁去四边。   100%    ↑ 图面上方为北",3.1,"cn",MUTE)
                p.c.restoreState()
                p.c.showPage()
    p.c.save()


def export(folder,label):
    paper_size="A3" if label=="S" else "A2"
    transfers(folder/("01a_定位底图_"+paper_size+".pdf"),label)
    tiles(folder/"01b_定位底图_A4拼贴.pdf",label)


if __name__=="__main__":
    from parts import TEMP
    print(len(pins()))
    for label in SIZES:
        transfers(TEMP/(label+".pdf"),label)
