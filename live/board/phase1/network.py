"""Route the 306 residential addresses. Local access stubs never cross a building or water.
Transit stops, intersections and building entrances split the same street segments.
Travel uses centreline distances to approximate footpaths along the streets.
"""
import heapq
import math
from collections import defaultdict
from functools import lru_cache
from itertools import pairwise
from shapely import LineString, Point, STRtree, union_all, get_parts, box
from shapely.ops import substring
from plan import (DATA, PARTS, BLOCKS, FOOT, WATER, TEMP, BAYS, ROADS, SERVICES,
                  STATIONS, BUS, TRAILS, BRIDGES, SEAM, dump)

HOMES=[b for b in BLOCKS if b.get('units')]
# Classroom scenario: equal storey height and jobs per unit of floor area.
# w*d*h is proportional to floor area. 'layers' counts craft sheets, not storeys.
# Use actual addresses (the original eight O numbers are not contiguous).
OFFICES={b['id']:b['w']*b['d']*b['h'] for b in BLOCKS if b['key']=='B2'}
assert len(OFFICES)==9 and 'B2' in OFFICES and all(v>0 for v in OFFICES.values())
OFFICE_TOTAL=sum(OFFICES.values())
JOBS={'T1':.34,**{i:.21*v/OFFICE_TOTAL for i,v in OFFICES.items()},
      'B1':.10,'C4':.11,'C1':.09,'B3':.15}
SCHOOLS={'S1':.50,'S2':.25,'S3':.25}
DESTS=[*JOBS,*SCHOOLS,'M03']
BAY={'S1':'K1','S2':'K1','S3':'K2'}
METRES=DATA['scale']/1000
MOTOR={b['id']:b for b in BRIDGES if b.get('lanes')}
# At 20 km/h, allow 45 s for the riverside junctions and 30 s for the
# through connection. Selection costs include delays; distances never do.
CAR_M_PER_MIN=20000/60
DELAYS={'lower':.75,'upper':.5}

def upper_links():
    ramps={a['id']:a for a in DATA['approaches']}
    assert len(DATA['approaches'])==4 and set(ramps)=={i+s for i in MOTOR for s in 'WE'}
    links={}
    for i,b in MOTOR.items():
        west,east=(ramps[i+s] for s in 'WE')
        for sign,ramp in [(-1,west),(1,east)]:
            pts=ramp['points']
            assert ramp['bridge']==i and ramp['lanes']==b['lanesPerDeck']==4
            assert ramp['width']>=ramp['lanes']*ramp['laneWidth']
            assert math.dist(pts[0],(b['x']+sign*b['w']/2,b['y'],b['h']))<.001,ramp['id']
            assert len(pts)==3 and pts[-1][2]==0,ramp['id']
            x,y,z=pts[0]
            assert math.dist(pts[1],(x+sign*15,y,z))<.001,ramp['id']
            assert math.dist(pts[2],(x+sign*125,y,0))<.001,ramp['id']
            assert all(0<x<DATA['width'] and 0<y<DATA['height'] and (x-SEAM)*sign>0
                       for x,y,z in pts),ramp['id']
        # A single indivisible edge, with the real 3D length. Its interior
        # never enters the ground street union or the driveway search.
        xyz=[*reversed(west['points']),*east['points']]
        links[i]=(xyz,sum(math.dist(a,b) for a,b in pairwise(xyz)))
    return links

def lower_ends():
    # Intersect the 15 mm horizontal overhang with the actual bank road.
    # The printed link endpoints are approximate and overlap.
    streets=[LineString(r['points']) for r in ROADS if not r.get('link')
             and r['kind']!='track' and r.get('access')!='walk']
    ends={}
    for ramp in DATA['approaches']:
        flat=LineString([p[:2] for p in ramp['points'][:2]])
        hits=[p for line in streets for p in get_parts(line.intersection(flat)) if p.geom_type=='Point']
        assert len(hits)==1,(ramp['id'],'expected one riverside junction',hits)
        ends[ramp['id']]=[hits[0].x,hits[0].y]
    return {i:[ends[i+'W'],ends[i+'E']] for i in MOTOR}

