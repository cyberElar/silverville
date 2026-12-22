"""Silver Creek bridges, using station distances along the actual road splines."""
from bisect import bisect_right
from math import atan2, ceil, cos, dist, hypot, sin, tau
from urban_utils import Urban, mat


def _paint():
    return {
        'rib':mat('Bridge • ceramic white','f9faf5',.31,.21),
        'steel':mat('Bridge • marine steel','284759',.41,.50),
        'satin':mat('Bridge • silver','becbd1',.31,.58),
        'cable':mat('Bridge • strands','d1dcdb',.4,.53),
        'ochre':mat('Bridge • enamel','db7438',.36,.31),
        'light':mat('Bridge • strip','ffce83',.41,.04,2.3),
        'road':mat('Bridge • wearing course','5d6167',.87),
        'white':mat('Street / White paint','f3f2ec',.84),
        'reflective':mat('Bridge • glass bead paint','f3f2ec',.71,.03,.26),
        'led':mat('Bridge • recessed LED','fff3d9',.38,.07,6.0),
        'yellow':mat('Street / Ivory divider','f5dda0',.78),
        'stop':mat('Bridge • closure','cf3a2b',.48,.05,.36),
        'go':mat('Bridge • lane signal','4adeac',.37,.03,1.6),
        'wood':[mat('Bridge • plank '+c,c,.68) for c in ('c78f5e','bd8050','c58c58','d39b67')],
    }


def _bank(rows,y,col):
    k=bisect_right(rows,y,key=lambda p:p[1])-1
    k=max(0,min(k,len(rows)-2))
    a,b=rows[k],rows[k+1]
    return a[col]+(b[col]-a[col])*(y-a[1])/(b[1]-a[1])


def _span(road,river):
    """Clip the road to the river in station space, retaining every bend and adding abutments."""
    pts=road['points']
    d=[0.]
    for a,b in zip(pts,pts[1:]):
        d.append(d[-1]+dist(a,b))
    banks=[]
    for col in (0,2):
        for i,((x,y),(xx,yy)) in enumerate(zip(pts,pts[1:])):
            if max(x,xx)<-260 or min(x,xx)>260:
                continue
            dx,dy=xx-x,yy-y
            for u,v in zip(river,river[1:]):
                if u[1]>max(y,yy) or v[1]<min(y,yy):
                    continue
                slope=(v[col]-u[col])/(v[1]-u[1])
                denom=dx-slope*dy
                if abs(denom)<1e-9:
                    continue
                t=(u[col]+slope*(y-u[1])-x)/denom
                if 0<=t<=1 and u[1]-1e-7<=y+dy*t<=v[1]+1e-7:
                    banks.append(d[i]+t*(d[i+1]-d[i]))
    if len(banks)<2:
        raise ValueError('Missing river crossing for '+road['name'])
    start,finish=min(banks)-6,max(banks)+6
    def station(s):
        target=start+s
        i=bisect_right(d,target)-1
        t=(target-d[i])/(d[i+1]-d[i])
        return tuple(a+(b-a)*t for a,b in zip(pts[i],pts[i+1]))
    knots=[0]+[s-start for s in d if start<s<finish]+[finish-start]
    return station,knots


def _sweep(m,rings,c):
    n=len(rings[0])
    faces=[tuple(reversed(range(n)))]
    for k in range(len(rings)-1):
        for i in range(n):
            a,b=k*n+i,k*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    faces.append(tuple(range(n*(len(rings)-1),n*len(rings))))
    m.add([v for r in rings for v in r],faces,c)


def _guard(m,p,at,length,base,timber=False,*,omit_post=None):
    """Open steel parapets. at(s,z) follows the deck edge, not the vehicle lane."""
    n=ceil(length/2.32)
    if n<1:
        return
    for k in range(n+1):
        if k==omit_post:
            continue
        s=length*k/n
        m.beam(at(s,base-.07),at(s,base+1.226),.052,p['steel'],6)
        if k%4==0:
            m.beam(at(s,base+1.22),at(s,base+1.31),.069,p['light'],8)
    for h,r,c in ((1.20,.063,p['wood'][1] if timber else p['satin']),
                  (1.106,.023,p['light']),(.81,.023,p['steel']),
                  (.53,.023,p['steel']),(.26,.024,p['steel'])):
        for j in range(0,n,4):
            m.beam(at(j*length/n,base+h),at(min(n,j+4)*length/n,base+h),r,c,6)


