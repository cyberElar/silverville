"""Draw the 1:1600 paper layers in board mm. All page cuts are translations only."""
from longboard import *
from boardmap import Draw,INK,TEAL,GOLD,CREAM,A2,CIVIC_PLAN,FRONT_PLAN
from fabricate import read,write
from inspect_kit import encoded
from manufacture import archive
from random import Random
from pypdf import PdfReader,PdfWriter
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from PIL import Image
import pypdfium2 as pdfium
import network
import site_art
import subprocess,io,hashlib
import shapely.affinity as af

ROWS=read(TMP/'rows.json')
BY={q['id']:q for q in ROWS}
WATER_BAND=(195.,365.)
LINERS=[box(24,195,380,365),box(380,195,736,365)]
BANKS=[panel.difference(WATER)for panel in PANEL]
assert all(t.is_valid and t.geom_type=='Polygon'for t in BANKS)
assert sh.union_all(LINERS).contains(WATER)or sh.union_all(LINERS).covers(WATER)
assert abs(sum(q.area for q in BANKS)+WATER.area-SHEET.area)<1.e-4
assert all(sh.union_all(BANKS).covers(g)for g in SHAPES.values())
assert all(any(panel.covers(g)for panel in BANKS)for key,g in SHAPES.items()if key!='B2')
assert all(ISLAND.covers(pads()[k])for k in JOIN_IDS[1:])
ALIGN='#30695E';COBALT='#1E6576';COOL='#2A6C87'
NORTH=(-sin(ANGLE),-cos(ANGLE))
GUIDE='#D1904E'
GREEN='#6DA369'
INSET=12
DBL=box(0,0,760,570)
FARM_COLOR='#E2C57B'
SITES=[(warp(Polygon(t['xy'])),t['fill']) for t in CIVIC_PLAN+FRONT_PLAN]
PARK_AREA=zone('P2')
WALKS=[warp(LineString(original.points(poly)))for poly in original.ATLAS['footpaths'][1:]]
WALKS+=site_art.routes()
PLANTED=sh.union_all([p.buffer(1.04)for p in WALKS])
NO_FILL=sh.union_all([BUILDINGS.buffer(1.5),WATER,PAVEMENT.buffer(.25),TRACK.buffer(3.5),
        RAMPS.buffer(1.0),PLANTED,site_art.reserve(),PARK_AREA,*FIELDS.values(),*[g for g,_ in SITES],*pads().values()])
sh.prepare(NO_FILL)


class Page(Draw):
    def __init__(self,file,size):
        super().__init__(file,size)
        self.c.setTitle('Silverville · 长边版 R3 / Long River · 1:1600')
        self.c.setAuthor('Silverville')
    def ruler(self,x,y):
        for i in range(5):
            self.rect(x+i*10,y,10,1.55,INK if i%2==0 else CREAM,INK,.15)
        for u in [x,x+50]:self.line([(u,y-.48),(u,y+2.12)],INK,.19,cap=0)
        self.label(x+25,y-1.78,'50 mm  =  80 m',2.29,INK,'No')


def fill(p,g,c,outline=None,t=.15):
    if g.is_empty:return
    for poly in sh.get_parts(g):
        if poly.geom_type!='Polygon' or poly.area<.002:continue
        if poly.interiors:
            land.road_area(p,poly,c)
        else:p.polygon(list(poly.exterior.coords),c,outline,t)


def stroke(p,g,c,w=.15,dash=None):
    for line in sh.get_parts(g):
        if line.geom_type in ('LineString','LinearRing'):p.line(list(line.coords),c,w,dash)


def around(p,x,y,a):
    p.c.saveState()
    p.c.translate(x,y);p.c.rotate(-degrees(a))


def turn(a):
    b=(-degrees(a)+180)%360-180
    return b-180 if b>90 else b+180 if b<-90 else b


def stamp(p,x,y,text,colour=TEAL,w=None):
    if w is None:w=2.2+stringWidth(text,'Bold',2.65)
    p.rect(x-w/2,y-2.36,w,4.72,colour,r=1)
    p.label(x,y,text,2.65,'#ffffff','Bold',limit=w-1.1)


