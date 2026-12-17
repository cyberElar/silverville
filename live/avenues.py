"""Silverville street markings and furnishings. XY in metres, north +Y."""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from math import atan2, ceil, cos, floor, hypot, pi, sin, tau

from urban_utils import Urban, mat


# These stations are measured on the road centreline, before the two opposing
# bus trajectories are offset. Keep the shelter and its approaches clear.
_BUS = {'arch': (974, 1131, 1356, 1666, 1804),
        'market street': (677, 940, 1049, 1196, 1530)}
_BAY_RADIUS = 2.55


class _Axis:
    """Distance parameterisation with mitred joins and positive offsets left."""
    def __init__(self, road):
        self.name = road['name']
        self.half = road['w'] * .5
        self.sw = road['sw']
        self.p = [road['points'][0]]
        self.ds = [0.]
        self.t = []
        for q in road['points'][1:]:
            dx, dy = q[0]-self.p[-1][0], q[1]-self.p[-1][1]
            length = hypot(dx, dy)
            if length > .0001:
                self.t.append((dx/length, dy/length))
                self.p.append(q)
                self.ds.append(self.ds[-1]+length)
        self.length = self.ds[-1]
        self.normals = []
        for i in range(len(self.p)):
            ax, ay = self.t[max(0,i-1)]
            bx, by = self.t[min(i,len(self.t)-1)]
            # The asphalt uses a rounded join. Limit the mitre on the two
            # tight market bends so the outer white line stays on pavement.
            k = min(1./max(1.,1.+ax*bx+ay*by),1.018/max(.001,hypot(ax+bx,ay+by)))
            self.normals.append((-(ay+by)*k, (ax+bx)*k))

    def at(self, s):
        i = max(0, min(len(self.t)-1, bisect_right(self.ds,s)-1))
        d = s-self.ds[i]
        f = d/(self.ds[i+1]-self.ds[i])
        ax, ay = self.normals[i]
        bx, by = self.normals[i+1]
        return (self.p[i][0]+self.t[i][0]*d, self.p[i][1]+self.t[i][1]*d,
                ax+(bx-ax)*f, ay+(by-ay)*f)

    def project(self, x, y):
        best = (float('inf'), 0., 0.)
        for i,(a,b) in enumerate(self.t):
            u,v = x-self.p[i][0], y-self.p[i][1]
            d = max(0., min(u*a+v*b, self.ds[i+1]-self.ds[i]))
            best = min(best, (hypot(u-d*a,v-d*b), self.ds[i]+d, v*a-u*b))
        return best[1:]


def _nearby(axes):
    # A road's own centreline may clear an oblique junction while the kerb
    # still crosses a branch. Protect the branch pavement, too.
    grid = defaultdict(list)
    for road in axes:
        r = road.half+road.sw+.5
        for j,((x,y),(u,v)) in enumerate(zip(road.p,road.p[1:])):
            a,b = road.t[j]
            seg = (road, x,y, a,b, road.ds[j+1]-road.ds[j], r*r)
            for ix in range(floor((min(x,u)-r)/32),floor((max(x,u)+r)/32)+1):
                for iy in range(floor((min(y,v)-r)/32),floor((max(y,v)+r)/32)+1):
                    grid[ix,iy].append(seg)

    def overlaps(own,x,y):
        for road,u,v,a,b,length,limit in grid.get((floor(x/32),floor(y/32)),()):
            if road is own:
                continue
            dx,dy = x-u,y-v
            d = min(length,max(0.,dx*a+dy*b))
            if (dx-a*d)**2+(dy-b*d)**2 < limit:
                return True
        return False
    return overlaps