def _arch(d):
    from detail.sites.northbridge import BRACES, crown, station
    m,p,point,length,half = d.m,d.p,d.upper,d.length,d.half

    # Two offset crowns, the taller one seen behind the lower one from downstream.
    def path(t,side):
        return crown(point,length,half,t,side)

    for sign in (-1,1):
        hangers=[]
        for j in range(1,20):
            t=j/20
            hangers.append((t,t+sign*.066*4*t*(1-t),.075,7))
            if j%2==0:
                hangers.append((t,t-sign*.072,.052,6))
        # Sample the actual rib at each connection. A cable aimed at the
        # analytic curve between two mesh rings misses the chord centre.
        joints={0.,1.,*BRACES,*(t for _,t,_,_ in hangers)}
        if sign>0:
            joints.update(t+.071 for t in BRACES)
        samples=joints.union(i/64 for i in range(1,64)
                             if min(abs(i/64-t) for t in joints)>.004)
        rings=[]
        glow=[]
        for t in sorted(samples):
            x,y,z=path(t,sign)
            a,b=path(t-.0005,sign),path(t+.0005,sign)
            theta=atan2(b[1]-a[1],b[0]-a[0])
            slope=atan2(b[2]-a[2],dist(a[:2],b[:2]))
            nx,ny=-sin(theta),cos(theta)
            # Section axes are transverse and normal to the rising arch.
            ux,uy,uz=-cos(theta)*sin(slope),-sin(theta)*sin(slope),cos(slope)
            def section(v,h):
                return (x+v*nx+h*ux,y+v*ny+h*uy,z+h*uz)
            depth=1.04-.422*(4*t*(1-t))
            rings.append([section(.514*cos(j*tau/12),depth*sin(j*tau/12)) for j in range(12)])
            glow.append(section(.511*sign,0))
        _sweep(m,rings,p['rib'])
        for a,b in zip(glow,glow[1:]):
            m.beam(a,b,.056,p['light'],6)
        sockets={}
        for t,u,r,n in hangers:
            if t not in sockets:
                sockets[t]=point(station(length,t),sign*(half-.235),.48)
            m.beam(sockets[t],path(u,sign),r,p['cable'],n)
        for seat in sockets.values():
            m.cyl(*seat,.165,.127,.81,p['satin'],8)
            m.cyl(seat[0],seat[1],seat[2]+.37,.147,.147,.108,p['ochre'],8)
    for t in BRACES:
        m.beam(path(t,-1),path(t,1),.202,p['rib'],10)
        m.beam(path(t,-1),path(t+.071,1),.075,p['satin'],7)


# Shared road datum with ground.py / city.py and the traffic clips (metres).
_ROAD = .07
_LANE = 3.
_EDGE = 2*_LANE
_STUB = 5.


class _Deck:
    """Stationed cross-sections, including the skew bend within each span."""
    def __init__(self, m, p, road, river, spec):
        self.m, self.p = m, p
        self.route, self.knots = _span(road,river)
        self.length = self.knots[-1]
        self.half = road['w']/2 + road['sw']
        self.street = road['w']/2
        self.arch = road['name']=='arch'
        self.rise = spec.get('deckRise',6.96)
        self.depth = spec.get('deckThickness',.96)
        self.soffit = _ROAD+self.rise-self.depth
        if (abs(self.soffit-_ROAD-spec.get('clearHeight',6.))>1e-6 or
                self.soffit < _ROAD+6-1e-6 or self.rise < 6.96-1e-6):
            raise ValueError('Inconsistent deck and clearance dimensions for '+road['name'])
        self.lo, self.hi = -_STUB, self.length+_STUB

    def point(self,s,v,z):
        # Bisector at an exact knot, as used by the close-up steelwork.
        x,y = self.route(s)
        a,b = self.route(s-.001),self.route(s+.001)
        dx,dy = b[0]-a[0],b[1]-a[1]
        scale = v/hypot(dx,dy)
        return x-dy*scale,y+dx*scale,z

    def upper(self,s,v,z):
        return self.point(s,v,z+self.rise)

    def stations(self,a,b):
        return [a]+[s for s in self.knots if a<s<b]+[b]

    def sweep(self,a,b,profile,color):
        _sweep(self.m,[[self.point(s,v,z) for v,z in profile]
                       for s in self.stations(a,b)],self.p[color])

    def band(self,a,b,v,w,z,h,color):
        l,r = v-w/2,v+w/2
        self.sweep(a,b,[(l,z),(r,z),(r,z+h),(l,z+h)],color)

    def stripe(self,a,b,v,w,z,color):
        stations = self.stations(a,b)
        for start,end in zip(stations,stations[1:]):
            self.m.face([self.point(s,u,z) for s,u in
                         ((start,v-w/2),(end,v-w/2),(end,v+w/2),(start,v+w/2))],
                        self.p[color])

    def box(self,s,v,z,w,d,h,color):
        x,y,_ = self.point(s,v,z)
        u,t,_ = self.point(s+.05,0,z)
        a,b,_ = self.point(s-.05,0,z)
        self.m.box(x,y,z,w,d,h,self.p[color],atan2(t-b,u-a))