def slope_masks():
    # Exclude the sloping portion from pavement stitching and driveway
    # shortcuts. Keep both feet and the riverside T junctions available.
    masks=[]
    for a in DATA['approaches']:
        (_,y,_),(x,_,_),(u,_,_)=a['points']
        masks.append(box(min(x,u)+.001,y-a['width']/2,max(x,u)-.001,y+a['width']/2))
    return union_all(masks)

def frontage_walks():
    # Model pedestrian access along the clear strip beside each slope.
    # The strip is not a street: drivers walk to a ground-level access
    # point at the bank road or the foot, never onto the ramp mid-slope.
    walks=[]
    banks=lower_ends()
    for a in DATA['approaches']:
        x,y,_=a['points'][-1]
        u=banks[a['bridge']][0 if a['id'].endswith('W') else 1][0]
        for sign in [-1,1]:
            v=y+sign*(a['width']/2+.5)
            points=[(x,y),(x,v),(u,v),(u,y)]
            line=LineString(points)
            assert line.disjoint(WATER) and all(line.disjoint(q) for q in FOOT.values()),a['id']
            walks.append((a['id'],points))
    return walks

def road_bridges():
    result=[]
    ends=lower_ends()
    for i,(xyz,length) in upper_links().items():
        b=MOTOR[i]
        links=[r for r in ROADS if r.get('link')==i]
        assert len(links)>=3 and all(r['lanes']==b['approachLanes']==4 for r in links),i
        assert b['lanes']==b['lanesPerDeck']==4 and b['levels']==2 and b['totalLanes']==8,i
        result.append(dict(id=i,levels=b['levels'],lanesPerDeck=b['lanesPerDeck'],
                           totalLanes=b['totalLanes'],approachLanes=b['approachLanes'],
                           upperConnected=True,upperLanes={a['id'][-1]:a['lanes'] for a in DATA['approaches']
                                                          if a['bridge']==i},
                           lowerEnds=ends[i],upperLengthM=round(length*METRES,3),
                           upperEnds=[xyz[0][:2],xyz[-1][:2]]))
    return result

def crossing_at(y):
    return next((i for i,b in MOTOR.items() if abs(y-b['y'])<.1),'T3')

def key(p):return (round(p[0],3),round(p[1],3))

def paths(walk):
    masks=slope_masks()
    upper=upper_links()
    streets=[]
    for b in ROADS:
        if b['kind']=='track' or (not walk and b.get('access')=='walk'):continue
        line=LineString(b['points'])
        if b.get('link') in upper:
            xyz,_=upper[b['link']]
            # Retain just the outside ground approaches. Motor crossings
            # are introduced separately after noding the planar network.
            line=line.difference(LineString([xyz[0][:2],xyz[-1][:2]]))
        else:
            line=line.difference(masks)
        streets.extend(s for s in get_parts(line) if s.geom_type=='LineString' and s.length>.001)
    # Several small lots join at the curb rather than the road centre. Bridge
    # these sub-width endpoint gaps before noding; never connect across water.
    tree=STRtree(streets)
    joins=[]
    split=defaultdict(list)
    for j,line in enumerate(streets):
        for xy in [line.coords[0],line.coords[-1]]:
            end=Point(xy)
            for k in tree.query(end.buffer(1.75)):
                if k==j:continue
                y=streets[k].interpolate(streets[k].project(end))
                if 1e-5<end.distance(y)<1.75:
                    link=LineString([xy,y.coords[0]])
                    if link.disjoint(WATER) and link.disjoint(masks):
                        joins.append(link)
                        split[k].append((streets[k].project(y),y.coords[0]))
    # A projected endpoint can miss the receiving segment by a floating
    # point ulp. Insert the very same point there before planar noding.
    for k,extra in split.items():
        coords=list(streets[k].coords)
        marks=[(0,coords[0])]
        for a,b in pairwise(coords):marks.append((marks[-1][0]+math.dist(a,b),b))
        streets[k]=LineString([xy for _,xy in sorted(marks+extra)])
    if walk:
        streets.extend(part for t in TRAILS for part in get_parts(LineString(t).difference(masks))
                       if part.geom_type=='LineString' and part.length>.001)
        streets.extend(LineString(t) for _,t in frontage_walks())
        streets.extend(LineString(ends) for ends in lower_ends().values())
    # Treat confirmed crossings of the rail alignment by public streets as
    # controlled crossings. T6 itself is never a car, walk or bus shortcut.
    result=[]
    for row in get_parts(union_all(streets+joins)):
        result.extend((a,b) for a,b in zip(row.coords,row.coords[1:]) if key(a)!=key(b))
    return result