@lru_cache(None)
def spaces():
    # Continuous green swales in the free band by the creek. Outlying
    # woodlands are clipped at their paths, never over building sockets.
    parts={'P4':zone('P4'),'P5':zone('P5')}
    for k,coords in [('P6',[(32,517),(108,501),(162,513),(176,552),(95,558),(29,548)]),
                     ('P7',[(26,124),(162,92),(181,140),(174,157),(100,175),(32,165)])]:
        g=Polygon(coords).buffer(3)
        parts[k]=g.difference(NO_FILL.buffer(1.)).buffer(-1).buffer(1)
    return parts


def parcels(p):
    rng=Random(611)
    # Group warm footprints around homes and cooler ones around public buildings.
    for prefix,color,pad in [('ADR','#F1ECDB',4.4),('S','#ECE6C7',5.8),
                             ('EG','#E6E1D9',6.5),('BCHMT','#F1ECE3',4.0)]:
        group=[SHAPES[k].buffer(pad+1,quad_segs=4)for k,b in MAIN.items()if b['key'][0]in prefix]
        g=sh.union_all(group).buffer(-1).difference(WATER)
        fill(p,g,color)
    named={b['source']for b in MAIN.values() if 'source'in b}
    named.update(b['source'] for b in ADDR.values()if 'source'in b)
    for i,lot in enumerate(land.DATA['lots']):
        if i<8 or i in named:continue
        x,y=worldxy(lot['x'],lot['y'])
        w,d=lot['w']/1.6,lot['d']/1.6
        a=lot['a']+ANGLE
        area=original.rect(dict(x=x,y=y,w=w,d=d,a=a))
        if not FRAME.contains(area)or area.intersects(NO_FILL):continue
        around(p,x,y,a)
        p.rect(-w/2,-d/2,w,d,'#D0DCC7','#BBCEB6',.14,.44)
        p.rect(.7-w/2,.7-d/2,w-1.4,d-1.4,'#E4E5D3',r=.48)
        if i%3==0 and min(w,d)>8.7:
            p.rect(1-w/2,1-d/2,w-2,d-2,'#B4BFBB',r=.27)
            for u in np.arange(1.7-w/2,w/2-1.8,1.95):
                for side in [-1,1]:
                    p.line([(u,(d/2-1.3)*side),(u,(d/2-4.22)*side)],'#F9FAE9',.12)
                    if rng.random()<.39 and u+1.99<w/2-1:land.car(p,u+.95,side*(d/2-2.8),90,rng)
        else:
            p.rect(-w/2+.5,-.44,w-1,.88,'#FFF7E5');p.rect(-.44,.5-d/2,.88,d-1,'#FFF7E5')
            for u in (-1,1):
                for v in (-1,1):
                    if rng.random()<.78:land.plant(p,u*(w*.5-1.9),v*(d*.5-1.9),rng.uniform(.7,1.36),rng)
        p.c.restoreState()
    for k,b in MAIN.items():
        w,d=b['w'],b['d']
        around(p,b['x'],b['y'],b['a'])
        p.rect(-.5-w/2,-.58-d/2,w+1,d+1.16,'#C4D5B6'if b['units']else'#D4D1C3',r=.43)
        p.c.restoreState()