def _slabs(d):
    h = d.half
    # The skiffs' cabin tops reach -.311. Keep the shallow existing floor
    # and its floorbeams below, carrying the deep trusses above the water.
    d.sweep(0,d.length,[(-h+.61,-.174),(h-.61,-.174),(h,-.078),
                        (h,.036),(-h,.036),(-h,-.078)],'steel')
    # The soffit turns up over the widened road margins. All transverse
    # structure fits inside the .96 m envelope, including the wearing course.
    z,t = d.soffit,_ROAD+d.rise
    d.sweep(d.lo,d.hi,[(-h,z+.29),(-4.8,z+.12),(-3.2,z),
                       (3.2,z),(4.8,z+.12),(h,z+.29),
                       (h,t-.08),(-h,t-.08)],'steel')
    d.band(d.lo,d.hi,0,2*h,t-.08,.08,'road')
    for side in (-1,1):
        d.band(d.lo,d.hi,side*(h+_EDGE+.30)/2,h-_EDGE-.30,t,.05,'satin')
        d.band(d.lo,d.hi,side*(h-.09),.18,z+.21,.55,'rib')
        d.band(d.lo,d.hi,side*(h+.005),.04,z+.31,.095,'ochre')
        _shoulder(d,side)


def _shoulder(d,side):
    # Keep the existing asphalt and both vehicle paths at .07. A cambered
    # strip covers the old edge marking and kerb, and tapers into each bank.
    # Only descend after clearing the .135 kerb at the old street width.
    edge = d.street-.32
    taper = 8*(_EDGE-d.street+.15)/(_EDGE-edge)
    sections = [(-8,edge+.10,.09),(-taper,d.street-.05,.15)]
    sections += [(s,6.30,.15) for s in d.knots]
    sections += [(d.length+taper,d.street-.05,.15),(d.length+8,edge+.10,.09)]
    rings = []
    for s,w,z in sections:
        profile = [(3.35,.04),(w,.04),(w,z),(min(5.28,w-.20),z),(3.35,.07)]
        rings.append([d.point(s,side*v,y) for v,y in profile[::side]])
    _sweep(d.m,rings,d.p['road'])
    for s,sign in ((0,-1),(d.length,1)):
        ends = [(s,_EDGE,.16),(s+sign*taper,d.street-.15,.16),(s+sign*8,edge,.096)]
        for a,b in zip(ends,ends[1:]):
            d.m.face([d.point(q,side*(v+u),y) for (q,v,y),u in
                      ((a,-.07),(b,-.07),(b,.07),(a,.07))][::side*sign],d.p['white'])


def _markings(d,upper,connected=False):
    # Existing double yellow centreline on the lower road comes from avenues.
    z = _ROAD+.016+(d.rise if upper else 0)
    white = 'white' if upper else 'reflective'
    a,b = 0,d.length
    if upper:
        # Match the approach paint at the exact end sections. Legacy decks
        # without approaches stop the lines short of the concrete barrier.
        inset = 0 if connected else .5
        a,b = d.lo+inset,d.hi-inset
        for v in (-.144,.144):
            d.stripe(a,b,v,.13,z,'yellow')
    for side in (-1,1):
        d.stripe(a,b,side*_EDGE,.14,z if upper else .16,white)
        if upper and connected:
            # One more dash on each five-metre extension before the joint.
            for start in (d.lo+1.2,d.length+1):
                d.stripe(start,start+2.8,side*_LANE,.15,z,white)
        n = round(d.length/7)
        for i in range(n):
            mid = d.length*(i+.5)/n
            d.stripe(mid-1.4,mid+1.4,side*_LANE,.15,z,white)
        # Right-hand traffic. Straight arrows in both lanes.
        for s in (d.length*.24,d.length*.76):
            for lane in (.5,1.5):
                v = side*lane*_LANE
                def arrow(x,y):
                    u = v-side*y
                    camber = 0 if upper else max(0,abs(u)-3.35)*.08/(5.28-3.35)
                    return d.point(s-side*x,u,z+camber)
                d.m.face([arrow(x,y) for x,y in
                          ((-1.9,-.09),(1.23,-.09),(1.23,.09),(-1.9,.09))],d.p[white])
                for sign in (-1,1):
                    d.m.face([arrow(x,y*sign) for x,y in
                              ((1.9,0),(.62,.55),(.62,.30),(1.23,0))][::sign],
                             d.p[white])


