"""Pedestrian poses in metres. Forward +X, left +Y, ground Z=0."""
from math import cos, sin, sqrt, tau
from mathutils import Vector as V
from urban_utils import Urban, mat


# Stature multiplier, build, jacket, trousers, shoes, skin, hair, accessory.
_LOOKS = (
    (1.036, 1.04, '205465', '344053', 'fbf1db', 'c78c65', '31251f', 'c19354'),
    (.955, .93, 'da6743', '243d4b', 'f1e7d1', 'eab78f', '442e20', '4d3a35'),
    (1.009, 1.12, 'e7cd91', '545d55', '542f25', '98603e', '261e1b', '26576a'),
    (.934, .89, '6f9194', 'e4c69e', '82432d', 'ca8b65', '39211c', 'f2b74b'),
    (1.052, 1.01, '33435a', 'a49b84', '342b27', 'e5b78b', '817167', 'e9edf1'),
    (.977, .97, 'ad4346', '263447', 'fcf8ed', '844f36', '1b191d', '222d38'),
)
# Ankle position relative to the person, shoe pitch, minimum sole clearance.
# The planted foot recedes by ~16 cm per sample on a 1.30 m walking cycle.
_FEET = (
    (.318, .21, 0), (.164, 0, 0), (.002, 0, 0), (-.160, -.014, 0),
    (-.309, -.40, 0), (-.350, -.72, .058), (-.071, -.23, .088), (.202, .11, .048),
)


def _color(value):
    return mat('Pedestrian '+value, value, .74)


def _loft(m, material, rows):
    n=len(rows[0])
    faces=[tuple(reversed(range(n)))]
    for j in range(len(rows)-1):
        for k in range(n):
            i=j*n+k
            b=j*n+(k+1)%n
            faces.append((i,b,b+n,i+n))
    faces.append(tuple(range(len(rows)*n-n,len(rows)*n)))
    m.add([tuple(v) for row in rows for v in row], faces, material)


def _body(m, color, levels, sides=6):
    """Horizontal sections, optionally sheared for hair and collars."""
    rows=[]
    for x,y,z,w,d,*slope in levels:
        rows.append([(x+w*cos(tau*i/sides), y+d*sin(tau*i/sides),
                      z+(slope[0] if slope else 0)*cos(tau*i/sides)) for i in range(sides)])
    _loft(m,color,rows)


def _limb(m,color,sections,n=5):
    # A continuous sweep through the elbow/knee avoids separated joint pieces.
    rows=[]
    for i,(center,width,depth) in enumerate(sections):
        axis=(sections[min(len(sections)-1,i+1)][0]-sections[max(0,i-1)][0]).normalized()
        ex=axis.cross(V((0,1,0))).normalized()
        ey=axis.cross(ex)
        rows.append([center+ex*(width*cos(tau*k/n))+ey*(depth*sin(tau*k/n))
                     for k in range(n)])
    _loft(m,color,rows)


def _joint(a,b,upper,lower,forward):
    """Two-link IK. Knees bend forward, elbows bend back."""
    displacement=b-a
    length=displacement.length
    axial=(upper*upper-lower*lower+length*length)/(2*length)
    lateral=sqrt(max(0,upper*upper-axial*axial))
    bend=V((-displacement.z,0,displacement.x)).normalized()
    return a+displacement.normalized()*axial+bend*(forward*lateral)


def _shoe(m,color,x,y,pitch,clearance):
    # Ankle as the pivot with a longer toe box. The heel rolls into contact
    # at the beginning of stance and the toes provide the pivot at push-off.
    c,s=cos(pitch),sin(pitch)
    height=.078*c-min(-.075*s,.191*s)+clearance
    point=V((x,y,height))
    rows=[]
    for dx,w,top in ((-.075,.041,.035),(.038,.054,.049),(.191,.044,-.014)):
        coords=((-w,-.078),(w,-.078),(w,top-.022),(0,top),(-w,top-.022))
        rows.append([point+V((c*dx-s*dz,dy,s*dx+c*dz)) for dy,dz in coords])
    _loft(m,color,rows)
    return point


