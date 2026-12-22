"""Offline movement planning. Resolve crossing times, schedule stops and share clips
between the realtime viewer and the Blender project. +X is local forward."""
from plan import (np,sh,LineString,Point,obb,xy,dist,at,rn,roads,railLine,river,water,walkEnds,walkway,
                  isle,flows,channel,rounded,atan2,hypot,sin,cos,pi,intersections,out)
import math, json,random,collections
rng=random.Random(3419)
period=120
def lane(line,off,wheel=2.3):
    # Interpolate normals over the wheelbase rather than snapping at polyline nodes.
    d=np.linspace(0,line.length,1+int(line.length/2.1))
    def interp(x):return sh.get_coordinates(sh.line_interpolate_point(line,np.clip(x,0,line.length)))
    v=interp(d+wheel)-interp(d-wheel); v/=np.linalg.norm(v,axis=1)[:,None]
    return LineString(interp(d)+np.array([-v[:,1],v[:,0]]).T*off)
def lineTracks(line,start,end=None,speed=10.,brake=1.6,stops=(),safety=0,elevation=.07,step=3.3):
    end=line.length if end is None else end
    axis=np.linspace(start,end,max(2,1+math.ceil((end-start)/step)))
    if stops:axis=np.unique(np.r_[axis,*[p[0]for p in stops]])
    t=0.;vel=np.full_like(axis,speed)
    for position,wait in stops:vel=np.minimum(vel,np.sqrt(2*brake*abs(axis-position)))
    distAhead=max(1.3,safety)
    def interp(x):
        return sh.get_coordinates(sh.line_interpolate_point(line,np.clip(x,0,line.length)))
    coords=interp(axis)
    delta=interp(axis+distAhead)-interp(axis-distAhead)
    heading=np.unwrap(np.arctan2(delta[:,1],delta[:,0]))
    paths=[]
    for i,(d,p,rot) in enumerate(zip(axis,coords,heading)):
        if i:t+=2*(axis[i]-axis[i-1])/(vel[i]+vel[i-1])
        paths.append([t,*p,elevation,rot,d-start])
        for s,hold in stops:
            if abs(s-d)<.0001:
                t+=hold
                paths.append([t,*p,elevation,rot,d-start])
    return np.array(paths)
def trackAt(path,t):
    return np.stack([np.interp(t,path[:,0],p) for p in path[:,1:].T],axis=-1)

bridges=[r for r in roads if r['name'] in ('arch','south bridge')]
def deckDistance(street,points):
    # Match crossings._span: six metres of abutment beyond each bank.
    axis=street['line']
    banks=sh.get_parts(axis.intersection(water.boundary))
    lo,hi=sorted(sh.line_locate_point(axis,banks))
    s=sh.line_locate_point(axis,points)
    return np.minimum(s-lo+6,hi+6-s)

def shoulderHeight(street,inside,v):
    # Cambered strip in crossings._shoulder, including the 8 m bank taper.
    half=street['w']/2
    taper=8*(6-half+.15)/(6-half+.32)
    edge=np.interp(inside,[-8,-taper,0],[half-.22,half-.05,6.30])
    rise=np.interp(inside,[-8,-taper],[.02,.08],left=0)
    slope=np.clip((v-3.35)/(np.minimum(5.28,edge-.20)-3.35),0,1)
    return .07+np.where(v<=edge,rise*slope,0)

def lowerDeck(path,street,offset):
    """Fit the baked poses to the outside lane without retiming the reserved trips."""
    if street not in bridges:
        return path
    inside=deckDistance(street,sh.points(path[:,1:3]))
    # Both tapers have zero slope and curvature at their ends. Ease out
    # earlier on the arch to straighten the 12 m bus before the barrier.
    if street['name']=='arch':
        u=np.clip(-inside/26,0,1)
        blend=1-u**5*(21-35*u+15*u*u)
    else:
        u=np.clip(-inside/20,0,1)
        blend=1-u**3*(10-15*u+6*u*u)
    shift=(4.5-offset)*blend
    clip=path.copy()
    clip[:,1]+=shift*np.sin(path[:,4])
    clip[:,2]-=shift*np.cos(path[:,4])
    clip[:,4]-=np.arctan2(np.gradient(shift),np.gradient(path[:,5]))
    clip[:,3]=shoulderHeight(street,inside,offset+shift)
    return clip

