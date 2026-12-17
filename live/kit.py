"""Classroom build kit. Vector map and nine physical transfer sheets. No raster map rescaling."""
from pathlib import Path
import json,math
from tempfile import TemporaryDirectory
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4,landscape
from reportlab.pdfbase.pdfmetrics import stringWidth as tw
from pypdf import PdfReader
from shapely.geometry import LineString,Polygon
from shapely.ops import substring
root=Path(__file__).resolve().parents[1]
tmp=root/'tmp/live'
for key,font in [('CN','msyh.ttc'),('CB','msyhbd.ttc'),('R','arial.ttf'),('B','arialbd.ttf')]:
    fm.registerFont(TTFont(key,'C:/Windows/Fonts/'+font,subfontIndex=0))
def get(name):return json.loads((tmp/f'{name}.json').read_text(encoding='utf8'))
plan,study,moves=get('plan'),get('study'),get('movement')
lots=plan['lots'];home={h['index']:h for h in study['homes']}
site={s['id']:s.copy() for s in study['sites']};grid=study['grid']
front=plan['riverfront'];plant=front['nuclear']
assert all(abs(plant[k]-site['E3'][k])<.01 for k in ('x','y')), 'Rebuild grid and study for E3'
assert any(math.dist(link['pts'][0],(plant['x'],plant['y']))<.01 for link in grid['lines'])
def pin(code,name,point):
    x,y=point.coords[0]
    tile='ABC'[int((615-y)//375)]+str(1+int((x+750)//500))
    site.setdefault(code,dict(id=code,x=x,y=y,tile=tile))['en']=name
# Match the Live bridge abutments, including the bend in each road.
water=Polygon([(l,y) for l,y,r in plan['river']]+[(r,y) for l,y,r in reversed(plan['river'])])
bridges={}
for code,name,title in [('T2','arch','North double-decker'),('T5','south bridge','South double-decker')]:
    spec=front['bridges'][code]
    assert spec.get('road',name)==name and (spec['decks'],spec['lanesPerDeck'])==(2,4)
    path=LineString(next(r['points'] for r in plan['roads'] if r['name']==name))
    a,b=sorted(path.project(pt) for pt in path.intersection(water).boundary.geoms)
    bridges[code]=substring(path,a-6,b+6)
    pin(code,title,bridges[code].interpolate(.5,normalized=True))
for farm in front['farms']:
    pin(farm['id'],'Upstream farm',Polygon(farm['points']).centroid)
sites=list(site.values())
stats=study['stats']
DARK='#153744';TEAL='#086c65';DIM='#486573';W='#ffffff';LINE='#c8d7d7';BG='#f1f6f5'
INK={'C':'#185377','B':'#984b25','E':'#b45100','T':'#773f96','P':'#2f7146','S':'#9f5613','G':'#a83f28','F':'#566a1c'}
PAINT={'D':'#e9a568','R':'#bd5b48','A':'#526dab'}
labels={'D':'Single-family','R':'Townhome','A':'Apartment block'}
nrows=['A','B','C']
names=[a+str(i+1) for a in nrows for i in range(3)]
paper=root/'output/live/Silverville-Field-Kit.pdf'
c=canvas.Canvas(None,pagesize=landscape(A4),pageCompression=1,invariant=True)
c.setTitle('Silverville | River district • APES model and transfer plans')
c.setAuthor('Silverville team • AI-assisted design study')
def col(t):return HexColor(t)
def fill(t):c.setFillColor(col(t))
def stroke(t,w):c.setStrokeColor(col(t));c.setLineWidth(w)
def box(x,y,w,h,f,edge=None,lw=.22):
    if f:fill(f)
    if edge:stroke(edge,lw)
    c.rect(x,y,w,h,fill=int(bool(f)),stroke=int(bool(edge)))
def circle(x,y,r,f,edge=None,lw=.22):
    if f:fill(f)
    if edge:stroke(edge,lw)
    c.circle(x,y,r,fill=int(bool(f)),stroke=int(bool(edge)))
def line(x,y,X,Y,color=LINE,lw=.24):
    stroke(color,lw);c.line(x,y,X,Y)
def poly(points,f=None,e=None,lw=.2,closed=True):
    p=c.beginPath()
    for i,(x,y) in enumerate(points):
        if i==0:p.moveTo(x,y)
        else:p.lineTo(x,y)
    if closed:p.close()
    if f:fill(f)
    if e:stroke(e,lw)
    c.drawPath(p,fill=int(bool(f)),stroke=int(bool(e)))
def txt(x,y,s,size=10,font='CN',color=DARK,just='l',fit=None):
    s=str(s)
    if fit and tw(s,font,size)/mm>fit:size=size*fit/(tw(s,font,size)/mm)
    c.setFont(font,size/mm);fill(color)
    {'l':c.drawString,'r':c.drawRightString,'c':c.drawCentredString}[just](x,y,s)
def body(x,y,lines,size=10,step=5.7,w=122,clr=DIM):
    for t in lines:txt(x,y,t,size,'CN',clr,fit=w);y-=step
    return y
def page(n,title,sub):
    c.saveState();c.scale(mm,mm);c.setLineJoin(1);c.setLineCap(1)
    c.bookmarkPage('s'+str(n));c.addOutlineEntry(title,'s'+str(n))
    txt(12,192.5,title,20,'CB');txt(285,193,sub,10,'CN',TEAL,'r')
    line(12,187,285,187,DARK,.48)
    line(12,17,285,17,DARK,.34)
    txt(12,10,'Silverville',10.5,'B');txt(39,10,'Powerville   /   AP Environmental Science   /   2026–27',8,'R',DIM)
    txt(285,10,'%.2d  /  15'%n,9,'B',TEAL,'r')
def done():
    c.restoreState();c.showPage()
def rect(x,y,w,d,a,color,stroke=None,lw=.12):
    c.saveState();c.translate(x,y);c.rotate(a*180/math.pi)
    box(-w/2,-d/2,w,d,color,stroke,lw);c.restoreState()
def project(x,y):return .4*x+300,.4*y+204
def ring(edges):return [project(l,y) for l,y,r in edges]+[project(r,y)for l,y,r in reversed(edges)]
def plot(points,color,width,dashed=None):
    c.saveState()
    if dashed:c.setDash(dashed)
    poly([project(*q[:2])for q in points],None,color,width,False)
    c.restoreState()
def marker(x,y,s,r=3.05):
    circle(x,y,r,INK[s[0]],W,.36)
    txt(x,y-r*.268,s,r*2.12,'B',W,'c',r*1.58)
def farmland(farm):
    ring=[project(*v) for v in farm['points']]
    poly(ring,'#e8ce82','#8e753c',.24)
    a,b,d,e=ring
    if math.dist(a,b)>math.dist(b,d):a,b,d,e=b,d,e,a
    n=round(math.dist(a,b)/1.35)
    for i in range(n):
        t=(i+.5)/n
        def at(u):return tuple(x+t*(y-x)+u*(z-x) for x,y,z in zip(a,b,e))
        line(*at(.035),*at(.965),['#789840','#c19f31','#658c48'][i//3%3],.94)
def bridge(code,span):
    # At 1:2500 the decks coincide. Mark the four lanes on plan and show both
    # levels in the sheet margin. Route colours sit outside the carriageway.
    c.saveState();c.setLineCap(0)
    plot(span.coords,DARK,6.8 if code=='T5' else 7.6)
    plot(span.coords,'#eee6cd',6.2 if code=='T5' else 7.0)
    plot(span.coords,'#475963',4.8)
    plot(span.coords,'#ffdb74',.2)
    for side in (-1,1):
        plot(span.offset_curve(side*3).coords,W,.13,[1.4,1])
        if code=='T2':
            plot(span.offset_curve(side*7.65).coords,INK['T'] if side>0 else '#d45a13',
                 .54,None if side>0 else [1.7,.85])
    for t in (.24,.76):
        a,b=[span.interpolate(t*span.length+i) for i in (-1,1)]
        c.saveState();c.translate(*project(*span.interpolate(t,normalized=True).coords[0]))
        c.rotate(math.degrees(math.atan2(b.y-a.y,b.x-a.x)))
        for v in (.6,1.8):
            for s in (-1,1):
                line(s,v*s,-s*.4,v*s,W,.16)
                poly([(-s*1.15,v*s),(-s*.28,v*s-.36),(-s*.28,v*s+.36)],W)
        c.restoreState()
    c.restoreState()
def deck_key(code):
    txt(221,57.5,code+'  双层车桥  /  每桥 8 条机动车道',8.2,'CB',DARK,fit=63)
    for y,label in [(52.5,'上层'),(47.8,'下层')]:
        txt(221,y,label,8,'CN',DIM)
        box(230,y-.8,32,3.9,DARK)
        for i in range(4):
            x=234+i*8;s=-1 if i<2 else 1
            line(x-1.9*s,y+1,x+1.2*s,y+1,W,.27)
            poly([(x+2.2*s,y+1),(x+s*.7,y+1.9),(x+s*.7,y+.1)],W)
            if i<3:line(x+4,y-.8,x+4,y+3.1,'#ffdb74' if i==1 else W,.2)
        txt(264,y,'双向各 2 条',8,'CN',DIM)
def plotmap():
    # One shared vector form means there is no rounding drift between sheets.
    c.beginForm('live',0,0,600,450);c.saveState()
    clip=c.beginPath();clip.rect(0,0,600,450);c.clipPath(clip,stroke=0)
    c.setLineJoin(1);c.setLineCap(1);box(0,0,600,450,'#e7efdc')
    poly(ring(plan['river']),'#77c7dc','#429eaf',.33);poly(ring(plan['island']),'#8bbd7b','#5b995e',.21)
    for j in range(0,len(plan['river']),65):
        l,y,r=plan['river'][j]
        if y<615 and y>-510 and not -160<y<91:
            x,v=project((l+r)*.5,y)
            line(x,v+1,x,v-5,'#1d798c',.35);poly([(x-1.3,v-3.5),(x,v-6.2),(x+1.3,v-3.5)],'#1d798c')
    for linepts in [*plan['riverside'],plan['walkway']]:
        plot(linepts,'#d4be86',2.56);plot(linepts,'#fff6c8',1.65)
    for rd in plan['roads']:plot(rd['points'],'#f9f7ef',.4*(rd['w']+2*rd['sw']))
    for rd in plan['roads']:plot(rd['points'],'#939f9e',.4*rd['w'])
    if 'entrance' in plant:
        plot([plant['entrance'],(plant['x'],plant['y'])],'#939f9e',.4*plant['driveWidth'])
    for rd in plan['roads'][:10]:plot(rd['points'],'#ffffff',.16,[1.9,2])
    for i in (2,4):plot(plan['roads'][i]['points'],'#7c3f97',.95)
    plot(plan['walkEnds'],'#ac8254',2.62);plot(plan['walkEnds'],'#f0cf94',1.88)
    plot(plan['rail'],'#303e50',1.91);plot(plan['rail'],W,.45,[1.45,1.3])
    rect(*project(-175,247),49,7,.0,'#4f667e','#1a3647')
    for x,y,a,*_ in moves['stops']:circle(*project(x,y),1.05,W,'#7c3f97',.39)
    for i,l in enumerate(lots):
        x,y=project(l['x'],l['y'])
        if not (-10<x<610 and -10<y<460):continue
        w=.4*l['w'];d=.4*l['d'];a=l['a']
        if i in home:
            ident=home[i]['id'];key=ident[0]
            rect(x,y,w,d,a,PAINT[key],'#fcf6d9',.15)
            c.saveState();c.translate(x,y);c.rotate(((a*180/math.pi+90)%180)-90+(90 if key=='R' else 0))
            txt(0,-.36 if key!='A' else -.86,ident[1:] if key!='A' else ident,3.0 if key!='A' else 6.1,'B',W if key!='D' else '#3c251b','c')
            c.restoreState()
        elif i<8:
            rect(x,y,w,d,a,['#c68357','#c68357','#65a5be','#65a5be','#f3ca6b','#f3ca6b','#f7b141','#d58b4f'][i],DARK,.31)
            for lx,ly,ww,dd in {2:[(0,13,26,19),(-29,6,18,16),(29,11,18,17)],
                    4:[(-20,14,32,14),(21,16,31,20)],5:[(-6,23,50,12),(0,-9,68,33)],
                    6:[(0,22,69,4),(-12,-10,47,30)],7:[(20,13,31,10),(-19,-17,38,16)]}.get(i,[]):
                k=l['scale']*.4
                rect(x+k*(lx*math.cos(a)-ly*math.sin(a)),y+k*(lx*math.sin(a)+ly*math.cos(a)),k*ww,k*dd,a,None,DARK,.19)
            if i==6:
                c.saveState();c.translate(x,y);c.rotate(math.degrees(a))
                for u in range(5):
                    for v in range(3):
                        box(-14.32+u*3.82,-11.1+v*4.65,3.44,3.8,'#335990',W,.13)
                c.restoreState()
        else:
            rect(x,y,w*.91,d*.91,a,'#d1d6cd','#a5b1aa',.13)
    for farm in front['farms']:farmland(farm)
    for key,color in [('site','#68a170'),('pitch','#39834f'),('court','#16878e')]:
        x,y,w,d,a=study['park'][key]
        rect(*project(x,y),.4*w,.4*d,a,color,W,.24)
    for link in grid['lines']:
        plot(link['pts'],'#fffbdc',1.17);plot(link['pts'],'#d45a13',.56,[1.7,.85])
    for node in grid['nodes']:
        circle(*project(node['x'],node['y']),1.55,'#b64b12',W,.24)
    for code,span in bridges.items():bridge(code,span)
    c.saveState();c.translate(*project(plant['x'],plant['y']));c.rotate(math.degrees(plant['a']))
    rect(0,0,.4*plant['w'],.4*plant['d'],0,'#ffdb85',DARK,.26)
    box(-4.8,-4.8,9.6,12,'#335990',W,.2)
    box(-4.3,-7.68,8.6,2.88,'#eaa138',W,.2)
    stroke(W,.19);c.translate(0,1.2)
    for i in range(3):
        c.ellipse(-3,-1.1,3,1.1);c.rotate(60)
    circle(0,0,.48,'#ffdb74');c.restoreState()
    for s in sites:
        x,y=project(s['x'],s['y'])
        code=s['id']
        dx,dy={'T2':(-3,10),'T5':(-2,-10),'E3':(12,-8),'E2':(-5,15)}.get(code,(0,0))
        if dx or dy:
            line(x,y,x+dx,y+dy,W,.62);line(x,y,x+dx,y+dy,INK[code[0]],.24)
            circle(x,y,.49,INK[code[0]],W,.15)
        marker(x+dx,y+dy,code,2.22)
    c.restoreState();c.endForm()
def plan_view(x,y,zoom,dx=0,dy=0,w=200,h=150):
    c.saveState();path=c.beginPath();path.rect(x,y,w,h);c.clipPath(path,stroke=0)
    c.translate(x-dx*zoom,y-dy*zoom);c.scale(zoom,zoom);c.doForm('live')
    c.restoreState();box(x,y,w,h,None,DARK,.19)
def mini(x,y,name,side=14.5):
    for i,n in enumerate(names):
        u,v=x+i%3*side,y-(i//3+1)*side*.68
        box(u,v,side-.44,side*.68-.44,TEAL if n==name else '#e4efea')
        txt(u+side*.5,v+side*.23,n,8,'B',W if n==name else DARK,'c')
def scale(x,y):
    for i in range(5):
        box(x+i*10,y,10,2.1,DARK if i%2==0 else W,DARK,.15)
    txt(x,y-4.4,'0',7,'R',DIM);txt(x+50,y-4.4,'50 mm',7,'R',DIM,'r')
def tally(name):
    return [sum(1 for e in home.values() if e['tile']==name and e['id'].startswith(k))for k in 'DRA']
plotmap()
page(1,'Silverville   银溪河谷','精细城区   /   1:2500   /   600 × 450 mm   /   不与实体首期纸样混用')
plan_view(12,29,1/3)
for i in (1,2):
    c.setDash(1.2,1.55);line(12+i*200/3,29,12+i*200/3,179,DARK,.28)
    line(12,29+i*50,212,29+i*50,DARK,.28);c.setDash()
for i,n in enumerate(names):
    x,y=12+(i%3)*200/3,179-(i//3)*50
    box(x,y-6,10,6,DARK)
    txt(x+5,y-4.35,n,8,'B',W,'c')
# Enlarged leader labels remain legible at one-third size.
for code,caption,dx,dy in [
    ('E1','E1',1,-10),('E2','E2',-8,7),('G1','G1',-10,-5),
    ('E4','E4',9,5),('B3','B3',12,-6),('E3','E3',10,-6),
    ('F1','F1',1,13),('F2','F2',9,5),('T5','T5',-5,-9),
    ('C1','C1–C3',12,7),('C4','C4',14,-8),
    ('T1','T1',-4,12),('T2','T2',-5,8),('T3','T3',2,-8),('T4','T4',-6,9),
    ('S1','S1–S2',-11,-6),('S3','S3',9,2),('P2','P2',0,-8),
    ('P3','P3',-10,-8),('P1','P1',9,8),('B1','B1',-12,-4),('B2','B2',-2,7)]:
    s=site[code];a,b=project(s['x'],s['y']);x=12+a/3;y=29+b/3
    w=tw(caption,'B',7.2)/mm+3.2
    xx,yy=x+dx,y+dy
    line(x,y,xx,yy,W,.75);line(x,y,xx,yy,INK[code[0]],.29)
    circle(x,y,.72,INK[code[0]],W,.22)
    box(xx-w/2,yy-2.32,w,4.64,INK[code[0]],W,.23)
    txt(xx,yy-.89,caption,7.2,'B',W,'c')
txt(12,21,'A row at top   /   Water flows down ↓     风向朝上 ↑     橙色虚线为配电示意，紫色实线为公交，灰色楼块为背景。',8.7,'CN',DIM)
txt(220,174,'图例索引',12,'CB',DARK);txt(285,174,'底图页号',8,'CN',DIM,'r')
for i,s in enumerate(sites):
    y=165-5.88*i
    marker(223,y+.78,s['id'],2.57);txt(228,y,s['en'],8.6,'R',DARK,fit=42)
    txt(285,y,f"{s['tile']}  /  {7+names.index(s['tile']):02}",8,'B',DIM,'r')
done()

page(2,'600 户怎么摆','Housing schedule   /   住宅地块按中心点所在页计数')
for i,(k,n,h,d) in enumerate([('D','200','栋独栋住宅','每栋 1 户，适合 2–8 人家庭'),('R','100','户联排住宅','相邻共墙，每户适合 1–4 人家庭'),('A','300','套公寓','6 栋 × 10 层 × 每层 5 户')]):
    x=12+i*92
    box(x,154,2,24,PAINT[k])
    txt(x+6,167,k+'   '+n,21,'B',DARK);txt(x+44,167,h,11,'CB')
    txt(x+6,157,d,9.6,'CN',DIM)
line(12,147,285,147)
txt(12,137,'按拼板复核',13,'CB')
for j,t in enumerate(['拼板','独栋','联排','公寓楼','户数']):
    txt([14,53,77,102,132][j],127,t,9.3,'CB',TEAL,'l' if j==0 else 'r')
for i,name in enumerate(names+['合计']):
    y=117.6-i*9.5
    n=tally(name) if i<9 else [200,100,6]
    if i==9:box(12,y-3.1,123,8.5,TEAL)
    elif i%2==0:box(12,y-3.1,123,8.5,BG)
    for j,v in enumerate([name,*n,n[0]+n[1]+50*n[2]]):
        txt([14,53,77,102,132][j],y,v,9.3,'CB' if i==9 else 'B' if j in (0,4) else 'R',W if i==9 else DARK,'l' if j==0 else 'r')
txt(149,137,'在图上找得到，也能数得清',13,'CB')
body(149,127,['按颜色和序号核对。独栋 001–200，联排 001–100，公寓 A01–A06。','地块跨过拼缝时，先拼图，再粘建筑。地块中心所在页负责计数。','灰色建筑用来表现街道空间，不计入住户，可以只做桥头和站区几栋。'],w=133)
txt(149,103,'可验证的问题   /   哪些住宅离车站较远？',11,'CB',TEAL)
txt(149,90,f"{stats['access400']} / 600",22,'B')
txt(204,90,'户的模型路径在 400 m 以内',10,'CB')
body(149,80,[f"用 400 m 作为本次比较阈值，覆盖率约 {stats['access400']/6:.1f}%。换成 500 m 则是 {stats['access500']} 户。",f"按户数加权，平均约 {stats['mean']:.0f} m，最长约 {stats['max']:.0f} m。可讨论是否增设接驳站。","路径从地块中心接入最近的街道或步道，沿中心线网络找最近的公交站，","计入两端接入距离。每栋公寓按 50 户计，未计楼内行走和等红灯时间。","这些是模拟结果。400 m 和 500 m 是分析选择，不是老师的硬性要求。"],size=9.65,step=5.9,w=134)
line(149,47,285,47)
body(149,39,['复核位置和距离可查 Silverville-Housing.csv。坐标从底图左上角量起。','数字为当前设计版本计算值。展示前请自行复算，并说明数据来源和限制。'],size=9.1,w=134)
done()

page(3,'四种能源如何接入城市','Power and mobility   /   设计示意，不代表已验证的供电能力')
txt(12,174,'从东北 A3 和南端 C2 追踪至两岸',13,'CB')
# White background and a much quieter base than the cutting sheets.
def diagram(x,y):return (93.5+.106*x,93.5+.106*y)
c.saveState();clip=c.beginPath();clip.rect(12,31,163,136);c.clipPath(clip,stroke=0)
box(12,31,163,136,'#f0f4ef')
for bank,f in [(plan['river'],'#97d5df'),(plan['island'],'#7cb178')]:
    poly([diagram(x,y)for x,y,z in bank]+[diagram(z,y)for x,y,z in reversed(bank)],f)
for rd in plan['roads']:poly([diagram(x,y)for x,y in rd['points']],None,'#bdc9c8',1.2,False)
for farm in front['farms']:
    poly([diagram(*p) for p in farm['points']],'#acbb64',INK['F'],.24)
txt(31,138,'F1 / F2   上游农田',8.8,'CB',INK['F'])
line(29,139,25,139,INK['F'],.26)
for link in grid['lines']:
    poly([diagram(*p) for p in link['pts']],None,'#fffdf2',1.87,False)
    poly([diagram(*p) for p in link['pts']],None,'#b64e16',.83,False)
for i,s in enumerate(grid['sources']+grid['nodes']):
    x,y=diagram(s['x'],s['y']);circle(x,y,1.02,'#b64e16')
    p={'E1':(146,134),'E2':(130,158),'E3':(117,42),'E4':(164,158),'G1':(121,142),'G2':(161,139),
       'G3':(137,112),'G4':(136,74),'G5':(101,121),'G6':(75,60),'G7':(44,70)}[s['id']]
    line(x,y,*p,DARK,.26)
    marker(*p,s['id'],3.64)
txt(18,157,'Wind ↑     Water ↓',10,'CB',DARK)
txt(23,121,'T2   北桥',9,'CB',DIM);line(40,122,*diagram(site['T2']['x'],site['T2']['y']),DIM,.22)
txt(23,44,'T5   南桥',9,'CB',DIM);line(40,45,*diagram(site['T5']['x'],site['T5']['y']),DIM,.22)
txt(123,41,'下游概念选址',9,'CB',INK['E'])
c.restoreState()
for i,(s,t) in enumerate([
    ('E1  Wind','用三台风机标出风能。风向可读，风速尚未给出。'),
    ('E2  Solar PV','蓝色倾斜阵列代表光伏，并接入同一座变电站。'),
    ('E3  Nuclear microreactor','南端下游的微型核电概念选址，沿东岸接入 G5。'),
    ('E4  Natural gas CHP','东北工业区保留天然气热电联产，经 G2 接入 G1。')]):
    y=171-i*18
    txt(183,y,s,11,'B','#a44b0d')
    txt(183,y-6.8,t,9.2,'CN',DARK,fit=100)
line(183,104,285,104)
txt(183,95,'线路图例',11.5,'CB',TEAL)
for j,(a,b) in enumerate([('G1 / G2','变电站与工业接入点'),('G3 / G4','东岸分支和医院附近'),('G5','市政区分支，电缆随拱桥过河'),('G6 / G7','西岸住宅区与学校附近')]):
    txt(183,86-j*7,a,9,'B',DARK);txt(204,86-j*7,b,9,'CN',DIM)
txt(183,54,'汇报前需要核实',10.6,'CB',TEAL)
body(183,46,['E3 选址仍需与公共供水部门和下游社区协调。','上游农田径流也会影响下游，需讨论水质监测。','模型未验证供电能力、排放量或选址安全性。'],size=9.3,w=100)
txt(12,22,'图中仅示意主要连接，未绘制每户支线。风向、水流取自 Unit 6 课件第 12–13 页。',8.9,'CN',DIM)
done()

page(4,'剪下标牌，按图定位','Cut-out labels   /   背面贴纸条或牙签，放在对应图号旁')
cards=[(s['id'],s['en'],s['tile'],INK[s['id'][0]])for s in sites]
cards+=[('D','200 single-family homes','2–8 people per home',PAINT['D']),('R','100 townhomes','1–4 people per home',PAINT['R']),('A','300 apartments','6 buildings × 50 homes',PAINT['A'])]
for i,(code,en,t,clr) in enumerate(cards):
    x=12+55*(i%5);y=161-20.5*(i//5)
    box(x,y,52.8,18.6,W,'#84999b',.18);box(x,y,2.2,18.6,clr)
    txt(x+5,y+11.6,code,10.8,'B',DARK)
    if code in site:txt(x+49,y+11.8,('2 × 4 lanes    /    ' if code in bridges else '')+'Sheet '+t,7.2,'R',DIM,'r')
    else:txt(x+49,y+11.5,t,7.4,'B',DARK,'r',37)
    txt(x+5,y+4,en,10.4,'B',DARK,fit=46)
for j in range(6):
    x=12+46*j
    box(x,36,43,18,W,DIM,.2)
    txt(x+3,47,'A0'+str(j+1)+'   50 units',9.8,'B',PAINT['A'])
    txt(x+3,39.7,'10 floors × 5 units',8.7,'R',DIM)
txt(12,24,'每栋公寓只放一张 A01–A06 小牌。住宅总牌和图例放在模型旁，密集街区可用细引线，避免标签挡住建筑。',9.4,'CN',DIM)
done()

page(5,'纸样与手工装配','Materials and assembly   /   原型底图 600 × 450 mm')
txt(12,174,'先核实尺寸，再裁底板',12,'CB',TEAL)
body(12,165,[
    '项目书第 2 页写 42 × 62 至 84 × 62 cm。课件第 7 页和评分表另列',
    '8.5 × 11 英寸至 2 × 2 英尺，最大边约 60.96 cm。两者有出入。',
    '方案 A 采用 60 × 45 cm 主板。方案 B 在右侧接 2 × 45 cm 可拆',
    '边条，旋转后为 45 × 62 cm。先问老师采用哪条规定，再做底板。',
    '第 7–15 页按 A4 横向、单面、实际大小 100% 打印。先检查 50 mm',
    '标尺，再裁十字线。第一排 A1–A3，第二排 B1–B3，第三排 C1–C3。',
    '每块为 200 × 150 mm。先拼接转印，再开河槽或铺蓝纸。'
],size=9.65,step=6.3,w=132)
txt(151,174,'按材料批量制作',12,'CB',TEAL)
body(151,165,[
    '独栋用 3 mm 木条短段，每个橙格放一栋。屋顶贴折纸，颜色分街区。',
    '联排用 3–4 mm 宽的长条，按红格分户画门和屋脊，每组不超过 5 户。',
    '公寓用 6 个同类纸盒，每个约 10 × 8 × 14 mm，画 10 层窗带。',
    '办公楼和车站可用叠纸盒。量图后再裁，楼高可按需要示意性放大。',
    'T2、T5 各叠两层卡纸，每层双向各 2 条机动车道，每桥共 8 条。',
    '河心岛步行桥和铁路另做。光伏用蓝网格纸，E3 用蓝顶纸盒。',
    '沿橙色线描电网，标明桥下电缆。最后装图例，检查耐搬运性。'
],size=9.65,step=6.3,w=133)
line(12,119.3,285,119.3)
txt(12,111,'可拆图例边条',11.5,'CB')
txt(285,111,'剪下以下三条，依次首尾相接。若采用 60 cm 主板，可将图例立在板内或单独展示。',8.8,'CN',DIM,'r')
for j,(head,cols) in enumerate([
    ('SILVERVILLE',[('D   200 houses',PAINT['D']),('R   100 townhomes',PAINT['R']),('A   300 apartments',PAINT['A'])]),
    ('City map',[('C   Public services',INK['C']),('S   Schools',INK['S']),('B   Work & shops',INK['B'])]),
    ('Connections',[('Transit',INK['T']),('Power',INK['E']),('Parks',INK['P']),('River','#3d99bd'),('Farms',INK['F'])])
]):
    x=12;y=83-26*j
    box(x,y,150,20,W,DIM,.17)
    txt(x+4,y+8.4,head,10,'B',DARK,'l',31)
    for i,(text,clr) in enumerate(cols):
        dx=37+(110/len(cols))*i
        box(x+dx,y+8,3.2,4,clr);txt(x+dx+5,y+8.85,text,8.4,'B',DARK,'l',109/len(cols)-6)
for i,(name,dirn,cc) in enumerate([('Wind flow',1,TEAL),('Water flow',-1,'#14768e')]):
    x=171+i*58
    box(x,66,55,37,W,DIM,.17);txt(x+27.5,70,name,10,'B',cc,'c')
    line(x+27.5,78,x+27.5,98,cc,1.2)
    y=98 if dirn==1 else 78
    poly([(x+27.5,y),(x+23,y-6*dirn),(x+32,y-6*dirn)],cc)
txt(171,56,'按河流方向定位',10,'CB',TEAL)
body(171,47,['水流向南，风吹向北。西北上游 F1、F2 沿田垄上色。','东北保留风机、光伏和天然气，南端 C2 放 E3 概念模型。','球场画边线和球门，保留河心岛公园与滨河步道。'],9.3,6.3,113)
done()
page(6,'展示核对单','Part 2  /  15–20 min  /  PPT 或教育视频  /  60 分')
txt(12,175,'按课件配套项目书第 3–4 页的顺序作答',11,'CB',TEAL)
questions=[
  ('来源历史','谁先开发？何时投入使用？哪件事改变了它的发展？'),
  ('用途与原理','解释发电、供热或动力用途，指出适合和不适合的地区。'),
  ('技术演变','历史用法与现代技术有何差异？'),
  ('成本','比较用户费用、建设和运维成本。注明地区、年份和单位。'),
  ('效率','选同一任务和分母比较，引用数据或展示计算过程。'),
  ('典型选址','用真实地点解释资源、地形与基础设施的适配条件。'),
  ('环境收益','说明具体的正面影响及发生机制。'),
  ('环境代价','讨论资源、水、空气或生态成本和缓解方式。'),
  ('未来研究','给出当前研究、潜在改进或新用途。'),
  ('继续使用的理由','综合环境与经济证据解释是否值得保留。'),
  ('为什么适合银溪','指向模型设施，与可替代方案比较并承认局限。'),
  ('个人问答','每人做 1 分钟 AI 反思，回答角色问题并交代贡献。')]
for i,(t,h) in enumerate(questions):
    y=164-i*11.8
    line(12,y-4.4,179,y-4.4)
    box(13,y-1.1,3.6,3.6,None,DIM)
    txt(19,y,'%02d'%(i+1),8.7,'B',DIM);txt(26,y,t,9.6,'CB',DARK,fit=32)
    txt(60,y,h,8.95,'CN',DIM,fit=118)
txt(186,175,'团队与学术要求',11,'CB',TEAL)
body(186,165,[
    '组员签署分工合同，写明退出与解聘条款。每人参与',
    '调研、制作和展示，并记录本人实际贡献。',
    '交通组面向市长，解释通行效率、可持续性和易达性。',
    '环境组解释如何降温、改善空气和提供休闲空间。',
    '社区组解释可负担住房、商业发展和服务可及性。'
],9.4,6,98)
txt(186,127,'个人反思   /   每人 1 分钟',10,'CB',TEAL)
body(186,117,[
    '我在项目中怎样使用了 AI？',
    '哪些信息我核查过？使用了什么独立证据？',
    '用 AI 做环境决策有哪些好处与局限？',
    '所有数据和科学判断都要用可信资料核实，',
    '在口头及视觉材料中标出来源，按 APA 格式引用。',
    '请用自己的话解释。AI 可辅助头脑风暴和提纲，',
    '展示须由本人实质参与，不能由 AI 包办。'
],9.35,6,98)
txt(186,65,'时间与材料',10,'CB',TEAL)
body(186,55,[
    'Unit 6 课件第 14 页标注 1 月 25 日交，25–28 日展示。',
    '以老师最终安排为准。实体模型占 40 分，交后不退。',
    '课件资料来自 Unit 6 Powerville & Slides 2026–27。',
    '评分、分工及 AI 条款见 Powerville Project 第 4–13 页。',
    '本册是辅助材料，不能代替实体模型或正式汇报。'
],8.85,5.6,98)
done()
for index,name in enumerate(names):
    row,indexcol=divmod(index,3)
    page(7+index,name+'    模型定位底图','打印比例 100%    /    A4 横向    /    切下 200 × 150 mm')
    dx=indexcol*200;dy=300-row*150
    plan_view(12,29,1,dx,dy)
    # Corner crop marks extend outside the transfer area.
    for x,s in [(12,-1),(212,1)]:
        for y,t in [(29,-1),(179,1)]:
            line(x+s*.6,y,x+s*4.0,y,DARK,.18);line(x,y+t*.6,x,y+t*4.0,DARK,.18)
    txt(12,21,'按十字线裁，不要按纸张边缘拼接。小号数字为住宅编号，图例见第 1–2 页。',8.8,'CN',DIM)
    txt(221,173,'拼接位置',11,'CB',TEAL)
    mini(221,167,name,18)
    txt(221,121,'本页住宅数量',11,'CB',TEAL)
    D,R,A=tally(name)
    for k,(ch,n,item) in enumerate([('D',D,'栋独栋'),('R',R,'户联排'),('A',A,'栋公寓楼')]):
        yy=110-7*k
        box(221,yy-1,4.3,4.3,PAINT[ch]);txt(228,yy,ch,9,'B')
        txt(236,yy,f'{n} {item}',9,'CN',DIM)
    txt(221,86,f'合计 {D+R+50*A} 户',10,'CB')
    line(221,81,285,81)
    txt(221,75,'本页标牌',10.4,'CB',TEAL)
    tags=[s['id'] for s in sites if s['tile']==name]
    if tags:
        for j in range(0,len(tags),6):txt(221,69-5*(j//6),'   '.join(tags[j:j+6]),9.5,'B')
    else:txt(221,66,'按图连接道路和绿地',9,'CN',DIM)
    for code in bridges:
        if code in tags:deck_key(code)
    if not any(code in tags for code in bridges):
        txt(221,47,'先量校准尺，再粘贴',9.4,'CB',DARK)
    scale(221,38)
    txt(221,24,'地面比例为图上 1 mm 对应 2.5 m。',8.4,'CN',DIM,fit=63)
    done()
# Validate before replacing the directory entry, even in a hard-linked build tree.
with TemporaryDirectory(dir=paper.parent) as work:
    proof=Path(work)/paper.name
    proof.write_bytes(c.getpdfdata())
    test=PdfReader(str(proof))
    assert len(test.pages)==15
    assert all(abs(float(p.mediabox.width)/mm-297)<.05 and
               abs(float(p.mediabox.height)/mm-210)<.05 for p in test.pages)
    proof.replace(paper)
print('Generated',paper.name,paper.stat().st_size,len(test.pages),'A4 pages')



