"""Road-based and continuous-pavement routing; no implicit river crossings."""
from paths import *
from shapely.ops import nearest_points
from functools import cache
from math import isfinite
from base64 import b64encode
import hashlib
import csv

ROAD_NEAR=.16
def route_road(i,origin):
    l=ROADS[i][0]
    p=origin if isinstance(origin,Point)else Point(origin)
    return nearest_points(l,p)[0]


class Driving(Graph):
    """At grade, use the measured host-street bends around the four ramp toes."""
    def __init__(self):
        super().__init__()
        self.roads=[(roadcheck.alternate(l,i,GATES),w,s,i)for l,w,s,i in PATHS]
        self.marks=defaultdict(dict);self.access={}
        self.bad=[];self.spurs={}
        for i,(l,w,sw,n)in enumerate(self.roads):
            self.put(i,Point(l.coords[0]));self.put(i,Point(l.coords[-1]))
            for j,(other,u,h,z)in enumerate(self.roads[:i]):
                if z==n:continue
                for p,d in network.junctions._hits(l,other):
                    if WET.intersects(p):continue
                    a=self.put(i,p);b=self.put(j,p)
                    assert dist(self.nodes[a],self.nodes[b])<.24
                    self.link(a,b,'join')
        # Avoid routes that imply driving through a landing, a shelter or a house.
        block=sh.union_all([walls().buffer(.055),BUILDINGS.buffer(-.015),WET])
        sh.prepare(block)
        for k in [*RES,'B1','T1','C3','S1','S2','S3','C1','M04','E3']:
            p=at_door(k)
            for _,ix in sorted((l.distance(p),ix)for ix,(l,w,sw,n)in enumerate(self.roads)):
                l=self.roads[ix][0]
                q=nearest_points(l,p)[0]
                leg=LineString([p,q])
                if not block.intersects(leg):break
            else:raise ValueError(('Unclear vehicle pickup',k))
            self.spurs[k]=leg;self.point(k,p,self.put(ix,q),leg)
        # Separately measured vehicle courts avoid drawing a straight route
        # through the pedestrian entrance. Both loop ends are legal connections.
        for k,n in [('W1',10),('C4',28)]:
            route=public_space()[1][k]
            aim=Point(PINS['W1'if k=='W1'else'H+'])
            t=route.project(aim);p=route.interpolate(t)
            it=self.node(p);self.anchors[k]=it;self.entries[k]=p
            for end in [0.,route.length]:
                leg=substring(route,t,end)
                ix=self.find(n,leg.coords[-1])
                b=self.put(ix,Point(leg.coords[-1]))
                self.link(it,b,'court',chain(leg,self.nodes[b]))
        # West-side handover on Market Street, kept separate from the on-map hospital.
        idx=self.find(4,(24,400))
        outside=self.roads[idx][0].coords[-1]
        self.anchors['XW']=self.put(idx,Point(outside))
        self.entries['XW']=Point(outside)
        for code in ['T2','T5']:
            gates={g['key'][-1]:g for g in GATES if g['key'].startswith(code)}
            ends=[];curves=[]
            for side in ['W','E']:
                h=gates[side]
                ix=self.find(h['road'],h['origin'])
                ends.append(self.put(ix,Point(h['origin'])))
                curves.append([xy(*original.pt(*s[:2]))for s in original.ARMS[code+side]['sections']])
            path=LineString([self.nodes[ends[0]],*curves[0][::-1],*curves[1],self.nodes[ends[1]]])
            self.link(*ends,code+'U',path)
        for ix,(path,w,sw,n)in enumerate(self.roads):
            marks=sorted(self.marks[ix].items())
            for (a,i),(b,j)in zip(marks,marks[1:]):
                segment=substring(path,a,b)
                tag=f'r{n}'
                if segment.intersection(WET).length>1:
                    assert n in (2,3)
                    tag='T2L'if n==2 else'T5L'
                self.link(i,j,tag,segment)
        for i,n in enumerate(network.streets()[0]['nodes']):
            p=Point(xy(n['x'],n['y']))
            if n['ramps']:continue
            d,j=min((p.distance(Point(self.nodes[v])),v)for a,b,w,g,pt in self.edges if g=='join'for v in [a,b])
            assert d<.25,(i,d)
        print('Vehicle graph',len(self.nodes),'nodes',len(self.edges),'links')
    def put(self,ix,p):
        l=self.roads[ix][0]
        a=round(l.project(p),7)
        if a not in self.marks[ix]:self.marks[ix][a]=self.node(l.interpolate(a))
        return self.marks[ix][a]
    def find(self,n,q):
        return min((l.distance(Point(q)),i) for i,(l,w,sw,r) in enumerate(self.roads)if r==n)[1]