def graph(walk):
    segs=paths(walk)
    masks=slope_masks()
    cuts=[[(0,a),(1,b)]for a,b in segs]
    walls=list(FOOT.values())
    ids=list(FOOT)
    tree=STRtree(walls)
    ports={}
    access={}
    frontages=[] if walk else frontage_walks()
    def anchor(i,x,y,own=None):
        options=[]
        for k,((x0,y0),(x1,y1)) in enumerate(segs):
            dx=x1-x0;dy=y1-y0
            t=max(0,min(1,((x-x0)*dx+(y-y0)*dy)/(dx*dx+dy*dy)))
            q=(x0+t*dx,y0+t*dy)
            options.append((math.hypot(q[0]-x,q[1]-y),k,t,q,[]))
        if own:
            for name,(foot,a,b,bank) in frontages:
                if not min(a[0],b[0])<=x<=max(a[0],b[0]) or abs(y-a[1])>40:continue
                for end,corner,tag in [(foot,a,name),(bank,b,name+'Bank')]:
                    via=[(x,a[1]),corner]
                    length=LineString([(x,y),*via,end]).length
                    options.append((length,-1,0,ports[tag][0],via))
        for length,k,t,q,via in sorted(options):
            if length>.0001:
                l=LineString([(x,y),*via,q])
                if l.intersects(WATER) or l.intersects(masks) or any(ids[j]!=own for j in tree.query(l,predicate='intersects')):continue
            if via:access[i]=via
            else:cuts[k].append((t,q))
            ports[i]=(key(q),length,(x,y))
            return
        raise ValueError('No safe access stub for '+i)
    if walk:
        for k,(_,x,y) in STATIONS.items():anchor('@'+k,x,y)
    else:
        anchor('GateN',205.33,0)
        anchor('GateE',760,267)
        upper=upper_links()
        lower=lower_ends()
        for i,(xyz,_) in upper.items():
            for side,pt in [('W',xyz[0]),('E',xyz[-1])]:
                name=i+side
                anchor(name,*pt[:2])
                assert ports[name][1]<.02,(name,'ramp must meet ground centreline',ports[name])
            for side,pt in zip('WE',lower[i]):
                anchor(i+side+'Bank',*pt)
                assert ports[i+side+'Bank'][1]<.001
    for b in HOMES+[PARTS[i] for i in DESTS]:
        anchor(b['id'],b['x'],b['y'],b.get('row',b['id']))
    for b in BAYS:anchor(b['id'],b['x'],b['y'])
    adj=defaultdict(dict)
    for pts in cuts:
        keys=[key(p)for t,p in sorted(pts)]
        for a,b in zip(keys,keys[1:]):
            if a==b:continue
            crossing=''
            if min(a[0],b[0])<SEAM<=max(a[0],b[0]):
                y=(a[1]+b[1])/2
                crossing=crossing_at(y)
                # All motor crossings must be explicit edges below. A
                # projected surface must never survive as a third crossing.
                assert walk,(a,b,crossing)
            length=math.dist(a,b)
            adj[a][b]=(length,crossing)
            adj[b][a]=(length,crossing)
    elevated={}
    if not walk:
        for i,(xyz,length) in upper.items():
            a,b=(ports[i+s][0] for s in 'WE')
            assert adj[a] and adj[b] and b not in adj[a],i
            adj[a][b]=adj[b][a]=(length,i)
            elevated[a,b]=[p[:2] for p in xyz]
            elevated[b,a]=elevated[a,b][::-1]
            west,east=(ports[i+s+'Bank'][0] for s in 'WE')
            assert len({a,b,west,east})==4 and len(adj[west])>=2 and len(adj[east])>=2
            adj[west][east]=adj[east][west]=(math.dist(*lower[i]),i)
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
                delay=0
                if link and not walk:
                    delay=DELAYS['upper' if (u,v) in elevated else 'lower']*CAR_M_PER_MIN/METRES
                cost=d+length+delay
                if cost>=distance.get(v,math.inf):continue
                distance[v]=cost
                after[v]=(u,link)
                heapq.heappush(queue,(cost,v))
        return distance,after
    def route(i,j,closed='',layered=False):
        distance,after=paths_to(j,closed)
        u,stub,source=ports[i]
        target,last,end=ports[j]
        if u not in distance:raise ValueError((i,j,closed,walk,ports[i],ports[j]))
        metres=(stub+last)*METRES
        pts=[source,*access.get(i,[]),u]
        cross=[]
        layer=''
        def simplify(points):
            line=LineString(points)
            return list(line.simplify(.11).coords) if line.length>.001 else [points[0],points[-1]]
        prefix=[]
        while u!=target:
            prev=u
            u,link=after[prev]
            metres+=adj[prev][u][0]*METRES
            if link:
                cross.append(link)
                if not walk:layer='upper' if (prev,u) in elevated else 'lower'
            if (prev,u) in elevated:
                # Keep both ramp feet and all projected profile samples.
                prefix=simplify(pts)[:-1]+elevated[prev,u][:-1]
                pts=[]
            pts.append(u)
        pts.extend([*reversed(access.get(j,[])),end])
        assert len(cross)<=1,(i,j,cross)
        # Display simplification is applied after measuring the full path.
        result=(round(metres,1),cross[0] if cross else '',prefix+simplify(pts))
        if not layered:return result
        access_m=round(((stub if i in access else 0)+(last if j in access else 0))*METRES,1)
        return (*result,layer,access_m) if access_m else (*result,layer)
    return route,ports