def _person(m,look,phase,standing=False,riding=False):
    scale,build,*colors=_LOOKS[look]
    coat,denim,shoe,skin,hair,accent=map(_color,colors)
    theta=phase*tau/8
    if riding:
        scale,build=1,.96
        hip=V((-.177,0,.988))
        lean=.292
    elif standing:
        hip=V((0,.015 if look==1 else -.014,.946))
        lean=.016
    else:
        hip=V((0,.022*sin(theta),(.911,.929,.950,.935)[phase%4]))
        lean=.036+.007*sin(2*theta)
    shoulder=hip+V((lean,-.42*hip.y,.421 if riding else .509))
    head=shoulder+V((.092 if riding else .017,0,.187))
    b=build
    # Coat hem, waist, chest, shoulders and neckline.
    hem=.126 if look in (1,4) and not riding else .064
    _body(m,coat,[
        (hip.x,hip.y,hip.z-hem,.126*b,.18*b),
        (hip.x+lean*.24,hip.y,hip.z+.135,.11*b,.148*b),
        (shoulder.x-.025,shoulder.y,shoulder.z-.119,.138*b,.188*b),
        (*shoulder,.098*b,.207*b),
        (shoulder.x+.013,shoulder.y,shoulder.z+.037,.068,.087)],8)
    _limb(m,skin,[(shoulder,.053,.051),(head-V((0,0,.056)),.054,.053)])
    x,y,z=head
    _body(m,skin,[(x+.037,y,z-.107,.041,.054),
                  (x+.018,y,z-.035,.094,.088),
                  (x,y,z+.061,.096,.09),
                  (x-.009,y,z+.095,.062,.058)])
    # Forehead, nape, crown. The slanted lower hairline exposes the face.
    _body(m,hair,[(x-.02,y,z-.014,.103,.093,.069),
                  (x-.006,y,z+.069,.105,.105),
                  (x-.015,y,z+.127,.061,.065)])
    m.add([(x+.105,y-.019,z+.012),(x+.105,y+.019,z+.012),
           (x+.128,y,z-.027),(x+.101,y,z-.034)],[(0,2,1),(0,3,2),(2,3,1)],skin)
    if riding or look==2:
        _body(m,accent,[(x,y,z+.034,.125,.112),
                        (x,y,z+.092,.117,.108),
                        (x-.016,y,z+.142,.068,.066)])
        if not riding:
            m.box(x+.119,y,z+.047,.108,.143,.012,accent)
    elif look in (1,5):
        _body(m,hair,[(x-.133,y,z-.135,.035,.046),
                      (x-.116,y,z-.052,.06,.082),
                      (x-.077,y,z+.058,.056,.07)],5)
    if look in (0,3) and not riding:
        # A day pack sits against the back from waist to shoulder blades.
        _body(m,accent,[(hip.x-.145,0,hip.z+.085,.06,.106),
                        (hip.x-.161,0,hip.z+.166,.089,.143),
                        (shoulder.x-.149,0,shoulder.z-.068,.081,.143),
                        (shoulder.x-.133,0,shoulder.z,.05,.11)],6)
    for side in (1,-1):
        t=(phase+(0 if side==1 else 4))%8
        turn=0 if standing or riding else cos(t*tau/8)
        root=hip+V((.022*turn,.089*side*b,0))
        if riding:
            ankle=_shoe(m,shoe,-.021,.133*side,0,.305+.15*side)
        elif standing:
            ankle=_shoe(m,shoe,.064*side,.12*b*side,0,0)
        else:
            ax,angle,clearance=_FEET[t]
            ankle=_shoe(m,shoe,ax,.089*b*side,angle,clearance)
        knee=_joint(root,ankle,.45,.43,1)
        _limb(m,denim,[(root+V((0,0,.04)),.105*b,.095*b),
                       (root.lerp(knee,.42),.095*b,.082*b),
                       (knee,.073*b,.065*b),
                       (knee.lerp(ankle,.38),.072*b,.061*b),
                       (ankle,.054*b,.055*b)])
        pivot=shoulder+V((-.029*turn,.19*b*side,-.028))
        if riding:
            wrist=V((.396,.24*side,1.064))
            elbow=_joint(pivot,wrist,.302,.265,-1)
        else:
            swing=-turn*.36-.12
            if standing:
                swing=.084 if side>0 else -.17
            elbow=pivot+V((.295*sin(swing),.043*side,-.295*cos(swing)))
            bend=swing+.37-.08*turn
            if standing and side>0 and look==1:
                bend=1.52
            wrist=elbow+V((.259*sin(bend),-.014*side,-.259*cos(bend)))
        _limb(m,coat,[(pivot+V((0,0,.038)),.068*b,.061*b),
                      (pivot.lerp(elbow,.28),.077*b,.072*b),
                      (elbow,.056*b,.055*b),
                      (wrist,.043,.043)])
        reach=(wrist-elbow).normalized()
        if riding:
            reach=V((.27,0,-.96))
        _limb(m,skin,[(wrist-reach*.014,.037,.031),
                      (wrist+reach*.073,.049,.032),
                      (wrist+reach*(.103 if riding else .135),.032,.022)],4)
    if scale!=1:
        m.verts[:]=[(a*scale,b*scale,c*scale) for a,b,c in m.verts]