def _headroom(data):
    """Conservative underside Z over a fixture's footprint, in world metres."""
    riverfront = data.get('riverfront',{})
    if not riverfront.get('approaches'):
        return lambda x,y,radius: float('inf')

    from riverfront.approaches import _approaches
    grid = defaultdict(list)

    def reserve(points,margin,z):
        xs,ys = zip(*points)
        left,right = min(xs)-margin,max(xs)+margin
        bottom,top = min(ys)-margin,max(ys)+margin
        # Include the largest query radius (the bench / bicycle bay).
        for i in range(floor((left-_BAY_RADIUS)/32),floor((right+_BAY_RADIUS)/32)+1):
            for j in range(floor((bottom-_BAY_RADIUS)/32),floor((top+_BAY_RADIUS)/32)+1):
                grid[i,j].append((left,right,bottom,top,z))

    for code,arm in _approaches(data).items():
        depth = riverfront['bridges'][code[:2]]['deckThickness']
        # Use the model's tapered edges and flat ends. A round end buffer
        # would extend through the junction onto the opposite pavement.
        for a,b in zip(arm.ts,arm.ts[1:]):
            edges = [arm.pt(s,side*arm.width(s))[:2] for s in (a,b) for side in (-1,1)]
            reserve(edges,.02,min(arm.frame(a)[2],arm.frame(b)[2])-depth)
        for support in arm.data['supports']:
            s,pads = support['s'],support['pads']
            # Crossheads extend beyond the deck to the outside columns.
            reserve([arm.pt(s,0)[:2],*pads],1.,arm.frame(s)[2]-depth)
            for pad in pads:
                reserve([pad],.8,0.)

    def ceiling(x,y,radius):
        limit = float('inf')
        for a,b,c,d,z in grid.get((floor(x/32),floor(y/32)),()):
            if a-radius <= x <= b+radius and c-radius <= y <= d+radius:
                limit = min(limit,z)
        return limit
    return ceiling


def _light(m, colors, x, y, nx, ny, side, height=6.10):
    steel,brass,light = colors
    # Sweep a slender tapered post into a constant-radius curved arm.
    bend = height-.94
    profile = [(0.,.12,.101,0.),(0.,.68,.095,0.),(0.,bend,.064,0.)]
    for j in range(1,6):
        angle = pi*j/10
        profile.append((.94*(1-cos(angle)),bend+.94*sin(angle),.064,angle))
    profile.append((1.51,height,.056,pi/2))
    verts,faces = [],[]
    n = 6
    for i,(reach,z,r,angle) in enumerate(profile):
        for j in range(n):
            u = r*cos(tau*j/n)
            v = r*sin(tau*j/n)
            t = -side*reach+v*cos(angle)
            verts.append((x+u*ny+t*nx,y-u*nx+t*ny,z+v*side*sin(angle)))
            if i:
                a = (i-1)*n+j
                b = (i-1)*n+(j+1)%n
                faces.append((a,b,b+n,a+n))
    m.add(verts,faces,steel)
    m.cyl(x,y,.26,.177,.133,.28,steel,7)
    m.cyl(x,y,.57,.101,.101,.076,brass,6)
    x,y = x-1.675*side*nx,y-1.675*side*ny
    yaw = atan2(ny,nx)
    m.box(x,y,height,.74,.314,.128,steel,yaw)
    m.box(x,y,height-.092,.605,.247,.060,light,yaw)


def _amenity(m, palette, frame, bike):
    steel, wood, brass, turquoise, tire = palette
    x,y,nx,ny = frame
    yaw = atan2(-nx,ny)

    def at(u,v,z):
        return (x+u*ny+v*nx,y-u*nx+v*ny,z)

    if not bike:
        for u in (-.77,.77):
            m.box(*at(u,0,.31),.09,.43,.38,steel,yaw)
            m.box(*at(u,.22,.66),.064,.063,.75,steel,yaw)
        for v in (-.18,0.,.18):
            m.box(*at(0,v,.54),1.96,.16,.084,wood,yaw)
        for h in (.79,.964):
            m.box(*at(0,.20,h),1.96,.068,.142,wood,yaw)
        m.cyl(*at(1.58,0,.49),.21,.245,.74,steel,8)
        m.cyl(*at(1.58,0,.827),.249,.249,.06,brass,8)
        return

    # Longitudinal U-racks leave the inner sidewalk clear for through traffic.
    for u in (-1.30,1.30):
        for v in (-.31,.31):
            m.beam(at(u+v,.13,.12), at(u+v,.13,.88), .035, steel,5)
        m.beam(at(u-.34,.13,.88),at(u+.34,.13,.88),.035,steel,5)
    def axle(u,z):
        return at(1.30+u,-.066,z)
    for hub in (-.53,.53):
        rim=[axle(hub+.33*cos(tau*i/12),.459+.33*sin(tau*i/12)) for i in range(12)]
        for i,p in enumerate(rim):
            m.beam(p,rim[i-1],.022,tire,4)
    for a,b in [((-.53,.46),(-.21,.91)), ((-.53,.46),(.01,.41)),
                ((.01,.41),(-.21,.91)), ((.01,.41),(.36,.85)),
                ((-.21,.86),(.36,.85)), ((.53,.46),(.30,1.067))]:
        m.beam(axle(*a),axle(*b),.029,turquoise,5)
    m.box(*axle(-.215,.936),.238,.144,.068,tire,yaw)
    m.box(*axle(.30,1.072),.046,.49,.043,steel,yaw)


