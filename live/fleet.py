"""Instanced Silverville transport. +X forward, Y port, Z up. Units are metres."""
from math import tau, sin, cos
from urban_utils import Urban, mat


def _coat(name, color, rough=.34, metal=.18, light=0):
    return mat('Transit ' + name, color, rough, metal, light)


def _palette():
    return dict(
        rubber=_coat('Tyres', '181d24', .83, 0),
        ink=_coat('Graphite', '26303c', .42, .26),
        rim=_coat('Machined alloy', 'd6e0e1', .24, .63),
        glass=_coat('Glazing', '284455', .12, .31),
        white=_coat('Porcelain', 'f7f7ef'),
        teal=_coat('Lagoon', '00a599', .28, .21),
        sun=_coat('Sunflower', 'ffbb27'),
        deck=_coat('Teak', 'bc8354', .7, 0),
        led=_coat('Daytime running light', 'def5ff', .28, .02, 2.2),
        red=_coat('Tail lamps', 'ff3526', .31, .04, 1.45),
        amber=_coat('Route display', 'ffb038', .39, 0, 2.5),
    )


def _section(z, rear, front, half, chamfer=.14):
    """Counterclockwise bevelled rectangle in a horizontal plane."""
    c = chamfer
    return [(rear+c,-half,z), (front-c,-half,z), (front,-half+c,z),
            (front,half-c,z), (front-c,half,z), (rear+c,half,z),
            (rear,half-c,z), (rear,-half+c,z)]


def _loft(m, paint, *levels):
    rings = [_section(*s) if isinstance(s, tuple) else s for s in levels]
    n = len(rings[0])
    faces = [tuple(reversed(range(n)))]
    for k in range(len(rings)-1):
        start = k*n
        for i in range(n):
            a, b = start+i, start+(i+1)%n
            faces.append((a, b, b+n, a+n))
    faces.append(tuple(range(n*(len(rings)-1), n*len(rings))))
    m.add([v for ring in rings for v in ring], faces, paint)


def _side(m, s, xy, paint):
    # x, absolute y, z. Polygon CCW in the XZ projection when viewed from the door side.
    q = [(x,s*y,z) for x,y,z in xy]
    m.face(q if s < 0 else q[::-1], paint)


def _end(m, s, x, y, z, w, h, paint):
    q = [(s*x, y+dy*w/2, z+dz*h/2) for dy,dz in ((-1,-1),(1,-1),(1,1),(-1,1))]
    m.face(q if s>0 else q[::-1], paint)


def _wheels(m, p, axles, width, r):
    # Open spoke alloy inserts are separate faces so the tyre stays visibly recessed.
    for x in axles:
        for s in (-1,1):
            outside = width+.042
            # Explicit angular alignment puts one vertex of each tyre at z=0.
            ys=sorted([s*(width-r*.66),s*outside])
            m.rings([(x+r*cos(j*tau/12),y,r-r*sin(j*tau/12))
                     for y in ys for j in range(12)],12,p['rubber'])
            def disc(t, radius, off):
                return (x+radius*r*cos(t),s*(outside+off),r+radius*r*sin(t))
            def plate(q, c):
                m.face(q if s<0 else q[::-1],p[c])
            plate([disc(i*tau/12,.70,.008) for i in range(12)],'rim')
            plate([disc(i*tau/10,.57,.014) for i in range(10)],'ink')
            for j in range(5):
                t=j*tau/5
                plate([disc(0,0,.022), disc(t-.10,.60,.022), disc(t+.22,.60,.022)],'rim')
            plate([disc(i*tau/6,.20,.028) for i in range(6)],'rim')


def _fascia(m, p, half_l, half_w, belt, car=True):
    for s in (-1,1):
        x=half_l+.006
        _end(m,s,x,0,.483,half_w*1.36,.165,p['ink'])
        _end(m,s,x+.012,0,.485,.478,.126,p['white'] if s>0 else p['sun'])
        for side in (-1,1):
            _end(m,s,x,side*(half_w-.355),belt-.152,.382,.104,p['led' if s>0 else 'red'])
        if car:
            _end(m,s,x,0,belt-.152,2*half_w-1.08,.035,p['led' if s>0 else 'red'])


