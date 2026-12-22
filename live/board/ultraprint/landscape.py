"""Top-down artwork for the two boards. All dimensions are drawing millimetres."""
from functools import lru_cache
import base64
import gzip
import json
import math
import re
from random import Random

import shapely as sh
from shapely import Point, LineString, Polygon, box
from shapely.ops import unary_union

from layout import ATLAS, ROOT, SCALE, SEAM, PARTS, SHAPES, ARMS, WATER, ISLAND, RAIL, ZONES, points, arm_polygon
from layout import PLAZA,COURTYARD,DRIVE,WATERFRONT

FRAME=box(12,26,748,544)
routes=(ROOT/'output/live/Silverville-Live.html').read_bytes()
ORIGINAL_DATA=json.loads(gzip.decompress(base64.b64decode(re.search(rb'<script id="routes"[^>]*>([^<]+)',routes)[1])))
del routes


def updated_city(source):
    data=dict(source,lots=[dict(b)for b in source['lots']],trees=[list(t)for t in source['trees']])
    names={r['name']for r in data['roads']}
    for move in WATERFRONT['moves']:
        lot=data['lots'][move['source']]
        assert all(lot[k]==v for k,v in move['old'].items())
        assert move['new']['road']in names
        assert lot['type']in ('office','spire','tower','block','loft')
        lot.update(move['new'])
    for t in WATERFRONT['trees']:
        assert data['trees'][t['index']][:2]==t['old']
        data['trees'][t['index']][:2]=t['new']
    return data


DATA=updated_city(ORIGINAL_DATA)


def project(x,y,*args):
    return (380+x/2,308.4-y/2)


def corridors():
    for j,road in enumerate(DATA['roads']):
        w=road['w']/2
        center=LineString([project(*xy)for xy in road['points']])
        for path in sh.get_parts(center.intersection(FRAME)):
            if path.geom_type=='LineString' and path.length>1:
                yield path.simplify(.073), w,road['sw']/2,j


PATHS=list(corridors())
PAVEMENT=unary_union([q.buffer(w/2+sw)for q,w,sw,_ in PATHS])
CARS=unary_union([q.buffer(w/2)for q,w,sw,_ in PATHS])
BUILDINGS=unary_union(list(SHAPES.values()))
RAMPS=unary_union([arm_polygon(q) for q in ARMS.values()])
PATH_SPACE=unary_union([LineString(line).buffer(.8) for line in
                        [points(z) for z in ATLAS['footpaths']+ZONES['T4']['lines']+ZONES['T4E']['lines']]])
HARD=unary_union([BUILDINGS.buffer(.44),WATER.difference(ISLAND),PAVEMENT.buffer(.08),
                 COURTYARD.buffer(.4),PLAZA.buffer(.7),DRIVE.buffer(2.4),
                 RAIL.buffer(2),RAMPS.buffer(.43),PATH_SPACE,
                 *[Polygon(points(ZONES[k]['lines'][0]))for k in ('P2','F1','F2')]])
sh.prepare(HARD)


@lru_cache(None)
def centre_precincts():
    """Recalculate the centre tint so the old tower blocks leave no ghost pads."""
    ids=[k for k,b in PARTS.items()if b['key']in ('B1','B2','C1','C2','C3','C4','H','T1')]
    patches=unary_union([SHAPES[k].buffer(8*SCALE,quad_segs=3)for k in ids])
    site=patches.buffer(-2*SCALE).difference(unary_union([PAVEMENT,WATER,RAIL.buffer(2)]))
    return [g.simplify(.12)for g in sh.get_parts(site.buffer(-.82).buffer(.82))if g.area>23]