def planting(p):
    rng=Random(904)
    for code,poly in spaces().items():
        fill(p,poly,'#A7CE93' if code in ('P4','P5')else'#92BE84')
        for part in sh.get_parts(poly.buffer(-1.9)):
            if part.area<=15:continue
            lo,t,r,b=part.bounds
            for _ in range(min(2400,int((r-lo)*(b-t)*.06))):
                x,y=rng.uniform(lo,r),rng.uniform(t,b)
                if part.contains(Point(x,y))and not NO_FILL.intersects(Point(x,y).buffer(1.5)):
                    land.plant(p,x,y,rng.uniform(.67,1.65),rng)
    for q in FIELDS.values():
        fill(p,q,FARM_COLOR,'#8F9555',.22)
        ymin,ymax=q.bounds[1],q.bounds[3]
        for y in np.arange(ymin+1.4,ymax,2.2):
            stroke(p,q.intersection(LineString([(18,y-3),(150,y+3)])),'#B4A155',.47)
        stroke(p,q.buffer(-1.15).exterior,'#F2E1AA',.47)
    for x,y,h,t in land.DATA['trees']:
        u,v=worldxy(x,y)
        if not FRAME.contains(Point(u,v)):continue
        radius=max(.73,min(2.7,h*.172))
        if not NO_FILL.intersects(Point(u,v).buffer(radius*.94,quad_segs=4)):
            land.plant(p,u,v,radius,rng)
    for _ in range(1600):
        u,v=rng.uniform(24,736),rng.uniform(10,562)
        if not NO_FILL.intersects(Point(u,v).buffer(.95,quad_segs=3)):
            p.circle(u,v,rng.uniform(.14,.35),'#C9D8B6')


def water(p):
    rng=Random(21)
    p.c.saveState();p.clip_area(WATER)
    fill(p,WATER,'#78BCCD')
    for w,c in [(12,'#B9DDD7'),(7,'#ABDADC'),(3,'#90CACD')]:
        stroke(p,WATER.exterior,c,w)
    for _ in range(1740):
        u,v=rng.uniform(23,737),rng.uniform(208,360)
        if WATER.contains(Point(u,v)):
            p.line([(u,v),(u+rng.uniform(1,6),v+rng.uniform(-.37,.15))],rng.choice(['#9AD0D7','#A1D5DC','#67ABC2']),.127)
    stroke(p,ISLAND.exterior,'#C1E0D2',4)
    p.c.restoreState()


def island(p):
    rng=Random(178)
    fill(p,ISLAND,'#9AC780','#5F9472',.22)
    stroke(p,ISLAND.buffer(-1.46).exterior,'#C3DF94',.76)
    for _ in range(510):
        u,v=rng.uniform(362,475),rng.uniform(262,315)
        pt=Point(u,v)
        if not ISLAND.buffer(-3).covers(pt)or PLANTED.distance(pt)<1.7:continue
        if any(foot.distance(pt)<2 for k,foot in pads().items() if k.startswith(('P1','T3'))):continue
        if (u-411)**2+(v-290)**2<225:continue
        if rng.random()<.39:land.plant(p,u,v,rng.uniform(.74,1.57),rng)
        else:p.circle(u,v,.4,'#7AAF66')


def sports(p):
    fill(p,PARK_AREA,'#93BC79','#658E66',.2)
    for i,(a,b,w,d,ang)in enumerate(original.ATLAS['pitches']):
        x,y=xy(*original.pt(a,b))
        w*=original.SCALE*K;d*=original.SCALE*K
        around(p,x,y,ang+ANGLE)
        p.rect(-w/2,-d/2,w,d,'#529275' if i==0 else '#609AB9','#FFFFFF',.26)
        p.line([(0,-d/2),(0,d/2)],'#FFFFFF',.27)
        p.circle(0,0,min(w,d)*.188,None,'#FFFFFF',.27)
        for side in (-1,1):
            p.rect(side*w/2-(.154*w if side==1 else 0),-d*.24,w*.154,d*.48,None,'#FFFFFF',.22)
        p.c.restoreState()


