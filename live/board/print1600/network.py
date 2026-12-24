"""Solve the street graph again inside the angled crop; all map units are mm."""
from longboard import *
import junctions
from manufacture import csvbytes
from shapely import STRtree

ROADS=['西岸路','东岸路','北桥大道','南桥大道','市场街','大学街','山坡路','果园路','山麓大道','公园大道']
KINDS={'cross':'十字路口','tee':'丁字路口','complex':'复合路口','ramp':'上层匝道落地口'}
REG={'signal':'信号控制','stop':'停车让行','yield':'减速让行','through':'主路先行'}
CHANNEL_OFFSET=1.55
TOE_ZEBRA_SHIFT=.85
SHORT_METRES=12.


def control_groups(plan):
    """Pair controls on links that will not store two 6 m queuing units."""
    links=[e for e in plan['links'] if e['free_mm']*2<SHORT_METRES]
    plan['short']=links
    # The numbered stop/signal inks remain in place. A no-wait zone extends
    # between each pair. J005/J032/J028 are released as one cluster.
    for n in plan['nodes']:
        if not n['ramps']:continue
        for a in n['arms']:
            for pos in ('','stop_'):
                for k in ('x','y'):a[pos+k]+=a['d'+k]*TOE_ZEBRA_SHIFT/K
            a['setback']+=TOE_ZEBRA_SHIFT/K
    # Reserve the longer ramp throats and all short stretches for controls.
    extra=[]
    for n in plan['nodes']:
        if n['ramps']:
            for a in n['arms']:
                extra.append(Point(a['x'],a['y']).buffer(a['w']/2+.4))
    for e in links:
        nd=[plan['nodes'][e[t]]for t in ('source','target')]
        extra.append(LineString([(v['x'],v['y'])for v in nd]).buffer(1.65))
    plan['mask']=sh.union_all([plan['mask'],*extra])


def portals(plan):
    """Define the slip lane beyond the physical toe of each elevated ramp.

    In local coordinates X follows the receiving street, Y points away from
    the ramp. Both main-street directions share this lane in distinct phases.
    """
    for i,n in enumerate(plan['nodes']):
        if not n['ramps']:continue
        key,=n['ramps'];p=Point(xy(n['x'],n['y']))
        r,w,_,_=next(v for v in PATHS if v[3]==n['primary']and v[0].distance(p)<.16)
        s=r.project(p)
        u=np.subtract(r.interpolate(s+.15).coords[0],r.interpolate(s-.15).coords[0])
        u/=np.linalg.norm(u)
        v=np.array([-u[1],u[0]])
        if ARMS[key].contains(Point(p.coords[0]+v*2)):v*=-1
        origin=np.array(p.coords[0])
        def place(x,y):return origin+u*x+v*y
        # Ease into the alternate-running lane. Leave the host centreline
        # unchanged outside this short section, including the next junction.
        def loc(t):
            f=np.clip((abs(t)-5.3)/5.28,0.,1.)
            f=f*f*(3.-2.*f)
            return f*np.array(r.interpolate(s+t).coords[0])+(1.-f)*place(t,CHANNEL_OFFSET)
        course=LineString([loc(t)for t in np.linspace(-10.58,10.58,100)])
        yield dict(id=f'J{i+1:03}',key=key,road=n['primary'],origin=origin,u=u,v=v,width=w,course=course)