def _edges(d,side,upper):
    # Stagger the openings for the skew quay walks, closing the parapet
    # all the way to land on the opposite side of each landing.
    skew = 1 if d.arch else -1
    a,b = (d.lo,d.hi) if upper else ((4.7,d.length) if side==skew else (0,d.length-4.7))
    offset = d.rise if upper else 0
    h = d.half
    for v,w,z,t,c in ((h-.17,.34,.018,.231,'satin'),(h-.088,.235,-.151,.219,'rib'),
                      (h+.04,.028,-.115,.081,'light'),(h-.193,.283,.242,.183,'steel')):
        d.band(a,b,side*v,w,z+offset,t,c)
    if upper:
        # Keep the original main-span post pitch for the detailed clamps.
        for start,end,omit in ((a,0,ceil(-a/2.32)),(0,d.length,None),(d.length,b,0)):
            _guard(d.m,d.p,lambda s,z:d.upper(start+s,side*(h-.16),z),
                   end-start,.198,omit_post=omit)
    else:
        _guard(d.m,d.p,lambda s,z:d.point(a+s,side*(h-.16),z),b-a,.198)
    # Separate footways from traffic, leaving the riverside path crossings
    # open on the lower level. Light the lower deck from its outside girders.
    v = side*(_EDGE+(.43 if upper else .31))
    base = offset+.12 if upper else .15
    d.band(a,b,v,.19,base-.035,.19,'satin')
    d.band(a,b,v,.15,base+.58,.17,'steel')
    d.band(a,b,v,.164,base+.71,.052,'rib')
    count = ceil((b-a)/3.6)
    for i in range(count+1):
        d.box(a+(b-a)*i/count,v,base+.37,.11,.10,.50,'steel')
    if not upper:
        # Flush grates between the lower edge line and the crash barrier.
        for j in range(6):
            s = 12+(d.length-24)*j/5
            d.box(s,side*6.14,.151,.72,.13,.008,'steel')
            for k in range(-4,5):
                d.box(s+k*.072,side*6.14,.157,.025,.12,.006,'satin')
        d.band(d.lo,d.hi,side*(h-.85),.30,d.soffit+.06,.19,'steel')
        for i in range(10):
            s = d.length*(i+.5)/10
            d.band(s-1.6,s+1.6,side*(h-.85),.21,d.soffit+.04,.045,'light')
            # Recessed fittings stay above the six-metre envelope.
            d.band(s-1.76,s+1.76,side*4.55,.42,d.soffit+.083,.065,'steel')
            d.band(s-1.66,s+1.66,side*4.55,.32,d.soffit+.077,.012,'led')


def _lighting(d,side):
    # Raise the complete mast (including the old luminous strip), moving
    # T2 inboard to clear the inclined network hangers.
    offset = d.half-(1.43 if d.arch else .63)
    for i in range(4):
        s = (i+.52)*d.length/4
        def at(v,z):
            return d.upper(s,side*(offset-v),z)
        for a,b,r,c in (((0,.125),(.24,5.246),.074,'steel'),
                        ((.24,5.246),(1.67,5.47),.093,'steel'),
                        ((1.49,5.327),(.63,5.192),.092,'light')):
            d.m.beam(at(*a),at(*b),r,d.p[c])


