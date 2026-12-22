"""Vector setting-out drawing from the very same placement data as the 3MF set."""
from math import cos, sin, pi, degrees
from pathlib import Path
import json
import random
import subprocess

from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader
import shapely as sh
from shapely import box, LineString, Point, Polygon

from layout import (ROOT,STAGE,OUT,ATLAS,ZONES,PARTS,SHAPES,ISLAND,WATER,ARMS,
                    SCALE,pt,points,arm_polygon,STREETS,SEAM,RAIL,W,H,rect)
from bearings import mark,print_contacts
from civic_site import build as civic
from waterfront_site import build as waterfront_site
import landscape

for face,file in (('HZ','msyh.ttc'),('Bold','msyhbd.ttc'),('No','arialbd.ttf')):
    pdfmetrics.registerFont(TTFont(face,str(Path('C:/Windows/Fonts')/file),subfontIndex=0))

INK='#123e43'
TEAL='#146057'
CREAM='#FAF8F1'
GOLD='#B15431'
A2=(420,594)
FRAME=(12,26,748,544)
output=OUT/'Maps'
output.mkdir(parents=True,exist_ok=True)
rows=json.loads((STAGE/'rows.json').read_text(encoding='utf8')) if (STAGE/'rows.json').is_file() else []
rowmap={r['id']:r for r in rows}
rng=random.Random(82)
CIVIC_PLAN=civic()['plan']
FRONT_PLAN=waterfront_site()['plan']


class Draw:
    def __init__(self,file,size):
        self.c=canvas.Canvas(str(file),pagesize=tuple(x*mm for x in size),pageCompression=1,invariant=1)
        self.c.setTitle('Silverville   /   Ultra   /   1:2000')
        self.size=size

    def begin(self,x=0,y=0):
        self.c.saveState()
        self.c.translate(x*mm,(self.size[1]-y)*mm)
        self.c.scale(mm,-mm)
        self.c.setLineJoin(1);self.c.setLineCap(1)

    def shape(self,fill,stroke,t):
        if fill:self.c.setFillColor(HexColor(fill))
        if stroke:self.c.setStrokeColor(HexColor(stroke))
        self.c.setLineWidth(t)

    def line(self,pts,color,t=.2,dash=None,cap=1):
        if len(pts)<2:return
        c=self.c
        self.shape(None,color,t)
        c.setLineCap(cap)
        if dash:c.setDash(dash)
        path=c.beginPath()
        path.moveTo(*pts[0])
        for p in pts[1:]:path.lineTo(*p)
        c.drawPath(path)
        if dash:c.setDash([])
        c.setLineCap(1)

    def polygon(self,pts,fill,stroke=None,t=.15):
        self.shape(fill,stroke,t)
        path=self.c.beginPath()
        path.moveTo(*pts[0])
        for p in pts[1:]:path.lineTo(*p)
        path.close()
        self.c.drawPath(path,fill=bool(fill),stroke=bool(stroke))

    def rect(self,x,y,w,h,fill,stroke=None,t=.15,r=0):
        self.shape(fill,stroke,t)
        self.c.roundRect(x,y,w,h,r,fill=bool(fill),stroke=bool(stroke))

    def circle(self,x,y,r,fill,stroke=None,t=.13):
        self.shape(fill,stroke,t)
        self.c.circle(x,y,r,fill=bool(fill),stroke=bool(stroke))

    def label(self,x,y,s,size=2.5,color=INK,font='HZ',align='center',limit=None,angle=0):
        c=self.c
        c.saveState();c.translate(x,y);c.rotate(angle);c.scale(1,-1)
        if limit:
            size=min(size,limit/pdfmetrics.stringWidth(s,font,1))
        c.setFont(font,size);c.setFillColor(HexColor(color))
        {'center':c.drawCentredString,'left':c.drawString,'right':c.drawRightString}[align](0,-size*.34,s)
        c.restoreState()

    def clip(self,x,y,w,h):
        path=self.c.beginPath();path.rect(x,y,w,h);self.c.clipPath(path,stroke=0)

    def clip_area(self,polygon):
        path=self.c.beginPath()
        for area in sh.get_parts(polygon):
            if area.geom_type!='Polygon':continue
            for loop in (area.exterior,*area.interiors):
                path.moveTo(*loop.coords[0])
                for xy in loop.coords[1:]:path.lineTo(*xy)
                path.close()
        self.c.clipPath(path,stroke=0,fillMode=0)

    def end(self):
        self.c.restoreState();self.c.showPage()

    def ruler(self,x,y):
        for i in range(5):
            self.rect(x+i*10,y,10,1.75,INK if i%2==0 else CREAM,INK,.15)
        self.line([(x,y-.85),(x,y+2.5)],INK)
        self.line([(x+50,y-.85),(x+50,y+2.5)],INK)
        self.label(x+25,y-2.65,'50 mm   /   100 m',2.6,INK,'No')


