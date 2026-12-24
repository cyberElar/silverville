"""Pedestrian and service corridors for the 1:1600 revision, in paper millimetres."""
from longboard import *
from terraces import _RIGHT_DOOR
from shapely.ops import nearest_points
from shapely.affinity import translate
import network

ROADS={i:(l,w,sw,i)for l,w,sw,i in PATHS}
SCALE=1.6

def road(x,i):
    l=ROADS[i][0]
    return l.interpolate(l.project(x if isinstance(x,Point)else Point(x)))

def facade(b):
    # Local X follows the facade, -Y points out of the door. Ultra dimensions
    # in the module builders are measured before enlargement to this board.
    key=b['id']
    dx={'C4':10.2-31.5/2,'S2':4.7-7.2,'S3':-2}.get(key,0)
    if key.startswith('R'):dx=.36 if int(key[1:])in _RIGHT_DOOR else -.36
    if key.startswith('D'):dx=1.075-1.8
    a=b['a']
    return Point(b['x']+sin(a)*b['d']*.5+K*dx*cos(a),b['y']+cos(a)*b['d']*.5-K*dx*sin(a))

def axis(k):return warp(LineString(original.points(original.ZONES[k]['lines'][0])))

def road_ends(a,extra=.67):
    return [xy(a['x']-a['dy']*u,a['y']+a['dx']*u)for u in (-a['w']/2-extra,a['w']/2+extra)]

def crossing(n,r,target):
    candidates=[a for a in network.streets()[0]['nodes'][n-1]['arms']if a['road']==r and a['crossing']]
    chosen=min(candidates,key=lambda a:math.dist(xy(a['x'],a['y']),target))
    return sorted(road_ends(chosen))

def sub(line,a,b):
    return substring(line,line.project(Point(a)),line.project(Point(b)))

def chain(*geos):
    out=[]
    for g in geos:
        for p in (g.coords if hasattr(g,'coords')else[g]):
            if not out or math.dist(out[-1],p)>1.e-6:out.append(p)
    return LineString(out)

def reroute(line,start,end,via):
    a,b=(line.project(Point(t))for t in (start,end))
    if a>b:a,b,via=b,a,via[::-1]
    return chain(substring(line,0,a),*via,substring(line,b,line.length))

def transverse(line,center,direction,delta):
    org=np.array(center)+np.array(direction)*delta
    normal=np.array([-direction[1],direction[0]])
    pt=line.intersection(LineString([org-normal*22,org+normal*22]))
    assert pt.geom_type=='Point'and not pt.is_empty
    return pt.coords[0]

def splice(line,center,direction,d,via):
    return reroute(line,transverse(line,center,direction,-d),transverse(line,center,direction,d),via)

def patch_x(line,x1,x2,via):
    def at(x):return line.intersection(LineString([(x,0),(x,570)])).coords[0]
    return reroute(line,at(x1),at(x2),via)

def geometry(k):
    v=next(r for r in pieces()if r['id']==k)
    return original.rect(dict(v,w=v['dims'][0],d=v['dims'][1],a=v['angle']))