def _car(m, p, i):
    # length, width, shoulder height, glass height, rear glass foot, roof rear,
    # windscreen foot, roof front, tyre radius, paint. Different wheelbases and rooflines.
    l, w, b, rise, boot, back, toe, head, r, hue = (
        (4.64,1.87,.945,.432,-1.83,-.95,1.12,.35,.337,'e9eeef'),
        (4.52,1.89,1.08,.532,-2.08,-1.78,1.18,.47,.368,'315c79'),
        (4.12,1.80,1.02,.482,-1.92,-1.43,1.27,.57,.321,'fcb02d'),
        (4.45,1.92,.89,.398,-1.80,-.81,.97,.23,.342,'ce3f35'),
        (4.71,1.86,1.01,.478,-2.17,-1.77,1.18,.43,.349,'6c837e'),
        (4.32,1.82,1.00,.51,-1.96,-1.50,1.31,.57,.339,'49b8b5'),
        (4.78,1.91,.99,.456,-1.91,-1.03,1.22,.45,.351,'343844')
    )[i]
    a,w=l/2,w/2
    c=_coat('Finish %d'%i,hue,.245,.35)
    _loft(m,c,(.197,-a+.14,a-.16,w-.087,.18),(.391,-a,a,w,.136),
          (b-.088,-a,a,w,.145),(b,-a+.108,a-.14,w-.049,.205))
    _loft(m,p['glass'],(b-.018,boot,toe,w-.063,.11),(b+rise,back,head,w-.21,.14))
    roof = p['ink'] if i in (1,2,5) else c
    _loft(m,roof,(b+rise-.011,back-.035,head+.03,w-.188,.145),
          (b+rise+.062,back+.031,head-.052,w-.239,.127))
    _wheels(m,p,(-l*.303,l*.304),w,r)
    _fascia(m,p,a,w,b)
    for s in (-1,1):
        # Pillars lean inward with the side glazing.
        for u,v,half,finish in ((boot+.146,back+.144,.069,c),(-.25,-.316,.046,p['ink']),
                                (toe-.124,head-.138,.046,c)):
            _side(m,s,[(u-half,w-.053,b),(u+half,w-.053,b),
                       (v+half,w-.196,b+rise),(v-half,w-.196,b+rise)],finish)
        for dx in (-1.13,-.11):
            _side(m,s,[(dx,w+.009,b-.19),(dx+.157,w+.009,b-.19),
                       (dx+.157,w+.009,b-.145),(dx,w+.009,b-.145)],p['rim'])
        m.box(toe-.28,s*(w+.022),b+.068,.157,.212,.113,c)
    if i in (1,4):
        for s in (-1,1):
            m.box((back+head)/2,s*(w-.32),b+rise+.093,head-back-.17,.055,.068,p['rim'])
    elif i in (2,5):
        m.box(-.29,0,b+rise+.128,.244,.79,.14,p['amber'])
        m.box(-.29,0,b+rise+.11,.251,.46,.08,p['ink'])
    else:
        m.box((back+head)/2,0,b+rise+.065,head-back-.31,1.04,.022,p['glass'])


def _van(m,p):
    _loft(m,p['white'],(.22,-2.59,2.54,.91),(.4,-2.7,2.7,1.005),
          (1.17,-2.7,2.7,1.005),(1.25,-2.67,2.55,.983))
    _loft(m,p['glass'],(1.22,.52,2.18,.966,.11),(2.24,.52,1.595,.842,.112))
    _loft(m,p['white'],(1.18,-2.7,.687,1.005),(2.30,-2.67,.687,.952),
          (2.43,-2.57,.617,.856))
    _loft(m,p['white'],(2.20,.51,1.65,.879),(2.318,.52,1.578,.837))
    for s in (-1,1):
        _side(m,s,[(-2.47,1.016,1.29),(-1.93,1.016,1.29),(-1.39,.972,2.12),(-1.93,.972,2.12)],p['teal'])
        _side(m,s,[(-1.8,1.016,1.29),(-1.51,1.016,1.29),(-.975,.972,2.12),(-1.26,.972,2.12)],p['sun'])
        m.box(.45,s*1.008,1.126,.21,.034,.073,p['ink'])
        m.box(1.67,s*1.041,1.51,.167,.243,.302,p['ink'])
        m.box(-1.08,s*1.009,.894,2.77,.019,.072,p['teal'])
        _end(m,-1,2.707,.805*s,1.24,.09,.473,p['red'])
    m.box(-2.696,0,1.265,.052,.036,1.68,p['ink'])
    _wheels(m,p,(-1.715,1.744),1.005,.385)
    _fascia(m,p,2.70,1.005,1.11,False)