def quayCrossings(clip):
    # The promenade ends at the sidewalk. Keep the original XY and clock
    # through the rail openings, descending to the at-grade road crossing.
    points=sh.points(clip[:,1:3])
    for street in bridges:
        half=street['w']/2
        v=sh.distance(street['line'],points)
        crossing=v<=half+street['sw']
        inside=deckDistance(street,points[crossing])
        road=shoulderHeight(street,inside,v[crossing])
        clip[crossing,3]=np.maximum(road,np.where(v[crossing]>=half,.12,.07))

paths=[]
actors=[]
stops=[]
quayRoutes=[]
def store(path):
    paths.append(path.tolist())
    return len(paths)-1
def spawn(id,name,start,size=1.0,kind='road',visible=True):
    actors.append(dict(route=id,asset=name,phase=start,k=size,kind=kind,visible=visible))
def bioRoute(routeid,seconds,items,delay=0,duration=0):
    path=paths[routeid]
    total=path[-1][0]
    repeat=duration or total
    for i,asset in enumerate(items):
        actor=dict(route=routeid,asset=asset,phase=(delay+seconds*i)%repeat,k=1.,kind='traffic',visible=True)
        actor['cycle']=repeat
        actors.append(actor)
stopSpecs={2:[974,1131,1356,1666,1804],4:[677,940,1049,1196,1530]}
def getStops(idx,sign,driving):
    rd=roads[idx];road=rd['line']
    result=[]
    for d in stopSpecs.get(idx,[]):
        pt=road.interpolate(d)
        s=driving.project(pt)
        result.append((s,4.4))
        x,y,a=at(road,d)
        heading=a if sign==1 else a+pi
        r=rd['w']/2+1.65
        stops.append([x+r*sin(heading),y-r*cos(heading),heading,idx,s])
    return sorted(result)
# Build a time-distance diagram for each of two lanes of all 10 through streets.
# Departure offsets are solved together, using reserved time windows at the
# intersections; no cars need to teleport to turn or stop on the centre stage.
traffic=[]
for i,street in enumerate(roads[:10]):
    offset=street['w']*.236
    for sg in [1,-1]:
        line=lane(street['line'] if sg==1 else street['line'].reverse(),-offset)
        bays=getStops(i,sg,line)
        p=lineTracks(line,0,speed=10.15 if i in (2,3) else 8.35 if i<=1 else 9.6,step=2.75)
        t=np.interp(line.project(Point(55,110)),p[:,5],p[:,0])
        traffic.append(dict(i=i,sg=sg,line=line,cp=p,id=store(lowerDeck(p,street,offset)),bays=bays,t=t))
        if bays:
            bp=lineTracks(line,0,speed=10.15 if i==2 else 9.6,brake=1.38,stops=bays,safety=5,step=1.25)
            traffic[-1].update(bus=bp,bid=store(lowerDeck(bp,street,offset)))
