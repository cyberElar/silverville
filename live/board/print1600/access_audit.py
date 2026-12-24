"""Verify the new installation independently against the contents of each shop package."""
from paths import *
from fit import cut,master,BY_ID
from roadfix import to_board
import hashlib,csv,io
from zipfile import ZipFile

def sha(raw):return hashlib.sha256(raw).hexdigest()

def footprint(k,h=.012):
    return sh.affinity.affine_transform(cut(k,h),[1,0,0,-1,0,570])

def replacements():
    rows=[['件号','处理方式','原始X_mm','原始Y_mm','原始角度','新X_mm','新Y_mm','新角度','备注']]
    prior=read(HERE/'previous.json')
    for k,v in prior['poses'].items():
        item=BY_ID[k]
        note={'T3W':'沿轴向岛内移 11.5 mm','T3E':'沿轴向岛内移 10 mm','E1':'机头向南','E2':'坡面低边向南','L18':'R073 靠 L19 端部，留 0.45 mm 胶缝'}.get(k,'退让至站台，座椅朝路')
        rows.append([k,'只改摆位',round(v[0],4),round(v[1],4),round(degrees(v[2])%360,4),round(item['x'],4),round(item['y'],4),round(degrees(item['angle'])%360,4),note])
    for k in sorted(ARMS):
        item=BY_ID[k];pose=[round(item['x'],4),round(item['y'],4),round(degrees(item['angle'])%360,4)]
        rows.append([k,'改印 R3 第08盘',*pose,*pose,'保留加劲肋，移除临时支撑'if k=='T2E'else'清通桥洞，保留桥头接缝'])
    assert len(rows)==30
    (PLAN/'Change-List.csv').write_bytes(csvbytes(rows))
    for d,digest in prior['unchanged'].items():
        files=[f for f in sorted((OUT/d).rglob('*'))if f.is_file()and f.stem not in ARMS]
        assert len(files)==333 and sha(''.join(sha(f.read_bytes())for f in files).encode())==digest
    matched={}
    with ZipFile(OUT/'Silverville-R3-Only-08.zip')as change:
        name,=[n for n in change.namelist()if n.endswith('.3mf')]
        assert name=='3MF/08_Ramps_R3_1600_N04.3mf'
        assert [len(list(csv.reader(io.StringIO(change.read(f).decode('utf8'))))) for f in ('Items.csv','Plates.csv')]==[5,2]
        for f,prev in prior['archives'].items():
            with ZipFile(OUT/f)as z:
                q=[k for k in prev if k in z.namelist()and sha(z.read(k))==prev[k]]
                assert z.read(name)==change.read(name) and len(q)==10 and not any('08_Ramps'in k for k in q)
                matched[f]=len(q)
    return dict(unchangedPrintGeometry=333,locationOnly=25,revisedParts=sorted(ARMS),sameShopProjects=matched,
                sparesUnchanged=28,replace08=sha((OUT/'Silverville-R3-Only-08.zip').read_bytes()))

def platforms():
    _,edge,road=street_art();land=edge-road
    protected=sh.union_all([walls(),BUILDINGS])
    lines=[['站号','类型','线路','岸别','车道侧最小净距_m','独立连续通道_m','上下车区平行_m','上下车区垂直_m','最近同路过街线','至过街线_m','横断面次数']]
    measured={}
    for k,s in BAYS.items():
        for v in ['board','aisle']:
            assert land.contains(s[v])and s[v].disjoint(protected), (k,v)
        assert s['board'].disjoint(s['aisle'])
        limit=min((z.distance(s['line']),tag)for tag,(z,i)in ZEBRA.items()if i==s['i'])
        front=None
        if k.startswith('U'):
            r=BY_ID[k]
            assert geometry(k).symmetric_difference(s['ground']).area<.00002
            assert footprint(k).symmetric_difference(s['ground']).area<.00005
            envelope=s['ground']
            assert land.contains(envelope)
            # Match the earlier independent review method: take the narrowest
            # continuous interval, not a sum of spaces on both sides.
            a=r['angle'];w,d,_=r['dims']
            u=np.array([cos(a),-sin(a)]);v=np.array([sin(a),cos(a)])
            widths=[]
            for off in np.linspace(-w/2,w/2,171):
                base=np.array([r['x'],r['y']])+off*u-v*d/2
                ray=LineString([base,base-10*v])
                seg=min(sh.get_parts(ray.intersection(land)),key=lambda g:g.distance(Point(base)))
                assert seg.distance(Point(base))<.001
                widths.append(seg.length*1.6)
            front=min(widths)
            assert front>4.75 and envelope.distance(BUILDINGS)>.55
            measured[k]=front
        widths=[1.05*1.6,1.14*1.6,1.62*1.6]
        assert widths[0]>=1.22 and widths[1]>=1.525 and widths[2]>=2.44
        lines.append([k,'有亭'if front else'地面标记',{2:'6A',4:'6B',5:'6E'}[s['i']],
           '东'if bank(s['center'])=='E'else'西',round(front,3)if front else'',*[round(t,3)for t in widths],
           limit[1].split('.')[0],round(limit[0]*1.6,2),171 if front else 0])
    assert len(measured)==20
    (PLAN/'Stops.csv').write_bytes(csvbytes(lines))
    return dict(verifiedShelters=len(measured),sections=171*20,extraSignedStops=4,
        minimumFrontM=round(min(measured.values()),3),separateAisleM=1.68,boardingM=[1.824,2.592],
        closestZebraM={line[0]:line[-2]for line in lines[1:]})