def _bus(m,p):
    _loft(m,p['teal'],(.205,-5.86,5.88,1.158),(.392,-6,6,1.233),
          (1.16,-6,6,1.233),(1.25,-5.98,5.992,1.205))
    _loft(m,p['glass'],(1.21,-5.967,5.982,1.208),(2.878,-5.967,5.816,1.208))
    _loft(m,p['white'],(2.80,-5.987,5.856,1.236),(3.003,-5.92,5.77,1.218),
          (3.079,-5.805,5.66,1.13))
    _wheels(m,p,(-3.466,3.535),1.233,.504)
    _fascia(m,p,6,1.233,1.15,False)
    for s in (-1,1):
        m.box(-.04,s*1.213,2.638,11.55,.031,.102,p['ink'])
        for k in range(-4,5):
            m.box(k*1.25,s*1.211,1.971,.087,.036,1.616,p['ink'])
        m.box(-.09,s*1.239,1.071,11.45,.023,.097,p['white'])
        m.box(5.64,s*1.335,2.293,.142,.375,.07,p['ink'])
        m.box(5.59,s*1.49,2.153,.137,.139,.364,p['ink'])
        _end(m,-1,6.012,s*1.006,.781,.112,.566,p['red'])
    for x in (-.962,4.816):
        m.box(x,-1.239,1.422,1.334,.062,2.37,p['ink'])
        for s in (-1,1):
            m.box(x+s*.318,-1.286,1.5,.535,.043,1.87,p['glass'])
            m.box(x+s*.318,-1.318,.704,.512,.021,.065,p['amber'])
    m.box(-1.313,0,3.18,5.781,1.886,.244,p['white'])
    for x in (-3.2,-1.84):
        m.cyl(x,0,3.311,.516,.516,.045,p['ink'],12)
        for dy in (-.24,0,.24):
            m.box(x,dy,3.335,.85,.052,.027,p['rim'])
    m.box(2.38,0,3.113,1.99,1.24,.085,p['ink'])
    for x in (1.97,2.79):
        m.box(x,0,3.157,.769,1.11,.026,p['glass'])
    # Amber 6A destination board, built entirely from outward-facing dots.
    m.box(5.871,0,2.563,.095,2.03,.451,p['rubber'])
    for row,bits in enumerate(('1110110','1001001','1111111','1011001','1111001')):
        for col,b in enumerate(bits):
            if b=='1':
                _end(m,1,5.93,-.787+col*.083,2.71-row*.072,.063,.053,p['amber'])
    for k in range(6):
        _end(m,1,5.93,-.003+k*.155,2.565,.119,.086,p['amber'])


def _bow(z, rear, front, w):
    """Swept, double-chined bow with a wide transom."""
    l=front-rear
    edge=[(rear,w*.75),(rear+.052*l,w),(front-.28*l,w),
          (front-.114*l,w*.722),(front-.036*l,w*.323),(front,w*.087)]
    return [(x,-y,z) for x,y in edge]+[(x,y,z) for x,y in reversed(edge)]