def _bicycle(m):
    rim=_color('9da8ac')
    tyre=_color('272f33')
    paint=_color('dd6235')
    for x in (-.527,.527):
        # Open wheels with hollow polygonal tyres, narrow spokes and hubs.
        verts,faces=[],[]
        for i in range(20):
            phi=tau*i/20
            for radius,y in ((.337,0),(.319,-.018),(.298,0),(.319,.018)):
                verts.append((x+radius*cos(phi),y,.337+radius*sin(phi)))
            for k in range(4):
                a,b=4*i+k,4*i+(k+1)%4
                faces.append((a,(a+4)%80,(b+4)%80,b))
        m.add(verts,faces,tyre)
        m.beam((x,-.065,.337),(x,.065,.337),.021,rim)
        for i in range(4):
            dx=.31*cos(tau*i/8)
            dz=.31*sin(tau*i/8)
            m.beam((x+dx,0,.337+dz),(x-dx,0,.337-dz),.0045,rim,3)
    head=(.352,0,.831)
    seat=(-.158,0,.797)
    crank=(.036,0,.30)
    for side in (1,-1):
        hub=(-.527,.055*side,.337)
        m.beam(hub,seat,.014,paint,4)
        m.beam(hub,crank,.016,paint,4)
        m.beam((.527,.052*side,.337),(.393,.038*side,.706),.018,paint,4)
        m.beam(crank,(.036,.089*side,.305+.15*side),.013,tyre,4)
        m.box(.036,.133*side,.288+.15*side,.099,.114,.033,tyre)
    for a,b in ((seat,head),(seat,crank),(crank,(.393,0,.706)),
                ((.393,0,.706),head),(head,(.405,0,.99)),
                ((.405,-.268,.99),(.405,.268,.99)),
                (seat,(-.185,0,.915))):
        m.beam(a,b,.023,paint,5)
    m.box(-.175,0,.918,.231,.142,.045,tyre)
    _person(m,2,0,riding=True)


def make_people():
    """One linked mesh per pose. All eight poses share a ground pivot."""
    people={}
    for look in range(len(_LOOKS)):
        for phase in range(8):
            name=f'person{look}_{phase}'
            m=Urban(name)
            _person(m,look,phase)
            people[name]=m.finish()
    for i,look in enumerate((1,4)):
        name=f'standing{i}'
        m=Urban(name)
        _person(m,look,0,standing=True)
        people[name]=m.finish()
    m=Urban('bike')
    _bicycle(m)
    people['bike']=m.finish()
    return people