def landings(p):
    for code,g in pads().items():
        r=BY[code]
        if r.get('pier'):
            fill(p,g,'#FFF4DC','#AD6336',.20)
            p.label(r['x'],r['y'],f"{r['pier']:02}",2.18,'#743D22','No',angle=turn(r['angle']))
        elif code.startswith('U'):
            around(p,r['x'],r['y'],r['angle'])
            w,d,h=r['dims']
            p.rect(-w/2,-d/2,w,d,'#E9F6F0','#00716C',.135)
            p.label(0,.05,code,.95,'#144F4C','No',angle=180 if (degrees(r['angle'])%360)>90 and degrees(r['angle'])%360<270 else 0)
            p.line([(-1.67,-d/2),(1.67,-d/2)],'#E6832A',.22)
            p.c.restoreState()
        elif code.startswith('P1-')or code=='Q1':
            x,y=g.centroid.coords[0]
            fill(p,g,'#FFF4DC','#AD6336',.155)
            p.label(x,y,code,1.56,'#7D432A','No',angle=turn(r['angle']+pi/2)if code!='Q1'else turn(r['angle']),limit=4.65)
        else:
            for part in sh.get_parts(g):
                if part.area<.055:continue
                fill(p,part,'#FEF4DA','#AF6834',.176)
                x,y=part.centroid.coords[0]
                if code in ARMS and part.area>18:p.label(x,y,code,1.72,'#773E25','No',limit=4.6)
                elif min(part.bounds[2]-part.bounds[0],part.bounds[3]-part.bounds[1])>1.1:
                    p.circle(x,y,.28,'#AB5C36')


def sockets(p,labels):
    for k,g in SHAPES.items():
        b=MAIN[k];a=b['a'];u,v=b['x'],b['y'];w,d=b['w'],b['d']
        fill(p,g,'#FFFEF6',INK,.177)
        if not labels:continue
        around(p,u,v,a)
        p.line([(-w*.30,d/2-.22),(w*.30,d/2-.22)],GOLD,.4)
        if k.startswith('L'):p.circle(-w/2+.47,d/2-.54,.29,GOLD)
        p.c.restoreState()
        if k=='B2':
            for shift in (-7.6,7.6):p.label(u+shift,v,'B2',3.04,INK,'No')
            p.label(u,v+6,'合板后放置',1.99,TEAL,'Bold')
        else:
            vertical=w<5.5
            p.label(u,v,k,1.95 if vertical else 2.6,INK,'No',angle=turn(a+pi/2 if vertical else a),
                    limit=(d-.76 if vertical else w-.83))


def margins(p,labels):
    p.rect(24,10,712,552,None,'#5D8375',.26)
    p.label(9,554,'SILVERVILLE',7.25,INK,'No','left',angle=-90)
    p.label(17.4,554,'长边版 R3   /   1∶1 600    ·    760 × 570 mm    ·    银溪平原',3.24,TEAL,'Bold','left',angle=-90)
    p.label(9,258,'01   上游    /    UPSTREAM',4.18,TEAL,'Bold',angle=-90)
    p.label(17.2,258,'河流从左向右，主导风由南向北。',2.99,INK,'HZ',angle=-90)
    p.label(751,16,'02   下游    /    DOWNSTREAM',4.1,TEAL,'Bold','left',angle=90)
    p.label(743,16,'600 户    /    348 个地址    /    337 件正式件',3.16,INK,'HZ','left',angle=90)
    p.label(751,555,'SILVERVILLE    /    LONG RIVER    R3    1 : 1 600',3.78,INK,'No','right',angle=90)
    if labels:
        p.label(743,555,'橙线对正门，棕框放墩脚，青框放站亭。',3.06,TEAL,'HZ','right',angle=90)
    p.label(12,24,'N',4,INK,'No')
    p.polygon([(4,37),(18.4,30.7),(15.1,36.1),(19.1,41.1)],TEAL)
    p.label(200,5.2,'1∶1 600     /     左板   380 × 570 mm     /     向右对齐中缝',3.13,TEAL,'Bold')
    p.label(560,5.2,'1∶1 600     /     右板   380 × 570 mm     /     向左对齐中缝',3.13,TEAL,'Bold')
    for x in (302,408):p.ruler(x,566.3)
    p.label(36,566.05,'棕色 01–15    城铁墩位     /     P1 河心岛和 B2 办公园区可拆',2.97,INK,'HZ','left')
    p.label(722,566.05,'开口朝车道    /    联排圆点标起始端    /    只按接地框定位桥梁',2.96,INK,'HZ','right')
    for y in [4.7,566.2]:
        p.line([(374,y),(386,y)],GOLD,.31)
        p.line([(380,y-2.9),(380,y+2.9)],GOLD,.37)