def deliverySchedule():
    # A repeating 120 s departure schedule. Generate one train of vehicles per
    # lane and clone it by headway, from offstage to offstage.
    reservation=[]
    def schedule(tr,bus=False,desired=None,goal=1):
        path=tr['bus'] if bus else tr['cp']
        seq=tr['bid'] if bus else tr['id']
        line=tr['line'];segments=[]
        for prev in reservation:
            p,q=prev['path'],prev['line']
            if prev['i']==tr['i']:
                if tr['sg']!=prev['sg']:continue
                # Compare expected and actual separation over the full path,
                # including dwell and acceleration at every stop.
                s=np.linspace(0,min(q.length,line.length),250)
                diff=np.interp(s,path[:,5],path[:,0])-np.interp(s,p[:,5],p[:,0])
                margin=2.9 if bus or prev['bus'] else 1.28
                lo,hi=prev['phase']+diff.min()-margin,prev['phase']+diff.max()+margin
                segments.append(((hi+lo)*.5,(hi-lo)*.5))
                continue
            if not q.intersects(line): continue
            for junction in sh.get_parts(q.intersection(line)):
                a=line.project(junction);b=q.project(junction)
                _,_,hd=at(line,a);_,_,ho=at(q,b)
                t=np.interp(a,path[:,5],path[:,0]);t0=np.interp(b,p[:,5],p[:,0])
                gap=(2.33 if (bus or prev['bus']) else 1.49)/max(.36,abs(sin(hd-ho)))
                segments.append((prev['phase']+t-t0,gap))
        valid=np.ones(600,dtype=bool);times=np.arange(len(valid))*.2
        for mid,g in segments:
            valid&=np.abs((times-mid+period*.5)%period-period*.5)>g
        for k in range(goal):
            left=times[valid]
            if not len(left):break
            best=(desired if k==0 and desired!=None else rng.uniform(0,period))
            phase=left[np.argmin(abs((left-best+.5*period)%period-.5*period))]
            valid&=np.abs((times-phase+.5*period)%period-period*.5)>(22 if bus else 2.45)
            asset='bus' if bus else rng.choice(['car0','car1','car2','car3','car4','car5','car6','van'])
            reservation.append(dict(path=path,phase=phase,line=line,i=tr['i'],sg=tr['sg'],asset=asset,bus=bus))
            for off in range(0,int(path[-1,0])+period,period):
                if phase+off-period>=path[-1,0] or phase+off<0:continue
                # Wrap phase after full period by activating the next copy. Each
                # boundary in the middle of the district has a matching twin.
                spawn(seq,asset,phase+off-period,kind='bus' if bus else 'road')
    # First bus is stopped by the riverside at t=0 and rolls onto the arch.
    for tr in traffic:
        if 'bus' in tr:
            s=tr['bays'][2][0]
            arr=np.interp(s-.01,tr['bus'][:,5],tr['bus'][:,0])
            schedule(tr,True,arr-(8 if tr['sg']==-1 else -1.2),2 if tr['i']==2 else 1)
    for tr in sorted(traffic,key=lambda item:[2,0,1,4,5,3,6,7,8,9].index(item['i'])):
        schedule(tr,False,tr['t']-7,goal=12 if tr['i']<6 else 8)
    print('Vehicle departures',dict(collections.Counter(v['i'] for v in reservation)))
deliverySchedule()

def timedPath(line,asset,kind,count,cruise,z,offset=0,step=2,cycle=None,quay=False):
    clip=lineTracks(line,0,speed=cruise,elevation=z,step=step)
    if quay:quayCrossings(clip)
    if cycle is not None:clip[:,0]*=cycle/clip[-1,0]
    length=clip[-1,0];idx=store(clip)
    if quay:quayRoutes.append(idx)
    for i in range(count):
        # At a boundary, wrap between two points outside the urban area.
        k=rng.uniform(.935,1.045) if asset=='person' else 1.
        name='person'+str(rng.randrange(6)) if asset=='person' else asset
        actors.append(dict(route=idx,asset=name,phase=(offset+length*i/count+rng.random()*1.8)%length,k=k,kind=kind,cycle=length))

def circuit(line,offset):
    # Turn through a half-circle on the widened landings; a walker returning
    # to the same position at the end of the path has a continuous heading.
    path=line.buffer(offset,quad_segs=9,cap_style='round').exterior
    return LineString(list(path.coords)[::-1])
