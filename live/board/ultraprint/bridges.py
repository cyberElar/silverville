"""Two road bridges, four approach ramps and a two-part footbridge, in mm."""
from math import cos,sin,pi,hypot
import numpy as np
from shapely import LineString, box as rect, orient_polygons
from shapely.ops import unary_union
import manifold3d as mf

from forms import M,box,loft,union
from layout import SCALE,pt,ZONES,ARMS,ISLAND,SEAM,SHAPES,arm_polygon
from buildings import item

SLAB=1.2
CLEAR=3.
JOINT=1.0
RISE=round(SLAB+CLEAR,2)
TOP=round(SLAB+RISE,2)
ARCH_THICK=1.2
SPRING=3.15
MARGIN=.98
PAD=(4.,1.8)
NAMES={'T2':'北桥','T5':'南桥'}


def component(code,title,geo,colors,xy,angle=0,z=0,tilt=0,**kwargs):
    data=dict(id=code,key='bridge',x=xy[0],y=xy[1],side='桥梁',units=0,name=title)
    return item(data,geo,colors,'Bridges',angle=angle,elevation=z,tilt=tilt,**kwargs)


def section(code):
    b=ZONES[code]['deck']
    # The four approaches retain the surveyed tips. Shorten both decks at
    # each end to leave a 1 mm glue gap even when the bridge is off-centre.
    return (pt(b['x'],b['y']),round(b['w']*SCALE-2*JOINT,5),round(b['d']*SCALE,5),b['a'])


def on_deck(code,x,y):
    (cx,cy),w,d,a=section(code)
    return cx+cos(a)*x-sin(a)*y,cy-sin(a)*x-cos(a)*y


def road_deck(code,upper):
    p,w,d,a=section(code)
    base=box(0,0,0,w,d,SLAB)
    # Two directions, each with two lanes. A dashed stripe divides each pair.
    center=box(0,d/2-.25,SLAB-.4,w,.5,.4)
    bars=[box(x,y-.235,SLAB-.4,2.0,.47,.4)
          for y in (d/2-1.5,d/2+1.5)for x in np.arange(2,w-3.2,4)]
    # Flush ivory inlays, not sockets. Fully hidden by the feet after glue-up.
    if not upper or code=='T2':
        u,v=(2.34,.80)if upper else (3.44,1.26)
        bars.extend(box(x-u/2,y-v/2,SLAB-.4,u,v,.4)
                    for x in (SPRING,w-SPRING)for y in (MARGIN,d-MARGIN))
    white=union(bars)
    metal=base-(center+white)
    return component(code+('_U' if upper else '_L'),NAMES[code]+('上层桥面' if upper else '下层桥面'),
                     base,dict(Slate=metal,Ivory=white,Ochre=center),p,a,RISE if upper else 0,
                     span=code,deck='upper' if upper else 'lower')


def pier_set(code):
    _,w,d,angle=section(code)
    u,v=PAD
    pillar=union([box(0,0,0,u,v,.54),loft(0,0,.51,u,v,.62,u-1.10,v-.26),
                  box(.55,.13,1.10,u-1.10,v-.26,CLEAR-2.20),
                  loft(.55,.13,CLEAR-1.13,u-1.10,v-.26,.62,u,v),box(0,0,CLEAR-.54,u,v,.54)])
    for i,(x,y,side) in enumerate(((-1,1,'西北'),(-1,-1,'西南'),(1,1,'东北'),(1,-1,'东南')),1):
        xy=on_deck(code,x*(w/2-SPRING),y*(d/2-MARGIN))
        yield component(f'{code}P{i}',NAMES[code]+side+'层间墩',pillar,{'Stone':pillar},
                        xy,angle,SLAB,span=code,roadPier=i)


def rib(code,side):
    # Follow the Ultra asymmetric crown profile in elevation. Flatten the
    # lateral lean so the whole rib and its hangers print on one plane.
    p,w,d,a=section(code)
    gap=w-2*SPRING
    def high(t):
        return .85+(18.4 if side>0 else 12.9)*4*t*(1-t)*(1-side*.43*(2*t-1))
    points=[(gap*k/64,high(k/64)) for k in range(65)]
    curve=LineString(points).buffer(.65,quad_segs=4,join_style='round')
    pieces=[curve,rect(-1.4,0,gap+1.4,.85)]
    for s in (0,gap):
        pieces.append(rect(s-1.4,0,s+1.4,1.57))
    for j in range(1,10):
        t=j/10
        u=t+side*.04*4*t*(1-t)
        pieces.append(LineString([(gap*t,.39),(gap*u,high(u))]).buffer(.46,cap_style='flat'))
    outline=unary_union(pieces).intersection(rect(-1.4,0,gap+1.4,40))
    assert outline.geom_type=='Polygon'
    outline=orient_polygons(outline)
    outer=mf.CrossSection([list(r.coords)[:-1]for r in [outline.exterior,*outline.interiors]])
    assert abs(outer.area()-outline.area)<1e-4
    shape=outer.extrude(ARCH_THICK).translate((1.4,0,0))
    return component('T2_'+('North' if side>0 else 'South'), '北桥'+('北侧高拱' if side>0 else '南侧低拱'),
                     shape,{'Ivory':shape},on_deck(code,0,side*(d/2-MARGIN)),a,TOP,pi/2,
                     span='T2',arch=True)


