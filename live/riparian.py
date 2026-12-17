"""River works for the Silver Creek district."""
from math import cos,sin,tau
from random import Random
import bpy
from urban_utils import Urban,mat

def bank_clearance(data):
    """Return clear(x, y, radius) in world metres for riprap and fine bank plants."""
    # Bin swept centreline segments by northing. Check the whole footprint,
    # including the rounded end of each segment at bends and bridgeheads.
    rows={}
    def segment(x,y,u,v,half,*,plants_only=False):
        dx,dy=u-x,v-y
        length2=dx*dx+dy*dy
        if not length2:return
        for row in range(int((min(y,v)-half)//16),int((max(y,v)+half)//16)+1):
            rows.setdefault(row,[]).append((x,y,dx,dy,length2,half,plants_only))

    widths={}
    for road in data['roads']:
        half=widths[road['name']]=road['w']/2+road['sw']
        for a,b in zip(road['points'],road['points'][1:]):
            segment(*a,*b,half)
    for a,b in zip(data['rail'],data['rail'][1:]):
        segment(*a,*b,4.71)  # outer face of the railway parapet
    frontage=data.get('riverfront',{})
    for name,arm in frontage.get('approaches',{}).get('arms',{}).items():
        half=widths[frontage['bridges'][name[:-1]]['road']]
        line=arm['line']
        for (s,x,y,_),(_,u,v,_) in zip(line,line[1:]):
            # Upper deck tapers from the bridge width over the first 30 m.
            segment(x,y,u,v,7.5+(half-7.5)*max(0,1-s/30))

    # T3 spans both channels and the island walk. The 3.20 m half-deck
    # extends to 3.2225 m at the edge lights (crossings._walk). Keep the
    # existing gravel and riprap, including pieces below the timber deck.
    if data.get('walkEnds'):
        west,east=data['walkEnds']
        segment(*west,*east,3.23,plants_only=True)

    def clear(x,y,radius,*,tuft=False):
        for row in range(int((y-radius)//16),int((y+radius)//16)+1):
            for a,b,dx,dy,length2,half,plants_only in rows.get(row,()):
                if plants_only and not tuft:
                    continue
                px,py=x-a,y-b
                t=max(0,min(1,(px*dx+py*dy)/length2))
                if (px-t*dx)**2+(py-t*dy)**2 <= (half+radius)**2:
                    return False
        return True
    return clear

def shore_detail(data,trees):
    m=Urban('Banks • granite and landings')
    clear=bank_clearance(data)
    rng=Random(65852)
    palette=[mat('Stone '+t,t,.81) for t in ['#8e8170','#a39d88','#615f55','#7e7566','#807f73']]
    for islet,line in enumerate((data['river'],data['island'])):
        for side in (0,2):
            sign=(1 if side==0 else -1)*(-1 if islet else 1)
            for p,q in zip(line,line[1:]):
                if abs(p[1])>432:continue
                for i in range(3 if islet else 5):
                    k=i/(3 if islet else 5);x=p[side]*(1-k)+q[side]*k;y=p[1]*(1-k)+q[1]*k
                    if abs(y+45)<3.3 or abs(y-105)<13:continue
                    if not islet and abs(y-184)<19 and side==0:continue
                    # Long retaining walls alternate with riprap, short grasses and willows.
                    weight=sin(y*.114+side*1.8)+.4*sin(y*.291)
                    if weight<-.56 and not islet:continue
                    r=rng.uniform(.8,1.95);a=rng.uniform(0,tau)
                    z=-1.43+min(.4,weight*.23)
                    bx=x+sign*rng.uniform(.6,1.63)
                    points=[(bx+.18,y,z+r*.96),(bx,y,z-r)]
                    for j in range(6):
                        v=tau*j/6+a
                        points.append((bx+cos(v)*r,y+sin(v)*r,z+rng.uniform(-.3,.41)))
                    faces=[f for j in range(6) for f in [(0,j+2,(j+1)%6+2),(1,(j+1)%6+2,j+2)]]
                    # Consume every draw, even for omitted stones. The same
                    # stream places the trees and the rest of both banks.
                    color=rng.choice(palette)
                    if clear(bx,y,r):
                        m.add(points,faces,color)
                    if i==0 and rng.random()<(.16 if islet else .26) and abs(y+45)>9 and abs(y)<310:
                        if islet and not (-109<y<12):continue
                        trees.append([x-sign*rng.uniform(1.5,3.8),y,rng.uniform(4.7,10.2),0])
    # A little timber pier below the station and a dual-level access ramp.
    beam=mat('Mooring fender','#474334')
    teak=mat('Landing stage','#ac8350')
    brass=mat('Dock metal','#526470',.34,.6)
    lamp=mat('Jetty beacon','#ffdb91',.34,.16,3.3)
    for y in range(172,200,4):
        for x in (34,44):
            m.cyl(x,y,-2,.18,.18,4.36,beam,10)
            m.cyl(x,y,.22,.2,.2,.1,lamp,10)
    m.box(39,184,-1.8,10.8,25.3,.47,beam)
    for j in range(74):
        m.box(39,171.45+j*.344,-1.51,10.8,.32,.14,teak)
    for j in range(10):
        m.box(32.1+.4*j,184.5,-.045-j*.155,.41,4,.17,teak)
    for y in (182.6,186.4):m.beam((32,y,1.08),(35.91,y,-.32),.068,brass)
    m.box(28,184.5,.113,12,4,.18,teak)
    # Keep pedestrians off the water even where bridge pavements meet trails.
    for sign in (-1,1):
        for j in range(9):
            x=35.6+sign*4.34; y=174+j*2.32
            if sign==-1 and abs(y-184.5)<2.5:continue
            m.cyl(x,y,-.95,.055,.055,1.08,brass,7)
    return m.finish()

def boatwake(obj,ferry):
    # A thin broken V of foamy water on the wave crests. Curved manoeuvres
    # on the waterbus use a shorter wake to avoid touching the riverbank.
    m=Urban('Water trail • '+obj.name)
    rng=Random(4123)
    foam=[mat('Wake '+str(i),c,.37)for i,c in enumerate(['#7ca7a5','#b0c5bc','#54858a','#d2d8c6'])]
    for s in [-1,1]:
        for j in range(122):
            t=rng.random()
            x=-1.2-12*t
            y=(1.35+t*3+rng.uniform(-.2,.2)*(1+3*t))*s
            if ferry:x-=3.85;y+=s*.86
            w=.049+.085*(1-t)
            m.face([(x,y,.029),(x-.1,y-w,.04),(x-rng.uniform(.26,.94),y+s*w,.046),(x-.04,y+w,.031)],rng.choice(foam))
    coll=m.finish()
    for ob in coll.objects:ob.parent=obj
    coll.hide_viewport=True

