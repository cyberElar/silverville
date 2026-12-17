"""Measured street fixtures. X runs along the kerb, -Y faces the roadway."""
from math import cos, sin, tau, pi, atan2
from mathutils import Vector

from parts import Kit, material
from urban_utils import mat


def bench(city):
    k=Kit(city,'Quay bench')
    for name in ('seat','seat_back','back_support_r','back_support_l','crossbar'):
        k.part(name,(1.16,0,0))
    for sign in (-1,1):
        x=sign*.96
        k.part('legs_single',(x-2.32*sign,0,0),scale=(-sign,1,1))
        k.part('arm_rest_01',(x+2.32,0,-.10))
        for v in (-.206,.206):
            k.box(x,v,.009,.121,.144,.018,k.steel)
            for q in (-1,1):
                k.bolt((x+q*.039,v,.018),r=.0078)
        for j in range(6):
            k.bolt((sign*.854,-.25+j*.1,.450),r=.0051)
        for j in range(4):
            k.bolt((sign*.775,.266+j*.016,.541+j*.093),(0,-.985,.174),.0051)
            k.box(sign*.84,.317+j*.016,.541+j*.093,.187,.039,.035,k.steel)
        k.beam((sign*.808,.288,.424),(sign*.808,.368,.86),.016,k.steel,14)
        k.bolt((x+sign*.041,.143,.4),(sign,0,0),.012)
    # A small stamped survey plate, held off the grain by four corner screws.
    k.box(0,.27,.557,.242,.022,.056,k.brass)
    k.inscription('SILVERVILLE', (0,.256,.56),.022,k.black)
    for x in (-.11,.11):
        k.bolt((x,.257,.559),(0,-1,0),.0042)
    k.finish()