def _arch_pier(d,s,side):
    """T2: one centred, chamfered pier from submerged footing to arch shoe."""
    v = side*(d.half+.16)
    z = d.soffit
    concrete = mat('Bridge • cast concrete','b2b5af',.86)

    def solid(material,*levels):
        # Horizontal octagons (elevation, half-length, half-width, chamfer).
        rings = []
        for height,x,y,c in levels:
            profile = ((-x+c,-y),(x-c,-y),(x,-y+c),(x,y-c),
                       (x-c,y),(-x+c,y),(-x,y-c),(-x,-y+c))
            rings.append([d.point(s+a,v+b,height) for a,b in profile])
        _sweep(d.m,rings,material)

    # The shore cuts diagonally through both landings. Two foundations are
    # buried and two are submerged (water -2.6). Keep the flare below grade.
    solid(concrete,(-5.65,1.86,1.38,.38),(-4.12,1.86,1.38,.38),
          (-3.82,1.56,1.08,.30))
    solid(concrete,(-4.08,1.32,.94,.26),(-.72,1.18,.85,.25),
          (-.40,1.06,.74,.23),(.54,1.01,.68,.22),
          (1.42,.78,.56,.18),(z-1.42,.78,.56,.18),
          (z-.35,1.35,.74,.24),(z+.27,1.48,.78,.26))
    solid(d.p['steel'],(-.46,1.28,.88,.24),(-.25,1.38,.92,.28),(-.04,1.38,.92,.28))
    # One crosshead per bank, within the upper slab depth. Nothing hangs
    # below the shallow lower deck across the channel.
    if side<0:
        d.box(s,0,z+.40,2.32,2*(abs(v)+.54),.68,'steel')
    solid(d.p['steel'],(z+.12,1.57,.85,.25),(d.rise+.21,1.57,.85,.25),
          (d.rise+1.62,1.12,.69,.18),(d.rise+2.04,.82,.62,.16))
    solid(d.p['ochre'],(d.rise+.06,1.59,.87,.25),(d.rise+.18,1.59,.87,.25))
    # Projecting cheek and pin through the arch seat, on the river face.
    def pin(offset):
        return d.upper(s,v+side*offset,1.02)
    for a,b,r,c in ((.64,.83,.55,'satin'),(.80,.88,.40,'steel'),
                    (.86,.90,.27,'light'),(.89,.93,.23,'ochre')):
        d.m.beam(pin(a),pin(b),r,d.p[c],16)


def _structure(d,side):
    # Open side frames leave the centre free for boats below and buses
    # above. T2's paired arches carry its upper chord. T5 uses a Warren web.
    v = side*(d.half+.16)
    a,b = 5.35,d.length-5.35
    if d.arch:
        from detail.sites.northbridge import SPRING
        a,b = SPRING,d.length-SPRING
    n = 8 if d.arch else 12
    d.band(a,b,v,.42,-.13,.52,'steel')
    d.band(d.lo,d.hi,v,.42,d.soffit+.03,.59,'steel')
    d.band(a,b,v,.46,.31,.105,'ochre')
    d.band(d.lo,d.hi,v,.46,d.soffit+.025,.105,'ochre')
    for i in range(n+1):
        s = a+(b-a)*i/n
        end = i in (0,n)
        low,high = .23,d.soffit+.23
        if end and d.arch:
            _arch_pier(d,s,side)
            sign = -1 if i==0 else 1
            d.box(s+sign*6.8,v,high,.96,.53,.55,'steel')
            d.m.beam(d.point(s,v,2.98),d.point(s+sign*6.8,v,high),.23,d.p['rib'],8)
            continue
        if end:
            d.box(s,v,-1.68,1.75,1.38,3.42,'satin')
            d.box(s,v,-.25,2.22,1.68,.46,'steel')
        width = .89 if end else .35
        d.box(s,v,(high+low)/2,width,.40,high-low,'rib')
        for z in (low,high):
            d.box(s,v,z,width+.35,.51,.43,'steel')
            d.box(s,v+side*.27,z,.31,.07,.31,'ochre')
        if i<n and not d.arch:
            y,z = (low,high) if i%2==0 else (high,low)
            d.m.beam(d.point(s,v,y),d.point(s+(b-a)/n,v,z),.216,d.p['rib'],8)
        if end:
            # Knee brackets support the short cantilevers without putting
            # a wall or ramp in the riverside walking/cycling route.
            sign = -1 if i==0 else 1
            d.m.beam(d.point(s,v,2.98),d.point(s+sign*6.8,v,high),.23,d.p['rib'],8)
            # Side drain, socket and shoes at the two abutments.
            u = v+side*.48
            d.m.beam(d.point(s,u,.12),d.point(s,u,high),.108,d.p['satin'],8)
            for z in (.47,2.86,5.56,high):
                d.box(s,(u+v)/2,z,.33,.76,.108,'steel')


