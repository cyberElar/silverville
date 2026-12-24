"""Separate sidewalk and road graphs on the assembled 1:1600 model.

A walking connection only exists on a sidewalk, an illustrated public path,
a marked crossing or a signed deck. Private approaches are measured to the
visible pavement from the door and charged separately. Coordinates in mm.
"""
from connections import *
from collections import defaultdict
import heapq
from shapely.ops import substring
from shapely import constrained_delaunay_triangles,STRtree
import roadcheck
from manufacture import csvbytes
from fabricate import write,read
from math import inf

PLAN=OUT/'Planning'
PLAN.mkdir(exist_ok=True)
RES={k:q['units']for k,q in ADDR.items()if q.get('units',0)}
SIDES={('E'if g.centroid.y<270 else'W'):g for g in sh.get_parts(FRAME-WATER)}
def bank(k):
    p=k if isinstance(k,Point)else Point(ADDR[k]['x'],ADDR[k]['y'])
    return min(SIDES,key=lambda side:SIDES[side].distance(p))
def count(keys):return sum(RES[k]for k in keys)
def coord(p):return p.coords[0]if hasattr(p,'coords')else p
def dist(a,b):return math.dist(coord(a),coord(b))*1.6
def roundxy(a):return [round(float(z),4)for z in coord(a)]
def snaplo(g):return sh.set_precision(g,.001)
def record(g):return [roundxy(z)for z in g.coords]

STOPS={k:b['center']for k,b in BAYS.items()}
GATES=list(network.portals(network.streets()[0]))
ZEBRA={f'J{i+1:03}.{j+1}':(LineString(road_ends(a,.89)),a['road'])for i,n in enumerate(network.streets()[0]['nodes'])for j,a in enumerate(n['arms'])if a['crossing']}
assert len(ZEBRA)==235
@lru_cache(None)
def walls():
    _,support,_=roadcheck.physical(False)
    return sh.union_all([*support.values(),*FOOT.values(),*[q['ground']for q in BAYS.values()],pads()['Q1'],
         *[pads()[k] for k in JOIN_IDS[1:]],*[geometry(k)for k in BYPIERS]])
BYPIERS=['T'+z+'P'+str(i)for i in range(1,5)for z in ['2','5']]

def lanes():
    gate=network.streets()[0]
    for n,r,k,n2 in [(1,2,'T2',2),(3,3,'T5',4)]:
        a,b=(Point(xy(gate['nodes'][i-1]['x'],gate['nodes'][i-1]['y']))for i in [n,n2])
        line=ROADS[r][0]
        route=substring(line,line.project(a)+4.,line.project(b)-4.)
        yield k,route

@lru_cache(None)
def corridors():
    _,edge,pave=street_art()
    a=edge.difference(pave)
    g=greenway()
    links=public_space()[0]
    # Drawn curb to curb pedestrian crossings and existing river paths. Stop
    # all unmarked crossings of the road surface, including near portal toes.
    walkway=sh.union_all([l.buffer(.81,quad_segs=5) for l in [g['T4'],g['T4E'],g['park'],*g['links'].values(),*links.values()]])
    grade=sh.union_all([a,walkway.difference(pave)]).difference(WET)
    bars=sh.union_all([t.buffer(.796,quad_segs=4)for t,r in ZEBRA.values()])
    # Where there is no separate model sidewalk on a lower deck, pedestrian
    # travel requires a supervised phase with motor traffic held. The line
    # is a controlled walking reservation within the deck, not another lane.
    open_spans={k:l.buffer(.92,quad_segs=4)for k,l in lanes()}
    open_spans['T3']=over_island().buffer(.83,quad_segs=4)
    obstacles=sh.union_all([walls(),BUILDINGS])
    full=sh.union_all([grade,bars,*open_spans.values()]).intersection(FRAME).difference(obstacles)
    # A 1.22 m-wide path is screened by insetting each side by half that width.
    inside=full.buffer(-.41,quad_segs=5).simplify(.014,preserve_topology=True)
    inside=snaplo(inside)
    return full,inside,open_spans

def foot_targets():
    g=greenway();town,drive=public_space()
    keys={k:at_door(k)for k in ADDR}
    keys.update({k:Point(b['line'].interpolate(.5,normalized=True))for k,b in BAYS.items()})
    keys.update({'P1':Point(g['inner'].coords[1]),'Q1':Point(g['links']['Q1'].coords[0]),'P2':Point(town['P2'].coords[-1]),
                 'E5':Point(PINS['E5']),'W1':Point(PINS['W1']),'W2':Point(PINS['W2'])})
    return keys