def build_avenues(data, amenities=None):
    m = Urban('Avenues • road paint, luminaires and furniture')
    chalk = mat('Street / White paint','f3f2ec',.84)
    ivory = mat('Street / Ivory divider','f5dda0',.78)
    steel = mat('Street / Deep blue steel','324551',.40,.56)
    brass = mat('Street / Brushed brass','cf965c',.38,.45)
    light = mat('Street / LED','ffe5bd',.27,.07,1.54)
    wood = mat('Street / Teak','b16e45',.72)
    turquoise = mat('Street / Bicycle','159d9b',.42,.20)
    tire = mat('Street / Rubber','202a32',.81)
    axes = [_Axis(r) for r in data['roads']]
    junctions = data.get('junctions') or []
    overlaps = _nearby(axes)
    ceiling = _headroom(data)
    river = data.get('river',[])
    byname = {}
    reserved = defaultdict(list)
    entrances = data.get('bankLinks')
    if entrances is None:
        entrances = dict.fromkeys(('west bank','east bank'),(-455,-210,-118,-45,13,164,338,444))

    def paint(road, start, end, lo, hi, color, z=.086):
        if end-start < .015:
            return
        i,j = bisect_right(road.ds,start),bisect_left(road.ds,end)
        prev = None
        for s in (start,*road.ds[i:j],end):
            x,y,nx,ny = road.at(s)
            a,b = (x+lo*nx,y+lo*ny,z),(x+hi*nx,y+hi*ny,z)
            if prev:
                m.face([prev[0],a,b,prev[1]],color)
            prev = a,b

    def clear_runs(road, a, b, offset):
        # The centreline intervals alone miss some outside stripes at forks.
        # Check each edge separately. Sample only for clipping, never adding
        # vertices along a straight, uninterrupted strip of paint.
        start = None
        count = max(1,ceil((b-a)/1.45))
        step = (b-a)/count
        for k in range(count+1):
            s = a+k*step
            x,y,nx,ny = road.at(s)
            if overlaps(road,x+nx*offset,y+ny*offset):
                if start is not None and s-step-start>.8:
                    yield start,s-step
                start = None
            elif start is None:
                start = s
        if start is not None and b-start>.8:
            yield start,b

    def junction(road, edge, direction, free):
        # Use the side of the incoming lane for the transverse stop bar.
        # Traffic keeps right, so positive station approaches use -normal.
        half = road.half
        for step in range(13):
            dist = 1.1+step
            if dist+6 > free*.48:
                break
            a = edge+direction*dist
            b = a+direction*3.25
            bad = False
            for s in (a,(a+b)/2,b):
                x,y,nx,ny = road.at(s)
                if any(overlaps(road,x+nx*v,y+ny*v) for v in (-half,0,half)):
                    bad = True
                    break
            if bad:
                continue
            # Equidistant longitudinal bars form a true zebra across the street.
            count = round((half*2-.54)/.84)
            pitch = (half*2-.54)/count
            for i in range(count):
                v = -.5*count*pitch+(i+.5)*pitch
                paint(road,min(a,b),max(a,b),v-.26*pitch,v+.26*pitch,chalk,.096)
            c = b+direction*1.25
            v0,v1 = (.20,half-.40) if direction==1 else (-half+.40,-.20)
            paint(road,c-.19,c+.19,v0,v1,chalk,.092)
            return dist+4.92
        return 0.

    def site(road,s,side,offset,clearance):
        x,y,nx,ny = road.at(s)
        if abs(x)>500 or abs(y)>530:
            return None
        if any(abs(s-stop)<clearance+8 for stop in _BUS.get(road.name,())):
            return None
        if road.name in ('arch','south bridge') and river:
            k = min(len(river)-1, max(0,bisect_left(river,y,key=lambda v:v[1])))
            if river[k][0]-16<x<river[k][2]+16:
                return None
        if road.name in entrances and any(abs(y-e)<clearance+3.6 for e in entrances[road.name]):
            return None
        if any(a-clearance<s<b+clearance for a,b in reserved[road]):
            return None
        scale = side*(road.half+offset)
        for delta in (-clearance,0,clearance):
            xx,yy,u,v = road.at(s+delta)
            if overlaps(road,xx+u*scale,yy+v*scale):
                return None
        return x+nx*scale,y+ny*scale,nx,ny

    for i,road in enumerate(axes):
        byname[road.name] = road
        w = road.half
        major = w>=4
        spans = junctions[i] if i<len(junctions) else []
        reserved[road].extend(spans)
        left = 0.
        for right,next_start in [*spans,(road.length,road.length)]:
            right = min(road.length,right)
            free = right-left
            if free>1:
                a,b = left+.25,right-.25
                if major and free>20:
                    for s,sign in ((left,1),(right,-1)):
                        if s==0 or s==road.length:
                            continue
                        x,y,_,_ = road.at(s)
                        if abs(x)>500 or abs(y)>530:
                            continue
                        gap = junction(road,s,sign,free)
                        if gap:
                            start,end = sorted((s,s+sign*gap))
                            reserved[road].append((start,end))
                            if sign==1:
                                a=end
                            else:
                                b=start
                for side in (-1,1):
                    edge=side*(w-.32)
                    for first,last in clear_runs(road,a,b,edge):
                        paint(road,first,last,edge-.063,edge+.063,chalk)
                for first,last in clear_runs(road,a,b,0):
                    if w>=4.5:
                        for v in (-.144,.144):
                            paint(road,first,last,v-.065,v+.065,ivory)
                    else:
                        d=first+.42
                        while d<last-.8:
                            paint(road,d,min(d+2.84,last),-.075,.075,chalk)
                            d+=8.0
            left=max(left,min(next_start,road.length))

        # Opposite kerbs alternate, with the retail streets more closely lit.
        spacing = 25.5 if major else 42.
        s = 13.5+(i*7.3)%spacing
        side = 1
        while s<road.length-3:
            frame = site(road,s,side,.38,1.35)
            if frame:
                x,y,nx,ny = frame
                # Enclose the full arm and head, including lamps whose foot
                # is outside the deck. Leave 0.30 m above the housing.
                z = ceiling(x-.95*side*nx,y-.95*side*ny,1.35)
                max_height = z-.064-.30
                if max_height >= 5.50:
                    if max_height >= 6.10:
                        _light(m,(steel,brass,light),*frame,side)
                    else:
                        _light(m,(steel,brass,light),*frame,side,height=5.50)
                    reserved[road].append((s-1,s+1))
            s+=spacing
            side=-side

    for index,lot in enumerate(data.get('lots',())):
        if lot['type'] not in ('shop','market','city','campus','hospital','sports'):
            continue
        road = byname.get(lot['road'])
        if not road or abs(lot['x'])>480 or abs(lot['y'])>510:
            continue
        s,v = road.project(lot['x'],lot['y'])
        side = 1 if v>0 else -1
        bike = lot['type']!='shop' or index%4==0
        for d in (4.,-4.,7.,-7.):
            if not 3<s+d<road.length-3:
                continue
            frame = site(road,s+d,side,road.sw-.50,_BAY_RADIUS)
            if frame and ceiling(*frame[:2],_BAY_RADIUS) >= 2.:
                x,y,nx,ny = frame
                frame=(x,y,nx*side,ny*side)
                if amenities:
                    amenities(m,frame,bike,index)
                else:
                    _amenity(m,(steel,wood,brass,turquoise,tire),frame,bike)
                reserved[road].append((s+d-3.,s+d+3.))
                break
    return m.finish()