def _lower_signal(d,s,sign,v):
    z = d.soffit+.45
    d.box(s,v,z,.14,1.43,.83,'steel')
    for a,b in (((0,.32),(0,-.30)),((-.38,.041),(0,-.30)),((.38,.041),(0,-.30))):
        d.m.beam(d.point(s+sign*.08,v+a[0],z+a[1]),
                 d.point(s+sign*.08,v+b[0],z+b[1]),.054,d.p['go'],6)


def _terminal(d,sign,connected=False):
    s = d.lo if sign<0 else d.hi
    if connected:
        # Keep the signals on the two incoming lower lanes. The approach
        # starts directly at this cross-section, including the side rails.
        for i in (-1.5,-.5,.5,1.5):
            if i*sign>0:
                _lower_signal(d,s,sign,i*_LANE)
        return
    # Older plans have no approach mesh. Retain the full-width closure
    # and the original part order used by the legacy geometry checks.
    t = _ROAD+d.rise
    d.box(s-sign*.22,0,t+.52,.44,2*d.half,1.04,'steel')
    d.box(s-sign*.22,0,t+1.06,.46,2*d.half,.085,'rib')
    for k in range(-7,8):
        v = k*1.04
        for face in (-1,1):
            q = s-sign*.22+face*.23
            d.m.beam(d.point(q,v-.24,t+.19),d.point(q,v+.24,t+.87),.114,d.p['ochre'],6)
    for i in (-1.5,-.5,.5,1.5):
        v = i*_LANE
        d.box(s-sign*.22,v,t+1.46,.12,.085,.82,'satin')
        d.box(s-sign*.22,v,t+1.92,.16,1.26,1.18,'steel')
        for face in (-1,1):
            q = s-sign*.22+face*.087
            for hand in (-1,1):
                d.m.beam(d.point(q,v-hand*.41,t+1.52),d.point(q,v+hand*.41,t+2.32),
                         .083,d.p['stop'],6)
        if i*sign>0:
            _lower_signal(d,s,sign,v)
    for side in (-1,1):
        x,y,z = d.point(s-sign*.22,side*(d.half-.61),t+1.23)
        d.m.cyl(x,y,z,.14,.12,.32,d.p['light'],8)


def _vehicle(m,p,road,river,spec,connected=False):
    d = _Deck(m,p,road,river,spec)
    _slabs(d)
    for upper in (False,True):
        _markings(d,upper,connected)
        for side in (-1,1):
            _edges(d,side,upper)
    for side in (-1,1):
        _structure(d,side)
        _lighting(d,side)
        _terminal(d,side,connected)
    if d.arch:
        _arch(d)


def _walk(m,p,data):
    y=-45.
    west,east=data['walkEnds']
    a,b=_bank(data['island'],y,0),_bank(data['island'],y,2)
    spans=[(west[0]+8,a+3),(b-3,east[0]-8)]
    for i,(lo,hi) in enumerate(spans):
        length=hi-lo
        mid=(lo+hi)*.5
        m.box(mid,y,-.005,length,6.36,.30,p['steel'])
        n=ceil(length/.34)
        for j in range(n):
            x=lo+length*(j+.5)/n
            m.box(x,y,.1825,length/n-.009,6.4,.095,p['wood'][(j*11+j//3)%4])
        for sign in (-1,1):
            edge=y+sign*3.08
            m.box(mid,edge,-.027,length,.24,.31,p['steel'])
            m.box(mid,edge+sign*.113,-.082,length,.059,.097,p['light'])
            m.box(mid,edge+sign*.096,.114,length,.076,.109,p['wood'][1])
            # Leave pedestrian openings wherever the deck crosses a bank walk.
            x=_bank(data['river'],edge,i*2)+(10 if i else -10)
            start,end=(lo,min(hi,x-4.23)) if i else (max(lo,x+4.23),hi)
            if end>start:
                _guard(m,p,lambda s,z:(start+s,edge,z),end-start,.229,True)
    return spans


def build_crossings(data):
    mesh=Urban('Silverville | Silver Creek crossings')
    palette=_paint()
    riverfront=data.get('riverfront',{})
    specs=riverfront.get('bridges',{})
    connected=bool(riverfront.get('approaches'))
    for code,name in (('T2','arch'),('T5','south bridge')):
        road=next(r for r in data['roads'] if r['name']==name)
        _vehicle(mesh,palette,road,data['river'],specs.get(code,{}),connected)
    _walk(mesh,palette,data)
    if connected:
        from riverfront.approaches import build_approaches
        build_approaches(mesh,palette,data)
    return mesh.finish()
