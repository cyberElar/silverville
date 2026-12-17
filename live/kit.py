"""Classroom build kit. Vector map and nine physical transfer sheets. No raster map rescaling."""
from pathlib import Path
import json,sys,math,collections,random
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4,landscape
from reportlab.pdfbase.pdfmetrics import stringWidth as tw
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader
root=Path(__file__).resolve().parents[1]
tmp=root/'tmp/live'
for key,font in [('CN','msyh.ttc'),('CB','msyhbd.ttc'),('R','arial.ttf'),('B','arialbd.ttf')]:
    fm.registerFont(TTFont(key,'C:/Windows/Fonts/'+font,subfontIndex=0))
def get(name):return json.loads((tmp/f'{name}.json').read_text(encoding='utf8'))
plan,study,moves=get('plan'),get('study'),get('movement')
lots=plan['lots'];home={h['index']:h for h in study['homes']}
sites=study['sites'];site={s['id']:s for s in sites};grid=study['grid']
stats=study['stats']
DARK='#153744';TEAL='#086c65';DIM='#486573';W='#ffffff';LINE='#c8d7d7';BG='#f1f6f5'
INK={'C':'#185377','B':'#984b25','E':'#b45100','T':'#773f96','P':'#2f7146','S':'#9f5613','G':'#a83f28'}
PAINT={'D':'#e9a568','R':'#bd5b48','A':'#526dab'}
labels={'D':'Single-family','R':'Townhome','A':'Apartment block'}
nrows=['A','B','C']
names=[a+str(i+1) for a in nrows for i in range(3)]
paper=root/'output/live/Silverville-Field-Kit.pdf'
c=canvas.Canvas(str(paper),pagesize=landscape(A4),pageCompression=1,invariant=True)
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
                    6:[(0,22,69,4),(-12,-10,47,30)],7:[(-19,18,38,17),(20,13,31,10),(-19,-17,38,16)]}.get(i,[]):
                k=l['scale']*.4
                rect(x+k*(lx*math.cos(a)-ly*math.sin(a)),y+k*(lx*math.sin(a)+ly*math.cos(a)),k*ww,k*dd,a,None,DARK,.19)
        else:
            rect(x,y,w*.91,d*.91,a,'#d1d6cd','#a5b1aa',.13)
    for key,color in [('site','#68a170'),('pitch','#39834f'),('court','#16878e')]:
        x,y,w,d,a=study['park'][key]
        rect(*project(x,y),.4*w,.4*d,a,color,W,.24)
    for link in grid['lines']:
        plot(link['pts'],'#fffbdc',1.17);plot(link['pts'],'#d45a13',.56,[1.7,.85])
    for node in grid['nodes']:
        circle(*project(node['x'],node['y']),1.55,'#b64b12',W,.24)
    for s in sites:
        x,y=project(s['x'],s['y'])
        marker(x,y,s['id'],2.22)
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
page(1,'Silverville   银溪河谷','全城索引   /   右上地块   /   课堂模型')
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
    ('E1','E1–E2   G1',-12,-9),('E4','E3–E4   B3',13,0),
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
    y=165-6.45*i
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
txt(12,174,'从 A3 能源区追踪至两岸',13,'CB')
# White background and a much quieter base than the cutting sheets.
x0,y0=12,34
k=.147
def diagram(x,y):return (x0+80+k*x,y0+33+k*y)
c.saveState();clip=c.beginPath();clip.rect(12,31,163,136);c.clipPath(clip,stroke=0)
box(12,31,163,136,'#f0f4ef')
for bank,f in [(plan['river'],'#97d5df'),(plan['island'],'#7cb178')]:
    poly([diagram(x,y)for x,y,z in bank]+[diagram(z,y)for x,y,z in reversed(bank)],f)
for rd in plan['roads']:poly([diagram(x,y)for x,y in rd['points']],None,'#bdc9c8',1.2,False)
for link in grid['lines']:
    poly([diagram(*p) for p in link['pts']],None,'#fffdf2',1.87,False)
    poly([diagram(*p) for p in link['pts']],None,'#b64e16',.83,False)
for i,s in enumerate(grid['sources']+grid['nodes']):
    x,y=diagram(s['x'],s['y']);circle(x,y,1.02,'#b64e16')
    p={'E1':(143,157),'E2':(145,142),'E3':(161,156),'E4':(169,160),'G1':(137,133),'G2':(169,129),
       'G3':(138,98),'G4':(141,53),'G5':(113,98),'G6':(59,49),'G7':(34,54)}[s['id']]
    line(x,y,*p,DARK,.26)
    marker(*p,s['id'],3.64)