def sweep(rows):
    """Loft four-vertex sections in XYZ. Winding is consistent for both banks."""
    vertices=[]
    for left,right,low,high in rows:
        vertices.extend([(*left,low),(*right,low),(*right,high),(*left,high)])
    faces=[(0,2,1),(0,3,2)]
    for j in range(len(rows)-1):
        for k in range(4):
            u,v=4*j+k,4*j+(k+1)%4
            faces.extend(((u,v,v+4),(u,v+4,u+4)))
    n=len(vertices)-4
    faces.extend(((n,n+1,n+2),(n,n+2,n+3)))
    v=np.array(vertices,dtype=np.float64)
    t=np.array(faces,dtype=np.uint64)
    a,b,c=v[t].transpose(1,0,2)
    if np.einsum('ij,ij->',a,np.cross(b,c))<0:
        t=t[:,[0,2,1]].copy()
    obj=M(mf.Mesh64(v,t))
    assert obj.status()==mf.Error.NoError and obj.volume()>0
    return obj


def ramp(code):
    arm=ARMS[code]
    span=code[:2]
    sections=arm['sections']
    ends=ZONES[span]['lines'][0]
    assert sections[0][:2]==ends[code.endswith('E')]
    assert abs(sections[0][5]*2*SCALE-section(span)[2])<1.e-4
    poly=arm_polygon(arm)
    x0,y0,x1,y1=poly.bounds
    height0=sections[-1][2]
    factor=RISE/(sections[0][2]-height0)
    def strip(index,left,right,low,high):
        x,y,z,nx,ny,half=sections[index]
        u,v=pt(x,y)
        def loc(off):
            return (u-x0+nx*off,y1-v-ny*off)
        return loc(left),loc(right),low,high
    # Narrow shoulders are load-bearing. Pillars touch the table at the head;
    # remove the underside in the crossing zone so bank roads stay open.
    a=[];stripe=[]
    for j,(x,y,z,nx,ny,hw) in enumerate(sections):
        h=round(SLAB+max(0,z-height0)*factor,6)
        a.append(strip(j,-hw*SCALE,hw*SCALE,0,h))
        stripe.append(strip(j,-.255,.255,h-.32,h+.25))
    solid=sweep(a)
    # Open under the approach until the overlay clears the lower street.
    run={'T2W':38,'T2E':98,'T5W':33,'T5E':38}[code]
    end=min(a[j][3] for j in range(run+1))-.94
    def passage(first,last,left,right):
        return sweep([strip(j,left,right,-.22,end) for j in range(first,last+1)])
    # Cut a shared centre tunnel with lateral exits across the bank road.
    left,right=({'T2W':(18,37),'T2E':(11,33),'T5W':(13,32),'T5E':(15,37)})[code]
    # Extend subtraction beyond the starting plane to avoid coplanar caps.
    def channel():
        rows=[strip(j,-3,3,-.23,end)for j in range(run+1)]
        p,q,lo,hi=rows[0]
        delta=(np.array(p)-np.array(rows[1][0]))*.26
        rows.insert(0,(np.array(p)+delta,np.array(q)+delta,lo,hi))
        return sweep(rows)
    solid-=channel()+passage(left,right,-6,6)
    # Generate the centre inset from the same sampled height profile.
    insert=sweep(stripe[2:-2])
    # A ruled top is not necessarily coplanar across the entire width. Clip
    # the insert against the finished solid so both colour volumes meet.
    insert=solid ^ insert
    base=solid-insert
    title=NAMES[span]+('西' if code.endswith('W') else '东')+'弯引道'
    return component(code,title,solid,dict(Slate=base,Ochre=insert),((x0+x1)/2,(y0+y1)/2),
                     span=span,ramp=True,run=round(sum(hypot(b[0]-a[0],b[1]-a[1])
                     for a,b in zip(sections,sections[1:]))*SCALE,3))


def walkways():
    a,b=map(lambda p:pt(*p),ZONES['T3']['lines'][0])
    land=LineString([a,b]).intersection(ISLAND).bounds
    d=3.6
    for end,start,stop in [('W',a[0],land[0]+1.45),('E',land[2]-1.45,b[0])]:
        w=stop-start
        wood=box(0,0,0,w,d,.85)
        cuts=[box(x,.67,.65,.48,d-1.34,.35)for x in np.arange(1.4,w-.95,1.85)]
        wood-=union(cuts)
        rails=[]
        for v in (0,d-.75):
            rails.append(box(0,v,.78,w,.75,.79))
            for x in np.linspace(0,w-.91,max(4,round(w/4))):
                rails.append(box(x,v,1.49,.91,.75,.37))
        wood+=union(rails)
        yield component('T3'+end,'步行桥'+('西段' if end=='W' else '东段'),wood,{'Sand':wood},
                        ((start+stop)/2,a[1]),span='T3')


# The full viaduct including the river crossing is in elevated.py.


def all_bridges():
    for code in NAMES:
        lower,upper=road_deck(code,False),road_deck(code,True)
        assert abs(lower['dims'][2]+CLEAR-upper['elevation'])<.001
        assert abs(lower['dims'][2]+CLEAR+upper['dims'][2]-TOP)<.001
        yield lower
        yield upper
        yield from pier_set(code)
        for side in 'WE':
            yield ramp(code+side)
    yield rib('T2',1)
    yield rib('T2',-1)
    yield from walkways()


if __name__=='__main__':
    for entry in all_bridges():
        print(entry['id'],entry['dims'],entry['solid'].num_tri(),round(entry['solid'].volume(),3))
