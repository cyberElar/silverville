"""Shared geometry for the long-river edition. All drawing coordinates in mm."""
from pathlib import Path
from math import pi, radians, degrees, sin, cos, hypot
from functools import lru_cache
import sys
import json
import math
from collections import Counter

import shapely as sh
from shapely import Point,LineString,Polygon,box
from shapely.affinity import affine_transform,rotate
from shapely.ops import substring
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'ultraprint'
if str(BASE)not in sys.path:sys.path.insert(1,str(BASE))
import layout as original
import landscape as land
import elevated as rail
from layout import ROOT
from buildings import PALETTE,buildings
from bridges import all_bridges
from riverside import riverside
from shelters import shelters

OUT=ROOT/'output/Silverville-Print-1600'
TMP=ROOT/'tmp/scratch/print1600'
MAP=OUT/'Maps'
for p in (OUT,MAP,TMP):p.mkdir(parents=True,exist_ok=True)
W,H=760.,570.
K=2000/1600
ANGLE=radians(94.5)
C,S=K*cos(ANGLE),K*sin(ANGLE)
ORIGIN=(380-20.68,285-4.36)
M=[C,S,-S,C,ORIGIN[0]-380*C-285*S,ORIGIN[1]+380*S-285*C]
FRAME=box(24,10,736,562)
SHEET=box(0,0,W,H)
SEAM=LineString([(380,0),(380,H)])
PANEL=[box(0,0,380,570),box(380,0,760,570)]
PANEL_NAMES=['上游','下游']
# Full-size footprints that require a different siting in this edition.
# Local -Y faces the doors. A shelter opens along +Y towards the road instead.
CHANGES={
 'E1':(52.,36.,ANGLE),
 'E2':(76.,27.5,ANGLE),
 'B3':(72.09588792,98.46471853,2.7410574334),
 'E4':(48.49904421,88.47324257,2.7410574334),
 'U01':(356.69696164,525.17433939,1.27232782108+pi),
 'U06':(366.01589421,528.04139288,1.27232782108)}
# Move both ends onto dry land without rescaling. Positive local X points east.
BRIDGE_SLIDE={'T3W':11.5,'T3E':-10.0}
TERRACE_JOINT=.45
FIELDS={
 'F1':Polygon([(36.31536,503.47232),(64.35366,501.26566),(57.68464,416.52768),(29.64634,418.73434)]),
 'F2':Polygon([(99.72622,491.51994),(123.91360,480.21237),(106.27378,442.48006),(82.08640,453.78763)])}
RAIL_IDS=['T6C','T6D','T6','T6F','T6G']
JOIN_IDS=['B2','P1-A','P1-B','P1-C']
# Printed end faces sit on the wider terminal pads, extending to their far edge.
# Internal seats and openings retain 1.25 mm of longitudinal glue clearance.
START=rail.SS[8]-3.4
END=rail.SS[22]+3.4
RAIL_OLD=[(code,name,START if code=='T6C'else a,END if code=='T6G'else b)
           for code,name,a,b in rail.SECTIONS if code in RAIL_IDS]
PIERS={i:f'T6P{i:02}'for i in range(1,16)}
SPEC={k:(a,b)for k,_,a,b in RAIL_OLD}
SUPPORTS={'T6C':[1,2,3,4,5],'T6D':[6,7,8],'T6':[8,9],'T6F':[9,10,11,12,13],'T6G':[13,14,15]}


def xy(x,y):return (C*x+S*y+M[4],-S*x+C*y+M[5])
def worldxy(x,y,*_):return xy(*land.project(x,y))
def warp(g):return affine_transform(g,M)
def zone(k):return warp(Polygon(original.points(original.ZONES[k]['lines'][0])))
def oldzone(k):return Polygon(original.points(original.ZONES[k]['lines'][0]))
def oldxy(x,y):
    u=x-ORIGIN[0];v=y-ORIGIN[1]
    return 380+(u*C-v*S)/(K*K),285+(u*S+v*C)/(K*K)
def place(key,x,y,a):
    if key in CHANGES:return CHANGES[key]
    u,v=xy(x,y)
    step=BRIDGE_SLIDE.get(key,0.)
    return u+step*cos(ANGLE),v-step*sin(ANGLE),(a+ANGLE)%(2*pi)
def side(x):return '上游'if x<380 else'下游'


