"""Recover the address geometry packed with Ultra, retaining the original world transform."""
import collections
import gzip
import hashlib
import json
import math
from pathlib import Path
import re

import shapely as sh
from shapely import box, LineString, Polygon
from shapely.affinity import rotate

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/'output/Silverville-Ultra-Print'
STAGE = ROOT/'tmp/scratch/ultraprint'
STAGE.mkdir(parents=True,exist_ok=True)
OUT.mkdir(exist_ok=True,parents=True)
SOURCE = ROOT/'assets/closeup/studio-board.gz'
RAW = gzip.decompress(SOURCE.read_bytes())
ATLAS = json.loads(re.search(rb'<script id="data"[^>]*>([^<]+)',RAW)[1])
ZONES = {z['id']:z for z in ATLAS['zones']}
SCALE = .90                 # 1:1800 archive -> 1:2000
W,H,SEAM = 760,570,380
KEYS = {c['key']:c['cn'] for c in ATLAS['categories']}
DIMS = ('w','d','h')
CIVIC = json.loads(Path(__file__).with_name('civic-location.json').read_text(encoding='utf8'))
WATERFRONT = json.loads(Path(__file__).with_name('waterfront.json').read_text(encoding='utf8'))
OFFICE_MOVES = {q['id']:q for q in WATERFRONT['moves'] if q['id'].startswith('O')}
assert set(OFFICE_MOVES)=={f'O{n:02}'for n in range(1,17)}


def pt(x,y):
    return (SEAM+(x-420)*SCALE, H/2+(y-297)*SCALE)


def points(line):
    return [pt(*q[:2]) for q in line]


def scaled(b):
    x,y=pt(b['x'],b['y'])
    placed=dict(b,x=round(x,6),y=round(y,6),**{k:round(b[k]*SCALE,5)for k in DIMS})
    if b['id'] in OFFICE_MOVES:
        move=OFFICE_MOVES[b['id']]
        old,new=move['old'],move['new']
        assert move['source']==b['source'] and abs(b['a']-old['a'])<.00001
        assert math.hypot(2*(x-380)-old['x'],2*(308.4-y)-old['y'])<.001
        placed.update(x=round(380+new['x']/2,6),y=round(308.4-new['y']/2,6),a=new['a'])
    if b['id']=='C3':
        assert all(abs(placed[k]-v)<.00001 for k,v in CIVIC['former'].items())
        placed.update(CIVIC['new'])
        placed.update(cn='监狱（短期羁押所）',en='Jail')
        assert abs((placed['x']-380)*2-CIVIC['world']['x'])<1.e-5
        assert abs((308.4-placed['y'])*2-CIVIC['world']['y'])<1.e-5
    return placed


def part(raw):
    b=scaled(raw)
    i=b['id']
    b['name']=b.get('cn') or {'L':'联排住宅','O':'办公楼','M':'临街商铺','H':'酒店'}.get(i[0],KEYS[b['key']])
    if i=='E1':
        # The old atlas marked one turbine. The actual Ultra utility lot has
        # three masts at local x = -26.5, 0, 26.5 m. Keep their shared ID.
        b.update(w=37.3,h=24.95,name='风电 · 三机')
    if i=='T1':
        # 24 m shed ridge in live/railway.py. The former 9 mm block
        # would leave a 2.64 mm step at both ends of the four rails.
        b.update(h=12.0)
    if i=='C3':
        b.update(h=3.8)
    b['units']=b.get('units',0)
    b['side']='西' if b['x']<SEAM else '东'
    return b


def rect(b):
    x,y=b['x'],b['y']
    w,d=b['w']/2,b['d']/2
    return rotate(box(x-w,y-d,x+w,y+d),-b['a'],use_radians=True)


def arm_polygon(arm):
    sides=[[pt(x+sign*nx*half,y+sign*ny*half)
            for x,y,z,nx,ny,half in arm['sections']]for sign in (-1,1)]
    return Polygon(sides[0]+sides[1][::-1])


BLOCKS={r['id']:scaled(r)for r in ATLAS['blocks']}
PARTS={r['id']:part(r) for r in ATLAS['blocks']+ATLAS['strips'] if not r.get('row')}
STREETS=[(points(road['points']),road['w']*SCALE)for road in ATLAS['streets']]
ROADS=sh.union_all([LineString(pts).buffer(width/2)for pts,width in STREETS])
SHAPES={i:rect(b)for i,b in PARTS.items()}
PLAZA=rect(dict(CIVIC['former'],w=7.2,d=7.2))
COURTYARD=rect(dict(CIVIC['new'],**CIVIC['site']))
DRIVE=LineString(CIVIC['site']['link'])
ARMS={a['id']:a for z in ZONES.values()for a in z.get('arms',[])}
WATER=Polygon(points(ZONES['P3']['lines'][0]))
ISLAND=Polygon(points(ZONES['P1']['lines'][0]))
RAIL=LineString(points(ZONES['T6']['lines'][0]))
SEAM_LINE=LineString([(SEAM,0),(SEAM,H)])
TILES=box(0,0,W,H)


def validate():
    assert len(BLOCKS)==348 and len(PARTS)==273
    addresses=[x for i,b in PARTS.items()for x in b.get('members',[i])]
    assert collections.Counter(addresses)==collections.Counter(BLOCKS.keys())
    assert sum(b['units']for b in PARTS.values())==600
    assert sum(i.startswith('D')for i in PARTS)==200
    assert len(ARMS)==4
    assert all(PARTS[k]['w']==10.8 and PARTS[k]['d']==9. for k in OFFICE_MOVES)
    assert all(75<WATER.distance(sh.Point(q['x'],q['y']))<116
               for k,q in PARTS.items() if k in OFFICE_MOVES)
    assert not any(COURTYARD.intersects(SHAPES[k])for k in OFFICE_MOVES)
    assert COURTYARD.contains(SHAPES['C3'])
    assert not any(COURTYARD.intersects(g)for k,g in SHAPES.items()if k!='C3')
    assert not any(PLAZA.intersects(g)for g in SHAPES.values())
    residences=[SHAPES[k]for k,p in PARTS.items()if p['units']]
    former=min(PLAZA.distance(h)for h in residences)*2
    current=min(SHAPES['C3'].distance(h)for h in residences)*2
    assert current>130 and former<12
    for i,b in PARTS.items():
        if b['key']=='R':
            assert b['units']==len(b['members'])
            assert sh.union_all([rect(BLOCKS[k])for k in b['members']]).symmetric_difference(SHAPES[i]).area<.001
        assert TILES.contains(SHAPES[i]) and not SHAPES[i].intersects(SEAM_LINE)
    edges=list(SHAPES.items())
    clearance=min((s.distance(t),i,j)for k,(i,s)in enumerate(edges)for j,t in edges[:k])
    ramp=min((arm_polygon(a).distance(s),n,i)for i,s in edges for n,a in ARMS.items())
    road=min((ROADS.distance(s),i)for i,s in edges)
    river=min((WATER.distance(s),i)for i,s in edges)
    seam=min((SEAM_LINE.distance(s),i)for i,s in edges)
    assert min(g[0] for g in [clearance,ramp,road,river,seam])>0,(clearance,ramp,road,river,seam)
    return dict(sourceSHA256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),scale=2000,
                width=W,height=H,seam=SEAM,addresses=len(BLOCKS),parts=len(PARTS),homes=600,
                civic=dict(CIVIC,nearestNumberedHousingMetres=[round(former,3),round(current,3)]),
                minDistanceMm=dict(adjacent=clearance,ramps=ramp,streets=road,river=river,seam=seam))


if __name__=='__main__':
    print(validate())
