"""Route the 306 residential addresses. Local access stubs never cross a building or water.
Transit stops, intersections and building entrances split the same street segments.
Travel uses centreline distances to approximate footpaths along the streets.
"""
import heapq
import math
from collections import defaultdict
from functools import lru_cache
from shapely import LineString, Point, STRtree, union_all, get_parts
from shapely.ops import substring
from plan import (DATA, PARTS, BLOCKS, FOOT, WATER, TEMP, BAYS, ROADS, SERVICES,
                  STATIONS, BUS, TRAILS, BRIDGES, SEAM, NORTH, SOUTH, W, H, dump)

HOMES=[b for b in BLOCKS if b.get('units')]
JOBS={'T1':.34,'B2':.21,'B1':.10,'C4':.11,'C1':.09,'B3':.15}
SCHOOLS={'S1':.50,'S2':.25,'S3':.25}
DESTS=[*JOBS,*SCHOOLS,'M03']
BAY={'S1':'K1','S2':'K1','S3':'K2'}
METRES=1.2
def key(p):return (round(p[0],3),round(p[1],3))

def paths(walk):
    streets=[LineString(b['points']) for b in ROADS if b['kind']!='track' and (walk or b.get('access')!='walk')]
    # Several small lots join at the curb rather than the road centre. Bridge
    # these sub-width endpoint gaps before noding; never connect across water.
    tree=STRtree(streets)
    joins=[]
    for j,line in enumerate(streets):
        for xy in [line.coords[0],line.coords[-1]]:
            end=Point(xy)
            for k in tree.query(end.buffer(1.75)):
                if k==j:continue
                y=streets[k].interpolate(streets[k].project(end))
                if 1e-5<end.distance(y)<1.75:
                    link=LineString([xy,y.coords[0]])
                    if link.disjoint(WATER):joins.append(link)
    if walk:
        streets.extend(LineString(t) for t in TRAILS)
    # Treat confirmed crossings of the rail alignment by public streets as
    # controlled crossings. T6 itself is never a car, walk or bus shortcut.
    result=[]
    for row in get_parts(union_all(streets+joins)):
        result.extend((a,b) for a,b in zip(row.coords,row.coords[1:]) if key(a)!=key(b))
    return result

def graph(walk):
    segs=paths(walk)
    cuts=[[(0,a),(1,b)]for a,b in segs]
    walls=list(FOOT.values())
    ids=list(FOOT)
    tree=STRtree(walls)
    ports={}
    def anchor(i,x,y,own=None):
        options=[]
        for k,((x0,y0),(x1,y1)) in enumerate(segs):
            dx=x1-x0;dy=y1-y0
            t=max(0,min(1,((x-x0)*dx+(y-y0)*dy)/(dx*dx+dy*dy)))
            q=(x0+t*dx,y0+t*dy)
            options.append((math.hypot(q[0]-x,q[1]-y),k,t,q))
        for length,k,t,q in sorted(options):
            if length>.0001:
                l=LineString([(x,y),q])
                if l.intersects(WATER) or any(ids[j]!=own for j in tree.query(l,predicate='intersects')):continue
            cuts[k].append((t,q))
            ports[i]=(key(q),length,(x,y))
            return
        raise ValueError('No safe access stub for '+i)
    for b in HOMES+[PARTS[i] for i in DESTS]:
        anchor(b['id'],b['x'],b['y'],b.get('row',b['id']))
    for b in BAYS:anchor(b['id'],b['x'],b['y'])
    if walk:
        for k,(_,x,y) in STATIONS.items():anchor('@'+k,x,y)
    else:
        anchor('GateN',205.33,0)
        anchor('GateE',760,267)
    adj=defaultdict(dict)
    for pts in cuts:
        keys=[key(p)for t,p in sorted(pts)]
        for a,b in zip(keys,keys[1:]):
            if a==b:continue
            crossing=''
            if min(a[0],b[0])<SEAM<=max(a[0],b[0]):
                y=(a[1]+b[1])/2
                crossing='T2' if abs(y-NORTH)<.1 else 'T5' if abs(y-SOUTH)<.1 else 'T3'
                assert crossing!='T3' or walk
            length=math.dist(a,b)
            adj[a][b]=(length,crossing)
            adj[b][a]=(length,crossing)
    @lru_cache(None)
    def paths_to(j,closed):
        start=ports[j][0]
        distance={start:0}
        queue=[(0,start)]
        after={}
        while queue:
            d,u=heapq.heappop(queue)
            if distance[u]<d:continue
            for v,(length,link) in adj[u].items():
                if closed and link==closed:continue
                cost=d+length
                if cost>=distance.get(v,math.inf):continue
                distance[v]=cost
                after[v]=(u,link)
                heapq.heappush(queue,(cost,v))
        return distance,after
    def route(i,j,closed=''):
        distance,after=paths_to(j,closed)
        u,stub,source=ports[i]
        target,last,end=ports[j]
        if u not in distance:raise ValueError((i,j,closed,walk,ports[i],ports[j]))
        cost=round((stub+distance[u]+last)*METRES,1)
        pts=[source,u]
        cross=[]
        while u!=target:
            u,link=after[u]
            if link:cross.append(link)
            pts.append(u)
        pts.append(end)
        assert len(cross)<=1,(i,j,cross)
        # Display simplification is applied after measuring the full path.
        line=LineString(pts)
        if line.length<.001:pts=[source,end]
        else:pts=list(line.simplify(.11).coords)
        return cost,cross[0] if cross else '',pts
    return route,ports