def study():
    assert math.isclose(sum(JOBS.values()),1) and math.isclose(sum(SCHOOLS.values()),1)
    walk,walk_ports=graph(True)
    drive,drive_ports=graph(False)
    # Test the actual shortest paths, including the case in which a ramp
    # and a bank road coincide on paper but are vertically separated.
    for b in road_bridges():
        i=b['id']
        for suffix,level in [('', 'upper'),('Bank','lower')]:
            west,east=(i+side+suffix for side in 'WE')
            for start,finish in [(west,east),(east,west)]:
                m,link,_,layer=drive(start,finish,layered=True)
                assert (link,layer)==(i,level),(i,level,link,layer)
                expected=b['upperLengthM'] if layer=='upper' else math.dist(*b['lowerEnds'])*METRES
                assert abs(m-expected)<.06,(i,layer,m,expected)
                assert drive(start,finish,i)[1] in MOTOR.keys()-{i}
        for side in 'WE':
            foot=i+side
            bank=foot+'Bank'
            m,link,_=drive(foot,bank)
            assert not link and m>math.dist(drive_ports[foot][0],drive_ports[bank][0])*METRES+1,foot
    homes=[(b['id'],b['key'],b['units']) for b in HOMES]
    dot={}
    def path_ids(pts):
        return [dot.setdefault((round(x,2),round(y,2)),len(dot))for x,y in pts]
    def encode(r):
        distance,link,pts,*layer=r
        return [distance,link,path_ids(pts),*layer]
    legs=[]
    upper=upper_links()
    masks=slope_masks()
    # Check the bus geometry against the printed road axes. For routing,
    # only the complete upper crossing can traverse the masked portion.
    street_axes=union_all([LineString(r['points']) for r in ROADS
                           if r['kind']!='track' and r.get('access')!='walk'])
    bus_corridors=street_axes.buffer(.05)
    for code,(_,x,y) in STATIONS.items():
        assert walk_ports['@'+code][1]<.05 and Point(x,y).disjoint(masks),code
    assert len(BUS)==len(SERVICES)
    for j,(id,order) in enumerate(SERVICES):
        line=LineString(BUS[j])
        assert bus_corridors.covers(line),(id,'off the mapped road axis')
        for a,b in zip(order,order[1:]):
            s,t=[line.project(Point(*STATIONS[i][1:]))for i in [a,b]]
            assert t>s,(id,a,b)
            section=substring(line,s,t)
            crossings=[crossing_at(y+(v-y)*(SEAM-x)/(u-x))
                       for (x,y),(u,v) in pairwise(section.coords)
                       if min(x,u)<SEAM<=max(x,u)]
            assert len(crossings)<=1 and all(k in MOTOR for k in crossings),(id,a,b,crossings)
            bridge=crossings[0] if crossings else ''
            length=t-s
            pts=section.coords
            if bridge:
                xyz,actual=upper[bridge]
                if section.coords[0][0]>SEAM:xyz=xyz[::-1]
                feet=[Point(q[:2]) for q in [xyz[0],xyz[-1]]]
                assert all(section.distance(q)<.001 for q in feet),(id,a,b,'stop on slope')
                start,end=[section.project(q) for q in feet]
                assert abs(end-start-math.dist(xyz[0][:2],xyz[-1][:2]))<.001
                length+=actual-(end-start)
                pts=[*list(substring(section,0,start).coords)[:-1],*[q[:2] for q in xyz],
                     *list(substring(section,end,section.length).coords)[1:]]
            else:
                assert section.disjoint(masks),(id,a,b,'bus cuts across slope')
            legs.append(dict(line=id,start=a,end=b,m=round(length*METRES,1),pts=path_ids(pts),
                             bridge=bridge,layer='upper' if bridge else ''))
    assert sorted((l['line'],l['bridge']) for l in legs if l['bridge'])==[('U1','T2'),('U3','T5')]
    people=[b[0]for b in homes]
    scenarios={}
    for closed in ['',*MOTOR]:
        ped={s:{t:encode(walk(s,t,closed)) for t in DESTS}for s in people}
        car={s:{t:encode(drive(s,BAY.get(t,t),closed,layered=True))for t in DESTS}for s in people+['K1','K2']}
        stops={s:{k:encode(walk(s,'@'+k,closed))for k in STATIONS}for s in people+DESTS}
        for s in people:
            for t in DESTS:
                for r in [ped[s][t],car[s][t]]:
                    assert not closed or r[1]!=closed
                    assert (PARTS[t]['x']<SEAM)!=(walk_ports[s][2][0]<SEAM) or not r[1]
        freight={k:encode(drive(a,b,closed,layered=True))for k,a,b in [
            ('west','GateN','B1'),('east','GateE','M03'),('backup','GateE','B1')]}
        assert not freight['west'][1] and not freight['east'][1]
        assert freight['backup'][1] in MOTOR and freight['backup'][1]!=closed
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
                carMetresPerMinute=CAR_M_PER_MIN,bridgeDelayMin=DELAYS,
                frontageWalks=[pts for _,pts in frontage_walks()],
                roadBridges=road_bridges(),lines=SERVICES,stations=STATIONS,legs=legs,xy=list(dot),paths=scenarios)

if __name__=='__main__':
    (TEMP/'routes.json').write_text(dump(study()),encoding='utf8')