def bin_pair(city):
    """Two removable rolled steel liners. The slats are separate solid pieces."""
    k=Kit(city,'Sorting station')
    blue=mat('Recycling enamel','176a75',.34,.23)
    waste=mat('Landfill enamel','414942',.37,.25)
    liner=mat('Liner','4f514d',.32,.82)
    woods=[k.wood,material('Street / Teak')]
    k.box(0,0,.053,.975,.392,.049,k.steel)
    for x in (-.395,.395):
        for y in (-.143,.143):
            k.cyl(x,y,.017,.037,.037,.034,k.black,32)
            k.bolt((x,y,.078),r=.011)
    for side,color,label in ((-1,blue,'RECYCLE'),(1,waste,'GENERAL')):
        x=side*.25
        # Inside wall and a closed bottom below the opening.
        k.lathe((x,0,0),[(0,.093),(.173,.093),(.186,.139),(.186,.793),(.178,.802),
                        (.172,.797),(.169,.148),(.163,.131),(0,.131)],liner,80)
        k.cyl(x,0,.158,.166,.165,.025,k.black,64)
        for z in (.116,.705):
            k.lathe((x,0,z),[(.177,-.04),(.213,-.04),(.219,-.032),(.219,.033),
                             (.216,.04),(.174,.04),(.174,-.04)],k.steel,80)
        for j in range(24):
            a=tau*j/24
            u,v=sin(a),-cos(a)
            k.box(x+u*.202,v*.202,.409,.046,.022,.526,woods[(j//2+j)%2],a)
            for z in (.174,.644):
                k.bolt((x+u*.213,v*.213,z),(u,v,0),.005)
        k.lathe((x,0,0),[(.175,.688),(.214,.688),(.223,.7),(.223,.806),
                        (.221,.822),(.206,.843),(.163,.854),(.145,.85),(.139,.84),
                        (.139,.817),(.146,.805),(.172,.802),(.175,.688)],color,80)
        k.lathe((x,0,.845),[(.135,-.021),(.137,.002),(.14,.007),(.151,.008),
                          (.155,.004),(.14,-.023),(.135,-.021)],k.silver,80)
        # Hinged rain cowl, high enough to leave room for the user's hand.
        for sign in (-1,1):
            k.box(x+sign*.155,.11,.866,.036,.054,.299,k.steel)
            k.bolt((x+sign*.172,.11,.989),(sign,0,0),.015)
        k.lathe((x,0,1.012),[(0,-.005),(.214,-.009),(.223,-.026),(.231,-.032),
                        (.235,-.022),(.234,-.011),(.226,.003),(.145,.022),
                        (.039,.03),(0,.031)],color,80)
        for sign in (-1,1):
            v=sign*.224
            k.box(x,v,.749,.289,.024,.082,color)
            k.inscription(label,(x,sign*.238,.75),.039,k.paper,0 if sign<0 else pi)
            for q in (-1,1):
                k.bolt((x+q*.128,sign*.237,.751),(0,sign,0),.004)
    k.finish(.0016)


def bicycle(city):
    k=Kit(city,'Touring bicycle')
    paint=mat('Touring cycle','216361',.26,.33)
    cream=mat('Reflective sidewall','c9b48c',.53)
    red=mat('Ruby lens','aa321e',.19,0,.32)
    leather=mat('Saddle leather','784331',.53)
    ring=lambda c,r,z:[(c+r*cos(j*tau/80),z,.349+r*sin(j*tau/80)) for j in range(80)]
    for hub in (-.54,.54):
        k.tube(ring(hub,.325,0),.024,k.black,14,True)
        k.tube(ring(hub,.314,-.018),.0025,cream,6,True)
        k.lathe((hub,0,.349),[(.303,-.012),(.311,-.011),(.311,.011),(.302,.012),
                             (.296,.007),(.296,-.008),(.303,-.012)],k.silver,80,'Y')
        k.lathe((hub,0,.349),[(0,-.069),(.019,-.069),(.019,-.044),(.034,-.042),
                              (.034,-.038),(.016,-.034),(.016,.034),(.034,.038),
                              (.034,.042),(.019,.044),(.019,.069),(0,.069)],k.silver,32,'Y')
        for j in range(32):
            a=tau*j/32
            b=a+(.326 if j%4<2 else -.326)
            k.beam((hub+.031*cos(a),.04*(-1)**j,.349+.031*sin(a)),
                   (hub+.297*cos(b),0,.349+.297*sin(b)),.00142,k.silver,6)
        # Rolled mudguards with two stays, tyre tread and fork crown.
        lo,hi=(-.4,2.3) if hub>0 else (.47,3.56)
        pts=[(hub+.371*cos(t),0,.349+.371*sin(t)) for t in [lo+(hi-lo)*j/44 for j in range(45)]]
        for off in range(5):
            k.tube([(x,.011*(off-2),z) for x,y,z in pts],.0067,paint,6)
        for s in (-1,1):
            k.beam((hub,.061*s,.349),(hub+(.33 if hub>0 else -.33),.018*s,.519),.004,k.silver)
            k.bolt((hub,.069*s,.349),(0,s,0),.008)
        for j in range(56):
            a=tau*j/56
            k.beam((hub+.349*cos(a),-.008,.349+.349*sin(a)),
                   (hub+.349*cos(a+.033),.008,.349+.349*sin(a+.033)),.0015,k.black,5)
    for s in (-1,1):
        for a,b in [((-.54,.059*s,.349),(-.071,.024*s,.31)),((-.54,.059*s,.349),(-.22,.014*s,.78)),
                    ((.54,.056*s,.349),(.361,.033*s,.78))]:
            k.beam(a,b,.013,paint,12)
    for a,b,r in [((-.071,.0,.31),(-.236,.0,.84),.021),((-.22,.0,.78),(.341,0,.802),.02),
                  ((-.071,0,.31),(.362,0,.722),.024),((.366,0,.702),(.31,0,.862),.028),
                  ((-.22,0,.795),(-.257,0,.91),.012),((.31,0,.84),(.263,0,1.017),.014)]:
        k.beam(a,b,r,paint,16)
    k.tube([(.263-.13*(abs(j)/16)**2,j*.019,1.018+.046*(j/16)**2)for j in range(-16,17)],.014,k.silver,12)
    for s in (-1,1):
        k.beam((.206,s*.204,1.036),(.123,s*.313,1.067),.021,leather,20)
        k.beam((.229,s*.201,1.02),(.199,s*.296,1.015),.006,k.silver)
        k.tube([(.242,s*.189,1.023),(.382,s*.167,.931),(.397,s*.128,.78),
                (.365,s*.058,.76)],.003,k.black,6)
        k.beam((-.071,s*.069,.308),(-.192 if s==1 else .05,s*.069,.346 if s==1 else .27),.011,k.silver)
        k.box(-.192 if s==1 else .05,.108*s,.346 if s==1 else .27,.081,.076,.021,k.black)
    k.lathe((-.071,-.055,.31),[(0,-.005),(.091,-.005),(.093,.005),(0,.005)],k.silver,64,'Y')
    for h in (-1,1):
        k.beam((-.54,-.045,.349+h*.042),(-.071,-.056,.31+h*.092),.006,k.steel,6)
    k.lathe((-.29,0,.896),[(0,0),(.066,.004),(.081,.017),(.078,.035),(.04,.043),(0,.045)],leather,32)
    k.beam((-.319,0,.916),(-.147,0,.923),.028,leather,16)
    for s in (-1,1):
        k.beam((-.54,.064*s,.349),(-.674,.071*s,.78),.008,k.steel)
        k.beam((-.78,.072*s,.78),(-.214,.072*s,.78),.008,k.steel)
    for j in range(6):
        k.beam((-.751+j*.078,-.072,.78),(-.751+j*.078,.072,.78),.008,k.steel)
    k.box(-.775,0,.768,.025,.097,.043,red)
    k.lathe((.395,0,.834),[(0,-.059),(.04,-.037),(.052,.035),(.047,.058),(0,.058)],k.brass,32,'X')
    k.beam((.449,0,.834),(.46,0,.834),.044,k.paper,24)
    k.finish(.0008)


def build(city):
    bench(city)
    bin_pair(city)
    bicycle(city)
    for weathered in (False,True):
        k=Kit(city,'Faded hydrant' if weathered else 'Hydrant')
        for tag in ('','_cap_01','_cap_02','_cap_03','_chain'):
            k.part('fire_hydrant'+tag+('_aged' if weathered else ''),
                   (-.3 if weathered else .3,0,0))
        k.finish()
    k=Kit(city,'Delivery can')
    for tag in ('','_handle_left','_handle_right'):
        k.part('metal_trash_can'+tag,(-.5,0,0))
    k.part('metal_trash_can_lid',(0,0,.892))
    k.finish()
    k=Kit(city,'Drain')
    k.part('water_manhole_cover_frame',(0,0,-.033))
    k.part('water_manhole_cover',(0,0,-.033))
    k.finish()
    k=Kit(city,'Philodendron')
    for tag in ('pot','dirt','leaves'):
        k.part('potted_plant_02_'+tag)
    k.finish()