def sides(r):
    x,y=r['x'],r['y']
    w,d,h=r['dims']
    if r.get('arch'):d=h
    return list(rect(dict(x=x,y=y,w=w,d=d,a=r['angle'])).exterior.coords)


def badge(p,x,y,text,fill=TEAL,w=14):
    p.rect(x-w/2,y-2.3,w,4.6,fill,r=1.1)
    p.label(x,y,text,2.54,'#FFFFFF','Bold',limit=w-1.1)


def callouts():
    protected=sh.union_all([*SHAPES.values(),*[arm_polygon(a)for a in ARMS.values()],
                          landscape.PAVEMENT,RAIL.buffer(2.7),
                          box(378,0,382,H),WATER,*print_contacts().values(),
                          *[Polygon(q['xy'])for q in CIVIC_PLAN]])
    sh.prepare(protected)
    done=[];leaders=[]
    order=sorted(PARTS,key=lambda k:(k.startswith(('D','L','H','O','M')),k.startswith('D'),k))
    for i in order:
        target=SHAPES[i];b=PARTS[i]
        x,y=b['x'],b['y']
        width=5.7 if i.startswith('D')else 8.25
        height=2.25 if i.startswith('D')else 3.44
        for gap in (1.35,2.2,3.6,5.9,8.5,12.5):
            chosen=False
            for angle in [0,pi,pi/2,-pi/2]+[(j+.5)*pi/4 for j in range(8)]:
                c,s=cos(angle),sin(angle)
                reach=LineString([(x,y),(x+c*150,y+s*150)]).intersection(target).length
                start=x+reach*c,y+reach*s
                u=start[0]+(gap+width/2)*c;v=start[1]+(gap+height/2)*s
                leader=LineString([(start[0]+.08*c,start[1]+.08*s),(u,v)])
                frame=box(u-width/2,v-height/2,u+width/2,v+height/2)
                if not box(*FRAME).contains(frame) or protected.intersects(frame) or protected.intersects(leader):
                    continue
                if any(frame.intersects(q) or leader.intersects(q)for q in done):
                    continue
                done.extend((frame.buffer(.12),leader.buffer(.09)))
                leaders.append((i,start,(u,v),width,height))
                chosen=True
                break
            if chosen:break
            if i.startswith('D') and gap>1.4:break
    return leaders


