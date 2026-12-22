"""Phase 1 source of truth. Millimetres from the map's NW corner, positive y south.

Stock edge allowance is OUTSIDE this coordinate system. The station road and
site footprints are the surveyed geometry of the approved riverside study.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from pathlib import Path
import math
import sys
import riverpark
import noisescreen
import rampmarks
import json
import random
import shapely as sh
from shapely import Polygon, Point, LineString, box
from shapely.affinity import rotate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT/'output'
TEMP = ROOT/'tmp/live/phase1'
TEMP.mkdir(parents=True,exist_ok=True)
W,H,SEAM = 760,570,380
AREA = box(0,0,W,H)
N = 1200
LINKS=[
 ('Northern Power Systems  ·  NPS 100C-21    风轮 20.7 m，取轮心高 37 m',
  'https://northernpower.com/wp/wp-content/uploads/2025/11/brochure-NPS-100C-21_ed2020_light_ENG.pdf'),
 ('Westinghouse  ·  eVinci Microreactor    冷却方式与用水说明',
  'https://westinghousenuclear.com/innovation/evinci-microreactor/'),
 ('U.S. Department of Energy  ·  Westinghouse Completes Study for First eVinci Microreactor Experiment',
  'https://www.energy.gov/ne/articles/westinghouse-completes-study-first-evinci-microreactor-experiment'),
 ('North Somerset Council  ·  Wind turbines supplementary planning document  § 2.9',
  'https://n-somerset.gov.uk/sites/default/files/2020-03/Wind%20turbines%20supplementary%20planning%20document.pdf'),
 ('U.S. Environmental Protection Agency  ·  Smart Growth','https://www.epa.gov/smartgrowth')
]
NAME = 'Silverville'
# These four have dedicated paths to the bank. The station and school
# apartments also face the water, with access from the adjacent streets.
RIVER_HOMES = {'A02','A03','A05','A06'}
KIND = {'D':'D','L':'R','A':'A','M':'B1','O':'B2','S':'S','H':'H'}
LABEL = {'B1':('社区商场','Shopping district'),'B2':('办公园区','Office park'),
         'S1':('小学','Elementary school'),'S2':('初中','Middle school'),'S3':('高中','High school'),
         'P8':('岛上凉亭','Pavilion')}
def source(f):
    return json.loads((HERE/f).read_text(encoding='utf8'))
CAT={c['key']:c for c in source('categories.json')}
ROADS=source('roads.json')

def fmt(a):
    return ('%.4f'%a).rstrip('0').rstrip('.') or '0'

def dump(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)

def savecsv(path,header,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(header)
        for row in rows:
            assert len(row)==len(header)
            writer.writerow(row)

def side(b):
    return '左' if b['x']<SEAM else '右'

def local(b,x,y=0):
    c,s=math.cos(b['a']),math.sin(b['a'])
    return [round(b['x']+x*c+y*s,5),round(b['y']-x*s+y*c,5)]

def rect(x,y,w,d):
    return box(x-w/2,y-d/2,x+w/2,y+d/2)

def footprint(b):
    return rotate(rect(*(b[k] for k in ('x','y','w','d'))),-b['a'],use_radians=True)

def outline(p):
    return [[round(x,4),round(y,4)] for x,y in list(p.exterior.coords)[:-1]]

def style(b):
    i,key=b['id'],b['key']
    if key=='D':return 'D_gable' if int(i[1:])%2 else 'D_hip'
    if key=='R':return 'R%d_%s'%(b['units'],'gable' if int(i[1:])%2 else 'shed')
    if key=='E2':return 'E2_PV_'+fmt(b['w'])+'x'+fmt(b['d'])
    if key=='A':return 'A_apartment'
    if key=='E1':return 'E1_wind'
    if i.startswith('M'):return 'M_shop'
    if i.startswith(('O','H')):return i[0]+'_'+fmt(b['h'])
    return i

def layers(b):
    if b['key'] in ('E1','E2'):return []
    h=b['h']
    sheets=[]
    for t in (5,2.5,1):
        if t==2.5 and h%1==0:continue
        sheets.extend([t]*int(h//t))
        h=h%t
    assert h==0,(b,h)
    return sheets

def method(b):
    k=b['key']
    if k in ('D','R'):
        return '白板 5 + 2.5 mm 贴合，切宽 7.5 mm 条，'+('每 6 mm 切一栋' if k=='D' else '整段切长 '+fmt(b['w'])+' mm，每 4.5 mm 分户')
    if k=='E1':return '白卡纸风机，轮心高 30.8 mm，粘折脚底座。风叶迎南风'
    if k=='E2':return '剪深蓝阵列纸样，北边垫 1.5 mm 卡条，南沿贴地'
    v=Counter(layers(b))
    text='按底面平叠，'+' + '.join(f'{fmt(t)} mm × {n}' for t,n in v.items())
    return text+{'A':'，每 3 mm 画楼层线','C4':'，屋顶标十字','P8':'，屋面画条纹'}.get(k,'')

PARTS={}
BLOCKS=[]
STRIPS=[]
GROUPS=defaultdict(list)
for b in source('sites.json'):
    i=b['id']
    key=KIND.get(i[0],i[:2] if i.startswith('E') else i)
    b.update(key=key,a=math.radians(b.pop('angle')),owner='西岸领料' if side(b)=='左' else '东岸领料')
    if key in ['D','A','R']:
        b.update(units=1 if key=='D' else 50 if key=='A' else len(b['members']))
    cn,en=LABEL.get(i,(CAT[key]['cn'],CAT[key]['en']))
    if i[0]=='M':cn,en='街铺','Shop'
    if key=='A':cn,en='临河公寓','Waterfront apartment'
    if key=='E2':cn=('西南' if side(b)=='左' else '东南')+'光伏'
    if key=='R':cn='联排 '+str(b['units'])+' 户'
    b.update(cn=cn,en=en,model=style(b),layers=len(layers(b)),method=method(b))
    assert i not in PARTS
    PARTS[i]=b
    GROUPS[b['model']].append(i)
    if key=='R':
        STRIPS.append(b)
        for j,addr in enumerate(b['members']):
            x,y=local(b,(j+.5)*4.5-b['w']/2)
            door={k:v for k,v in b.items() if k!='members'}
            door.update(x=x,y=y,id=addr,row=i,w=4.5,units=1,cn='联排')
            BLOCKS.append(door)
    else:BLOCKS.append(b)

# Smooth, flared channel and a two-part island. Control stations are in the
# approved 1:800 core's local coordinates. Everything exported is at 1:1200.
def xy(x,y):
    return (100+x*2/3,67+y*2/3)

def center(t):return 420+8*math.sin((t-42)/67)+6*math.sin(t/41)
def width(t):return 42.75+22.65*math.exp(-((t-310)/86)**2)
def bank(y,sign,extra=0):
    t=(y-67)*1.5
    return [round(xy(center(t)+sign*width(t),0)[0]+sign*extra,4),y]
def loop(scale=1):
    pts=[]
    for i in range(180):
        a=math.tau*i/180
        f=math.sin(a)
        y=308+104*f
        u=420+.55*(center(y)-420)+2.2*math.sin((y-300)/42)
        half=46*math.cos(a)*(1+.085*f-.045*math.sin(2*math.pi*f))
        pts.append(xy(u+scale*half,308+104*f*scale))
    return Polygon(pts)
def banks(sign,m=0):
    return [bank(y,sign,m) for y in range(0,H+1,2)]
ISLAND=loop()
CHANNEL=Polygon(banks(-1)+banks(1)[::-1])
WATER=CHANNEL.difference(ISLAND)
DRY=AREA.difference(WATER)
PANELS=[box(0,0,380,H),box(380,0,W,H)]
PITCHES=[rect(x,415.6667,85.5,52.5) for x in (259.3333,500.6667)]
RESERVE=box(12,10,92,91)
# A conceptual site on the downstream east bank, not a safety boundary.
MICRO=box(415,513.5,446,557.5)
FARM_SHAPES=[box(211,9,294,49),box(440,12,535,52)]
FARMS=[dict(id=f'F{i}',points=outline(p),areaM2=round(p.area*1.44,2))
       for i,p in enumerate(FARM_SHAPES,1)]
WIND=box(3,465,315,567)
# Straight decks are independent of building counts. The central pedestrian
# crossing has its own bearing on each half, and no rigid part over the join.
BRIDGES=[]
for i,x,y,w,d in [('T6',380,136.3333,134,9),('T2',382,175.6667,78,15),
                  ('T3W',342.75,267,17,4.8),('T3E',417.25,267,17,4.8),
                  ('T5',374,357.6667,78,15)]:
    deck=dict(id=i,x=x,y=y,w=w,d=d,a=0,h=.8)
    if i.startswith('T3'):
        deck.update(access='walk',lanes=0,rail=.8,clear=3.2,h=1.8,deckThickness=.8)
    if i in ('T2','T5'):
        # Two independent decks. Count deck lanes separately from the shared approaches.
        deck.update(lanes=4,lanesPerDeck=4,levels=2,totalLanes=8,lanesPerDirection=2,
                    laneWidth=2.75,walkWidth=1.5,separator=.5,deckThickness=.8,
                    clearHeight=5.,deckRise=5.8,h=6.6,approachLanes=4,
                    pads=[[u,v] for u in [-36.5,36.5] for v in [-6.75,6.75]],
                    padSize=[4.,1.5,5.])
    BRIDGES.append(deck)
ARTERIALS=[b for b in BRIDGES if b.get('lanes')]

# One repeated hand-cut strip at all four bridgeheads. The deck remains
# level over the riverside T-junction, then lands on the through street.
# Local traffic turns at the river. There is no junction through the slab.
APPROACHES=[]
for bridge in ARTERIALS:
    bridge.update(upperConnected=True, lowerAccess='bank', upperAccess='through',
                  upperBus=True, rampLength=110, approachLength=125)
    for tag,sign in (('W',-1),('E',1)):
        start=bridge['x']+sign*bridge['w']/2
        y=bridge['y']
        pts=[[start,y,6.6],[start+15*sign,y,6.6],[start+125*sign,y,0.]]
        APPROACHES.append(dict(id=bridge['id']+tag,bridge=bridge['id'],width=15,
             lanes=4,laneWidth=2.75,points=pts,grade=.06,flat=15,run=110,
             sheetLength=round(15+math.hypot(110,6.6),3),padSize=[2,13,5.8],
             supports=[dict(x=start+14*sign,y=y,z=6.6,a=math.pi if sign<0 else 0.,width=13)]))
STREET_BANDS=[box(205.3333,b['y']-7.5,554.6667,b['y']+7.5) for b in ARTERIALS]
ROAD_POLYS=[LineString(r['points']).buffer(r['width']/2,quad_segs=5).intersection(AREA) for r in ROADS]
ROAD=sh.union_all(ROAD_POLYS+STREET_BANDS)
# Old and new corridor envelopes include the printed verges. Exclude the
# channel and existing junctions from incremental impervious land area.
def surfaced(previous=False):
    lanes=[]
    for r in ROADS:
        line=LineString(r['points'])
        width=r['width']
        if r.get('link'):
            if not previous:continue
            width=7.5 if line.bounds[0]<SEAM<line.bounds[2] else 6.9
        lanes.append(line.buffer(width/2+1.075))
    if not previous:lanes+=STREET_BANDS
    return sh.union_all(lanes).intersection(DRY)
PAVEMENT=surfaced().difference(surfaced(True)).area*1.44
DECKS=sh.union_all([footprint(q) for q in BRIDGES])
# Public waterfront, shade and a green reserve. Walkways run past the four
# blocks rather than ending inside a residential compound.
ISLAND_WALK=next(r['points'] for r in ROADS if r.get('access')=='walk')
PARK_PADS=[(368.2,219.67),(391.8,302.33)]
PARK_SPUR=[[395.4,302.58],[399.2,303],[402.2,302]]
PARK_CLEAR=sh.union_all([Point(x,y).buffer(5.18) for x,y in PARK_PADS]+[LineString(PARK_SPUR).buffer(1.225)])
TRAILS=[banks(-1,4),banks(1,4),outline(loop(.807))]
TRAILS[2].append(TRAILS[2][0])
for code in sorted(RIVER_HOMES):
    b=PARTS[code];sgn=1 if b['x']>380 else -1
    TRAILS.append([[b['x']-sgn*(b['w']/2+.2),b['y']],bank(b['y'],sgn,4)])
TRAILS.extend([[[205.3333,255],[205.3333,182.4167],[259,182.4167]],
               [[549.6,188],[549.6,367.8],[501,367.8]],
               ISLAND_WALK,PARK_SPUR])
# Shared stops use the same code in both directions. Map units are mm.
NORTH,SOUTH=175.6667,357.6667
STATIONS={
    'W1':('西北办公区',66,NORTH),'W2':('站西',150,NORTH),'T1':('银溪站',211,NORTH),
    'A5':('东岸公寓',554.6667,185),'C4':('医院东门',554.6667,211),
    'C1':('市政街',554.6667,267),'SE':('东南住区',623,SOUTH),
    'W3':('西南街口',55,350.234),'M':('主街西',152.1111,267),
    'W4':('西岸花园',112,324),'W5':('西校区西',175,SOUTH),
    'S1':('小学与初中',201,SOUTH),'S3':('高中',546.3333,SOUTH),'EE':('东岸住区',638,267)
}
SERVICES=[('U1',['W1','W2','T1','A5','C4','C1','SE']),
          ('U2',['W3','M','T1']),('U3',['W4','W5','S1','S3','C1','EE'])]
STOPS=[list(t[1:])for t in STATIONS.values()]
BUS=[[[50,NORTH],[554.6667,NORTH],[554.6667,SOUTH],[648.6667,SOUTH]],
     [[50,354.52],[100,311.6667],[205.3333,221.381],[205.3333,NORTH],[211,NORTH]],
     [[112,301.38],[112,SOUTH],[554.6667,SOUTH],[554.6667,267],[648.6667,267]]]
# Curbside loading is outside the through lanes. School doors are reached on foot.
BAYS=[dict(id='K1',cn='西校区落客',x=211,y=380,w=2.7,d=24,places=4),
      dict(id='K2',cn='东校区落客',x=549.5,y=379,w=2.7,d=18,places=3)]
def ctr(i):return [PARTS[i]['x'],PARTS[i]['y']]
G=ctr('G1')
GRID=[[ctr('E3'),[430.5,476],[437.1999,467],[554.667,467],[554.667,175.667],[G[0],175.667],G],
      [ctr('E4'),G],[G,[G[0],136.3333],[205.333,136.3333],[205.333,465],[205.333,530]],
      [[205.333,530],[63,530],ctr('E1')],[[205.333,530],[271.333,530],ctr('E1C')],
      [ctr('E1B'),[167.167,530]], [ctr('E2'),[107.75,530]], [ctr('E2B'),[251.25,530]],
      [G,[G[0],175.667],[554.667,175.667],[554.667,467],[748,467]],
      [[554.667,467],[498,467],ctr('E2C')],[ctr('E2D'),[612,467]],[ctr('E2E'),[712,467]],
      [[205.333,267],[315,267]],[[554.667,267],[446,267]],[[554.667,357.667],[499,357.667],ctr('S3')]]
ZONES=[]
def zone(id,key,cn,en,lines,w=0,at=None):
    if not at:at=lines[0][len(lines[0])//2] if w else list(Polygon(lines[0]).representative_point().coords)[0]
    ZONES.append(dict(id=id,key=key,cn=cn,en=en,x=at[0],y=at[1],lines=lines,width=w))
zone('P3','river','银溪','Silver Creek',[outline(CHANNEL)],at=[380,160])
zone('P1','park','河心公园','Island Park',[outline(ISLAND)],at=[380,242])
zone('P6','reserve','西北发展预留地','Future reserve',[outline(RESERVE)])
for j,p in enumerate(PITCHES):
    zone(['P2','P2E'][j],'field',['西岸球场','东岸球场'][j],['West field','East field'][j],[outline(p)])
for side_id,sgn in enumerate([-1,1]):
    band=Polygon(banks(sgn)+banks(sgn,7)[::-1])
    zone(['P4','P5'][side_id],'park',['西岸绿带','东岸绿带'][side_id],['West park','East park'][side_id],[outline(band)])
    zone(['T4','T4E'][side_id],'trail',['西岸步道','东岸步道'][side_id],['West walk','East walk'][side_id],[TRAILS[side_id]],3.2)
zone('T4I','trail','环岛步道','Island loop',[TRAILS[2],PARK_SPUR],2.45,at=[402,263])
zone('T4C','trail','公园步行主径','Park path',[ISLAND_WALK],3.2,at=[369,264.3])
zone('T4A','trail','社区步行接驳','Community walks',TRAILS[3:9],2.45,at=[319,192])
for i,cn,en in [('T2','北桥 · 双层站前线','North double-deck bridge'),('T3','上岛步行桥','Park footbridges'),('T5','南桥 · 双层校园线','South double-deck bridge')]:
    decks=[p for p in BRIDGES if p['id'].startswith(i)]
    zone(i,'bridge',cn,en,[outline(footprint(q))for q in decks],at=[decks[0]['x'],decks[0]['y']])
zone('T6','rail','东西城铁','Railway',[[[0,136.3333],[760,136.3333]]],4)
for j,line in enumerate(BUS):zone('U'+str(j+1),'bus',['站前干线','斜街线','校园线'][j],'Bus '+str(j+1),[line],1.45)
zone('G','grid','配电干线','Power grid',GRID,1.15,at=G)
zone('P7','park','北岸绿地','North green',[outline(box(601,7,748,58))])
for farm in FARMS:
    bank_name='西' if farm['id']=='F1' else '东'
    zone(farm['id'],'farm','上游'+bank_name+'岸农田',
         'Upstream '+('west' if bank_name=='西' else 'east')+' farm',[farm['points']])
# Tidy grass stencils avoid all registered parts, decks, and the island paths.
FOOT={i:footprint(b) for i,b in PARTS.items()}
NOISE_SCREENS=noisescreen.layout(sys.modules[__name__])
CAT['rail']['aliases']+=' 隔音 声屏障 noise barrier noise screen'
CAT['rail']['hint']+=' 住宅侧的五段紫线表示声屏障。可直接描线，或折起 3 mm 高的纸条，粘脚朝住宅。'
ECO=riverpark.features(sys.modules[__name__])
for b in ECO['fittings']:
    seat=b['kind']=='seat'
    zone(b['id'],'eco','树荫座椅' if seat else '块石护脚','Shaded bench' if seat else 'Riprap toe',[b['points']])
for b in ECO['gardens']:
    zone(b['id'],'eco','雨水花园','Rain garden',[b['points']])
def grass():
    trims=sh.union_all([ROAD,DECKS,*FOOT.values(),*PITCHES]).buffer(.6)
    island=loop(.755).difference(box(336,259,424,275)).difference(FOOT['P8'].buffer(1))
    plots=[RESERVE,box(601,7,748,58),box(13,288,39,319),box(210,391,214,439),
           box(277,201,310,222),box(471,326,500,344),box(564,111,635,119),box(148,328,175,349)]
    out=[]
    for p in plots+[island]:
        for half in PANELS:
            for q in sh.get_parts(p.intersection(half).difference(trims)):
                # Slit any internal void to an edge, so a beginner can cut from outside.
                if q.area<100:continue
                if q.interiors:
                    x=q.interiors[0].bounds[0]+1
                    for cut in [box(0,0,x,H),box(x,0,W,H)]:
                        out.extend(c for c in sh.get_parts(q.intersection(cut)) if c.area>50)
                else:out.append(q)
    out=[max(sh.get_parts(q.difference(PARK_CLEAR.buffer(.4))),key=lambda bit:bit.area) if q.intersects(ISLAND) else q for q in out]
    assert all(q.is_valid and q.area>50 and q.disjoint(PARK_CLEAR) for q in out)
    assert not any(q.interiors for q in out)
    plots=[dict(id='V'+str(j),points=outline(p.simplify(.10)),trees=[])for j,p in enumerate(out,1)]
    assert all(Polygon(g['points']).distance(PARK_CLEAR)>.25 for g in plots)
    return plots

def validate():
    ids=[b['id'] for b in BLOCKS]
    assert len(set(ids))==len(ids)
    assert {i for i in ids if i.startswith('R')}=={f'R{i:03}' for i in range(1,101)}
    assert {i for i in ids if i.startswith('D')}=={f'D{i:03}' for i in range(1,201)}
    assert sum(b.get('units',0) for b in BLOCKS)==600
    assert len(STRIPS)==24 and all(b['w']==4.5*len(b['members'])for b in STRIPS)
    assert len([b for b in BLOCKS if b['key']=='B2'])==9
    assert sum(b['key']=='H' for b in BLOCKS)==2
    assert sum(p.area for i,p in FOOT.items()if PARTS[i]['key']=='E2')==37500
    assert 9500<ISLAND.area*1.44<9700 and WATER.is_valid
    assert sh.get_num_geometries(ROAD)==1
    assert MICRO.contains(FOOT['E3']) and MICRO.bounds[1]>SOUTH and MICRO.disjoint(WATER.buffer(7))
    assert all(FOOT['E3'].bounds[1]>p.bounds[3] for i,p in FOOT.items() if PARTS[i].get('units'))
    assert len(ARTERIALS)==2 and {d['id'] for d in ARTERIALS}=={'T2','T5'}
    assert abs(sum(f['areaM2'] for f in FARMS)-10252.8)<.01
    for field in FARM_SHAPES:
        assert field.bounds[3]<NORTH and field.within(AREA)
        assert field.disjoint(WATER.buffer(7)) and field.disjoint(ROAD) and field.disjoint(RESERVE)
        assert all(field.disjoint(p) for p in FOOT.values())
        assert all(field.disjoint(LineString(path)) for path in TRAILS)
    for b in ARTERIALS:
        assert b['levels']==2 and b['lanes']==b['lanesPerDeck']==4
        assert b['totalLanes']==b['lanesPerDeck']*b['levels']==8
        assert b['d']==b['laneWidth']*b['lanesPerDeck']+2*(b['walkWidth']+b['separator'])
        assert abs(b['deckThickness']*2+b['clearHeight']-b['h'])<.0001
        assert b['deckRise']==b['clearHeight']+b['deckThickness']
        assert all(abs(v)-b['padSize'][1]/2>=b['laneWidth']*2 for u,v in b['pads'])
        assert [r['lanes']for r in ROADS if r.get('link')==b['id']]==[4,4,4]
        for x in (b['x']-b['w']/2,b['x']+b['w']/2):
            assert DRY.contains(box(x-1,b['y']-7.5,x+1,b['y']+7.5))
    assert len(APPROACHES)==4
    for arm in APPROACHES:
        a,b,c=arm['points']
        assert a[2]==b[2]==6.6 and c[2]==0 and .06==arm['grade']
        assert abs(a[0]-b[0])==15 and abs(b[0]-c[0])==110
        assert (0<c[0]<a[0]<SEAM or SEAM<a[0]<c[0]<W)
        slope=rect((b[0]+c[0])/2,b[1],110,15)
        support=arm['supports'][0]
        pad=rect(support['x'],support['y'],2,13)
        assert DRY.contains(slope) and DRY.contains(pad)
        assert all(slope.disjoint(v) for v in FOOT.values())
        assert all(slope.disjoint(Point(x,y)) for n,x,y in STATIONS.values())
        assert all(slope.disjoint(p) and pad.disjoint(p) for r,p in zip(ROADS,ROAD_POLYS)
                   if r.get('link')!=arm['bridge']),arm['id']
    for b in BAYS:
        bay=rect(b['x'],b['y'],b['w'],b['d'])
        assert bay.disjoint(ROAD) and all(bay.disjoint(p) for p in FOOT.values()),b
    for (_,codes),path in zip(SERVICES,BUS):
        assert all(LineString(path).distance(Point(*STATIONS[k][1:]))<.05 for k in codes)
    for b in BLOCKS:
        for band in STREET_BANDS:
            assert footprint(b).distance(band)>=1,(b['id'],footprint(b).distance(band))
    assert all(LineString(t).disjoint(b) for t in TRAILS for b in FOOT.values())
    apartments={i for i,b in PARTS.items() if b['key']=='A'}
    assert len(apartments)==6 and RIVER_HOMES<=apartments
    assert all(35<=FOOT[i].distance(WATER)*1.2<47 for i in apartments)
    assert sum(b['w']*b['d'] for b in PARTS.values() if b['key']=='E2' and b['x']<SEAM)==13000
    pieces=Counter(t for b in PARTS.values() if b['key'] not in ('D','R') for t in layers(b))
    assert pieces=={5:134,2.5:2,1:20},pieces
    for i,p in FOOT.items():
        assert PANELS[int(PARTS[i]['x']>=SEAM)].contains(p),i
        assert p.disjoint(WATER) and p.disjoint(RESERVE),i
        assert all(p.disjoint(q) for q in PITCHES),i
        assert p.disjoint(ROAD) and p.disjoint(DECKS), (i,p.bounds,'road or deck')
        assert all(p.disjoint(q) for j,q in FOOT.items() if i<j),i
    for b in BRIDGES:
        q=footprint(b)
        for end in [b['x']-b['w']/2,b['x']+b['w']/2]:
            assert DRY.contains(Point(end,b['y'])),b
        if b['id'].startswith('T3'):assert ISLAND.intersects(q) and not q.intersects(LineString([(380,0),(380,H)]))
    for d in (b for b in BRIDGES if b.get('access')=='walk'):
        assert d['w']==17 and abs(d['d']-2*d['rail']-d['clear'])<.001
        for factor in (-1,1):
            x=d['x']+factor*(d['w']/2-.7)
            assert DRY.contains(rect(x,d['y'],1.4,d['d']))
    assert all(not LineString(r['points']).buffer(r['width']/2).intersects(ISLAND)
               for r in ROADS if r.get('access')!='walk')
    for i in apartments:
        sight=LineString([ctr(i),[380,ctr(i)[1]]]).buffer(7.5)
        assert not any(sight.intersects(p)for j,p in FOOT.items()if j!=i and j!='P8'),i

DATA=dict(revision='phase1-1200',width=W,height=H,scale=N,seam=SEAM,board=[400,600],mapOffset=[20,15],
          rampPaint=rampmarks.surface(APPROACHES),
          categories=list(CAT.values()),blocks=BLOCKS,strips=STRIPS,zones=ZONES,streets=ROADS,stops=STOPS,
          nodes=[G,*[ctr(i) for i in PARTS if i.startswith('E')]],bridges=BRIDGES,noiseScreens=NOISE_SCREENS,
          approaches=APPROACHES,upperConnected=True,farms=FARMS,farmAreaM2=round(sum(f['areaM2'] for f in FARMS),2),micro=outline(MICRO),wind=outline(WIND),reserve=outline(RESERVE),island=outline(ISLAND),
          addedPavement=round(PAVEMENT,2),reserveArea=round(RESERVE.area*1.44,2),stations=STATIONS,services=SERVICES,bays=BAYS,waterfront=sorted(RIVER_HOMES),parkArea=round(ISLAND.area*1.44),trails=TRAILS,
          parkPads=PARK_PADS,pitches=[outline(q)for q in PITCHES],bus=BUS,grid=GRID)
def prepare():
    validate()
    plots=grass()
    rng=random.Random(1200)
    blocked=sh.union_all([*FOOT.values(),*PITCHES,*FARM_SHAPES,MICRO,ROAD,WATER,DECKS,LineString([(380,0),(380,H)]),*[LineString(t)for t in TRAILS]])
    for patch in plots:
        zone=Polygon(patch['points'])
        for _ in range(80):
            x1,y1,x2,y2=zone.bounds
            x,y=rng.uniform(x1,x2),rng.uniform(y1,y2)
            size=rng.uniform(1.6,2.6)
            if zone.contains(Point(x,y)) and blocked.distance(Point(x,y))>size and all(math.hypot(x-u,y-v)>6 for u,v,_ in patch['trees']):
                patch['trees'].append([round(x,2),round(y,2),round(size,2)])
            if len(patch['trees'])>=min(7,math.ceil(zone.area/240)):break
    DATA['grass']=plots
    DATA['trees']=riverpark.plant(sys.modules[__name__],plots,ECO)
    DATA['ecology']=ECO
    plan=dump(DATA)
    OUT.mkdir(exist_ok=True)
    (OUT/'Silverville-Plan.json').write_text(plan+'\n',encoding='utf8')
    from riverprint import local_mesh
    from parkforms import footbridge
    details={}
    for b in ECO['fittings']+[q for q in BRIDGES if q.get('access')=='walk']:
        vs,ts=footbridge() if b.get('access')=='walk' else local_mesh(b)
        assert abs(vs[:,2].max()-b['h'])<.001,b['id']
        details[b['id']]=dict(left=round(b['x']-b['w']/2,5),north=round(b['y']-b['d']/2,5),
            kind=b.get('kind','walk'),mesh=[vs.round(5).tolist(),ts.tolist()])
    kit=dict(details=details,layout=sha256(plan.encode()).hexdigest(),bank=1,grass=plots,bridges=BRIDGES,
             panels=[outline(p) for half in PANELS for p in sh.get_parts(DRY.intersection(half))],
             stack={i:[b['h'],'叠高',b['layers'],b['model']] for i,b in PARTS.items()})
    (HERE.parent/'workshop.json').write_text(dump(kit)+'\n',encoding='utf8')
    print('parts',len(PARTS),Counter(map(side,PARTS.values())),'addresses',len(BLOCKS),'STLs',len(GROUPS),'grass',len(plots),'trees',len(DATA['trees']))
    return DATA
if __name__=='__main__':prepare()