def surface(p,labels=True):
    stack=len(p.c.state_stack)
    p.rect(0,0,760,570,'#FCFBF4')
    p.c.saveState();p.clip_area(FRAME)
    fill(p,FRAME,'#E7EEDA')
    parcels(p);planting(p);water(p);island(p)
    p.c.saveState();p.clip_area(FRAME-WET)
    for line in WALKS:stroke(p,line,'#FFF6D9',1.64)
    # Continue the public path into the extra downstream reach of the creek.
    for ln in sh.get_parts(WATER.buffer(5.8).exterior.intersection(FRAME)):
        if ln.geom_type=='LineString':
            outside=ln.difference(warp(box(0,30,760,540)))
            stroke(p,outside,'#FFF6D9',1.43)
    network.draw(p);sports(p)
    for g,c in SITES:fill(p,g,c)
    site_art.access_streets(p)
    network.signal_badges(p)
    if labels:landings(p)
    p.c.restoreState()
    for k,g in FIELDS.items():stamp(p,*g.centroid.coords[0],k,colour='#816637',w=10)
    for k in ['P6','P7']:
        g=spaces()[k]
        if g.area>160:
            x,y=sh.maximum_inscribed_circle(g,tolerance=.12).coords[0]
            stamp(p,x,y,k,colour='#295F46',w=9)
    stamp(p,438,306,'P1',w=9)
    sockets(p,labels)
    p.c.restoreState();margins(p,labels)
    assert len(p.c.state_stack)==stack,'Unbalanced graphics transform during map drawing'


def straight(p,n):
    p.begin(20-380*n,12)
    p.c.saveState();p.clip_area(PANEL[n]);surface(p);p.c.restoreState()
    for i in (0,1):
        x=(n+i)*380
        for y in [0,570]:
            dx,dy=1 if i else -1,1 if y else -1
            p.line([(x+dx*.55,y),(x+dx*6,y)],INK,.19)
            p.line([(x,y+dy*.55),(x,y+dy*5)],INK,.19)
    p.label(n*380+190,-4,'01 上游    /    右边靠中缝'if n==0 else'02 下游    /    左边靠中缝',2.96,INK,'Bold')
    p.label(n*380+190,574.35,'直拼版    ·    实际大小 100%    ·    按角标取 380 × 570 mm    ·    不裁河道',2.74,TEAL,'Bold')
    p.end()


def banks(p,n):
    q=BANKS[n]
    p.begin(20-380*n,12)
    p.c.saveState();p.clip_area(q);surface(p);p.c.restoreState()
    stroke(p,q.exterior,'#20665B',.18)
    p.label(190+380*n,-4,('01 上游   ·   左板   /   150 件主体' if not n else'02 下游   ·   右板   /   122 件主体')+
            '      1∶1600    ·    R3    ·    从中缝缺口沿深青线裁纸，勿裁底板',2.87,INK,'Bold')
    p.label(190+380*n,574.3,'先铺第 3 页蓝色底纸，再贴本页。B2 两半合成一格，合板后放一件。',2.67,INK,'Bold')
    empty=PANEL[n].intersection(WATER)
    x,y=sh.maximum_inscribed_circle(empty,tolerance=.3).coords[0]
    p.label(x,y,'裁去白色河槽',3.9,'#848F87','Bold')
    p.label(x,y+6.2,'CUT OUT',3.15,'#848F87','No')
    p.end()