def _boat(m,p,ferry):
    l,w=(6.5,2.017) if ferry else (3.0,1.108)
    z=1.012 if ferry else .60
    accent=p['sun'] if ferry else p['teal']
    _loft(m,accent,_bow(-.51,-l+.36,l*.775,w*.69),_bow(.071,-l+.128,l*.933,w*.921),
          _bow(z-.11,-l+.02,l-.04,w-.04))
    _loft(m,p['ink'],_bow(z-.134,-l,l,w),_bow(z-.031,-l,l,w))
    _loft(m,p['white'],_bow(z-.051,-l+.04,l-.058,w-.036),_bow(z,-l+.066,l-.095,w-.079))
    if ferry:
        _loft(m,p['white'],(.967,-4.99,4.433,1.68,.423),(1.68,-4.916,4.346,1.66,.38))
        _loft(m,p['glass'],(1.65,-4.911,4.33,1.647,.369),(3.046,-4.69,3.591,1.475,.287))
        _loft(m,accent,(3.023,-4.983,3.853,1.651,.344),(3.235,-4.811,3.718,1.536,.342))
        for s in (-1,1):
            for i in range(8):
                x=-4.019+i*1.038
                _side(m,s,[(x-.057,1.655,1.684),(x+.057,1.655,1.684),
                           (x-.072,1.484,3.022),(x-.186,1.484,3.022)],p['white'])
            m.box(-.258,s*1.674,1.486,8.331,.043,.135,accent)
            m.box(-.63,s*.691,3.244,6.686,1.155,.052,p['glass'])
            for x in (-3.15,-1.95,-.75,.45,1.65):
                m.box(x,s*.691,3.271,.058,1.149,.026,p['rim'])
            m.box(3.507,s*1.483,3.221,.15,.17,.167,p['red'] if s>0 else p['teal'])
            for x in (-5.42,-2.2,1.27):
                m.cyl(x,s*2.018,.781,.131,.15,.80,p['ink'],8)
        m.cyl(2.423,0,3.854,.07,.045,1.271,p['rim'],8)
        m.cyl(2.423,0,4.48,.098,.075,.146,p['led'],8)
        m.box(2.423,0,4.105,.162,1.422,.16,p['white'])
        m.box(3.98,0,1.247,1.114,1.302,.318,p['white'])
        m.box(4.539,0,1.311,.026,1.01,.121,p['led'])
    else:
        m.box(-.787,0,.605,3.777,1.688,.041,p['deck'])
        for s in (-1,1):
            m.box(-1.133,s*.858,.807,3.181,.216,.451,p['white'])
            m.box(-.791,s*.414,.813,.616,.639,.411,p['white'])
            m.box(-1.065,s*.414,1.116,.129,.647,.486,p['deck'])
            m.beam((-1.46,s*.803,.934),(-.84,s*.803,2.203),.042,p['rim'])
            m.beam((.601,s*.803,.934),(.43,s*.803,2.203),.042,p['rim'])
        _loft(m,p['white'],(.59,.035,1.129,.807),(.994,.032,.868,.803))
        _loft(m,p['glass'],(.97,.22,.828,.756),(1.455,.072,.289,.702,.078))
        m.box(-.313,0,2.209,1.947,1.93,.088,p['ink'])
        m.box(-.313,0,2.269,1.72,1.79,.039,p['teal'])
        m.box(-2.569,0,.831,.415,1.343,.451,p['white'])
        m.box(1.755,0,.614,1.082,1.034,.095,p['deck'])
    # Stainless guard rails follow the angle of the bow.
    for s in (-1,1):
        rail=[]
        for u,v in ((.36,.905),(.481,.815),(.701,.616),(.869,.279),(.909,0)):
            foot=(l*u,s*w*v,z)
            cap=(*foot[:2],z+(.789 if ferry else .394))
            if s>0 or v:
                m.beam(foot,cap,.034,p['rim'])
            if rail:
                m.beam(rail[-1],cap,.041,p['rim'])
            rail.append(cap)


def make_fleet():
    """Return unparented prototype collections. The caller places the instances."""
    p=_palette()
    fleet={}
    for i in range(7):
        name='car'+str(i)
        mesh=Urban(name)
        _car(mesh,p,i)
        fleet[name]=mesh.finish()
    for name, builder, args in (('van',_van,()),('bus',_bus,()),
                                ('ferry',_boat,(True,)),('skiff',_boat,(False,))):
        mesh=Urban(name)
        builder(mesh,p,*args)
        fleet[name]=mesh.finish()
    return fleet
