"""Audit the classroom subset against the trajectories and produce common label data."""
import sys,math,os,csv,json,collections
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tmp/live-py'))
import shapely as sh
from shapely.geometry import LineString,Point,Polygon,box
import networkx as nx
from math import sin,cos,hypot,dist
from grid import verify
folder=root/'tmp/live'
read=lambda name: json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
plan=read('plan');lots=plan['lots'];motion=read('movement');grid=read('grid')
verify(plan,grid)
frame=box(-750,-510,750,615)
def xy(l,u,v):
    c,s,k=cos(l['a']),sin(l['a']),l.get('scale',1.)
    return (l['x']+(u*c+v*s)*k,l['y']+(u*s-v*c)*k)
def tile(x,y):
    assert -750<=x<=750 and -510<=y<=615
    return 'ABC'[max(0,min(2,math.floor((615-y)/375)))]+str(1+max(0,min(2,math.floor((x+750)/500))))
def streets():
    # Model access = site centre to street + shortest route along the pedestrian
    # street graph + stop offset. No assumed walking speed or demographic weights.
    lines=[LineString(l['points']) for l in plan['roads']]
    lines+=list(map(LineString,plan['riverside']))+[LineString(plan['walkEnds']),LineString(plan['walkway'])]
    def stretch(line):
        p=list(line.coords)
        for a,b in [(0,1),(-1,-2)]:
            x,y=p[a];u,v=p[b];f=.45/dist(p[a],p[b]);p[a]=(x+f*(x-u),y+f*(y-v))
        return LineString(p)
    net=sh.node(sh.MultiLineString([stretch(l) for l in lines]))
    graph=nx.Graph();sections=[]
    for line in sh.get_parts(net):
        for p,q in zip(line.coords,list(line.coords)[1:]):
            if dist(p,q)>.00001: graph.add_edge(p,q,weight=dist(p,q));sections.append(LineString([p,q]))
    index=sh.STRtree(sections)
    def tie(node,x,y):
        dot=Point(x,y)
        road=sections[index.nearest(dot)]
        snap=road.interpolate(road.project(dot));gap=road.distance(dot)
        for pos in road.coords:graph.add_edge(node,pos,weight=snap.distance(Point(pos))+gap)
        return road,snap,gap
    sources=[]
    for i,(x,y,*_) in enumerate(motion['stops']):
        sources.append(('stop',i))
        tie(sources[-1],x,y)
    paths=nx.multi_source_dijkstra_path_length(graph,sources)
    def metres(x,y):
        road,snap,gap=tie('home',x,y)
        values=[paths.get(p,math.inf)+snap.distance(Point(p))+gap for p in road.coords]
        return min(values)
    return metres
def feature_positions():
    from park import SITE,PITCH,COURT
    label=[]
    def add(id,name,cn,coords,kind):
        x,y=coords[:2]
        label.append(dict(id=id,en=name,cn=cn,x=round(x,2),y=round(y,2),tile=tile(x,y),kind=kind))
    for id,k,en,cn,u,v in [
        ('C1',2,'City hall','市政厅',0,-13),('C2',2,'Courthouse','法院',-29,-6),
        ('C3',2,'Jail','监狱',29,-11),('C4',3,'Hospital','综合医院',0,0),
        ('B1',1,'Shopping district','社区商场与市集',0,0),('B2',0,'Office park','办公园区',0,0),('B3',7,'Industry','工业区',-17,19),
        ('S1',4,'Elementary school','小学',-20,-14),('S2',4,'Middle school','初中',21,-16),('S3',5,'High school','高中',-6,-23)]:
        add(id,en,cn,xy(lots[k],u,v),'services')
    for id,en,cn,p in [('P1','Island park','河心自然公园',(-24,-37)),('P2','Ball fields','社区球场',SITE),
                        ('P3','Silver Creek','银溪天然河道',(-88,-167))]:add(id,en,cn,p,'nature')
    for i,d in enumerate(grid['sources']):
        add(d['id'],d['name'],['风力发电','太阳能光伏','生物质沼气','天然气热电联产'][i],(d['x'],d['y']),'energy')
    add('G1','Substation','变电站',(grid['nodes'][0]['x'],grid['nodes'][0]['y']),'energy')
    for i,(en,cn,pt) in enumerate([('Rail station','银溪站',(-175,247)),('Bus bridge','跨河公交桥',(52,110)),('Footbridges','步行与骑行桥',(26,-45)),('Riverside path','滨河步道',(-119,-81))]):
        add('T'+str(i+1),en,cn,pt,'travel')
    return label,dict(site=SITE,pitch=PITCH,court=COURT)
def compute():
    access=streets()
    selected=collections.defaultdict(list)
    for i,l in enumerate(lots):
        if l['type'] in ('detached','row','apartment'):selected[l['type']].append((i,l))
    homes=[];seen=set()
    for name,code,dwellings,qty in [('detached','D',1,200),('row','R',1,100),('apartment','A',50,6)]:
        entries=selected[name];assert len(entries)==qty
        for n,(idx,l) in enumerate(sorted(entries,key=lambda item:(tile(item[1]['x'],item[1]['y']),-item[1]['y'],item[1]['x'])),1):
            x,y=l['x'],l['y']
            id=code+str(n).zfill(2 if code=='A' else 3)
            assert id not in seen;seen.add(id)
            assert frame.contains(Polygon([xy(l,u*l['w']/2,v*l['d']/2)for u,v in [(-1,-1),(-1,1),(1,1),(1,-1)]]))
            metres=access(x,y)
            assert math.isfinite(metres), (id,metres,x,y)
            homes.append(dict(id=id,index=idx,tile=tile(x,y),units=dwellings,access=round(metres,2)))
    total=sum(v['units'] for v in homes)
    assert total==600
    markers,park=feature_positions()
    study={'homes':homes,'sites':markers,'park':park,'grid':grid,'stats':{
        'total':total,'access400':sum(h['units']for h in homes if h['access']<=400),
        'access500':sum(h['units']for h in homes if h['access']<=500),
        'mean':round(sum(h['units']*h['access']for h in homes)/total,1),
        'max':round(max(h['access']for h in homes),1)}}
    (folder/'study.json').write_text(json.dumps(study,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    print(study['stats'],len(markers),'map labels')
    with (root/'output/live/Silverville-Housing.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['ID','Type','Units','Sheet','Centre X from left (mm)','Centre Y from top (mm)','Lot width (mm)','Lot depth (mm)','Angle counterclockwise (deg)','Model route to bus stop (m)'])
        for entry in homes:
            l=lots[entry['index']]
            w.writerow([entry['id'],l['type'],entry['units'],entry['tile'],round((l['x']+750)*.4,2),round((615-l['y'])*.4,2),round(l['w']*.4,2),round(l['d']*.4,2),round(l['a']*180/math.pi,1),entry['access']])
if __name__=='__main__':compute()
