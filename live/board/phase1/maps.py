"""Print the same vector artwork as a full plan, two centered A2 sheets or 12 A4 tiles."""
from pathlib import Path
import math
import pypdfium2 as pdfium
from shapely.geometry import Polygon,Point,LineString,box
from drawing import paper, INK, TEAL, MUTE, WHITE, RUST, BLUE, fit, ruler, arrow, mix
from plan import (PARK_PADS,ARTERIALS,BAYS,NAME, DATA, W,H, TEMP, OUT, AREA, PARTS,CAT,ISLAND,CHANNEL,BRIDGES,RESERVE, MICRO,
                  WIND, PITCHES, ROADS, ROAD,FOOT,DECKS,GRID,BUS,TRAILS,STOPS,RIVER_HOMES,outline,
                  bank,banks,loop,side,local,prepare)

PDF=OUT/'pdf'
PDF.mkdir(parents=True,exist_ok=True)
PAPER='#EFEDE3'
GRASS='#B7CE96'
RIVER='#65B8C3'
STREET='#A1AAAA'
CARD='#DCA571'
def cross(p,x,y,size,c):
    p.rect(x-size/2,y-size/7,size,size/3.5,c)
    p.rect(x-size/7,y-size/2,size/3.5,size,c)

def pitch(p,poly):
    x,y,X,Y=poly.bounds
    w,d=X-x,Y-y
    p.rect(x-2,y-2,w+4,d+4,'#6A9C77')
    for j in range(0,8,2):p.rect(x+j*w/8,y,w/8,d,'#609574')
    p.rect(x,y,w,d,None,WHITE,.48)
    p.line([((x+X)/2,y),((x+X)/2,Y)],WHITE,.46)
    p.dot((x+X)/2,(y+Y)/2,6.3,None,WHITE,.43)
    p.dot((x+X)/2,(y+Y)/2,.53,WHITE)
    for left in (x,X-14):p.rect(left,y+12,14,d-24,None,WHITE,.42)

def transport(p):
    for line in GRID:p.line(line,'#C36729',.65,[1.6,1.3])
    for x,y in DATA['nodes']:p.dot(x,y,1.2,WHITE,'#C36729',.5)
    for line in BUS:
        p.line(line,'#FFFDEF',1.72)
        p.line(line,'#007F77',.9)
    for x,y in STOPS:
        p.dot(x,y,1.6,WHITE,'#007F77',.7)

def lanes(p,x,y,w):
    # 18 m overall. Four 3.3 m traffic lanes, two 0.6 m buffers and 1.8 m footways.
    p.rect(x,y-7.5,w,15,'#F3E6C8')
    p.rect(x,y-6,w,12,'#94B4A7')
    p.rect(x,y-5.5,w,11,'#697F83')
    for n in [-1,1]:
        p.line([(x,y+n*.19),(x+w,y+n*.19)],'#FFD18A',.21)
        p.line([(x,y+n*2.75),(x+w,y+n*2.75)],WHITE,.24,[3,1.8])
        p.line([(x,y+n*5.41),(x+w,y+n*5.41)],WHITE,.22)

def approaches(p):
    for b in ARTERIALS:
        y=b['y']
        lanes(p,205.3333,y,349.3334)
        junctions=[205.33,258.67,333.72,430.72,554.67] if b['id']=='T2' else [205.33,325.42,422.92,554.67]
        for j,x in enumerate(junctions):
            w=8 if j in (0,len(junctions)-1) else 5.4
            p.rect(x-w/2,y-7.5,w,15,'#829397')
            if j==0 or j==len(junctions)-1:
                crossx=x+6 if j==0 else x-6
                for m in range(10):p.rect(crossx-1.2,y-5+m*1.08,2.4,.52,WHITE)
        for x in ([278,481,536] if b['id']=='T2' else [236,285,489]):
            for m in range(10):p.rect(x-1.22,y-5+m*1.08,2.44,.55,WHITE)
    for b in BAYS:
        x,y=b['x']-b['w']/2,b['y']-b['d']/2
        p.rect(x,y,b['w'],b['d'],'#DAB571',INK,.15)
        for j in range(b['places']):
            p.rect(x+j*6+.32,y+.27,5.36,b['d']-.54,None,WHITE,.19)
        p.text(b['x'],y+2,b['id'],1.94,'num',INK,'center')

