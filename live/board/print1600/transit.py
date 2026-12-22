"""Board coordinates for level passenger spaces. Keep the queue off the through aisle."""
from math import atan2
from shapely import Point,Polygon,LineString
from pathlib import Path
import numpy as np
import json

# Setback from the asphalt. Local X follows the kerb, local positive Y heads inland.
# A 1.10 x 1.62 mm boarding rectangle and a separate 1.05 mm continuous strip.
D=3.19
AISLE=(1.92,2.99)
BOARD=(.16,1.78)
WIDTH=5.34375
DEPTH=1.309375

def bay(road,t,sign,k):
    line,w,sw,i=road
    c=np.array(line.interpolate(t).coords[0])
    b,a=[np.array(line.interpolate(t+d).coords[0]) for d in (-3.,3.)]
    u=(a-b)*sign
    u/=np.linalg.norm(u)
    v=np.array([-u[1],u[0]])
    depth=1.05 if k=='U09' else DEPTH
    angle=atan2(-u[1],u[0])
    curb=c+v*w*.5
    def at(l,d):return curb+u*l+v*d
    def slab(left,right,lo,hi):
        return Polygon([at(x,y)for x,y in [(left,lo),(right,lo),(right,hi),(left,hi)]])
    paper=k.startswith('V')
    x,y=at(0,D+depth*.5 if not paper else D+.06)
    obj=slab(-WIDTH/2,WIDTH/2,D,D+depth) if not paper else Polygon()
    rear=D+.18 if paper else D+depth+.38
    footprint=Polygon([at(x,y)for x,y in [(-5,-.25),(-5,sw),(-3.28,rear),(3.28,rear),(5,sw),(5,-.25)]])
    return dict(id=k,s=t,i=i,sign=sign,pose=(float(x),float(y),angle),ground=obj,
        center=Point(c),paving=footprint,board=slab(-.57,.57,*BOARD),aisle=slab(-3.5,3.5,*AISLE),
        line=LineString([at(-3.5,sum(AISLE)/2),at(3.5,sum(AISLE)/2)]),
        kerb=LineString([at(-2.9,.12),at(2.9,.12)]),exit=Point(at(0,D)))

def read_bays(paths):
    roads={t[3]:t for t in paths}
    f=Path(__file__).with_name('transit.json')
    specs=json.loads(f.read_text(encoding='utf8'))
    return {k:bay(roads[i],t,z,k) for k,(i,t,z) in specs.items()}
