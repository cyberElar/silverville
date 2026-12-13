"""Generate a few actual-size texture inlays, protecting the printed walks and bridges."""
from dataclasses import dataclass
from functools import lru_cache

import shapely as sh
from shapely.affinity import translate, scale, rotate
from parts import DATA,ZONES,PARTS,polygon


def area(id):
    return sh.Polygon(ZONES[id]["lines"][0]).buffer(0)


SPLIT=[sh.box(14,12,419,582),sh.box(421,12,826,582)]
WATER=area("P3").difference(area("P1"))
GRASS=sh.union_all([area("P"+i) for i in "14567"])
KEEP=sh.union_all(
    [sh.LineString(p).buffer(1.55) for p in DATA["footpaths"]]+
    [sh.LineString(t["points"]).buffer(t["w"]/2+1.25) for t in DATA["streets"]]+
    [sh.LineString(p).buffer(max(1.2, z["width"]/2)+1.1)
     for z in ZONES.values() if z["width"] for p in z["lines"]]+
    [polygon(b).buffer(1) for b in PARTS.values()]+
    [sh.Point(x,y).buffer(2.5) for x,y in DATA["stops"]])


@dataclass
class Patch:
    id: str
    zone: str
    kind: str
    poly: object


def patches():
    result=[]
    for idx in "671453":
        i="P"+idx
        water=i=="P3"
        target=WATER if water else area(i)
        safe=target.buffer(-1).difference(KEEP)
        # The ground colour remains on the paper. Only add the broad, easy pieces.
        radius=4.2 if water or idx in "67" else 2.4
        candidates=[]
        for panel in SPLIT:
            region=safe.intersection(panel).buffer(-radius).buffer(radius-.95,quad_segs=3)
            for block in sh.get_parts(region):
                if block.area<115:
                    continue
                outline=block.simplify(.82)
                if outline.interiors:
                    continue
                assert not outline.intersects(KEEP) and target.covers(outline),i
                candidates.append(outline)
        count={"1":4,"3":12,"4":3,"5":3,"6":1,"7":1}[idx]
        biggest=sorted(candidates,key=lambda a:-a.area)[:count]
        for poly in sorted(biggest,key=lambda a:a.centroid.y):
            kind="水" if water else "草"
            n=1+sum(p.kind==kind for p in result)
            result.append(Patch(("W" if water else "V")+str(n),i,kind,poly))
    return result


INLAYS=patches()


def pack(rectangles, w=186,h=236, gap=1.0):
    """Maximal rectangles with a non-overlap gap. No rotation or mirroring."""
    space=[(0.,0.,w+gap,h+gap)]
    result={}
    for name,a,b in sorted(rectangles,key=lambda r:(-max(r[1:]),-min(r[1:]),r[0])):
        a,b=a+gap,b+gap
        choices=[(min(v-b,u-a),max(v-b,u-a),y,x) for x,y,u,v in space if u+1e-6>=a and v+1e-6>=b]
        if not choices:
            raise ValueError(f"Extra sheet needed: {name} {a} {b}")
        _,_,y,x=min(choices)
        result[name]=(x,y)
        free=[]
        for l,t,u,v in space:
            r,bot=l+u,t+v
            if x>=r or y>=bot or x+a<=l or y+b<=t:
                free.append((l,t,u,v))
            else:
                if x>l: free.append((l,t,x-l,v))
                if y>t: free.append((l,t,u,y-t))
                if x+a<r: free.append((x+a,t,r-x-a,v))
                if y+b<bot: free.append((l,y+b,u,bot-y-b))
        space=[(l,t,u,v) for l,t,u,v in set(free) if min(u,v)>.1 and not any(
            l>=i and t>=j and l+u<=i+m and t+v<=j+n and (l,t,u,v)!=(i,j,m,n)
            for i,j,m,n in free)]
    return result


@lru_cache(None)
def stencils(kind,s):
    work={}
    for p in INLAYS:
        if p.kind==kind:
            a=scale(p.poly,xfact=s,yfact=s,origin=(0,0))
            if p.id in ("W2","W6"):
                a=rotate(a,90)
            work[p.id]=translate(a,-a.bounds[0],-a.bounds[1])
    if kind=="水":
        # Two long pieces lie sideways so all seven fit one portrait A4 acetate.
        pos={"W2":(0,0),"W1":(172,0),"W6":(0,73),"W5":(146.7,75),
             "W3":(0,147),"W4":(60,147),"W7":(120,147)}
    else:
        pos=pack([(k,g.bounds[2],g.bounds[3]) for k,g in work.items()],gap=2.0)
    result={k:translate(g,*pos[k]) for k,g in work.items()}
    for k,g in result.items():
        assert sh.box(-.01,-.01,186.01,236.01).covers(g)
        assert all(g.distance(shape)>1.99 for name,shape in result.items() if name!=k)
    return result


if __name__=="__main__":
    print([(p.id,p.zone, round(p.poly.area),tuple(round(i) for i in p.poly.bounds)) for p in INLAYS])
    for k in ("草","水"):
        print(k,sh.union_all(list(stencils(k,1).values())).area)