def ground_detail(p):
    rng=Random(318)
    # Background parcels already present in the digital model. Draw their
    # ground treatment only, so none looks like an unallocated print socket.
    named={r['source']for r in ATLAS['blocks'] if 'source' in r}
    for i,b in enumerate(DATA['lots']):
        if i<8 or i in named:continue
        x,y=project(b['x'],b['y'])
        w,d=b['w']/2,b['d']/2
        if not FRAME.covers(Point(x,y)) or HARD.intersects(Point(x,y).buffer(min(w,d)*.32)):continue
        p.c.saveState();p.c.translate(x,y);p.c.rotate(-math.degrees(b['a']))
        p.rect(-w/2,-d/2,w,d,'#D4DDCE','#C2D0BC',.12,.72)
        p.rect(-w/2+.6,-d/2+.6,w-1.2,d-1.2,rng.choice(['#DADBCB','#E8E4D4','#D4DBBD','#D6DECC','#ECE8DC']),r=.5)
        if i%4==0 and w>=8 and d>=7:
            # A marked small car park adjoining the verge.
            p.rect(-w/2+.78,-d/2+.75,w-1.56,d-1.5,'#BBC2BC',r=.32)
            for j in range(int((w-2.7)/1.6)):
                u=-w/2+1.43+1.6*j
                for sign in (-1,1):
                    p.line([(u,sign*(d/2-1.02)),(u,sign*(d/2-3.5))],'#FFFBEA',.12)
                    if rng.random()<.35 and d>8:
                        car(p,u+.8,sign*(d/2-2.3),90,rng)
        else:
            # Green courtyards and paths, no invented extra housing units.
            v=min(1.42,d/5)
            p.rect(-.31,-d/2+.5,.62,d-.96,'#FAF2DD')
            p.rect(-w/2+.61,-.32,w-1.24,.64,'#FAF2DD')
            p.circle(0,0,v,'#C5D4BB','#F6F2DD',.27)
            for s in (-1,1):
                for t in (-1,1):
                    if rng.random()<.72:
                        plant(p,s*(w/2-1.8),t*(d/2-1.8),rng.uniform(.64,1.25),rng)
        p.c.restoreState()
    # Set a path and a small planted patch in front of the actual homes.
    for b in PARTS.values():
        if b['key']not in ('A','D','R','C1','C2','S','B1','B2','H'):continue
        c,s=math.cos(b['a']),math.sin(b['a'])
        x,y=b['x'],b['y'];w,d=b['w'],b['d']
        p.c.saveState();p.c.translate(x,y);p.c.rotate(-math.degrees(b['a']))
        p.rect(-w/2-.44,-d/2-.54,w+.88,d+1.1,'#D1DDBE'if b['key'] in ('D','R') else '#D7D6C9',r=.36)
        spacing=w/max(1,b['units'] if b['key']=='R' else 1)
        for j in range(round(w/spacing)):
            dx=-w*.5+(j+.5)*spacing
            p.rect(dx-.38,d/2-.15,.76,2.66,'#FAF3DA')
        p.c.restoreState()


def plant(p,x,y,r,rng):
    dark,mid,high=rng.choice([('#78996A','#85AE76','#A8C88B'),('#699973','#7AAD84','#9BC493'),
                              ('#6A9062','#86AA65','#ABC77D'),('#507E68','#619978','#88B891')])
    p.circle(x+.27*r,y+.34*r,r,'#9BB29B')
    p.circle(x,y,r,dark)
    p.circle(x-.09*r,y-.09*r,.91*r,mid)
    if r>1.2:
        for u,v in [(-.38,-.27),(.13,-.51),(-.5,.27)]:
            p.circle(x+u*r,y+v*r,.36*r,high)
        p.circle(x+.19*r,y+.18*r,.16*r,dark)


def green(p):
    rng=Random(14)
    pts=[]
    for x,y,h,style in DATA['trees']:
        u,v=project(x,y)
        if not FRAME.contains(Point(u,v)):continue
        r=min(2.25,max(.64,h*.143))
        if not HARD.intersects(Point(u,v).buffer(r*.78,quad_segs=4)):
            pts.append((u,v,r))
    for _ in range(1210):
        x,y=rng.uniform(13,747),rng.uniform(27,543)
        if not HARD.intersects(Point(x,y).buffer(1.85,quad_segs=4)):
            p.circle(x,y,rng.uniform(.17,.35),'#BFCEAF')
    for x,y,r in pts:plant(p,x,y,r,rng)


def rivers(p):
    rng=Random(21)
    p.c.saveState()
    path=p.c.beginPath()
    for k,xy in enumerate(WATER.exterior.coords):
        if k:path.lineTo(*xy)
        else:path.moveTo(*xy)
    path.close()
    p.c.clipPath(path,stroke=0)
    for width,shade in [(10,'#B6DCDA'),(6,'#A2D6DA'),(2.5,'#8BC6C8')]:
        p.line(list(WATER.exterior.coords),shade,width)
    for j in range(1100):
        x,y=rng.uniform(307,448),rng.uniform(28,542)
        if WATER.contains(Point(x,y)):
            p.line([(x,y),(x+rng.uniform(.78,5.18),y-.19)],rng.choice(['#A1D6DD','#9BCFD5','#7AAEC8']),.108)
    p.c.restoreState()
    # Island edge is printed over the river.
    p.line(list(ISLAND.exterior.coords),'#C3DEDA',3.3)
    p.polygon(list(ISLAND.exterior.coords),'#9EC886','#678F72',.19)
    p.line(list(ISLAND.buffer(-1).exterior.coords),'#CCE0A0',.55)


def car(p,x,y,angle,rng):
    p.c.saveState();p.c.translate(x,y);p.c.rotate(angle)
    color=rng.choice(['#FFFAEC','#376073','#CA6954','#628AA1','#F7C466','#446A69'])
    p.rect(-1.07,-.44,2.2,.98,'#687D7D',r=.21)
    p.rect(-1.13,-.51,2.2,.97,color,r=.2)
    p.rect(-.74,-.404,1.35,.759,'#476877',r=.159)
    p.rect(-.46,-.41,.73,.78,color,r=.15)
    p.c.restoreState()