def transit():
    for direction in (1,-1):
        rail=lane(railLine if direction==1 else railLine.reverse(),-2.1,wheel=7)
        station=rail.project(Point(-175,247))
        lead=lineTracks(rail,80,rail.length-9.6,speed=21.7,brake=1.27,stops=[(station+38.4,8.8)],safety=8.5,elevation=16.5,step=3.6)
        off=np.interp(rail.project(Point(51 if direction==1 else 504,247))-80,lead[:,5],lead[:,0])
        # Every carriage is located independently along the same curve (not a rigid train).
        for car in range(5):
            path=lead.copy();d=path[:,5]+80-19.2*car
            points=sh.get_coordinates(sh.line_interpolate_point(rail,d))
            heading=sh.get_coordinates(sh.line_interpolate_point(rail,d+8.7))-sh.get_coordinates(sh.line_interpolate_point(rail,d-8.7))
            path[:,1:3]=points;path[:,4]=np.unwrap(np.arctan2(heading[:,1],heading[:,0]))
            index=store(path)
            for k in (0,1):
                actors.append(dict(asset='railLead' if car==0 else 'railTail' if car==4 else 'railMid',
                                   phase=(off+lead[-1,0]*.5*k)%lead[-1,0],kind='rail',k=1,route=index,cycle=lead[-1,0]))
    # Separate lanes of the island-to-quay walking circuit, no pedestrian spawns on bridges.
    left,right=walkEnds[0][0]+11.65,walkEnds[1][0]-11.65
    center=LineString([(left,-45),(right,-45)])
    for k in (0,1):
        track=circuit(center,.51+k*.90)
        timedPath(track,'person','foot',26 if k==0 else 18,1.33 if k==0 else 1.07,.23,k*2.6,step=.39)
    timedPath(circuit(center,2.28),'bike','bike',6,3.47,.23,1,step=.38)
    timedPath(circuit(LineString(walkway[1:-1]),.81),'person','foot',26,1.18,.23,6,step=.49)
    for side in (1,-1):
        for bank,path in enumerate(flows):
            c=lane(path if side>0 else path.reverse(),-.65)
            timedPath(c,'person','foot',39,1.36,.193,3+side*8,step=4,quay=True)
            timedPath(lane(path if side>0 else path.reverse(),-1.85),'bike','bike',12,4.64,.193,4,step=4,quay=True)
        # More life along the high streets.
        for j in [0,1,2,4]:
            rd=roads[j]
            c=lane(rd['line'] if side==1 else rd['line'].reverse(),-rd['w']*.5-.96)
            timedPath(c,'person','foot',23,1.31,.12,8,step=4)
    # Two small boats use opposing branches. Waterbus stays upstream of the low arch.
    for side in (1,-1):
        points=[]
        for z in range(-850,865,2):
            a,b=channel(z)
            il,ir=isle(max(-132,min(40,z)))
            t=max(0,min(1,(z+192)/60,(99-z)/59))
            mid=(a+b)/2
            crossing= ((ir+b)/2 if side>0 else (il+a)/2)
            x=(mid+7*side)*(1-t)+crossing*t
            points.append([x,z])
        line=LineString(points[::side])
        s0=line.project(Point(26,-118) if side>0 else Point(-46,11))
        path=lineTracks(line,0,speed=4.48,elevation=-2.6,step=2.2)
        actors.append(dict(asset='skiff',kind='water',route=store(path),k=.86,phase=s0/4.48,cycle=path[-1,0]))
    # Out-and-back ferry on the upper reach, turning on a 13 m radius.
    def water_route(y):
        l,r=channel(y);return (l+r)*.5
    pts=[(water_route(y)-13,y) for y in range(821,153,-2)]
    for i in range(1,26):
        a=pi+pi*i/26; pts.append((water_route(155)+13*cos(a),155+13*sin(a)))
    pts.extend([(water_route(y)+13,y) for y in range(155,822,2)])
    for i in range(1,27):
        a=pi*i/26; pts.append((water_route(821)+13*cos(a),821+13*sin(a)))
    line=LineString(pts)
    path=lineTracks(line,0,speed=4.8,elevation=-2.6,step=1.3)
    actors.append(dict(asset='ferry',kind='water',route=store(path),k=1.,phase=line.project(Point(43,212))/4.8,cycle=path[-1,0]))
transit()

def stats(data):
    groups=collections.Counter(a['kind'] for a in data['actors'])
    print('Tracks',len(paths),'Population',groups,'Stops',len(stops))
    for k in (0,4,9,14,22,30,45,60):
        scene=[]
        for a in data['actors']:
            p=np.array(data['paths'][a['route']]);t=k+a['phase']
            if 'cycle' in a:t%=a['cycle']
            if t<0 or t>p[-1,0]:continue
            x,y,z,yaw,s=trackAt(p,t)
            if abs(x)<370 and abs(y)<370:scene.append(a['kind'])
        print('At',k,'s',dict(collections.Counter(scene)))
if __name__=='__main__':
    from riverfront.quay_timing import stagger
    data=rounded(dict(actors=actors,paths=paths,stops=stops,period=period))
    crossingRoutes=[tr[key] for tr in traffic if roads[tr['i']] in bridges
                    for key in ('id','bid') if key in tr]
    stagger(data,quayRoutes,crossingRoutes,[r['line'] for r in bridges])
    stats(data)
    (out/'movement.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf8')