def metric(costs):
    allvalues=[d for k,d in costs.items()if k in RES for _ in range(RES[k])]
    assert len(allvalues)==600
    ar=[d for d in allvalues if isfinite(d)]
    return dict(reachable=len(ar),within400=sum(d<=400 for d in ar),within800=sum(d<=800 for d in ar),
                mean=round(sum(ar)/len(ar),1)if ar else None,longest=round(max(ar),1)if ar else None)

def crossed(g,tag,l):
    """Find only zebra lines crossed by the route on the asphalt, not curb touches."""
    if tag=='car':return []
    a=street_art()[2]
    portion=l.intersection(a.buffer(-.12))
    ids=[]
    for z,(line,r)in ZEBRA.items():
        t=portion.intersection(line.buffer(.82)).length
        if t>1.35:ids.append((l.project(line.centroid),z.split('.')[0]))
    return [j for _,j in sorted(ids)]

def contains_bridge(name):
    return name in ('T2','T3','T5','T2L','T2U','T5L','T5U')

def trip(graph,mode,start,end,off=()):
    legs,pred=graph.solve(end,off)
    l,reach,t=graph.route(start,pred)
    if l is None:return dict(origin=start,end=end,off=off,meters=None,path=[],via=[],crossings=[])
    assert abs(legs[start]-l.length*1.6)<.002
    return dict(origin=start,end=reach,off=off,mode=mode,meters=round(legs[start],1),path=record(l),via=t,crossings=crossed(graph,mode,l))


def service_map():
    # All V stops are flat waiting pads rather than additional shelter models.
    paths={}
    for tag,i in [('6A',2),('6B',4),('6E',5)]:
        line=ROADS[i][0]
        keys=[k for k,v in BAYS.items()if v['i']==i]
        a,b=min(v['s'] for v in BAYS.values()if v['i']==i),max(v['s'] for v in BAYS.values()if v['i']==i)
        if i==5:
            p=network.streets()[0]['nodes'][6]
            end=Point(xy(p['x'],p['y']))
            b=line.project(end)
            t=ROADS[2][0]
            lead=substring(t,t.project(end),max(BAYS[k]['s']for k in ['U05','U10']))
            branch=chain(substring(line,a,b),lead)
        else:branch=substring(line,a,b)
        paths[tag]=record(branch)
    return paths