@lru_cache(None)
def greenway():
    West,East=axis('T4'),axis('T4E')
    island=warp(LineString(original.points(original.ATLAS['footpaths'][0])))
    join=axis('T3').intersection(island)
    links={};shores={};p1={};portals={}
    for key,sign in [('T3W',1.),('T3E',-1.)]:
        r=next(t for t in pieces()if t['id']==key)
        center=np.array([r['x'],r['y']])
        u=sign*np.array([cos(ANGLE),-sin(ANGLE)])
        v=np.array([-u[1],u[0]])
        shore=center-r['dims'][0]*.5*u
        tip=center+r['dims'][0]*.5*u
        base=shore-1.52*u
        path=West if sign>0 else East
        path=splice(path,shore,v,10.5,[base-3.50*v,base+3.50*v])
        if sign>0:West=path
        else:East=path
        links[key]=LineString([base,shore])
        links[key+'-island']=LineString([tip,join])
        shores[key]=tuple(shore);p1[key]=tuple(tip);portals[key]=tuple(base)
    c=FOOT['T6P09'].centroid
    East=splice(East,c.coords[0],(1.,0.),12,[(c.x-5.5,c.y+5.8),(c.x+5.5,c.y+5.8)])
    # Turn inland to the actual river-side zebra at all four lower bridge mouths.
    for n,r,l,h,target in [(1,2,308,346,(326,292)),(3,3,565,604,(585,358))]:
        cross=crossing(n,r,target)
        West=patch_x(West,l,h,[(cross[0][0]-3,cross[0][1]-1.5),*cross,(cross[1][0]+3,cross[1][1]-1.5)])
    for n,r,l,h,target in [(2,2,288,327,(308,201)),(4,3,577,615,(595,259))]:
        cross=crossing(n,r,target)
        East=patch_x(East,l,h,[(cross[0][0]-3,cross[0][1]+1.5),*cross,(cross[1][0]+3,cross[1][1]+1.5)])
    # Leave a continuous pass-by lane inland of the projecting wooden jetty.
    West=patch_x(West,258,287,[(264.,276.1),(281.,274.95)])
    links['Q1']=LineString([(272.3,275.54),(272.22,273.65)])
    walkway={'T4':West,'T4E':East}
    for key,n,r,tag in [('T3W',15,0,'T4'),('T3E',53,1,'T4E')]:
        page=crossing(n,r,shores[key])
        end=min(page,key=lambda p:Point(p).distance(walkway[tag]))
        axispt=nearest_points(Point(end),walkway[tag])[1]
        links[key+'-ramp']=LineString([end,axispt])
    tiny=chain(links['T3W-island'],sh.reverse(links['T3E-island']))
    assert abs(tiny.length-6.52)<.015
    return dict(**walkway,park=island,links=links,shores=shores,portals=portals,tips=p1,inner=tiny)

def over_island():
    g=greenway()
    a,b=g['links']['T3W-ramp'],g['links']['T3E-ramp']
    w,e=g['portals']['T3W'],g['portals']['T3E']
    west=sub(g['T4'],a.coords[-1],w);east=sub(g['T4E'],e,b.coords[-1])
    return chain(a,west,w,g['shores']['T3W'],g['inner'],g['shores']['T3E'],e,east,sh.reverse(b))

@lru_cache(None)
def street_art():
    plan,_,art,_=network.streets()
    return tuple(warp(g).intersection(FRAME-WET) for g in art)

def crossing_at(n,road_id,near):
    return LineString(crossing(n,road_id,near))

def goal(i,near):
    l,w,sw,_=ROADS[i]
    center=road(near,i)
    p=np.array(near)-np.array(center.coords[0]);p/=np.linalg.norm(p)
    return Point(np.array(center.coords[0])+p*(w/2+.78))

def at_door(key):return facade(ADDR.get(key) or MAIN[key])

def frontage_walk(k,rd,pts=()):
    start=at_door(k)
    return chain(start,*pts,goal(rd,pts[-1]if pts else start.coords[0]))

def roadway(i,near):return road(near,i).coords[0]