def draw_board(p,labels,leaders,*,atlas=False):
    reference=labels=='index'
    p.rect(0,0,W,H,CREAM)
    p.c.saveState();p.clip(12,26,736,518)
    p.rect(12,26,736,518,'#E8EEDC')
    landscape.ground_detail(p)
    for group,color in [('home','#F0EBDE'),('centre','#F2EEE8'),('works','#E3E1DF'),('education','#F3EED9')]:
        if group=='centre':
            for area in landscape.centre_precincts():
                p.polygon(list(area.exterior.coords),color)
            continue
        for shape in ATLAS['precincts'][group]:
            p.polygon(points(shape),color)
    palette={'P1':'#8FBC81','P3':'#7BBFD1','P4':'#A5CA92','P5':'#A5CA92','P2':'#77A378',
             'P6':'#A2C289','P7':'#8AB280','F1':'#DFCD8D','F2':'#D9C27F'}
    for code in ('P4','P5','P3','P1','P6','P7','F1','F2','P2'):
        zone=ZONES[code]
        for poly in zone['lines']:
            pts=points(poly)
            p.polygon(pts,palette[code],'#569A9F'if code=='P3' else '#72996D',.22)
            if code.startswith('F'):
                field=Polygon(pts);x0,y0,x1,y1=field.bounds
                for x in range(int(x0)+2,int(x1),2):
                    for seg in sh.get_parts(LineString([(x,y0),(x+3,y1)]).intersection(field)):
                        if seg.geom_type=='LineString':p.line(list(seg.coords),'#B1A265',.32)
            if code in ('P6','P7','P1','P4','P5'):
                area=Polygon(pts).buffer(-1.8)
                if area.is_empty:continue
                x0,y0,x1,y1=area.bounds
                for _ in range(round((x1-x0)*(y1-y0)*.032)):
                    x=rng.uniform(x0,x1);y=rng.uniform(y0,y1)
                    if area.contains(Point(x,y)):
                        p.circle(x,y,rng.uniform(.48,1.34),rng.choice(['#85AC76','#74A575','#699967']))
    landscape.rivers(p)
    p.c.saveState()
    p.clip_area(box(*FRAME).difference(WATER.difference(ISLAND)))
    landscape.green(p)
    for line in ATLAS['footpaths']:p.line(points(line),'#FFF4D3',1.23)
    for code in ('T4','T4E'):
        for line in ZONES[code]['lines']:p.line(points(line),'#FFF7DA',1.44)
    landscape.highways(p)
    if reference:
        for k in ('U1','U2'):
            for line in ZONES[k]['lines']:p.line(points(line),'#FFD188' if k=='U1' else '#277C80',.43,[2.2,1.65])
    for i,(x,y,w,d,a) in enumerate(ATLAS['pitches']):
        p.c.saveState();p.c.translate(*pt(x,y));p.c.rotate(-degrees(a))
        w*=SCALE;d*=SCALE
        p.rect(-w/2,-d/2,w,d,'#499471' if i==0 else '#609AB9','#FFFFFF',.22)
        p.line([(0,-d/2),(0,d/2)],'#FFFFFF')
        p.circle(0,0,min(w,d)*.185,None,'#FFFFFF')
        for side in (-1,1):p.rect(side*w/2-(w*.15 if side==1 else 0),-d*.24,w*.15,d*.48,None,'#FFFFFF')
        p.c.restoreState()
    # C3's new yard and the former city-hall block share their real site
    # geometry with the Blender model. All rail and bridge spans stay off paper.
    for item in [*CIVIC_PLAN,*FRONT_PLAN]:p.polygon(item['xy'],item['fill'])
    # Give way where the short driveway meets the uninterrupted footway.
    p.c.saveState();p.c.translate(556,340);p.c.rotate(degrees(1.66822))
    for j in range(6):p.rect(-1.16+j*.46,17.53,.264,1.01,'#FFFEED')
    p.line([(.25,17.20),(1.41,17.20)],'#FFFEED',.158,cap=0)
    p.c.restoreState()
    if labels:mark(p)
    p.c.restoreState()
    for code,txt in [('F1','F1'),('F2','F2'),('P6','P6  林地公园'),('P7','P7  缓冲林带'),('P1','P1  河心公园')]:
        if atlas:break
        z=ZONES[code]
        poly=Polygon(points(z['lines'][0]))
        center=sh.maximum_inscribed_circle(poly,tolerance=.12).coords[0]
        if code=='P1':center=(362,345)
        if code=='P6':center=(142,55)
        badge(p,*center,txt,w=9 if len(txt)==2 else 22)
    for code,poly in SHAPES.items():
        r=rowmap[code];x,y=r['x'],r['y']
        p.polygon(list(poly.exterior.coords),'#FFFDF5',INK,.153)
        p.c.saveState()
        p.c.translate(x,y);p.c.rotate(-degrees(r['a']))
        w,d=r['w'],r['d']
        if labels:
            p.line([(-w*.30,d/2-.18),(w*.30,d/2-.18)],GOLD,.32)
            if code[0]=='L':p.circle(-w/2+.39,d/2-.45,.24,GOLD)
            long=90 if w<5 else 0
            rotation=(-degrees(r['a'])+long)%360
            if 90.0001<rotation<269.9999:long+=180
            p.label(0,0,code,1.54 if w<5 else 2.3,INK,'No',angle=long,
                    limit=(d-.68 if long else w-.6))
        p.c.restoreState()
    if reference:
        for code,start,(u,v),width,height in leaders:
            col=INK if code.startswith('D')else TEAL
            p.line([start,(u,v)],col,.108)
            p.rect(u-width/2,v-height/2,width,height,CREAM if code.startswith('D') else col,r=.34)
            p.label(u,v,code,1.65 if code.startswith('D')else 2.2,col if code.startswith('D')else '#FFFFFF','No')
    p.c.restoreState()
    p.rect(12,26,736,518,None,'#687D75',.26)
    if atlas:return
    p.label(12,12,'SILVERVILLE',8.6,INK,'No','left')
    p.label(12,20,'银溪平原   /   滨河街区    R2    ·    1∶2 000    ·    760 × 570 mm',3.05,TEAL,'Bold','left')
    if labels:
        p.label(366,11,'西岸    WEST    01',4.6,INK,'Bold','right')
        p.label(366,19,'橙线为建筑正面   ·   圆点为联排起始端',2.84,TEAL,'HZ','right')
        p.label(394,11,'02   EAST    东岸',4.6,INK,'Bold','left')
        p.label(394,19,'街区底图   /   对齐中缝后放置桥和匝道',2.84,TEAL,'HZ','left')
    else:p.label(394,14,'600 户   /   348 个编号   /   273 件主体',3.9,TEAL,'Bold','left')
    p.label(742,9,'N',3.7,INK,'No')
    p.polygon([(742,12),(739.6,21.8),(742,19.9),(744.4,21.8)],INK)
    p.label(12,553,'P3   银溪自北向南   /   主导风自南向北',3.35,INK,'Bold','left')
    p.label(12,561,'浅色块放建筑。棕色小框对准桥脚，架空段留空。',2.68,TEAL,'HZ','left')
    p.ruler(309,559)
    p.ruler(400,559)
    p.label(747,553,'600 户    /    273 件主体    /    20 件桥梁    /    39 件高架铁路    /    24 件滨水与站亭',3.2,INK,'Bold','right')
    p.label(747,561,'棕色 01–30 放桥墩，青色 U 放站亭，橙边朝车道。轨道装在墩顶。',2.72,TEAL,'HZ','right')
    if labels:
        for y in (1,566):
            p.line([(380,y),(380,y+3)],GOLD,.52)
            p.line([(375,y+1.5),(385,y+1.5)],GOLD,.32)