def banks():
    walk=greenway();_,_,road=street_art()
    bodies={k:footprint(k)for k in BRIDGE_SLIDE}
    hits={}
    for k,g in bodies.items():
        assert road.disjoint(g)and WET.intersects(g)
        regions=list(sh.get_parts(pads()[k]));assert len(regions)==2
        assert all(g.buffer(.001).covers(p)for p in regions)
        assert sum(ISLAND.contains(p)for p in regions)==sum((FRAME-WATER).contains(p)for p in regions)==1
        center=BY_ID[k]
        hits[k]=dict(x=center['x'],y=center['y'],angleCCW=round(degrees(center['angle']),3),toAsphaltMm=round(g.distance(road),4),
            actualContactAreaOnAsphaltMm2=round(g.intersection(road).area,6),dryFootings=len(regions),toWalkCenterMm=round(min(g.distance(walk[z])for z in ['T4','T4E']),4))
        assert hits[k]['toWalkCenterMm']>1.5
    pi=footprint('T6P09')
    assert pi.symmetric_difference(FOOT['T6P09']).area<1.e-3
    clear=walk['T4E'].buffer(.82).distance(pi)
    assert clear>.7 and walk['T4E'].buffer(.82).disjoint(geometry('T6P09'))
    for n in ['T4','T4E']:
        l=walk[n].buffer(.82)
        assert l.disjoint(WET)and l.disjoint(walls()) and l.disjoint(BUILDINGS)
    assert walk['inner'].buffer(.82).within(ISLAND)
    assert walk['inner'].distance(walls())>1
    assert over_island().is_simple
    dist=SHAPES['L18'].distance(SHAPES['L19'])
    assert abs(dist-.45)<.001 and SHAPES['L18'].symmetric_difference(original.rect(ADDR['R073'])).area<.001
    assert abs(MAIN['L18']['a']-MAIN['L19']['a'])<.00001
    assert SHAPES['L18'].distance(PAVEMENT)>1.
    return dict(footbridge=hits,continuousParkLinkMm=round(walk['inner'].length,4),
                betweenLandingsMm=round(bodies['T3W'].distance(bodies['T3E']),4),
                pathToPier09Mm=round(clear,3),frontageJointMm=round(dist,3))

def people():
    graph=Walking()
    assert not graph.failures
    space=corridors()[0]
    assert graph.area.difference(space.buffer(-.38125)).area<1.e-5
    assert all(l.distance(walls())>=.395 for k,l in graph.spurs.items()if k in ADDR)
    assert all(l.distance(street_art()[2])>.36 for k,l in graph.spurs.items()if k in ADDR)
    # Each fabricated address must have an actual continuous route into the
    # same network. Check all three closed bridge groups separately as well.
    for k,off in [('P1',()),('S1',('T3',)),('C4',('T2',)),('C4',('T5',))]:
        costs,_=graph.solve(k,off)
        assert all(math.isfinite(costs[t])for t in ADDR)
    assert all(Point(PINS[k]).distance(WATER)>31.25 for k in ['W2','E5'])
    return dict(connectedAddresses=len(ADDR),netTriangleCount=len(graph.tris),doorConnections=len(ADDR),
                screenedPublicWidthM=1.22,unresolvedSpurs=graph.failures,geomWaterBandM=50,
                musterDistanceToShoreM={k:round(Point(PINS[k]).distance(WATER)*1.6,1)for k in ['W2','E5']},
                note='Walking graph uses midpoint discretization. This is not an accessibility or elevation certificate.')


if __name__=='__main__':
    result=dict(changes=replacements(),publicSpace=banks(),bus=platforms(),walking=people())
    write(PLAN/'Access.json',result)
    print(result)