def treatment(p,plan):
    """Actual-size arrows and entry decisions, outside the landing pads."""
    for gate in portals(plan):
        x,y=gate['origin'];ux,uy=gate['u'];vx,vy=gate['v']
        p.c.saveState();p.c.transform(ux,uy,vx,vy,x,y)
        yellow='#FFDA7B'
        white='#FEF9EE'
        # Paired, longitudinal chevrons indicate alternating traffic. Small
        # perpendicular arrows mark the controlled ramp entry and exit.
        for sign in [-1,1]:
            cx=sign*3.70
            p.line([(cx-sign*.96,1.55),(cx+sign*.83,1.55)],white,.24)
            p.polygon([(cx+sign*1.10,1.55),(cx+sign*.13,1.01),(cx+sign*.13,2.09)],white)
        for sign in [-1,1]:
            cx=sign*1.47
            # Handedness of the local frame depends on which bank is shown.
            h=-sign*(ux*vy-uy*vx)
            p.line([(cx,1.57-h*.79),(cx,1.57+h*.77)],yellow,.25)
            p.polygon([(cx,1.57+h*.96),(cx-.52,1.57+h*.06),(cx+.52,1.57+h*.06)],yellow)
        p.c.restoreState()
    # A small amber X marks a shared keep-clear area at the longitudinal
    # midpoint between the adjacent stop/crossing markings.
    for center,heading in keep_clear(plan):
        x,y=center;dx,dy=heading
        p.c.saveState();p.c.transform(dx,dy,-dy,dx,x,y)
        for s in [-1,1]:
            p.line([(-.93,-.52*s),(.93,.52*s)],'#FFE07E',.235)
        p.c.restoreState()


def keep_clear(plan):
    for e in plan['short']:
        i,j=e['source'],e['target']
        n=plan['nodes'][i]
        a=next(t for t in n['arms'] if t.get('neighbour')==j and t['road']==e['road'])
        # Keep it on the yield / departure side, clear of both opposing
        # stop lines and of the compact shared crossing in the middle.
        cx,cy=xy(a['x'],a['y'])
        dx,dy=xy(a['x']+a['dx']/K,a['y']+a['dy']/K)
        dx-=cx;dy-=cy
        yield (cx-3.21*dx-1.18*dy,cy-3.21*dy+1.18*dx),(dx,dy)

def unwarp(poly):
    cx,cy=oldxy(0,0)
    return affine_transform(poly,[C/K**2,-S/K**2,S/K**2,C/K**2,cx,cy])


def rn(index):
    return ROADS[index] if index<len(ROADS) else f'支路 {index}'


@lru_cache(None)
def streets():
    # The junction planner and all ramp contact points were surveyed in the
    # same R2 metric frame. Clip in the new board frame, apply its inverse
    # only during solving, then transform artwork and reports back together.
    outline=unwarp(FRAME)
    water=unwarp(WET)
    shapes=[unwarp(q)for q in [*FOOT.values(),*SHAPES.values()]]
    paths=[(unwarp(p),w/K,sw/K,index)for p,w,sw,index in PATHS]
    plan=junctions.plan(paths,frame=outline,wet=water,occupied=shapes)
    control_groups(plan)
    asphalt=sh.union_all([r.buffer(w/2) for r,w,sw,n in paths])
    road=unwarp(PAVEMENT)
    edge=road.buffer(1.96,quad_segs=4).buffer(-1.96,quad_segs=4)
    edge=edge.union(unwarp(BUS_PAVING))
    tint=edge.buffer(.22,quad_segs=3)
    surface=asphalt.buffer(1.54,quad_segs=4).buffer(-1.54,quad_segs=4).intersection(edge)
    assert not warp(surface).intersects(BUILDINGS)
    return plan,paths,(tint,edge,surface),water


def draw(p):
    config,paths,art,wet=streets()
    p.c.saveState()
    p.c.transform(C,-S,S,C,M[4],M[5])
    land.highways(p,network=config,streets=paths,layers=art,wet=wet)
    p.c.restoreState()
    treatment(p,config)


def signal_badges(p):
    """Restore the roadside signal icons if other ground artwork overlays them."""
    p.c.saveState()
    p.c.transform(C,-S,S,C,M[4],M[5])
    for n in streets()[0]['nodes']:
        for a in n['arms']:
            if a['control']!='signal':continue
            p.c.saveState()
            p.c.translate(a['x'],a['y'])
            p.c.rotate(degrees(math.atan2(a['dy'],a['dx'])))
            p.rect(-.63,-a['w']/2-.54,1.26,.48,'#1C3D41',r=.16)
            for j,col in enumerate(('#EF6146','#FAC646','#70D3A3')):
                p.circle(-.37+j*.37,-a['w']/2-.30,.127,col)
            p.c.restoreState()
    p.c.restoreState()