def deck(p,b):
    x,y,w,d=b['x']-b['w']/2,b['y']-b['d']/2,b['w'],b['d']
    walk=b['id'].startswith('T3')
    p.rect(x,y,w,d,CARD if walk else STREET,INK,.2)
    if b.get('lanes')==4:
        lanes(p,x,b['y'],w)
        return
    if b['id']=='T6':
        for j in range(1,int(w),3):p.rect(x+j,y+.8,1,d-1.6,'#585C5F')
        for j in [2,d-2]:p.rect(x,y+j,w,.6,WHITE)
    elif walk:
        for j in range(1,int(w)):p.line([(x+j,y+.5),(x+j,y+d-.5)],'#AD6B36',.11)
        for v in (y,y+d-.8):p.rect(x,v,w,.8,'#955E38')
    else:p.line([(x,y+d/2),(x+w,y+d/2)],WHITE,.5,[3,3])
    for j in [.5,d-.5]:p.line([(x,y+j),(x+w,y+j)],WHITE,.32)

def pv(p,x,y,w,d):
    p.rect(x,y,w,d,'#AAC693',INK,.2)
    rows=round((d-4)/6.85);cols=2 if w<70 else 3
    step=(d-4)/rows;q=(w-5)/cols
    for row in range(rows):
        for col in range(cols):
            xx=x+3.3+q*col;yy=y+2+step*(row+.18)
            width=q-1.6;depth=.64*step
            p.rect(xx,yy,width,depth,'#335B7D','#183D54',.12)
            for n in range(1,8):
                u=xx+n*width/8;p.line([(u,yy),(u,yy+depth)],'#82B6D2',.16)
            p.line([(xx,yy+depth*.5),(xx+width,yy+depth*.5)],'#C8DFE7',.14)

def registration(p,b):
    i,k,w,d=b['id'],b['key'],b['w'],b['d']
    p.c.saveState();p.c.translate(b['x'],b['y']);p.c.rotate(-math.degrees(b['a']))
    col=CAT[k]['color']
    p.rect(-w/2,-d/2,w,d,mix(col,WHITE,.81),INK,.18)
    if k=='R':
        for n,member in enumerate(b['members']):
            u=-w/2+n*4.5
            if n:p.line([(u,-d/2),(u,d/2)],TEAL,.14)
            p.c.saveState();p.c.translate(u+2.9,1.25);p.c.rotate(-90)
            p.text(0,0,member,1.65,'num',INK,'center');p.c.restoreState()
        p.dot(-w/2+.55,-d/2+.57,.32,INK)
        p.text(0,-1.9,i,1.45,'num',TEAL,'center')
    else:
        if k=='E2':pv(p,-w/2,-d/2,w,d)
        if k in ('D','P8'):
            p.text(0,.6,i,1.94,'num',INK,'center')
            p.line([(-1.05,-2.35),(1.05,-2.35)],col,.38)
        else:
            if k=='E2':p.rect(-17,-6.7,34,13,'#F5FAF6')
            if k=='E1':
                p.text(0,1,i,3.25,'num',INK,'center')
            else:
                p.text(0,.08,i,min(4.2,d*.33),'num',INK,'center')
                fit(p,0,min(4,d*.36),b['cn'],w-1,2.6,'bold',INK,'center',.6)
            if i in RIVER_HOMES:p.line([(-w*.35,-d*.33),(w*.35,-d*.33)],TEAL,.55)
    p.c.restoreState()

def badge(p,x,y,title,w):
    p.rect(x-w/2,y-3.9,w,6.7,'#FAFBF0','#577E68',.22,1)
    fit(p,x,y+.45,title,w-2,2.76,'bold',INK,'center')

def gardens(p,printable):
    for g in DATA['ecology']['gardens']:
        x,y=g['x'],g['y']
        for r,c in [(1,'#679C64'),(.83,'#92BB7F'),(.57,'#82B5A4'),(.32,'#9AC4B8')]:
            p.polygon([(x+r*(a-x),y+r*(b-y)) for a,b in g['points']],c)
        for j in range(17):
            a=j*math.tau/17
            p.dot(x+5.2*math.cos(a)+.7*math.sin(2*a),y+10.5*math.sin(a),.46 if j%3 else .68,
                  ['#486D4C','#D1D870','#427153'][j%3])
        if printable:badge(p,x,y,g['id'],10.3)

