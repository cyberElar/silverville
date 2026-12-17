"""精细版住宅编号与公交可达性。--root 指定输出目录，--plan 可传候选布局或 lots 数组。"""
import argparse,sys,math,csv,json
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tmp/live-py'))
import shapely as sh
from shapely.geometry import LineString,Point,Polygon,box
import networkx as nx
from math import sin,cos,dist
from grid import network,verify

def inputs(root, candidate=None):
    """试算目录可只放变动的输入，未提供的路网和交通沿用 Live 构建数据。"""
    def read(name):
        path=root/'tmp/live'/name
        if not path.exists():
            path=ROOT/'tmp/live'/name
        return json.loads(path.read_bytes())
    plan=json.loads(candidate.read_bytes()) if candidate else read('plan.json')
    if isinstance(plan,list):
        plan={'lots':plan}
    if 'roads' not in plan:
        plan=read('plan.json') | plan
    motion=plan['motion'] if 'motion' in plan else read('movement.json')
    grid=read('grid.json')
    if grid!=network(plan):
        raise ValueError('grid.json 与现有布局不匹配，请核对 live/grid.py 的输出')
    verify(plan,grid)
    return plan,motion,grid

frame=box(-750,-510,750,615)
def xy(l,u,v):
    c,s,k=cos(l['a']),sin(l['a']),l.get('scale',1.)
    return (l['x']+(u*c+v*s)*k,l['y']+(u*s-v*c)*k)
def tile(x,y):
    assert -750<=x<=750 and -510<=y<=615
    return 'ABC'[max(0,min(2,math.floor((615-y)/375)))]+str(1+max(0,min(2,math.floor((x+750)/500))))
def streets(plan,stops):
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
    def project(x,y):
        dot=Point(x,y)
        i=index.nearest(dot)
        road=sections[i]
        snap=road.interpolate(road.project(dot));gap=road.distance(dot)
        return i,snap,gap
    sources=[]
    same_section={}
    for n,(x,y,*_) in enumerate(stops):
        i,snap,gap=project(x,y)
        same_section.setdefault(i,[]).append((snap,gap))
        sources.append(('stop',n))
        for pos in sections[i].coords:
            graph.add_edge(sources[-1],pos,weight=snap.distance(Point(pos))+gap)
    paths=nx.multi_source_dijkstra_path_length(graph,sources)
    def metres(x,y):
        i,snap,gap=project(x,y)
        values=[paths.get(p,math.inf)+snap.distance(Point(p))+gap for p in sections[i].coords]
        # 两点投影在同一段时无须绕到端点。参见 docs/planning/simulations.md。
        values.extend(gap+snap.distance(stop)+offset for stop,offset in same_section.get(i,()))
        return min(values)
    return metres
def feature_positions(lots,grid):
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
    energy={'E1':'风力发电','E2':'太阳能光伏','E3':'微型核电','E4':'天然气热电联产'}
    for d in grid['sources']:
        add(d['id'],d['name'],energy[d['id']],(d['x'],d['y']),'energy')
    add('G1','Substation','变电站',(grid['nodes'][0]['x'],grid['nodes'][0]['y']),'energy')
    for i,(en,cn,pt) in enumerate([('Rail station','银溪站',(-175,247)),('Bus bridge','跨河公交桥',(52,110)),('Footbridges','步行与骑行桥',(26,-45)),('Riverside path','滨河步道',(-119,-81))]):
        add('T'+str(i+1),en,cn,pt,'travel')
    return label,dict(site=SITE,pitch=PITCH,court=COURT)
def calculate(plan,motion,grid):
    lots=plan['lots']
    access=streets(plan,motion['stops'])
    # 858b7b4 的 Live study.homes，已与 348 号纸样 source 逐项核对。
    # 合并页按行关联公交数据。搬迁跨图格时也要保持 D、R、A 各组原编号顺序。
    addresses=json.loads((ROOT/'live/riverfront/addresses.json').read_bytes())
    groups=[('detached','D',1,200),('row','R',1,100),('apartment','A',50,6)]
    types={name for name,*_ in groups}
    selected={i for i,l in enumerate(lots) if l['type'] in types}
    if len(addresses)!=306 or len(selected)!=306 or set(addresses.values())!=selected:
        raise ValueError('住宅地块与原 306 个地址索引不符')
    homes=[]
    raw=[]
    for name,code,dwellings,qty in groups:
        for n in range(1,qty+1):
            id=code+str(n).zfill(2 if code=='A' else 3)
            idx=addresses[id]
            l=lots[idx]
            if l['type']!=name or l.get('units',dwellings)!=dwellings:
                raise ValueError(f'{id} 对应的 lots[{idx}] 用途或户数已改变')
            x,y=l['x'],l['y']
            assert frame.contains(Polygon([xy(l,u*l['w']/2,v*l['d']/2)for u,v in [(-1,-1),(-1,1),(1,1),(1,-1)]]))
            metres=access(x,y)
            assert math.isfinite(metres), (id,metres,x,y)
            raw.append(metres)
            # 若四舍五入恰好把阈值外的住宅算入覆盖，保留原精度供图例比较。
            value=round(metres,2)
            if value in (300,380,400,500) and metres>value:
                value=metres
            homes.append(dict(id=id,index=idx,tile=tile(x,y),units=dwellings,access=value))
    total=sum(v['units'] for v in homes)
    assert total==600
    markers,park=feature_positions(lots,grid)
    study={'homes':homes,'sites':markers,'park':park,'grid':grid,'stats':{
        'total':total,'access400':sum(h['units']for h in homes if h['access']<=400),
        'access500':sum(h['units']for h in homes if h['access']<=500),
        'mean':round(math.fsum(h['units']*m for h,m in zip(homes,raw))/total,1),
        'max':round(max(raw),1)}}
    return study,raw

@contextmanager
def output(path,encoding='utf-8'):
    """用新文件替换，避免候选目录里的硬链接写穿到正式交付物。"""
    path.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        temp=Path(folder)/path.name
        with temp.open('w',encoding=encoding,newline='') as f:
            yield f
        temp.replace(path)

def compute(root=ROOT,candidate=None):
    plan,motion,grid=inputs(root,candidate)
    study,_=calculate(plan,motion,grid)
    with output(root/'tmp/live/study.json') as f:
        json.dump(study,f,ensure_ascii=False,separators=(',',':'))
    with output(root/'output/live/Silverville-Housing.csv','utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['ID','Type','Units','Sheet','Centre X from left (mm)','Centre Y from top (mm)','Lot width (mm)','Lot depth (mm)','Angle counterclockwise (deg)','Model route to bus stop (m)'])
        for entry in study['homes']:
            l=plan['lots'][entry['index']]
            w.writerow([entry['id'],l['type'],entry['units'],entry['tile'],round((l['x']+750)*.4,2),round((615-l['y'])*.4,2),round(l['w']*.4,2),round(l['d']*.4,2),round(l['a']*180/math.pi,1),entry['access']])
    print(study['stats'],len(study['sites']),'map labels')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--plan',type=Path)
    args=parser.parse_args()
    compute(args.root,args.plan)