def report():
    data=streets()[0]
    nodes=data['nodes']
    adjacency=[set()for q in nodes]
    for e in data['links']:
        a,b=e['source'],e['target'];adjacency[a].add(b);adjacency[b].add(a)
    remaining=set(range(len(nodes)))
    components=[]
    while remaining:
        todo=[remaining.pop()];part=[]
        while todo:
            ix=todo.pop();part.append(ix)
            for n in adjacency[ix]:
                if n in remaining:
                    remaining.remove(n);todo.append(n)
        components.append(part)
    result=[['图号','类型','中心 X mm','中心 Y mm','控制方式','道路','桥口','进口规则 / 地理朝向','相邻路口','绘制横道数']]
    markers=[]
    marks=[]
    for i,q in enumerate(nodes):
        x,y=xy(q['x'],q['y'])
        k=q['kind'];arms=q['arms']
        direction=lambda a:['东','东南','南','西南','西','西北','北','东北'][round(math.atan2(a['dy'],a['dx'])*4/pi)%8]
        rule=next((t for t in ['signal','stop','yield','through']if any(a['control']==t for a in arms)),'through')
        if not arms:print('Inspect missing arm',i+1,x,y,q['roads'])
        sec=[f"{direction(a)}侧 {rn(a['road'])} {REG[a['control']]}"for a in arms]
        link=q.get('lower')or next(iter(q['ramps']),'')
        title='J'+str(i+1).zfill(3)
        roads=' / '.join(map(rn,q['roads']))
        if q['ramps']:sec.append(f"{link} 分时进出，主路双向交替通行，行人独立放行")
        if q.get('lower'):sec.append('下层贯通，分向放行，转弯让行人，上层不在此转向')
        near=[e for e in data['short']if i in (e['source'],e['target'])]
        if near:sec.append('短段禁停，出口清空再放行，联控 '+ '、'.join(f"J{e['source']+e['target']-i+1:03}"for e in near))
        result.append([title,KINDS[k],round(x,4),round(y,4),REG[rule],roads,link,' | '.join(sec),
                     ' '.join('J'+str(t+1).zfill(3) for t in sorted(adjacency[i])),sum(a['crossing']for a in arms)])
        markers.append(dict(id=title,kind=k,x=x,y=y,rule=rule,link=link,roads=roads))
        for a in arms:
            if not a['crossing'] and a['control']=='through':continue
            w=a['w']
            def env(l,t,r,b):
                return Polygon([xy(a['x']+u*a['dx']-v*a['dy'],a['y']+u*a['dy']+v*a['dx'])
                                for u,v in [(l,t),(l,b),(r,b),(r,t)]])
            regions=[]
            if a['crossing']:regions.append(env(-.65,-w/2+.18,.65,w/2-.18))
            if a['control']!='through':regions.extend([env(.91,-w/2+.18,1.27,.02),env(1.01,-.06,1.69,.1)])
            if a['control']=='signal':regions.append(env(-.63,-w/2-.54,.63,-w/2-.06))
            marks.append(sh.union_all(regions))
    intersections=STRtree(marks).query(marks,predicate='intersects')
    assert len(intersections[0])==len(marks)
    paint=sh.union_all(marks)
    keep=sh.union_all([WET,BUILDINGS,*pads().values()])
    assert paint.disjoint(keep),paint.intersection(keep).area
    assert data['stats']['landings']==data['stats']['lower']==4
    assert not any(q['unmarked']for q in nodes)
    assert len(components)==1 and not any(q['rule']=='through'for q in markers)
    assert sum(1 for m in markers if m['rule']=='signal')>0
    report=dict(data['stats'],components=[len(q)for q in components],rules=dict(Counter(q['rule']for q in markers)))
    report.update(managedShortLinks=len(data['short']),alternatingRampThroats=len(list(portals(data))))
    (MAP/'Junctions.csv').write_bytes(csvbytes(result))
    (TMP/'network.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    (TMP/'nodes.json').write_text(json.dumps(markers,ensure_ascii=False),encoding='utf8')
    print(report)
    for part in components[1:]:print('Edge branch',[(j+1,nodes[j]['roads'])for j in part])
    return report


if __name__=='__main__':report()
