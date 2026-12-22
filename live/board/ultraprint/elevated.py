"""T6 • complete regional line, from the 396 visible Ultra rail survey points.

The millimetre board uses Y south. Construction below uses right-handed
(x, -y, z) until the final translation in component(). No pier under a road.
"""
from functools import lru_cache
from math import cos,sin,atan2,ceil
import numpy as np
import manifold3d as mf
from shapely import LineString, Point, box as window, union_all
from shapely.affinity import rotate

from buildings import item
from forms import box,loft,union
from layout import ZONES, PARTS, SEAM_LINE, SHAPES, WATER, SCALE, pt
from landscape import DATA, project, rounded, RAMPS, BUILDINGS, FRAME

TRACK=LineString([project(*p) for p in DATA['rail']]).intersection(window(14.6,0,745.4,570))
assert len(TRACK.coords)==396 and abs(TRACK.length-778.75623)<.001
SOURCE=ZONES['T6']
PIER=7.2
BASE=1.06
RAISE=.58
TOP=round(PIER+BASE+RAISE,3)
WIDTH=5.2
FOOT=(3.6,4.6)
CAP=(6.4,5.8)
GAUGE=(-1.56,-.62,.62,1.56)
BEAM_SLOT=3.40
# A glue joint is intentionally open. Each beam is 0.5 mm short per end.
# The station has a second 0.5 mm of longitudinal clearance per open shelf.
JOINT=1.
SIDE_CLEARANCE=1.
LX,_,RX,_=SHAPES['T1'].bounds
WEST,EAST=[TRACK.project(Point(x,PARTS['T1']['y'])) for x in (LX,RX)]
# Stations in drawing millimetres measured eastward from the west crop.
# Shift only along the real rail, keeping the enlarged bases off corner fillets,
# pavements, water, buildings and the board seam.
MOVES={5:96,6:135,9:179,10:216,12:260,13:280.6,16:395,17:468.6,
       20:544,23:614.3,27:699.5,28:731.6,30:767}
SS=[MOVES.get(i,round(TRACK.project(Point(pt(*p))),1))for i,p in enumerate(SOURCE['piers'],1)]
assert len(SS)==30 and SS==sorted(SS)
PIERS={i:('T6W' if i==16 else 'T6E' if i==17 else f'T6P{i:02}')for i in range(1,31)}
SECTIONS=[
    ('T6A','西段 1 · 入城',0,SS[4]),
    ('T6B','西段 2 · 弯道',SS[4],SS[8]),
    ('T6C','西段 3 · 进站',SS[8],WEST+BEAM_SLOT),
    ('T6D','西段 4 · 出站',EAST-BEAM_SLOT,SS[15]),
    ('T6','跨河段 · 可拆',SS[15],SS[16]),
    ('T6F','东段 1 · 隔音屏',SS[16],SS[20]),
    ('T6G','东段 2 · 弯道',SS[20],SS[24]),
    ('T6H','东段 3 · 坡前',SS[24],SS[26]),
    ('T6J','东段 4 · 出城',SS[26],TRACK.length)
]
# Keep a common set of cross sections so each successive piece shares the
# curve tangent, rail spacing and pier bearing with its neighbour.
RAW=np.asarray(TRACK.coords)*[1.,-1.]
KNOTS=np.r_[0,np.cumsum(np.linalg.norm(np.diff(RAW,axis=0),axis=1))]


def center(s):
    return np.column_stack([np.interp(np.atleast_1d(s),KNOTS,RAW[:,j])for j in (0,1)])


def pose(s):
    a=np.atleast_1d(s)
    tangents=center(a+.7)-center(a-.7)
    tangents/=np.linalg.norm(tangents,axis=1)[:,None]
    return center(a),np.column_stack((-tangents[:,1],tangents[:,0]))


def pier_pose(i):
    mid,n=pose(SS[i-1])
    x,y=mid[0]
    return float(x),float(-y),atan2(-n[0,0],n[0,1])


def pier_shape(i):
    x,y,a=pier_pose(i)
    return rotate(window(x-1.8,y-2.3,x+1.8,y+2.3),-a,origin=(x,y),use_radians=True)


def contact_shapes():
    return {key:pier_shape(i)for i,key in PIERS.items()}


def validate_supports():
    floor=union_all([rounded()[0],BUILDINGS,RAMPS,WATER,SEAM_LINE,FRAME.boundary])
    feet=contact_shapes()
    minimum=min((p.distance(floor),key)for key,p in feet.items())
    assert minimum[0]>=.55,minimum
    assert all(FRAME.contains(p)for p in feet.values())
    assert not any(q.intersects(r)for i,q in enumerate(feet.values())for r in list(feet.values())[:i])
    return minimum


