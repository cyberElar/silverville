"""East-bank public playing fields. XY metres, CCW rotation from east."""
from math import cos, sin, pi, tau, hypot
from random import Random



SITE = (62., -240., 80., 50., 1.74)
AREA = SITE
_X, _Y, _W, _D, _A = SITE
_C, _S = cos(_A), sin(_A)


def _xy(u, v):
    return _X+u*_C-v*_S, _Y+u*_S+v*_C


_FX, _FY = -11., -1.
_BX, _BY = 24., 8.
PITCH = (*_xy(_FX, _FY), 44., 24., _A)
COURT = (*_xy(_BX, _BY), 14., 15., _A)


def _gate(v):
    # The first straight segment of lane 29 runs from the east quay to
    # (68.7316,-181.9341). Its southern sidewalk edge is 5.55 m from axis.
    dx, dy = 68.7316-3.0885, -181.9341+201.6588
    x, y = _xy(0, v)
    return (dy*(x-3.0885)-dx*(y+201.6588)-5.55*hypot(dx,dy))/(dx*_S-dy*_C)


def add_park(data, trees, bench=None):
    """Build fixed features; feed the surrounding trees into the shared forest."""
    from urban_utils import Urban, mat
    m = Urban('East bank • Community playing fields')
    rng = Random(902)
    def paint(name, rgb, rough=.75, metal=0):
        return mat('Playing fields / '+name, rgb, rough, metal)
    lawn = paint('Meadow', '7f9d58')
    grass = [paint('Grass '+c,c) for c in ('487f46','538e4c')]
    stone = paint('Permeable paving', 'd4cbb4')
    lime = paint('Chalk', 'fff9e5')
    ink = paint('Powdercoat', '233d41', .39, .32)
    wood = paint('Bench slats', 'ab7145')
    teal = paint('Blue sport surface', '2a7b89')
    orange = paint('Clay sport surface', 'ca6343')
    gold = paint('Sculpture', 'd99138', .32, .58)
    green = [paint('Shrub '+c,c) for c in ('345b3c','47714b','608446','94a455')]
    def pt(u,v,h):
        return (*_xy(u,v),h)
    def block(u,v,h,w,d,t,c):
        m.box(*pt(u,v,h),w,d,t,c,_A)
    def line(a,b,r,c,n=6):
        m.beam(pt(*a),pt(*b),r,c,n)
    def arc(u,v,h,r,width,c,a=0,b=tau,count=48):
        points=[]
        for i in range(count+1):
            t=a+(b-a)*i/count
            for rr in (r-width/2,r+width/2):
                points.append(pt(u+rr*cos(t),v+rr*sin(t),h))
        m.add(points,[(i,i+1,i+3,i+2) for i in range(0,2*count,2)],c)
    def mark(u,v,w,d,h=.219):
        block(u,v,h,w,d,.009,lime)
    def outline(u,v,w,d,h=.219):
        for s in [-1,1]:
            mark(u+s*w/2,v,.11,d+.11,h)
            mark(u,v+s*d/2,w-.11,.11,h)

    # Clear existing crowns over both the grounds and their short approach.
    def outside(t):
        dx,dy=t[0]-_X,t[1]-_Y
        u,v=dx*_C+dy*_S,dy*_C-dx*_S
        r=t[2]*.51+.36
        return (hypot(max(0,abs(u)-40),max(0,abs(v)-25))>r and
                hypot(max(0,40-u,u-49),max(0,abs(v+2)-1.6))>r)
    trees[:]=[t for t in trees if outside(t)]
    # The house yards sit at .155 m but the exposed base grass is at zero.
    block(0,0,.0845,_W,_D,.169,lawn)
    # Main entrance, tree walk, spectator path and both courts' short spurs.
    for u,v,w,d in [(27.925,-2,24.15,3.2),(14.5,-.5,2.7,32.1),
                    (-10.875,-15.5,48.05,2.1),(-10.875,14.5,48.05,2.1),
                    (-36,-.5,2.2,32.1)]:
        block(u,v,.172,w,d,.036,stone)
    a,b=-3.6,-.4
    ramp=[pt(40,a,.19),pt(_gate(a),a,.123),pt(_gate(b),b,.123),pt(40,b,.19)]
    m.rings([(x,y,0) for x,y,z in ramp]+ramp,4,stone)
    for v in [-4.35,.35]:
        block(39.22,v,.75,.76,1.44,1.2,stone)
        block(39.22,v,1.37,.78,1.46,.08,ink)
    # Alternating mowing directions on a small-sided public football pitch.
    block(_FX,_FY,.183,47,26.5,.032,grass[0])
    for i in range(11):
        block(_FX-20+4*i,_FY,.204,4,24,.012,grass[i%2])
    outline(_FX,_FY,44,24)
    mark(_FX,_FY,.115,23.88)
    arc(_FX,_FY,.226,3.55,.115,lime)
    for dx in [-16,0,16]:
        m.cyl(*pt(_FX+dx,_FY,.227),.15,.15,.012,lime,12)
    for s in [-1,1]:
        x=_FX+22*s
        for depth,width in [(6,13),(2.5,7)]:
            mark(x-s*depth,_FY,.11,width)
            for v in [-width/2,width/2]:
                mark(x-s*depth/2,_FY+v,depth-.1,.11)
        for v in [-1.65,1.65]:
            line((x,_FY+v,.21),(x,_FY+v,2.23),.066,lime,8)
            line((x,_FY+v,2.23),(x+s*1.23,_FY+v,.21),.046,lime)
        line((x,_FY-1.65,2.23),(x,_FY+1.65,2.23),.066,lime,8)
        for j in range(12):
            v=_FY-1.65+j*.3
            line((x,v,2.2),(x+s*1.23,v,.21),.012,lime,4)
        for j in range(8):
            u=x+s*1.23*j/7
            z=2.21-2*j/7
            line((u,_FY-1.65,z),(u,_FY+1.65,z),.012,lime,4)

    # Blue half court with contrasting key, free throw circle and a single hoop.
    block(_BX,_BY,.186,16.4,16.5,.046,teal)
    block(28.1,_BY,.212,5.8,4.9,.006,orange)
    outline(_BX,_BY,14,15,.224)
    for side in [-1,1]:
        mark(28.1,_BY+side*2.45,5.8,.088,.224)
        mark(30.21,_BY+side*6.75,1.58,.088,.224)
    mark(25.2,_BY,.09,4.9,.224)
    arc(25.2,_BY,.231,1.8,.095,lime)
    arc(29.42,_BY,.231,6.75,.099,lime,pi/2,pi)
    arc(29.42,_BY,.231,6.75,.099,lime,pi,1.5*pi)
    line((31.72,_BY,.21),(31.72,_BY,3.73),.102,ink,8)
    line((31.72,_BY,3.68),(29.82,_BY,3.68),.08,ink,8)
    block(29.82,_BY,3.72,.075,1.83,1.08,lime)
    for i in range(12):
        def rim(k):
            return (29.49+.235*cos(k*tau/12),_BY+.235*sin(k*tau/12),3.26)
        line(rim(i),rim(i+1),.025,orange)
        u,v,h=rim(i)
        line((u,v,h),(29.49+(u-29.49)*.68,_BY+(v-_BY)*.68,2.88),.011,lime,4)
    line((29.72,_BY,3.26),(29.82,_BY,3.26),.032,orange)

    # A shaded public lawn and two interlocking bronze arcs on a seat plinth.
    m.cyl(*pt(25,-8.7,.195),4.3,4.3,.047,stone,32)
    block(25,-4,.187,2.25,2,.026,stone)
    m.cyl(*pt(25,-8.7,.50),1.66,1.60,.57,ink,20)
    for s in [-1,1]:
        def loop(k):
            t=k*tau/30
            return (25+s*.41+1.4*sin(t), -8.7+s*.82*sin(t), 2.6-1.94*cos(t))
        for k in range(30):
            line(loop(k),loop(k+1),.155,gold,7)
    for u,v in [(-28,16.25),(-13,16.25),(2,16.25),(-21,-17.3),(-6,-17.3),(25,-14)]:
        if bench:
            bench(pt(u,v,.188),_A if v>0 else _A+pi)
            continue
        for offset in [-.18,0,.18]:
            block(u,v+offset,.61,2.9,.162,.092,wood)
        for offset in [-1,1]:
            block(u+offset,v,.37,.095,.48,.40,ink)
    for u,v in [(-35,20),(-25,21),(-17,20.5),(-7,21),(3,20.5),(12,21),(22,20.5),
                (31,21),(36,16),(36.5,7),(35,-9),(32,-18),(18,-18.8),(10,-21),
                (1,-21),(-10,-21),(-20,-20.5),(-29,-21),(-36,-19)]:
        trees.append([*_xy(u,v),rng.uniform(5.3,7.2),0])
        for k in range(5):
            dx,dy=rng.uniform(-1.8,1.8),rng.uniform(-1.,1.)
            r=rng.uniform(.4,.9)
            m.cyl(*pt(u+dx,v+dy,.41),r*.77,r,.50,rng.choice(green),7)
            m.cyl(*pt(u+dx,v+dy,.79),r,.22,.26,green[(k+1)%4],7)
    return m.finish()