txt(18,157,'Wind ↑',10,'CB',DARK);txt(18,149,'Water ↓',10,'CB','#15677c')
txt(18,138,'Upper bank',8.2,'B',TEAL)
txt(23,124,'Station',8.7,'B',DIM);line(35,123,*diagram(-175,247),DIM,.23)
txt(21,87,'Bus bridge',9,'B',DIM);line(42,86,*diagram(56,109),DIM,.22)
c.restoreState()
for i,(s,t) in enumerate([
    ('E1  Wind','用三台风机标出风能。风向可读，风速尚未给出。'),
    ('E2  Solar PV','蓝色倾斜阵列代表光伏，并接入同一座变电站。'),
    ('E3  Biogas','消化罐对应生物质能，气体送到热电联产机组。'),
    ('E4  Natural gas','另设天然气供给。展示时分开解释两种气源。')]):
    y=171-i*18
    txt(183,y,s,11,'B','#a44b0d')
    txt(183,y-6.8,t,9.2,'CN',DARK,fit=100)
line(183,104,285,104)
txt(183,95,'线路图例',11.5,'CB',TEAL)
for j,(a,b) in enumerate([('G1 / G2','变电站与工业接入点'),('G3 / G4','东岸分支和医院附近'),('G5','市政区分支，电缆随拱桥过河'),('G6 / G7','西岸住宅区与学校附近')]):
    txt(183,86-j*7,a,9,'B',DARK);txt(204,86-j*7,b,9,'CN',DIM)
txt(183,54,'汇报前需要核实',10.6,'CB',TEAL)
body(183,46,['模型没有气象、负荷、燃料供应或成本实测数据。','不能据此声称自给、零排放或全年稳定供电。','确认老师允许的能源清单及汇报需要深讲的能源。'],size=9.3,w=100)
txt(12,22,'图中仅示意主要连接，未绘制每户支线。风向、水流取自 Unit 6 课件第 12–13 页。',8.9,'CN',DIM)
done()

page(4,'剪下标牌，按图定位','Cut-out labels   /   背面贴纸条或牙签，放在对应图号旁')
cards=[(s['id'],s['en'],s['tile'],INK[s['id'][0]])for s in sites]
cards+=[('D','200 single-family homes','2–8 people per home',PAINT['D']),('R','100 townhomes','1–4 people per home',PAINT['R']),('A','300 apartments','6 buildings × 50 homes',PAINT['A'])]
for i,(code,en,t,clr) in enumerate(cards):
    x=12+55*(i%5);y=157-24.3*(i//5)
    box(x,y,52.8,21.4,W,'#84999b',.18);box(x,y,2.2,21.4,clr)
    txt(x+5,y+13.2,code,10.8,'B',DARK)
    if i<22:txt(x+49,y+13.4,'Sheet '+t,7.2,'R',DIM,'r')
    else:txt(x+49,y+13.1,t,7.4,'B',DARK,'r',37)
    txt(x+5,y+4.7,en,10.4,'B',DARK,fit=46)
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
    '球场画出边线和球门，绿地种树。用弯曲卡纸和棉线做拱桥。',
    '风机用纸管和叶片，光伏用网格纸，沼气用圆筒，燃气机组用纸盒。',
    '沿橙色线描电网，标明桥下电缆。最后装图例，检查耐搬运性。'
],size=9.65,step=6.3,w=133)
line(12,119.3,285,119.3)
txt(12,111,'可拆图例边条',11.5,'CB')
txt(285,111,'剪下以下三条，依次首尾相接。若采用 60 cm 主板，可将图例立在板内或单独展示。',8.8,'CN',DIM,'r')
for j,(head,cols) in enumerate([
    ('SILVERVILLE',[('D   200 houses',PAINT['D']),('R   100 townhomes',PAINT['R']),('A   300 apartments',PAINT['A'])]),
    ('City map',[('C   Public services',INK['C']),('S   Schools',INK['S']),('B   Work & shops',INK['B'])]),
    ('Connections',[('Transit',INK['T']),('Power',INK['E']),('Parks',INK['P']),('River','#3d99bd')])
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
txt(171,56,'右上地块的水流和风向',10,'CB',TEAL)
body(171,47,['剪下箭头，按总图方向摆放。水流朝下，风吹向上游。','把工厂放在图上方的下风侧。仍需解释河水污染的风险，','以及为何必须保护下游社区及河岸自然带。'],9.3,6.3,113)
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
    txt(221,74,'本页标牌',10.4,'CB',TEAL)
    tags=[s['id'] for s in sites if s['tile']==name]
    if tags:
        for j in range(0,len(tags),6):txt(221,66-6*(j//6),'   '.join(tags[j:j+6]),9.5,'B')
    else:txt(221,66,'按图连接道路和绿地',9,'CN',DIM)
    txt(221,47,'先量校准尺，再粘贴',9.4,'CB',DARK)
    scale(221,38)
    txt(221,24,'地面比例为图上 1 mm 对应 2.5 m。',8.4,'CN',DIM,fit=63)
    done()
c.save()
test=PdfReader(str(paper))
assert len(test.pages)==15
assert all(abs(float(p.mediabox.width)/mm-297)<.05 for p in test.pages)
print('Generated',paper.name,paper.stat().st_size,len(test.pages),'A4 pages')