class Graph:
    def __init__(self):
        self.nodes=[]
        self.edges=[]
        self.adj=defaultdict(list)
        self.anchors={}
        self.entries={}
    def node(self,p):
        self.nodes.append(tuple(coord(p)))
        return len(self.nodes)-1
    def link(self,a,b,tag='',path=None):
        if a==b:return
        if path is None:way=[self.nodes[a],self.nodes[b]]
        else:way=[tuple(x) for x in path.coords]
        d=sum(dist(u,v)for u,v in zip(way,way[1:]))
        assert dist(self.nodes[a],way[0])<.002 and dist(self.nodes[b],way[-1])<.002,(a,b,tag)
        self.edges.append((a,b,d,tag,way))
        ix=len(self.edges)-1
        self.adj[a].append((b,d,tag,ix));self.adj[b].append((a,d,tag,ix))
    def point(self,key,p,n,way):
        self.entries[key]=p
        i=self.node(p)
        self.anchors[key]=i
        self.link(i,n,'entry',way)
    def solve(self,ends,closed=()):
        if isinstance(ends,str):ends=[ends]
        best={};prev={};heap=[]
        for k in ends:
            i=self.anchors[k];best[i]=0.;prev[i]=(None,k)
            heapq.heappush(heap,(0.,i))
        while heap:
            value,i=heapq.heappop(heap)
            if value>best[i]:continue
            for j,d,tag,e in self.adj[i]:
                if tag[:2]in closed:continue
                cost=value+d
                if cost<best.get(j,inf)-1.e-8:
                    best[j]=cost;prev[j]=(i,e)
                    heapq.heappush(heap,(cost,j))
        return {k:best.get(n,inf)for k,n in self.anchors.items()},prev
    def route(self,k,parent):
        node=self.anchors[k]
        if node not in parent:return None,None,[]
        way=[];tags=[]
        while True:
            nxt,f=parent[node]
            if nxt is None:break
            i,j,d,tag,segment=self.edges[f]
            if tag and tag.startswith('T')and tag not in tags:tags.append(tag)
            way+=segment if node==i else segment[::-1]
            node=nxt
        return LineString(way)if len(way)>1 else Point(self.nodes[node]),f,tags
    def serial(self):
        return dict(nodes=[roundxy(t)for t in self.nodes],edges=[[a,b,round(d,5),t,[roundxy(x)for x in pts[1:-1]]]for a,b,d,t,pts in self.edges],anchors=self.anchors)


def entrance(p,space,forbidden):
    # Clip the spur to curb or front door. Never let spurs act as shortcuts
    # through other buildings, traffic lanes or across the river.
    q=nearest_points(p,space)[1]
    if p.distance(q)<.001:return q
    path=LineString([p,q])
    if path.disjoint(forbidden):return q
    box=space.intersection(p.buffer(max(30,path.length+15)))
    candidates=[]
    for part in sh.get_parts(box):
        if part.geom_type!='Polygon':continue
        v=nearest_points(part,p)[0];candidates.append(v)
        candidates.extend(Point(x)for x in part.exterior.coords)
    for t in sorted(candidates,key=p.distance):
        if LineString([p,t]).disjoint(forbidden):return t
    return q


class Walking(Graph):
    def __init__(self):
        super().__init__()
        full,inside,spans=corridors()
        g=max(sh.get_parts(inside),key=lambda s:s.area)
        self.area=g
        sh.prepare(g)
        # Edges shared by triangulated pavement cells become routing nodes.
        tris=sh.get_parts(constrained_delaunay_triangles(g))
        self.tris=tris;self.search=STRtree(tris)
        self.border={};sides=defaultdict(list);self.centers=[]
        probes={k:part.intersection(WET) for k,part in spans.items()}
        for k in probes:sh.prepare(probes[k])
        for j,shape in enumerate(tris):
            vertices=list(shape.exterior.coords)
            self.centers.append(shape.centroid.coords[0])
            for u,v in zip(vertices,vertices[1:]):
                sides[tuple(sorted([u,v]))].append(j)
        self.cells=defaultdict(list)
        for (u,v),hit in sides.items():
            if len(hit)<2:continue
            ix=self.node(((u[0]+v[0])*.5,(u[1]+v[1])*.5))
            for j in hit:self.cells[j].append(ix)
        edge_tags={}
        for i,vs in self.cells.items():
            p=Point(self.centers[i]);tag=next((k for k,t in probes.items()if t.intersects(p)),'')
            for j,b in enumerate(vs):
                for a in vs[:j]:self.link(a,b,tag)
        self.failures=[];self.spurs={}
        forbidden=sh.union_all([BUILDINGS.buffer(-.015),walls().buffer(.395),WET,street_art()[2].buffer(-.012)])
        sh.prepare(forbidden)
        for key,p in foot_targets().items():
            q=entrance(p,g,forbidden)
            dist_to=p.distance(q)
            spur=LineString([p,q])
            if dist_to>.01 and spur.intersects(forbidden):self.failures.append(key)
            self.spurs[key]=spur
            j=int(self.search.nearest(q))
            assert q.distance(tris[j])<.003,(key,q.distance(tris[j]))
            ix=self.node(q)
            for v in self.cells[j]:self.link(ix,v,'')
            self.point(key,p,ix,spur)
        print('Walk mesh',len(tris),'triangles,',len(self.edges),'edges, outside links',self.failures,flush=True)


if __name__=='__main__':
    full,area,spans=corridors()
    print('Areas',[(round(g.area),len(g.interiors))for g in sorted(sh.get_parts(area),key=lambda t:-t.area)[:9]])
    graph=Walking()
    print('max approaches',sorted([(round(l.length,2),k)for k,l in graph.spurs.items()],reverse=True)[:19])
    for dest in ['C4','S1','S2','S3','W1','B1',list(STOPS)]:
        for off in [(),('T3',),('T3','T2','T5')]:
            costs,back=graph.solve(dest,off);l,found,tags=graph.route('A03',back)
            print(found,off,round(costs['A03'],1),round(costs['A02'],1),tags,count(k for k in RES if costs[k]==inf),count(k for k in RES if costs[k]<=400))