# Painted points use no extra building pieces. W1 is an emergency kiosk in
# the station forecourt. W2 and E5 mark two conditional muster lawns.
PINS={
 'W1':(270.,399.),'W2':(270.,425.),'E5':(451.,215.),
 'K1':(558.3,473.),'K2':(522.,477.),'K3':(542.5,190.),
 'H+':(427.,146.),'AE':(445.,111.),'S+':(282.,418.),
 'B+':(457.,371.),'R+':(459.,243.),
 'BG':(82.,59.),'BC':(393.,143.),
}
@lru_cache(None)
def public_space():
    walks={
      'S1':frontage_walk('S1',4,[(538.8,471.5),(544.6,455.5)]),
      'S2':frontage_walk('S2',12,[(530.5,490.55),(516.1,487.3)]),
      'S3':frontage_walk('S3',5,[(521.2,196.25)]),
      'C4':frontage_walk('C4',28,[(422.4,146.1),(419.3,152.8)]),
      'C3':frontage_walk('C3',33),
      'B1':frontage_walk('B1',0),'M04':frontage_walk('M04',1),
      'T1':frontage_walk('T1',4,[(259,396.8),(263,372)]),
      'O01':frontage_walk('O01',19),'O16':frontage_walk('O16',19),
      'E2':frontage_walk('E2',35,[(87.,28.6),(100.,28.6)]),
      'E1':frontage_walk('E1',5,[(60.6,35.4),(60.6,61.4)]),
      'G1':frontage_walk('G1',5),'B3':frontage_walk('B3',5),'E4':frontage_walk('E4',5),
      'E3':frontage_walk('E3',1),'C1':frontage_walk('C1',1),'C2':frontage_walk('C2',1),
      'A02':frontage_walk('A02',0),'A03':frontage_walk('A03',1),'A06':frontage_walk('A06',0),
      'D166':chain(at_door('D166'),(141.7,366.92),(144.12,365.9),(145.03,367.43),(145.27,369.27)),
      'O06':frontage_walk('O06',min(PATHS,key=lambda r:r[0].distance(at_door('O06')))[3]),
      'O08':frontage_walk('O08',min(PATHS,key=lambda r:r[0].distance(at_door('O08')))[3]),
      'W1':LineString([(251.,399.),(259.,396.8),PINS['W1'],PINS['W2']]),
      'E5':LineString([PINS['E5'],(448.,203.5),(442.,194.5),goal(5,(442.,194.5))]),
      'P2':LineString([(521.2,196.25),(533.8,192.4),(536.7,201.5),(542.,213.)]),
      'station':LineString([(235.,400.),(229.,400.),(224.,389.),(211.,388.),goal(19,(211.,388.))]),
      'market':LineString([(460.,375.6),(458.,373.),goal(0,(458.,373.))]),
    }
    for key,n,r,near in [('S1',23,4,(557,451)),('S2',31,12,(507,492)),('S3',63,5,(525,172))]:
        p=walks[key].coords[-1]
        t=min(crossing(n,r,near),key=lambda v:math.dist(v,p))
        walks[key+' zebra']=LineString([p,t])
    drives={
      'C4':chain(roadway(28,(430.,155.)),(425.,151.8),(426.4,146.),(432.2,138.5),roadway(28,(441.,142.))),
      'C4 service':chain((423.,109.),(430.,102.),(436.,95.),roadway(33,(436.,82.))),
      'C3':chain((416.,56.),(420.,60.),roadway(33,(420.,81.))),
      'W1':chain(roadway(10,(302.,401.)),(286.,402.),(276.,402.),(273.,399.),(276.,396.),(286.,396.),roadway(10,(302.,395.))),
      'K1':chain(roadway(13,(567,466)),(561.,466.),(558.3,473.),(560.,477.),roadway(13,(573,477))),
      'K2':chain(roadway(12,(515,469)),(523.,470.),(524.,473.),(521.,481.),roadway(12,(511,479))),
      'K3':chain(roadway(5,(535,168)),(538.,181.),(542.5,190.),(548.,188.),roadway(5,(551.,160.))),
      'E1':chain(roadway(5,(46,68)),(40.,56.),(41.6,37.),(47.5,36.)),
      'E2':chain((84.1,26.8),(92.,26.3),(102.,22.),roadway(35,(130.,22.))),
      'E4':chain((42.,91.),(36.,93.),roadway(36,(31.,95.))),
      'B3':chain((67.,104.),(64.,113.),(47,117.),roadway(36,(39.,116.))),
      'E3':chain((647.,211.),(656.,218.),roadway(37,(672.,211.))),
    }
    return walks,drives


if __name__=='__main__':
    g=greenway();tw=over_island()
    print('Island route',tw.length,'walk in island',g['inner'].length,'accessible',tw.is_simple)
    _,curb,pave=street_art()
    for k in ['T4','T4E','park']:
        l=g[k]
        print(k,'Wet',round(l.buffer(.82).intersection(WET).area,4),'pavement',sh.set_precision(l.intersection(pave),.01))
        for key,h in pads().items():
            if h.distance(l)<.83:print('conflict',key,h.distance(l))
    for k,l in g['links'].items():print(k,sh.set_precision(l,.01),'to road',round(l.distance(pave),2))
    for i,group in enumerate(public_space()):
        for k,l in group.items():
            obs=[z for z,o in SHAPES.items()if z!=k.split()[0] and o.distance(l)<(.85,1.22)[i]]
            others=[z for z,o in pads().items()if z!=k and o.distance(l)<(.85,1.22)[i]]
            if obs or others or l.intersects(WET):print('REVIEW',k,obs,others,l.intersects(WET))
    for k,p in PINS.items():print(k,'building',round(Point(p).distance(BUILDINGS),1),'water',round(Point(p).distance(WATER),1),'road',round(Point(p).distance(pave),1))