def run():
    walking=Walking();drive=Driving()
    assert not walking.failures
    assert not walking.area.difference(corridors()[0].buffer(-.38125)).area
    assert len(RES)==306 and sum(RES.values())==600
    groups={'E':count(k for k in RES if bank(k)=='E'),'W':count(k for k in RES if bank(k)=='W')}
    assert groups=={'E':242,'W':358}
    routes={};stat={};values={}
    def test(key,g,dest,closed=()):
        values[key]=g.solve(dest,closed)[0]
        stat[key]=metric(values[key])
        print(key,stat[key])
    for k,off in [('open',()),('north',('T2',)),('south',('T5',)),('both',('T2','T5'))]:
        test(k,drive,'C4',off)
        if k!='open':
            good=[r for r in RES if values[k][r]<inf]
            stat[k]['detours']=count(r for r in good if values[k][r]-values['open'][r]>.05)
            stat[k]['over300']=count(r for r in good if values[k][r]-values['open'][r]>=300)
    for k,target in [('W1','W1'),('response',('W1','C4')),('handover','XW')]:test(k,drive,target,('T2','T5'))
    assert stat['both']['reachable']==242 and stat['W1']['reachable']==358 and stat['response']['reachable']==600
    assert all((values['W1'][k]==inf)==(bank(k)=='E')for k in RES)
    for target in ['S1','S2','S3','B1','T1','C4','P1','P2','Q1','W2','E5']:
        test('walk-'+target,walking,target)
        assert stat['walk-'+target]['reachable']==600
    for target in ['S1','B1','S3']:
        test('noIsland-'+target,walking,target,('T3',))
    for k in ['W2','E5']:
        test('local-'+k,walking,k,('T2','T5','T3'))
    test('assembly',walking,('E5','W2'),('T2','T5','T3'))
    assert stat['assembly']['reachable']==600 and stat['local-W2']['reachable']==358 and stat['local-E5']['reachable']==242
    shelters=[k for k in BAYS if k.startswith('U')]
    west=[k for k in shelters if BAYS[k]['i']==4]
    # 6E turns at J007. U04 lies southwest of the turn and is only on 6A.
    east=['U05','U09','U10']+[k for k in BAYS if k.startswith('V')]
    test('shelters',walking,shelters)
    test('withShuttle',walking,list(BAYS))
    test('localTransit',walking,west+east,('T2','T5','T3'))
    test('shops',walking,['B1','M04'],('T3',))
    for k,g,orig,dest,off in [('C4',drive,'A02','C4',()),('C4b',drive,'A02','C4',('T2',)),
        ('C4c',drive,'A02','C4',('T2','T5')),('W1',drive,'A02','W1',('T2','T5')),
        ('transfer',drive,'W1','XW',('T2','T5')),('S1',walking,'A03','S1',()),('S1b',walking,'A03','S1',('T3',)),
        ('west',walking,'A02','W2',('T2','T5','T3')),('east',walking,'A03','E5',('T2','T5','T3')),
        ('C4bus',walking,'C4',list(BAYS),()),('S3bus',walking,'S3',list(BAYS),()),
        ('C4old',walking,'C4',shelters,()),('S3old',walking,'S3',shelters,())]:
        routes[k]=trip(g,'car'if g==drive else'walk',orig,dest,off)
        print(k,routes[k]['meters'],routes[k]['via'],routes[k]['crossings'])
    assert 'T3'in routes['S1']['via']and 'T3'not in routes['S1b']['via']
    assert routes['C4c']['meters']is None and 'T5'in routes['C4b']['via'][0]
    # One row per home address. Empty means unreachable in the clipped street graph.
    header={'open':'日常至医院_车','north':'封T2至医院_车','south':'封T5至医院_车','both':'双车桥封闭至医院_车',
        'W1':'双车桥封闭至W1_车','response':'同岸急救点或医院_车','handover':'西岸出图交接_车',
        'assembly':'同岸集合候选点_步','shelters':'最近20亭_步','withShuttle':'含6E_步','localTransit':'全断保留6B和6E_步','shops':'关岛就近取货_步'}
    table=[['门牌','户数','岸','分板','50m观察带']+[header.get(k,k.replace('walk-','步行至').replace('local-','全断至').replace('noIsland-','关岛至'))+'_m'for k in values]]
    watch=[]
    for k in sorted(RES):
        inside=original.rect(ADDR[k]).distance(WATER)*1.6<=50
        if inside:watch.append(k)
        table.append([k,RES[k],'东'if bank(k)=='E'else'西',ADDR[k]['side'],'是'if inside else'否']+
                 [round(v[k],1)if isfinite(v[k])else''for v in values.values()])
    (PLAN/'Journeys.csv').write_bytes(csvbytes(table))
    report=dict(stats=stat,cases=routes,sides=groups,homes=600,addresses=306,watch50=count(watch),graphUnit='metre',
      clearanceScreenM=1.22,observable=sorted(watch),walkTriangles=len(walking.tris),entryBlocked=walking.failures,
      transit=service_map(),stops={k:roundxy(p)for k,p in STOPS.items()})
    write(PLAN/'Mobility.json',report)
    data=dict(walk=walking.serial(),car=drive.serial(),homes=RES,
              side={k:bank(k)for k in RES},stats=stat,
              transit=service_map(),stops=report['stops'],watch=sorted(watch),paper=BOARD_DIM,
              zebra={k:record(l) for k,(l,i) in ZEBRA.items()},
              nodes={f'J{i+1:03}':roundxy(xy(n['x'],n['y']))for i,n in enumerate(network.streets()[0]['nodes'])})
    data['sites']={k:[ADDR[k]['x'],ADDR[k]['y']]for k in RES}
    data['structures']={k:record(l)for k,l in lanes()}
    for k in BRIDGE_SLIDE:
        data['structures'][k]=[roundxy(greenway()[v][k]) for v in ['shores','tips']]
    for code in ARMS:data['structures'][code]=[roundxy(xy(*original.pt(*s[:2])))for s in original.ARMS[code]['sections']]
    data['labels']={k:roundxy(LineString(data['structures'][k]).centroid)for k in ['T2','T5']}
    data['labels']['T3']=roundxy(greenway()['inner'].centroid)
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    (TMP/'routing.json').write_text(payload,encoding='utf8')
    raw=(HERE/'travel.html').read_text(encoding='utf8')
    html=raw.replace('__ROUTING__',payload).replace('__GROUND__',b64encode((MAP/'Ground.png').read_bytes()).decode('ascii'))
    (PLAN/'Mobility.html').write_text(html,encoding='utf8')
    print('Validated 306 addresses,',len(values),'trials, watch strip',count(watch))

BOARD_DIM=[760,570]
if __name__=='__main__':run()
