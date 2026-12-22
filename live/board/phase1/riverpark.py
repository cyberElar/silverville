"""Silver Creek park details. All coordinates are map mm and remain on their own panel."""
from math import tau, sin, cos, hypot
from shapely import Polygon, LineString, Point, box, union_all


def features(p):
    out=[]
    def add(name,kind,shape,**extra):
        assert shape.is_valid and not shape.interiors
        points=p.outline(shape)
        x1,y1,x2,y2=Polygon(points).bounds
        out.append(dict(id=name,kind=kind,points=points,x=round((x1+x2)/2,5),
                        y=round((y1+y2)/2,5),w=round(x2-x1,5),d=round(y2-y1,5),**extra))
    # The two main-bank strips are separated at each bridge. Keep at least
    # a small assembly margin between the toe and the printed walk.
    for j,(sign,y1,y2) in enumerate([(-1,185,199),(1,185,199),(-1,246,262),
                                     (1,246,262),(-1,334,348),(1,334,348)],1):
        stations=[y1, *range(y1+2,y2,2), y2]
        pts=[p.bank(y,sign,.19) for y in stations]+[p.bank(y,sign,1.92) for y in reversed(stations)]
        add(f'RP{j}','stone',Polygon(pts),h=1.2)
    # Split the island nose even though the hydraulic feature is continuous.
    # Build parallel offset curves and sew the pieces across the contour normals.
    from shapely.ops import nearest_points
    rim=p.ISLAND.buffer(-.24).boundary
    inner=p.ISLAND.buffer(-2.06).boundary
    for j,(x0,x1) in enumerate([(365.7,379.1),(381.2,392.3)],7):
        arc=rim.intersection(box(x0,196,x1,221))
        assert arc.geom_type=='LineString'
        line=[arc.interpolate(i/8,normalized=True) for i in range(9)]
        a=[list(k.coords[0])for k in line]
        b=[list(nearest_points(k,inner)[1].coords[0])for k in reversed(line)]
        add('RP'+str(j),'stone',Polygon(a+b),h=1.2)
    for j,(x,y,flip)in enumerate([(365,270.5,True),(394,263.0,False)],1):
        add('BK'+str(j),'seat',p.rect(x,y,6.4,3.4),flip=flip,h=1.6)
    gardens=[]
    for i,x in enumerate([316,445],1):
        pts=[]
        for j in range(64):
            a=tau*j/64
            pts.append([round(x+7*cos(a)+.98*sin(a*2),4),round(405+14*sin(a),4)])
        q=Polygon(pts)
        gardens.append(dict(id='RG'+str(i),x=x,y=405,points=pts,area=round(q.area*1.44,2)))
    # These are discussion markers, not civil works. The upstream study area
    # is outside the board. The two sampling points do not imply safe water.
    water=[dict(id='W0',x=370,y=2,cn='上游水源调查方向',status='off_board'),
           dict(id='W1',x=400,y=150,cn='工业区下游核查点',status='proposal'),
           dict(id='W2',x=367,y=556,cn='南界电站下游联测点',status='proposal')]
    return dict(fittings=out,gardens=gardens,water=water,
                gardenArea=round(sum(g['area']for g in gardens),1),
                publicWalk=3.2,bankOffset=4,parkPath=3.2,loopWidth=2.45,
                runoffDepth=.15,effectiveShare=.70)


def audit(p,eco):
    items=eco['fittings']+eco['gardens']
    obstacles=union_all([*p.FOOT.values(),*p.PITCHES,p.WATER,p.DECKS])
    walks=union_all([LineString(pts).buffer(1.6 if i<2 or i==9 else 1.225)
                     for i,pts in enumerate(p.TRAILS)])
    for i,b in enumerate(items):
        q=Polygon(b['points'])
        assert q.is_valid and q.area>0 and not q.intersects(obstacles),b['id']
        assert q.disjoint(walks),('walk clearance',b['id'])
        assert p.PANELS[int(b['x']>p.SEAM)].contains(q)
        assert all(q.distance(Polygon(a['points']))>.1 for a in items[i+1:])
        if b.get('kind')=='seat':assert p.ISLAND.contains(q)
        elif b.get('kind')=='stone':assert q.distance(p.WATER)<.4
        else:assert q.distance(p.ROAD)>1
    for b in eco['water']:assert p.WATER.contains(Point(b['x'],b['y'])),b
    return walks


def plant(p,plots,eco):
    # Use 44 tufts in total. Reallocate from meadow interiors to the river
    # and seats. Terrain stencils keep their original outlines and numbering.
    limits=[3,3,2,1,2,2,1,1,4,3,2,2,3]
    for q,n in zip(plots,limits,strict=True):
        q['trees']=q['trees'][:n]
    space=audit(p,eco)
    block=union_all([space,p.ROAD,p.WATER,p.DECKS,*p.FOOT.values(),*p.PITCHES,
                    LineString([(380,0),(380,p.H)]),
                    *[Polygon(x['points'])for x in eco['gardens']+eco['fittings']]])
    fixed=[t for q in plots for t in q['trees']]
    extras=[]
    def add(x,y,r):
        pt=Point(x,y)
        if pt.distance(block)<r+.08 or any(hypot(x-u,y-v)<r+s+.25 for u,v,s in fixed+extras):return False
        extras.append([round(x,3),round(y,3),r])
        return True
    for x,y in [(370.8,272),(388.2,261.7),(362,277),(399,258)]:
        add(x,y,2.18)
    target=44-len(fixed)
    for y in [228,304,249,283,317,211,327,234,301,390,422,444,105,480,85,55]:
        for s in (-1,1):
            if len(extras)>=target:break
            for m in [8.4,9.8,11.7,13.1,7.9]:
                if add(*p.bank(y,s,m),1.93):break
    assert len(fixed)+len(extras)==44,(fixed,extras)
    eco['shade']=extras
    return fixed+extras