@lru_cache(None)
def traffic():
    from junctions import plan
    return plan(PATHS)


def road_area(p,geometry,fill):
    """Round a joined kerb through the intersection, preserving block interiors."""
    g=geometry.simplify(.042,preserve_topology=True)
    c=p.c
    path=c.beginPath()
    for poly in sh.get_parts(g):
        if poly.geom_type!='Polygon':continue
        for loop in [poly.exterior,*poly.interiors]:
            path.moveTo(*loop.coords[0])
            for uv in loop.coords[1:]:path.lineTo(*uv)
            path.close()
    p.shape(fill,None,0)
    c.drawPath(path,stroke=0,fill=1,fillMode=0)


@lru_cache(None)
def rounded():
    # Fillets are confined to the surveyed clear ground.
    excluded=BUILDINGS.buffer(.25)
    curb=PAVEMENT.buffer(1.96,quad_segs=4).buffer(-1.96,quad_segs=4).difference(excluded)
    tint=curb.buffer(.22,quad_segs=3).difference(excluded)
    asphalt=CARS.buffer(1.54,quad_segs=4).buffer(-1.54,quad_segs=4).intersection(curb)
    assert not asphalt.intersects(BUILDINGS)
    return tint,curb,asphalt


def paint_arm(p,a):
    # In drawing coordinates, +X points away from the junction. Traffic
    # entering the junction uses the negative-Y half of the carriageway.
    w=a['w']
    p.c.saveState()
    p.c.translate(a['x'],a['y'])
    p.c.rotate(math.degrees(math.atan2(a['dy'],a['dx'])))
    if a['crossing']:
        n=max(5,round((w-.36)/.51))
        step=(w-.36)/n
        for k in range(n):
            p.rect(-.645,-w/2+.18+(k+.21)*step,1.29,step*.58,'#FFFCF1')
    kind=a['control']
    if kind!='through':
        sx=math.hypot(a['stop_x']-a['x'],a['stop_y']-a['y'])
        if kind=='yield':
            n=max(3,round((w/2-.3)/.46))
            for j in range(n):
                y=-.13-(w/2-.31)*(j+.5)/n
                p.polygon([(sx-.16,y-.156),(sx-.16,y+.156),(sx+.18,y)],'#FFF6DB')
        else:
            p.line([(sx,-w/2+.18),(sx,-.13)],'#FFFCF1',.256,cap=0)
            if kind=='signal':
                p.rect(-.63,-w/2-.54,1.26,.48,'#1C3D41',r=.16)
                for j,col in enumerate(('#EF6146','#FAC646','#70D3A3')):
                    p.circle(-.37+j*.37,-w/2-.30,.127,col)
        p.line([(sx,.02),(sx+.53,.02)],'#FFE5A9',.145)
    p.c.restoreState()


def highways(p,*,network=None,streets=None,layers=None,wet=None):
    rng=Random(365)
    config=traffic() if network is None else network
    # Contiguous fill and a single turning envelope keep all cross streets
    # at the same grade. The final land clip removes all elevated spans.
    tint,curb,asphalt=rounded() if layers is None else layers
    road_area(p,tint,'#C1C2B4')
    road_area(p,curb,'#F5EDDC')
    road_area(p,asphalt,'#7E8D92')
    crossings=config['mask']
    for road,w,sw,i in PATHS if streets is None else streets:
        for edge in (-1,1):
            curve=road.offset_curve(edge*(w/2-.195))
            for q in sh.get_parts(curve.difference(crossings)):
                if q.geom_type=='LineString' and q.length>.61:
                    p.line(list(q.coords),'#DFE5DE',.106)
        for q in sh.get_parts(road.difference(crossings)):
            if q.geom_type!='LineString' or q.length<.96:continue
            if i<10:
                p.line(list(q.coords),'#FFD794',.173,[1.8,1.2] if i not in (2,3,4,5) else None)
            else:p.line(list(q.coords),'#EDEDE4',.129,[1.52,1.8])
        for dist in range(8,round(road.length)-4,rng.randint(28,42)):
            u=road.interpolate(dist);v=road.interpolate(dist+1)
            if u.distance(crossings)<4 or (WATER if wet is None else wet).intersects(u) or u.distance(RAMPS)<4:continue
            angle=math.atan2(v.y-u.y,v.x-u.x)
            offset=w*.244*rng.choice((-1,1))
            car(p,u.x-math.sin(angle)*offset,u.y+math.cos(angle)*offset,math.degrees(angle),rng)
    for node in config['nodes']:
        for arm in node['arms']:paint_arm(p,arm)
    # The final printable layer places the 20 solar shelters by their feet,
    # including the six slight offsets that avoid a ramp or a junction.