def river():
    # Keep the exact central R2 bank for all abutments. Extend only beyond
    # the former crop limits using the original full-length Silver Creek.
    src=list(original.WATER.exterior.coords)[:-1]
    n=next(i+1 for i,p in enumerate(src)if p[1]==max(v[1]for v in src))
    left,right=src[:n],src[n:][::-1]
    assert left[0][1]<left[-1][1] and right[0][1]==left[0][1]
    extended=[]
    for j,bank in ((0,left),(2,right)):
        pts=sorted([land.project(q[j],q[1])for q in land.DATA['river']],key=lambda z:z[1])
        extended.append([v for v in pts if v[1]<bank[0][1]-1]+bank+[v for v in pts if v[1]>bank[-1][1]+1])
    body=warp(Polygon(extended[0]+extended[1][::-1])).intersection(FRAME)
    assert body.is_valid and body.geom_type=='Polygon'
    return body


WATER=river()
ISLAND=zone('P1')
WET=WATER-ISLAND
TRACK=warp(substring(rail.TRACK,START,END))
assert WATER.contains(ISLAND)
assert ISLAND.intersects(SEAM)
# The physical outlines of enlarged objects, computed from source poses.
def position(b):
    x,y,a=place(b['id'],b['x'],b['y'],b['a'])
    return {**b,'x':round(x,6),'y':round(y,6),'a':a,'w':b['w']*K,'d':b['d']*K,'h':b['h']*K,
            'side':'合板' if b['id']=='B2'else side(x)}


_end=position(original.PARTS['L19'])
_offset=(_end['w']+K*original.PARTS['L18']['w'])/2+TERRACE_JOINT
CHANGES['L18']=CHANGES['R073']=(_end['x']-_offset*cos(_end['a']),_end['y']+_offset*sin(_end['a']),_end['a'])
MAIN={k:position(b) for k,b in original.PARTS.items()}
ADDR={k:position(b) for k,b in original.BLOCKS.items()}
SHAPES={k:original.rect(b)for k,b in MAIN.items()}
BUILDINGS=sh.union_all(list(SHAPES.values()))
ARMS={k:warp(original.arm_polygon(v))for k,v in original.ARMS.items()}
RAMPS=sh.union_all(list(ARMS.values()))
FOOT={name:warp(rail.pier_shape(n+8))for n,name in PIERS.items()}


def rail_parts():
    for code,_,a,b in RAIL_OLD:
        info=rail.beam(code,'梁段',a,b)
        info['name']={'T6C':'西段 · 进站','T6D':'西段 · 出站','T6':'跨河主梁','T6F':'东段 · 隔音屏','T6G':'东段 · 端梁'}[code]
        info['supports']=SUPPORTS[code]
        yield info
    for item in rail.columns():
        n=item['pier']-8
        if n in PIERS:
            yield dict(item,id=PIERS[n],name=f'城铁 {n:02} 号墩',pier=n)


def convert(q):
    key=q['id']
    x,y,a=place(key,q['x'],q['y'],q['angle'])
    old={k:q[k]for k in ['x','y','angle']}
    b=dict(q,x=round(x,6),y=round(y,6),angle=a,a=a,
           side='合板'if key in JOIN_IDS else side(x),sourcePose=old)
    for k in ['w','h','d','elevation','run','start','end','stationMm','movedMm']:
        if k in q:b[k]=round(q[k]*K,6)
    if 'sourceXY' in b:b['sourceXY']=list(xy(*q['sourceXY']))
    b['solid']=q['solid'].scale((K,K,K))
    b['colors']={n:v.scale((K,K,K))for n,v in q['colors'].items()}
    b['dims']=[round(t,6)for t in b['solid'].bounding_box()[3:]]
    b['volume']=round(b['solid'].volume(),6);b['triangles']=b['solid'].num_tri()
    b['shades']=list(b['colors'])
    if key in SHAPES:assert np.allclose(b['dims'],[MAIN[key][k]for k in 'wdh'],atol=.0001)
    if q.get('pier'):b['stationMm']-=START*K
    if q.get('railDeck'):
        b['start']-=START*K;b['end']-=START*K
    return b


@lru_cache(None)
def pieces():
    allparts=[convert(r)for group in (buildings(),all_bridges(),rail_parts(),riverside(),shelters())for r in group]
    from roadfix import revise_ramp
    allparts=[revise_ramp(b)if b.get('ramp')else b for b in allparts]
    assert len({p['id']for p in allparts})==len(allparts)==337
    assert Counter(r['group'] for r in allparts)==dict(Buildings=73,Houses=200,Bridges=20,Railway=20,Riverside=4,Shelters=20)
    assert sum(r['units']for r in allparts)==600
    return allparts