def bank_detail(p,printed):
    # Keep vegetation, gravel and marked places in plan space. No material
    # is placed in a channel or on the centreline of the bank walks.
    for side in (-1,1):
        for j in range(2,569,3):
            x,y=bank(j,side,1.12+.26*math.sin(.17*j))
            for u,v in [(-.37,-.41),(.11,.19),(.4,-.55)]:
                p.line([(x,y+.45),(x+u,y+v-.2)],'#578559' if j%5 else '#758D51',.22)
            if j%4==0:p.dot(x-.32*side,y-.56,.29,'#F5D784')
    inset=outline(loop(.934))
    for i in range(0,180,2):
        x,y=inset[i]
        if abs(y-267)>4:p.dot(x,y,.42 if i%6 else .62,'#608D4F')
    for e in DATA['ecology']['fittings']:
        x,y=e['x'],e['y']
        if e['kind']=='seat':
            p.polygon(e['points'],'#E5C497',INK,.15)
            p.rect(x-2.6,y+(.49 if e['flip'] else -1.1),5.2,.61,'#884A29')
            p.rect(x-2.6,y-.36,5.2,.66,'#BE7940')
        else:
            pts=e['points'];half=len(pts)//2
            p.polygon(pts,'#7E8277')
            for j in range(half-1):
                corners=[pts[j],pts[j+1],pts[-j-2],pts[-j-1]]
                cx=sum(v[0]for v in corners)/4;cy=sum(v[1]for v in corners)/4
                p.polygon([(cx+(u-cx)*.94,cy+(v-cy)*.91) for u,v in corners],['#B6B3A3','#D3CCB9','#969F96'][j%3],INK,.1)
        if printed:
            if e['kind']=='seat':p.text(x,y+.56,e['id'],1.55,'num',WHITE,'center')
            else:
                j=int(e['id'][2:])
                dx=(6.3 if j%2 else -6.3) if j<7 else 0
                yy=y-5.8 if j>=7 else y
                p.line([(x,y),(x+dx,yy)],INK,.15)
                badge(p,x+dx,yy,e['id'],8.3)
    # Pavement at both landings ends at a zebra crossing and three low bollards.
    for s,x in [(-1,325.31),(1,434.51)]:
        for j in range(5):p.rect(x-2.65+j*1.13,265.25,.57,3.5,WHITE)
        for j in (-1,0,1):
            p.dot(x-s*4.23,267+j*1.49,.37,'#EAD3A3','#715E39',.16)