def columns():
    w,d=FOOT
    u,v=CAP
    shape=union([box(0,0,0,w,d,.88),
                 loft(.45,.55,.78,w-.90,d-1.10,PIER-3.77,2.15,d-1.6),
                 loft(.725,.80,PIER-3.02,2.15,d-1.6,2.32,u,v),
                 box((w-u)/2,(d-v)/2,PIER-.70,u,v,.70)]).translate(((u-w)/2,(v-d)/2,0))
    for i,code in PIERS.items():
        x,y,a=pier_pose(i)
        b=dict(id=code,key='pier',x=x,y=y,side='城铁',units=0,name=f'城铁 {i:02} 号墩')
        yield item(b,shape,{'Stone':shape},'Railway',angle=a,elevation=0,span='T6',
                   pier=i,stationMm=round(SS[i-1],3),section='西'if i<=16 else '东')


def screen_ranges():
    for i,p in enumerate(SOURCE['railScreens']):
        if p['mount']=='platform':continue # one in T1 and one on an extended sill on T6D
        ss=[TRACK.project(Point(pt(*uv)))for uv in p['points']]
        # Combine adjacent bays at the same height. Retain all changes in level.
        groups=[]
        for x,y,z in zip(ss,ss[1:],p['tops']):
            h=round(z*SCALE,3)
            if groups and abs(h-groups[-1][2])<.006:
                groups[-1][1]=y
            else:groups.append([x,y,h])
        for a,b,z in groups:
            yield i+1,a,b,p['side'],z


def beam(code,name,s0,s1):
    a=s0+(JOINT/2 if s0>0 else 0)
    b=s1-(JOINT/2 if s1<TRACK.length else 0)
    p,q=center([a,b])
    t=q-p
    alpha=atan2(t[1],t[0])
    transform=np.array([[cos(alpha),-sin(alpha)],[sin(alpha),cos(alpha)]])
    def strip(left,right,z,h,start=a,end=b):
        mid=KNOTS[(KNOTS>start+.09)&(KNOTS<end-.09)]
        pts,normals=pose(np.r_[start,mid,end])
        front=(pts+normals*left-p)@transform
        back=(pts+normals*right-p)@transform
        profile=mf.CrossSection([np.vstack([front,back[::-1]])])
        return profile.extrude(h).translate((0,0,z))
    deck=strip(-WIDTH/2,WIDTH/2,0,BASE)
    # Twin tracks with real sleepers and raised railheads. The central gaps
    # remain open even when the 3MF colour labels are discarded by a slicer.
    sleepers=[]
    for s in np.arange(a+1.18,b-.91,2.26):
        sleepers.append(strip(-1.89,1.89,BASE-.07,.25,s-.36,s+.36))
    deck=deck+union(sleepers)
    steel=union([strip(k-.22,k+.22,BASE-.12,RAISE+.12)for k in GAUGE])
    sound=[];screen_ids=[]
    for index,first,last,side,top in screen_ranges():
        start=max(a,first);end=min(b,last)
        if end-start<.2:continue
        centerline=side*2.245
        sound.append(strip(centerline-.315,centerline+.315,BASE-.04,top-PIER-BASE+.04,start,end))
        screen_ids.append(index)
    if code=='T6D':
        source=SOURCE['railScreens'][1]
        start=TRACK.project(Point(pt(*source['points'][0])))
        end=TRACK.project(Point(pt(*source['points'][-1])))
        # The outer end of the original platform extends beyond the shortened
        # printable station. Give the second screen its own supporting shelf.
        start=max(EAST+JOINT,start)
        deck+=strip(-4.9,-2.40,0,1.62,start,end)
        sound.append(strip(-4.86,-4.19,1.56,1.26,start,end))
        screen_ids.append(2)
    unioned=deck+steel
    colors={'Stone':deck-steel,'Slate':steel}
    if sound:
        panels=union(sound)
        colors['Stone']-=panels
        colors['Solar']=panels
        unioned+=panels
    x,y,z,r,d,h=unioned.bounding_box()
    assert abs(z)<.001
    placed=p+np.array([(r+x)/2,(d+y)/2])@transform.T
    delta=(-x,-y,-z)
    info=dict(id=code,key='viaduct',x=float(placed[0]),y=float(-placed[1]),side='城铁',
              units=0,name='城铁 '+name)
    return item(info,unioned.translate(delta),{k:v.translate(delta)for k,v in colors.items()},
                'Railway',angle=alpha,elevation=PIER,span='T6',railDeck=True,
                run=round(b-a,3),start=round(a,4),end=round(b,4),screens=sorted(set(screen_ids)),
                section='中' if code=='T6' else '西' if s1<=SS[15] else '东')


def railway():
    validate_supports()
    for entry in SECTIONS:yield beam(*entry)
    yield from columns()


if __name__=='__main__':
    print('clearance',validate_supports(),SS,flush=True)
    from manufacture import stl,plate,layout
    for row in railway():
        if row.get('pier',0)>1:continue
        print(row['id'],row['dims'],row['solid'].num_tri(),row.get('screens'),flush=True)
        stl(row['solid'],row['id'])
        plate(row['id'],next(layout([row])))