@lru_cache(None)
def pads():
    from bearings import print_contacts
    p={k:warp(g)for k,g in print_contacts().items() if not k.startswith('T6')and k not in CHANGES}
    for key,step in BRIDGE_SLIDE.items():
        p[key]=sh.affinity.translate(p[key],step*cos(ANGLE),-step*sin(ANGLE))
    p.update(FOOT)
    for r in pieces():
        if r['group']=='Shelters':
            p[r['id']]=original.rect(r)
        if r.get('ramp'):
            from roadfix import section
            key=r['id']
            foot=section(r,.00125)
            sub=p[key].intersection(foot.buffer(-.022))
            p[key]=sh.union_all([g for g in sh.get_parts(sub)if g.area>.085])
            assert p[key].area>16 and not p[key].intersects(WET),key
    assert len(p)==47
    for code,g in p.items():
        assert g.disjoint(BUILDINGS) and g.intersection(WET).area<.0001,code
        assert FRAME.contains(g),code
    return p


def roads():
    for i,r in enumerate(land.DATA['roads']):
        axis=LineString([worldxy(*p)for p in r['points']])
        for p in sh.get_parts(axis.intersection(FRAME)):
            if p.geom_type=='LineString' and p.length>1.1:
                yield p,r['w']/1.6,r['sw']/1.6,i


PATHS=list(roads())
PAVEMENT=sh.union_all([g.buffer(w/2+sw)for g,w,sw,i in PATHS])
ASPHALT=sh.union_all([g.buffer(w/2)for g,w,sw,i in PATHS])
from transit import read_bays
BAYS=read_bays(PATHS)
CHANGES.update({k:b['pose']for k,b in BAYS.items()if k.startswith('U')})
BUS_PAVING=sh.union_all([b['paving']for b in BAYS.values()])
assert BUS_PAVING.disjoint(BUILDINGS) and FRAME.contains(BUS_PAVING)
def validate():
    assert len(MAIN)==273 and len(ADDR)==348
    assert Counter(i for k,r in MAIN.items()for i in r.get('members',[k]))==Counter(ADDR.keys())
    assert sum(b['units']for b in MAIN.values())==600
    assert [k for k,g in SHAPES.items()if SEAM.intersects(g)]==['B2']
    assert BUILDINGS.disjoint(WATER) and BUILDINGS.disjoint(RAMPS) and FRAME.contains(BUILDINGS)
    assert PAVEMENT.disjoint(BUILDINGS)
    assert all(q.distance(ASPHALT)>2.95 for k,q in pads().items()if k.startswith('U'))
    assert all(q.distance(PAVEMENT)>.4 for k,q in FOOT.items())
    for k,f in FIELDS.items():
        assert f.disjoint(PAVEMENT) and f.disjoint(WATER) and f.disjoint(BUILDINGS)
        assert abs(f.area*1.6**2-oldzone(k).area*4)<.01
    for i,k in enumerate(MAIN):
        for j in list(MAIN)[:i]:
            gap=SHAPES[k].distance(SHAPES[j])
            if {k,j}=={'L18','L19'}:assert abs(gap-TERRACE_JOINT)<.00001
            else:assert gap>1.1,(k,j,gap)
    for k,g in SHAPES.items():
        if k.startswith('L'):
            assert g.symmetric_difference(sh.union_all([original.rect(ADDR[x])for x in MAIN[k]['members']])).area<.002
    print('Panel totals',Counter(b['side']for b in MAIN.values()),'rail',TRACK.length,'water',WATER.bounds)
    print('Min site clearances',BUILDINGS.distance(PAVEMENT),BUILDINGS.distance(RAMPS),BUILDINGS.distance(FRAME.boundary))
    print('Raised supports',len(pads()),'farm areas',[(k,g.area*2.56)for k,g in FIELDS.items()])


if __name__=='__main__':
    validate()
    from manufacture import layout
    from bambu import category,SPARES
    for n in range(1,12):
        group=[b for b in pieces()if category(b)==n]
        for b in group[:]:
            for i in range(SPARES.get(b['id'],0)):group.append(dict(b,id='Spare'+b['id']+str(i)))
        print(n,len(group),[len(a)for a in layout(group)])
    for q in pieces():
        if q.get('railDeck')or q.get('pier')or q['id']in ('B2','T1','U09'):
            print(q['id'],q['dims'],q['x'],q['y'],round(degrees(q['a']),2),q['side'])