def lining(p):
    p.begin()
    p.label(30,15,'03     银溪水面与河心岛     /     1∶1 600   R3',5.1,INK,'Bold','left')
    p.label(30,24,'保留两张蓝色矩形的全部出血。外框裁好后直接贴在底板上，深青岸线用于对齐。',3.02,TEAL,'HZ','left')
    for n,q in enumerate(LINERS):
        x=24+356*n;y=44+197*n
        p.label(32,y-6,('A    上游   /   左板    ·    右边靠中缝' if n==0 else'B    下游   /   右板    ·    左边靠中缝'),3.62,INK,'Bold','left')
        p.label(388,y-6,'356 × 170 mm',3.5,TEAL,'No','right')
        p.c.saveState();p.c.translate(32-x,y-195);p.clip_area(q)
        fill(p,q,'#78BCCD')
        water(p)
        fill(p,ISLAND,'#C3DCD2',TEAL,.29)
        stroke(p,WATER.exterior,TEAL,.168)
        if n==1:p.label(413,288,'P1',3.8,INK,'Bold')
        p.c.restoreState()
        p.rect(32,y,356,170,None,ALIGN,.203)
        xx=388 if n==0 else 32
        p.line([(xx,y-.1),(xx,y+170.1)],GOLD,.53)
        p.label(32,y+6.2+170,'长边朝左右，橙色边靠中缝，顶边距有效图幅顶部 195 mm，底边距图幅底部 205 mm。',3.14,INK,'HZ','left')
    p.line([(30,428),(390,428)],'#91B8AE',.2)
    p.label(32,441,'C    河心岛   /   P1 可拆件',4.6,INK,'Bold','left')
    p.label(32,451,'保持此方向，沿小岛实线裁下。',3.16,TEAL,'HZ','left')
    l,t,r,b=ISLAND.bounds
    p.c.saveState();p.c.translate(32-l,465-t)
    p.c.saveState();p.clip_area(ISLAND)
    surface(p);p.c.restoreState();stroke(p,ISLAND.exterior,ALIGN,.22)
    p.c.restoreState()
    p.label(32,533,f'外包尺寸约 {r-l:.1f} × {b-t:.1f} mm。岛上三件随岛收纳。',3.17,INK,'HZ','left')
    p.ruler(33,555)
    p.label(33,566,'量两端刻线中心，必须是 50 mm。',3.25,TEAL,'Bold','left')
    p.label(174,444,'拼板顺序   /   先试摆，再固定',4.6,INK,'Bold','left')
    for i,s in enumerate([
        '① 有效图幅 760 × 570 mm，中缝 X = 380 mm。',
        '    两块底板各留靠中缝一侧。两边纸图要等高。',
        '② 两张水面纸橙边贴中缝。先蓝底，后压两岸纸。',
        '③ 岛贴在浅蓝轮廓上。过缝处贴可移胶，便于分板。',
        '④ B2 是一件，跨两张定位框，最后放。不要切模型。',
        '⑤ 河岸与小岛要在同一高度。T3 两段步行桥分开摆。',
        '⑥ 深绿外框是裁切线，棕色框放桥脚，青色框放站亭。',
        '⑦ 只印这一套三张 A2。直拼版是另一种做法。',
    ]):p.label(174,459+11.3*i,s,3.63,INK,'HZ','left',214)
    p.label(174,563,'建议单面哑光彩印   /   100% 实际大小   /   不要适合页面',3.56,GOLD,'Bold','left',217)
    p.end()


def raster(src,n=0,px=4):
    with pdfium.PdfDocument(src)as doc:
        page=doc[n]
        img=page.render(scale=px/mm*(1-1e-6)).to_pil().convert('RGB')
        assert img.size==(round(page.get_width()*px/mm),round(page.get_height()*px/mm))
        return img


def render():
    network.report()
    for name,file,labels in [('Ground',MAP/'Ground.pdf',True),('Terrain',TMP/'Terrain.pdf',False)]:
        p=Page(file,(760,570));p.begin();surface(p,labels);p.end();p.c.save()
        raster(file,0,5).save(file.with_suffix('.png'))
        print(name,file,flush=True)
    data=read(TMP/'view-base.json')
    data['terrain']=encoded((TMP/'Terrain.png').read_bytes())
    data['contacts']={k:[[round(t.centroid.x,4),round(t.centroid.y,4)]for t in sh.get_parts(g)if t.area>.125]for k,g in pads().items()}
    (TMP/'view.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    for label,draw in [('Board_A2_x2',straight),('Banks_A2_x3',banks)]:
        p=Page(MAP/(label+'.pdf'),A2)
        for i in (0,1):draw(p,i)
        if draw==banks:lining(p)
        p.c.save()
        print(label,flush=True)


if __name__=='__main__':render()