def ground(p,printable=False,finish=False):
    p.c.saveState()
    p.c.clipPath(p.path([(0,0),(W,0),(W,H),(0,H),(0,0)]),stroke=0,fill=0)
    p.rect(0,0,W,H,PAPER)
    # Only texture the open land. No extra building footprints.
    for x,y,w,h,c in [(4,5,305,57,'#CED9B1'),(600,5,155,56,GRASS),
        (3,79,198,48,'#E3E6CD'),(557,81,197,50,'#DBE2C0'),
        (6,151,192,107,'#E2E7CF'),(559,150,196,109,'#DFE7CE'),
        (6,279,192,178,'#DDE6CA'),(559,281,195,175,'#DFE6CA'),
        (210,364,100,80,GRASS),(447,364,104,80,GRASS),(445,469,310,95,GRASS)]:
        p.rect(x,y,w,h,c)
    p.polygon(outline(WIND),GRASS)
    p.polygon(outline(RESERVE),'#9BC184')
    for j in range(1,9,2):p.rect(12+8*j,10,8,81,'#A6C88E')
    p.line(outline(RESERVE)+[outline(RESERVE)[0]],TEAL,.48,[2.4,1.7])
    p.polygon(outline(MICRO),'#BFCEAB','#527862',.32)
    for x,y,w,h in [(294,212,32,19),(278,299,12,26),(188,110,17,12),
                    (480,331,25,21),(511,248,25,17),(592,116,64,12),(244,246,22,16)]:
        p.rect(x-w/2,y-h/2,w,h,GRASS)
        p.line([(x-w/2,y),(x+w/2,y)],'#FBFAE5',1.4)
    for m in ('lane','road'):
        for r in ROADS:
            if r['kind']==m:p.line(r['points'],'#D1D0C6',r['width']+2.15)
        for r in ROADS:
            if r['kind']==m:p.line(r['points'],STREET if m=='road' else '#B7BCB5',r['width'])
    for line in [[[0,267],[320,267]],[[440,267],[W,267]],[[50,354.52],[258.67,175.67]]]:
        p.line(line,'#FFFDF1',.68,[4.5,4.5])
    for x in [111,205.33,554.67,648.67]:
        for j in range(-4,5):
            p.rect(x+5.4,267+j*1.4,3.3,.68,WHITE)
    p.rect(0,131.833,W,9,'#9C9F95')
    for x in range(1,W,3):p.rect(x,133.2,.85,6.26,'#536065')
    for y in (134,138):p.rect(0,y,W,.62,'#E8E7E2')
    for poly in PITCHES:pitch(p,poly)
    for s in (-1,1):
        pts=banks(s)
        p.polygon(pts+banks(s,7.2)[::-1],'#9BBF80')
        p.line(pts,'#B2976D',.95)
    p.polygon(outline(CHANNEL),RIVER)
    for n in range(10,0,-1):
        for sign in (-1,1):p.line(banks(sign,n*-.57),mix('#A4DAD3',RIVER,n/11),.69)
    for y in range(21,H-7,51):
        x=bank(y,-1,-10)[0]
        arrow(p,x,y-4,x,y+4,'#D1F2EA',.45,1.6)
    p.polygon(outline(ISLAND),'#A5C78B','#A08760',.6)
    p.polygon(outline(loop(.76)),'#C1D599')
    for region in DATA['grass']:
        p.polygon(region['points'],'#A3C285')
    for j,ln in enumerate(TRAILS):
        p.line(ln,'#FDF5D9',3.2 if j<2 else 2.45)
    p.line(TRAILS[9],'#D8C299',3.85)
    p.line(TRAILS[9],'#F7E5BD',3.2)
    for x,y in [(365,270.5),(394,263)]:
        p.rect(x-3.7,y-2.15,7.4,4.3,'#E5CD9F',r=.8)
        p.line([(x,y),(x,264.92 if x<380 else 269.6)],'#F7E5BD',1.85)
    # Short local paths connect the pavilion and overlooks. Never extend
    # the traffic markings or asphalt through the middle of the island.
    for x,y in PARK_PADS:
        p.dot(x,y,5.18,'#CEAC80')
        for j in range(-4,5):
            u=math.sqrt(24-j*j)
            p.line([(x-u,y+j),(x+u,y+j)],'#B58F61',.15)
    gardens(p,printable)
    bank_detail(p,printable)
    if printable:
        for region in DATA['grass']:
            shape=Polygon(region['points'])
            loc=shape.representative_point()
            p.line(region['points']+[region['points'][0]],'#6E9667',.19,[1,1])
            p.text(loc.x,loc.y,region['id'],2.15,'num','#295E39','center')
        for x,y,r in DATA['trees']:p.dot(x,y,.53,'#416C4F')
    approaches(p)
    for b in BRIDGES:deck(p,b)
    if printable:
        transport(p)
        for b in PARTS.values():registration(p,b)
        for b in BRIDGES:
            x=b['x'] if b['id'].startswith('T3') else b['x']-b['w']/2+12
            if b.get('access')=='walk':
                p.rect(x-3.75,b['y']-1.32,7.5,2.64,WHITE)
                p.text(x,b['y']+.64,b['id'],1.87,'num',INK,'center')
            else:
                p.rect(x-6,b['y']-2.45,12,4.9,WHITE)
                p.text(x,b['y']+.9,b['id'],2.45,'num',INK,'center')
        for x,y,t,w in [(52,60,'P6  发展预留草地',40),(668,24,'P7  北岸绿地',36),
           (535,50,'微型核电用地',30),(364,248,'P1',9),(368,391,'P3 银溪',16),
           (259,409,'P2  西岸球场',34),(500,409,'P2E  东岸球场',35),
           (73,453,'西岸住区',27),(719,455,'东岸住区',27)]:
            badge(p,x,y,t,w)
        p.line([(380,0),(380,H)],INK,.28,[2,2])
    for x in (116,219):
        arrow(p,x,563,x,539,TEAL,1.0,3.4)
    p.text(166,563,'南风向北   S  to  N',3.15,'bold',TEAL,'center')
    arrow(p,728,50,728,28,INK,1.06,3.3)
    p.text(728,24,'N',5,'num',INK,'center')
    p.c.restoreState()

def crop(p,x,y,w,h,ox,oy):
    p.c.saveState()
    p.c.translate(x,y)
    p.c.clipPath(p.path([(0,0),(w,0),(w,h),(0,h),(0,0)]),stroke=0,fill=0)
    p.c.translate(-ox,-oy)
    p.c.doForm('map')
    p.c.restoreState()
    for sx in (-1,1):
        for sy in (-1,1):
            u=x+(w if sx>0 else 0);v=y+(h if sy>0 else 0)
            p.line([(u+sx*.6,v),(u+sx*4,v)],INK,.15)
            p.line([(u,v+sy*.6),(u,v+sy*4)],INK,.15)