def generate():
    assert len(rows)==356,'Generate the 1:2000 solids with manufacture.py first'
    leaders=callouts()
    print(len(leaders),'external labels',flush=True)
    for labels,name in [('index','Overview'),('place','Ground'),(False,'Terrain')]:
        dest=output/(name+'.pdf') if labels else STAGE/'Terrain.pdf'
        rng.seed(82)
        p=Draw(dest,(W,H));p.begin()
        draw_board(p,labels,leaders)
        p.end();p.c.save()
        subprocess.run(['pdftoppm','-scale-to','3800' if not labels else '2280','-singlefile','-png',
                        str(dest),str(dest.with_suffix(''))],check=True)
    # A crop window is applied in full-board coordinates. The two pages
    # therefore share the same landmark positions, river and road geometry.
    dest=output/'Board_A2_x2.pdf'
    p=Draw(dest,A2)
    for half in (0,1):
        rng.seed(82)
        p.begin(20-380*half,12)
        p.c.saveState();p.clip(half*380,0,380,H)
        draw_board(p,'place',leaders)
        p.c.restoreState()
        for x in (380*half,380*(half+1)):
            for y in (0,H):
                dx=1 if x>380*half else -1
                dy=-1 if y==0 else 1
                p.line([(x+dx*.55,y),(x+dx*5,y)],INK,.17)
                p.line([(x,y+dy*.55),(x,y+dy*5)],INK,.17)
        p.label(380*half+190,-4,'西岸  01   /   右侧靠中缝' if half==0 else '东岸  02   /   左侧靠中缝',
                2.55,INK,'Bold')
        p.label(380*half+190,H+4,'100% 原大打印     ·     按裁切线取 380 × 570 mm     ·     先实测 50 mm 标尺',
                2.54,INK)
        p.end()
    p.c.save()
    pdf=PdfReader(str(dest))
    assert len(pdf.pages)==2
    for page in pdf.pages:
        assert abs(float(page.mediabox.width)/mm-420)<.001 and abs(float(page.mediabox.height)/mm-594)<.001
        assert '50 mm' in page.extract_text()
    print('A2 crops 380 x 570 and full 760 x 570 mm verified')


if __name__=='__main__':generate()