def study():
    assert math.isclose(sum(JOBS.values()),1) and math.isclose(sum(SCHOOLS.values()),1)
    walk,walk_ports=graph(True)
    drive,drive_ports=graph(False)
    homes=[(b['id'],b['key'],b['units']) for b in HOMES]
    dot={}
    def path_ids(pts):
        return [dot.setdefault((round(x,2),round(y,2)),len(dot))for x,y in pts]
    def encode(r):
        distance,link,pts=r
        return [distance,link,path_ids(pts)]
    legs=[]
    for j,(id,order) in enumerate(SERVICES):
        line=LineString(BUS[j])
        for a,b in zip(order,order[1:]):
            s,t=[line.project(Point(*STATIONS[i][1:]))for i in [a,b]]
            assert t>s,(id,a,b)
            section=substring(line,s,t)
            legs.append(dict(line=id,start=a,end=b,m=round((t-s)*METRES,1),pts=path_ids(section.coords)))
    people=[b[0]for b in homes]
    scenarios={}
    for closed in ['','T2','T5']:
        ped={s:{t:encode(walk(s,t,closed)) for t in DESTS}for s in people}
        car={s:{t:encode(drive(s,BAY.get(t,t),closed))for t in DESTS}for s in people+['K1','K2']}
        stops={s:{k:encode(walk(s,'@'+k,closed))for k in STATIONS}for s in people+DESTS}
        for s in people:
            for t in DESTS:
                for r in [ped[s][t],car[s][t]]:
                    assert not closed or r[1]!=closed
                    assert (PARTS[t]['x']<SEAM)!=(walk_ports[s][2][0]<SEAM) or not r[1]
        freight={k:encode(drive(a,b,closed))for k,a,b in [
            ('west','GateN','B1'),('east','GateE','M03'),('backup','GateE','B1')]}
        assert not freight['west'][1] and not freight['east'][1]
        assert freight['backup'][1] in ('T2','T5')
        scenarios[closed or 'open']=dict(ped=ped,car=car,stops=stops,freight=freight)
    # Last few metres at the school are walked after drop-off.
    last={j:encode(walk(b,j))for j,b in BAY.items()}
    facilities={k:[b['x'],b['y'],b['cn']]for k,b in PARTS.items() if k in DESTS}
    for b in BAYS:facilities[b['id']]=[b['x'],b['y'],b['cn']]
    ss=[(min(a[0] for a in scenarios['open']['stops'][s].values()),s,n)for s,k,n in homes]
    assert len(ss)==306 and sum(n for d,s,n in ss)==600
    print('stop avg m',round(sum(d*n for d,s,n in ss)/600,1),'worst',max(ss),'<=400m',sum(n for d,s,n in ss if d<=400))
    print('longest connectors m',sorted([(round(length*METRES,1),k)for k,(_,length,_)in walk_ports.items()],reverse=True)[:5])
    return dict(homes=homes,work=JOBS,schools=SCHOOLS,facilities=facilities,bay=BAY,last=last,
                lines=SERVICES,stations=STATIONS,legs=legs,xy=list(dot),paths=scenarios)

if __name__=='__main__':
    (TEMP/'routes.json').write_text(dump(study()),encoding='utf8')