def sheets(name,kind):
    w,h={'A2':(420,594),'A4':(210,297),'full':(W,H)}[kind]
    p=paper.Sheet(PDF/(NAME+name+'.pdf'),w,h,'首期定位图 '+kind+' 1:1200')
    p.c.beginForm('map',0,0,W,H)
    ground(p,True)
    p.c.endForm()
    if kind=='full':
        p.begin();p.c.doForm('map');p.c.showPage()
    else:
        tile=kind=='A4'
        for half in range(2):
            title=['西岸  LEFT','东岸  RIGHT'][half]
            for row in range(3 if tile else 1):
                for col in range(2 if tile else 1):
                    p.begin()
                    if tile:
                        tag='WE'[half]+str(row+1)+'AB'[col]
                        p.text(10,14,'SILVERVILLE    /    1:1200',4,'num',TEAL)
                        p.text(10,26,title+'    '+tag,6.7,'bold',INK)
                        p.text(10,34,'每格 190 × 190 mm。按角线裁成正方形，编号朝上，边对边拼接。',3.2,'cn',MUTE)
                        for j in range(6):
                            i=2*row+col==j
                            p.rect(168+j%2*15,9+j//2*11,14,10,TEAL if i else '#E7EFE7')
                            p.text(175+j%2*15,15.6+j//2*11,'WE'[half]+str(j//2+1)+'AB'[j%2],3,'num',WHITE if i else INK,'center')
                        crop(p,10,53.5,190,190,half*380+190*col,190*row)
                        ruler(p,10,260)
                        p.text(70,261,'100% 实际大小，单面。尺长不符请关闭适应纸张。',3,'bold',RUST)
                        p.text(10,273,'从中缝向板外铺图。西岸 B 列和东岸 A 列相接。',3.25,'cn',INK)
                        p.text(10,283,'左上角  X '+str(380*half+col*190)+'   Y '+str(190*row)+' mm',3,'bold',MUTE)
                        p.text(199,283,str(p.c.getPageNumber())+' / 12',3.2,'num',INK,'right')
                    else:
                        crop(p,20,12,380,570,380*half,0)
                        p.c.saveState();p.c.translate(9,544);p.c.rotate(-90)
                        p.text(0,0,title+'     SILVERVILLE     /     1:1200      380 × 570 mm     实际大小 100%   按四角裁线裁切',3.5,'bold')
                        ruler(p,325,0)
                        p.c.restoreState()
                    p.c.showPage()
    p.c.save()

def raster(pdf,target,scale=2):
    doc=pdfium.PdfDocument(pdf)
    page=doc[0]
    bm=page.render(scale=scale)
    bm.to_pil().convert('RGB').save(target)
    bm.close();page.close();doc.close()

def overview():
    # Reduced-scale presentation sheet. Construction IDs remain on the master.
    p=paper.Sheet(TEMP/'overview.pdf',1036,709,'银溪平原 / 首期规划')
    p.begin()
    p.rect(0,0,1036,709,'#F8F8F3')
    p.rect(32,31,8,42,TEAL)
    p.text(53,60,'银溪平原',26,'bold',INK)
    p.text(178,59,'SILVERVILLE',20,'num',TEAL)
    p.text(1010,52,'首期总图    /    住宅 600 户',15.8,'bold',INK,'right')
    p.text(1010,74,'沙盘比例 1∶1200     ·     实地 912 × 684 米',10.7,'cn',TEAL,'right')
    p.c.saveState();p.c.translate(32,96)
    ground(p);transport(p)
    for x,y,r in DATA['trees']:
        p.dot(x+.5,y+.5,r+.7,'#61895A');p.dot(x-.6,y-.75,r*.92,'#92B35C')
    for b in PARTS.values():
        i,k,w,d=b['id'],b['key'],b['w'],b['d']
        p.c.saveState();p.c.translate(b['x'],b['y']);p.c.rotate(-math.degrees(b['a']))
        if k=='E2':pv(p,-w/2,-d/2,w,d)
        elif k=='E1':
            p.rect(-w/2,-d/2,w,d,WHITE,INK,.45)
            p.rect(-1,-22,2,22,WHITE,INK,.45)
            for j in range(3):
                a=math.tau*j/3
                p.line([(0,-22),(8.6*math.sin(a),-22-8.6*math.cos(a))],INK,2.6)
                p.line([(0,-22),(8.6*math.sin(a),-22-8.6*math.cos(a))],WHITE,1.5)
        else:
            p.rect(-w/2+b['h']*.083,-d/2+b['h']*.09,w,d,'#A2A590')
            p.rect(-w/2,-d/2,w,d,WHITE,INK,.42)
            if k=='R':
                for j in range(1,b['units']):p.line([(4.5*j-w/2,-d/2),(4.5*j-w/2,d/2)],TEAL,.3)
            if k=='C4':cross(p,0,0,13,RUST)
            elif k=='A':p.rect(-w*.34,-d*.30,w*.68,d*.6,TEAL if i in RIVER_HOMES else '#93AEAE')
            elif k not in ['D','R','P8']:p.text(0,1.55,i,4.5,'num',INK,'center')
        p.c.restoreState()
    for num,(x,y) in enumerate([(51,52),(261,154),(380,241),(435.5,331),(264,413),(513,34),(159,494),(625,511)],1):
        p.dot(x,y,10,INK,WHITE,.95);p.text(x,y+3,str(num),8,'num',WHITE,'center')
    p.c.restoreState()
    p.rect(32,96,W,H,None,INK,.6)
    topics=[('发展预留地','西北 0.93 公顷先作公共草地','按就业与学位需求决定用途'),
            ('银溪站与斜街','公交走北桥，到站换乘城铁','南北两桥均为双向四车道'),
            ('无车河心公园','约 9,620 平方米，双桥只走人','保留树荫座椅与环岛步道'),
            ('临河住宅','两岸各两栋，共 200 套公寓','步道和休憩点向全城开放'),
            ('学校与球场','校门外分流，南桥连两岸','两座雨水花园试收清洁径流'),
            ('临水工业区','北段微型核电靠近银溪','燃气电厂与变电站靠近铁路'),
            ('西南风光场','三台小风机面向南风','北侧两片光伏共 1.872 公顷'),
            ('东南光伏场','三片阵列共 3.528 公顷','高中屋顶另有补充光伏')]
    for j,(title,a,b) in enumerate(topics):
        y=112+71*j
        p.text(819,y,'%02d'%(j+1),12,'num',TEAL)
        p.text(844,y,title,13.5,'bold',INK)
        p.text(844,y+19,a,9.3,'cn',INK)
        p.text(844,y+34,b,9.3,'cn','#476460')
        p.line([(819,y+47),(1010,y+47)],'#C8D4CB',.65)
    p.text(32,692,'图例',9.5,'bold',INK)
    for x,c,t in [(74,TEAL,'临河公寓'),(179,'#007F77','公交线'),(268,'#C36729','配电线'),(355,'#92B35C','公共绿地'),(462,'#335B7D','光伏阵列')]:
        if t=='公交线':
            p.line([(x,688),(x+14,688)],c,1.8);p.dot(x+7,688,3,WHITE,c,1.2)
        elif t=='配电线':p.line([(x,688),(x+14,688)],c,1.8,[2.7,1.8])
        else:p.rect(x,684,14,8,c)
        p.text(x+21,692,t,9.4,'cn',INK)
    p.rect(636,686,50,5,INK);p.rect(686,686,50,5,WHITE,INK,.45)
    p.text(745,692,'120 m',9.3,'num',INK)
    p.text(1010,692,'展示用图   /   下料请使用定位图',9.4,'bold',TEAL,'right')
    p.c.showPage();p.c.save()
    raster(TEMP/'overview.pdf',OUT/'Silverville-Overview.png',.94)

def generate():
    sheets('-A2','A2');sheets('-Tiles','A4');sheets('-Master','full')
    for name in ['build','finish']:
        pdf=TEMP/(name+'.pdf')
        p=paper.Sheet(pdf,W,H,name)
        p.begin();ground(p,False,name=='finish');p.c.showPage();p.c.save()
        raster(pdf,TEMP/(name+'.png'),1.45)
    p=paper.Sheet(TEMP/'blender.pdf',W,H,'Silverville / Blender')
    p.begin();ground(p);transport(p);p.c.showPage();p.c.save()
    raster(TEMP/'blender.pdf',TEMP/'blender.png',1.7)
    overview()
    raster(PDF/'Silverville-Master.pdf',OUT/'Silverville-Plan.png',1.1)

if __name__=='__main__':
    prepare();generate()
