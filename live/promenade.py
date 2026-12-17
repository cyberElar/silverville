"""Silverville island. Coordinates are metres, north +Y and height +Z."""
from bisect import bisect_right
from math import cos, sin, pi, tau, hypot
from random import Random

from urban_utils import Urban, mat


def add_promenade(island, walkway, trees=None, details=None):
    m = Urban('Island • waterside promenade')
    rng = Random(811)

    def paint(name, color, rough=.72, metal=0., emit=0.):
        return mat('Park / '+name, color, rough, metal, emit)

    pale = paint('Pale granite', 'ded5bf')
    flag = paint('Honed stone', 'bbb6ac')
    grout = paint('Joints', '827e79')
    iron = paint('Anodised steel', '233238', .37, .48)
    brass = paint('Champagne', 'b18b54', .32, .62)
    plank = paint('Elm', 'ae7040')
    ash = paint('Ash ribs', 'e0a969')
    cedar = paint('Cedar', '895232')
    glass = paint('Window', '34575a', .22, .48)
    lantern = paint('Opal light', 'ffdcad', .39, .1, 2.0)
    amber = paint('Strip', 'ffd09d', .51, .02, .48)
    canvas = paint('Canvas', 'fff5da')
    poppy = paint('Persimmon', 'ce5739')
    teal = paint('Lagoon', '1c756c')
    buff = paint('Ochre', 'd79d42')
    denim = paint('Denim', '354559')
    faces = [paint('Skin '+s,s) for s in ('ecb38b','b77c58','995d43')]
    hair = paint('Espresso', '362826')
    greens = [paint('Leaf '+s,s,.96) for s in ('436846','627f43','7f9a52','386352','759344')]
    moss = paint('Garden', '789449', .97)
    flowers = [paint('Bloom '+s,s) for s in ('e9aa3c','be5855','e7d5aa','9273a2')]
    box, cyl, beam = m.box, m.cyl, m.beam

    # All intersections are between piecewise linear curves. Checking every
    # knot of both curves bounds an entire rectangular site, including eaves.
    edges = sorted((y,(l,r)) for l,y,r in island)
    route = sorted((y,(x,)) for x,y in walkway)
    ys = sorted({y for y,_ in edges+route})

    def at(line,y):
        k = max(0,min(len(line)-2,bisect_right(line,(y,(float('inf'),)))-1))
        a,start = line[k]
        b,end = line[k+1]
        u = max(0.,min(1.,(y-a)/max(.00001,b-a)))
        return tuple(v+(w-v)*u for v,w in zip(start,end))

    # Insert all bank vertices between the original path waypoints. The
    # horizontal half-width compensates for oblique spans in plan view.
    start,end = max(edges[0][0],route[0][0]),min(edges[-1][0],route[-1][0])
    offsets = []
    for y in ys:
        if not start <= y <= end:
            continue
        l,r = at(edges,y)
        x, = at(route,y)
        lo,hi = max(start,y-.2),min(end,y+.2)
        slope = (at(route,hi)[0]-at(route,lo)[0])/max(.001,hi-lo)
        half = min(2.5*hypot(1,slope),x-l-.24,r-x-.24)
        if half > .1:
            offsets.append((y,(x-half,x+half)))
    if len(offsets) < 2:
        return m.finish()

    # Sawn pavers bounded by bronze drainage channels and limestone kerbs.
    def station(y):
        l,r = at(offsets,y)
        f = min(1.,(r-l)/.7)
        return (l,l+.18*f,l+.24*f,r-.24*f,r-.18*f,r)

    a,b = offsets[0][0],offsets[-1][0]
    # Terminate each end in an outlook instead of cutting the path off in turf.
    for y in [a,b]:
        cx=at(route,y)[0]
        cyl(cx,y,.185,5.7,5.7,.061,pale,36)
        cyl(cx,y,.213,4.9,4.9,.025,flag,36)
        for i in range(6):
            a0=pi*i/5*(1 if y==b else -1)
            px=cx+4.7*cos(a0)
            py=y+4.7*sin(a0)
            cyl(px,py,.39,.49,.47,.38,brass,12)
            cyl(px,py,.63,.49,.49,.11,plank,12)
    samples = sorted({y for y,_ in offsets} | {a+1.5*k for k in range(1,int((b-a)/1.5)+1)})
    for y0,y1 in zip(samples,samples[1:]):
        p,q = station(y0),station(y1)
        for i,col in enumerate((pale,brass,flag,brass,pale)):
            m.face([(p[i],y0,.23),(p[i+1],y0,.23),(q[i+1],y1,.23),(q[i],y1,.23)],col)
        for idx in [0,-1]:
            v = [(p[idx],y0,.16),(q[idx],y1,.16),(q[idx],y1,.23),(p[idx],y0,.23)]
            m.face(v if idx==-1 else v[::-1],grout)
    for k in range(1,int((b-a)/1.5)):
        y=a+1.5*k
        p,q=station(y),station(y+.025)
        m.face([(p[2],y,.235),(p[3],y,.235),(q[3],y+.025,.235),(q[2],y+.025,.235)],grout)

    def site(y,half,s):
        if abs(y+45)<half+7 or y-half<a or y+half>b:
            return (0.,0.)
        knots=[y-half,y+half]+[v for v in ys if y-half<v<y+half]
        outside=min(s*at(edges,t)[s==1] for t in knots)-.66
        inside=max(s*at(offsets,t)[s==1] for t in knots)+.8
        return s*inside,max(0.,outside-inside)

    # Carefully limited low-poly meshes for crown clusters, hair and jackets.
    def oval(x,y,z,rx,ry,rz,col,n=6):
        a=rng.random()*.45
        p=[(x,y,z-rz)]
        for dz,shift in ((-.38,0),(.47,.33)):
            p.extend((x+rx*cos(tau*i/n+a+shift),y+ry*sin(tau*i/n+a+shift),z+rz*dz) for i in range(n))
        p.append((x,y,z+rz))
        fs=[]
        for i in range(n):
            u,v=i+1,(i+1)%n+1
            fs.extend(((0,v,u),(u,v,v+n,u+n),(u+n,v+n,len(p)-1)))
        m.add(p,fs,col)

    def person(x,y,z,s,seated=False,coat=None):
        skin=rng.choice(faces)
        coat=coat or rng.choice([poppy,teal,canvas,buff,denim,cedar])
        if details:
            # Consume the same random numbers as the two head ovals and torso.
            for _ in range(3):rng.random()
            details.visitor(x,y,z,s,seated)
            return
        hip=.545 if seated else .91
        def p(u,v,h):
            return (x+s*u,y+v,z+h)
        for sign in [-1,1]:
            knee,foot=(.39,.49) if seated else (-sign*.04+.04,sign*.11)
            h,k,f=p(0,.091*sign,hip),p(knee,.108*sign,.48),p(foot,.112*sign,.091)
            beam(h,k,.093,denim,5)
            beam(k,f,.076,denim,5)
            box(x+s*(foot+.055),y+.112*sign,z+.058,.243,.135,.113,iron)
            arm=p(.093,sign*.18,hip+.23)
            beam(p(.028,sign*.175,hip+.45),arm,.065,coat,5)
            hand=p(.29 if seated else .13,sign*.14,hip+.09 if seated else hip-.01)
            beam(arm,hand,.054,skin,5)
        oval(*p(.04,0,hip+.245),.165,.224,.351,coat)
        cyl(*p(.064,0,hip+.55),.058,.062,.13,skin,6)
        oval(*p(.095,0,hip+.704),.116,.103,.15,skin)
        oval(*p(.047,0,hip+.763),.119,.115,.116,hair)

    def seat(x,y,base,s,occupied=True):
        if details:
            details.seat(x,y,base,s)
            if occupied:
                person(x,y-.32,base,s,True)
                if rng.random()<.45:
                    person(x,y+.42,base,s,True)
            return
        # Standing backs are open below the top two timber rails.
        for u in [-.17,0,.17]:
            box(x+u,y,base+.421,.155,2.56,.075,plank)
        for v in [-.94,.94]:
            box(x,y+v,base+.2,.38,.078,.4,iron)
            box(x-.23*s,y+v,base+.61,.052,.078,.6,iron)
        for h in [.67,.84]:
            box(x-.239*s,y,base+h,.061,2.56,.143,ash)
        if occupied:
            person(x,y-.32,base,s,True)
            if rng.random()<.45:
                person(x,y+.42,base,s,True)

    def maple(x,y,h):
        cyl(x,y,.36,1.24,1.31,.4,flag,12)
        cyl(x,y,.578,1.16,1.16,.05,moss,12)
        if trees is not None:
            trees.append([x,y,h+.9,0])
            return
        cyl(x,y,.6+h*.23,.155,.092,h*.46,cedar,7)
        leaf=rng.randrange(3)
        for i in range(3):
            angle=tau*i/3+.6
            u,v=cos(angle),sin(angle)
            beam((x,y,.6+h*.34),(x+u*.87,y+v*.87,h*.66),.071,cedar,5)
            oval(x+u*.71,y+v*.71,h*.665,1.42,1.38,h*.212,greens[(leaf+i)%5],7)
        oval(x,y,h*.821,1.5,1.48,h*.197,greens[leaf+1],7)

    def beds(x,y,span):
        box(x,y,.31,2.35,span,.3,flag)
        box(x,y,.465,2.18,span-.14,.13,moss)
        for j in range(int(span)):
            for u in [-.56,.53]:
                v=y-span*.5+j+.55
                oval(x+u,v,.64,.55,.51,rng.uniform(.24,.48),rng.choice(greens),5)
                if rng.random()<.65:
                    oval(x+u+.12,v,.978,.22,.23,.135,rng.choice(flowers),4)

    def lamp(x,y):
        if details:
            details.lamp(x,y)
            return
        cyl(x,y,2.14,.084,.052,3.96,iron,7)
        cyl(x,y,.34,.153,.143,.36,iron,8)
        cyl(x,y,4.23,.14,.186,.37,lantern,8)
        cyl(x,y,4.47,.425,.122,.12,iron,10)

    def connect(x,y,half,s):
        # Continuous level apron from the path to each activity pad.
        knots=[y-half]+[v for v,_ in offsets if y-half<v<y+half]+[y+half]
        for u,v in zip(knots,knots[1:]):
            q=[(at(offsets,u)[s==1],u,.23),(x,u,.23),(x,v,.23),(at(offsets,v)[s==1],v,.23)]
            m.face(q if s==1 else q[::-1],pale)

    def bandstand(x,y,s,depth):
        # The cantilever is a continuous ruled surface. Each rib sweeps
        # down into a planted bank and rises towards the audience.
        u=lambda d:x+s*d
        w=depth
        connect(x,y,6,s)
        for j in range(3):
            lo,hi=j*.43,w-.52
            box(u((lo+hi)*.5),y,.267+j*.144,hi-lo,13.5-j*.43,.193,plank)
            box(u(lo-.009),y,.318+j*.144,.025,13.5-j*.43,.033,amber)
        def arch(t,v):
            return (u(.17+(w-.57)*sin(t*pi*.5)),y+v*(7.48-.96*t),
                    .62+(5.2+1.44*cos(3.32*v)+.85*v)*cos(t*pi*.5)
                    +.92*sin(t*pi)*(1-v*v))
        # One curved solid strip per bay, separated by a fine bronze joint.
        for i in range(24):
            a,b=-1+i/12,-1+(i+1)/12
            verts=[]
            fs=[]
            for j in range(11):
                t=j/10
                p,q=arch(t,a+.0025),arch(t,b-.0025)
                verts.extend([p,q,(q[0]-.11*s*t,q[1],q[2]-.205*(1-t)),
                              (p[0]-.11*s*t,p[1],p[2]-.205*(1-t))])
                if j:
                    k=4*(j-1)
                    for c in range(4):
                        d=(c+1)%4
                        f=(k+c,k+c+4,k+d+4,k+d)
                        fs.append(f if s==1 else f[::-1])
            fs.extend(((0,1,2,3),(43,42,41,40)) if s==1 else ((3,2,1,0),(40,41,42,43)))
            m.add(verts,fs,[ash,plank,ash,plank,plank,ash][i%6])
            beam(arch(0,a),arch(0,b),.092,brass,6)
            if i%4==0:
                for j in range(10):
                    def rib(t):
                        X,Y,Z=arch(t,a)
                        return X-.16*t*s,Y,Z-.22*(1-t)
                    beam(rib(j/10),rib((j+1)/10),.085,cedar,5)
        for v in [-1,1]:
            for t in [.24,.62]:
                X,Y,Z=arch(t,v*.955)
                beam((X,Y,.17),(X,Y,Z),.119,cedar,6)
            box(u(w*.32),y+v*4.7,1.18,.67,.74,1.02,iron)
            for z in [.96,1.38]:
                beam((u(w*.32-.352),y+v*4.7,z),(u(w*.32-.376),y+v*4.7,z),.155,grout,10)
        # One keyboard player, a mic stand and a pair of stage monitors.
        xp=u(w*.47)
        person(xp,y,.652,-s,False,teal)
        for sy in [-.57,.57]:
            beam((xp-.37*s,y+sy,.66),(xp-.37*s,y-sy,1.57),.033,iron,5)
        box(xp-.37*s,y,1.61,.43,1.58,.13,iron)
        box(xp-.47*s,y,1.689,.22,1.46,.033,canvas)
        for j in range(18):
            box(xp-.405*s,y-.668+.077*j,1.718,.122,.033,.044,iron)
        beam((xp-.42*s,y+.82,.656),(xp-.42*s,y+.82,2.24),.032,iron,6)
        beam((xp-.42*s,y+.82,2.24),(xp-.17*s,y+.16,2.18),.034,iron,6)

    def kiosk(x,y,s,trim):
        def u(d):
            return x+s*d
        connect(x,y,4.4,s)
        box(u(3.28),y,.206,6.56,8.8,.092,pale)
        box(u(4.6),y,1.60,3.2,6.6,2.72,cedar)
        box(u(3),y,1.8,.08,5.67,1.38,glass)
        box(u(2.77),y,1.15,.7,6.15,.106,ash)
        for k in range(15):
            box(u(2.93),y+(k-7)*.409,.69,.127,.26,.8,plank)
        for v in [-1,1]:
            box(u(4.61),y+v*3.31,1.77,2.3,.04,1.36,glass)
            box(u(4.61),y+v*3.35,1.77,.085,.08,1.36,iron)
            box(u(1.62),y+v*3.14,1.595,.074,.074,2.7,iron)
            cyl(u(1.22),y+v*3.71,.585,.37,.42,.66,flag,8)
            oval(u(1.22),y+v*3.71,1.01,.51,.49,.55,rng.choice(greens))
        box(u(3.88),y,3.0,5.21,7.24,.16,iron)
        box(u(3.88),y,3.12,5.02,7,.084,moss)
        box(u(1.26),y,2.83,.093,7.21,.293,trim)
        for i in range(13):
            box(u(2.22),y+(i-6)*.54,2.888,1.76,.531,.067,canvas if i%2 else trim)
        for i in [-2,-1,0,1,2]:
            cyl(u(1.83),y+i*1.1,2.67,.09,.065,.24,lantern,7)
        box(u(2.911),y+1.87,1.92,.11,1.48,.92,iron)
        for k in range(4):
            box(u(2.849),y+1.86,2.16-k*.155,.033,.81+.22*sin(k),.032,canvas)
        for v in [-.43,-.12,.18,.79]:
            cyl(u(2.69),y+v,1.31,.063,.084,.206,canvas,7)
        person(u(1.88),y-.45,.252,s,False,denim)
        person(u(1.35),y-1.5,.252,s,False,canvas)

    def table(x,y,col,occupied):
        if details:
            details.table(x,y,col,occupied)
            if occupied:
                for s in (-1,1):
                    rng.choice(faces)
                    rng.choice([poppy,teal,canvas,buff,denim,cedar])
                    for _ in range(3):rng.random()
            return
        cyl(x,y,1.66,.033,.028,2.8,iron,6)
        cyl(x,y,.34,.32,.32,.16,iron,8)
        cyl(x,y,.951,.72,.72,.079,plank,12)
        cyl(x+.26,y-.38,1.063,.056,.077,.144,canvas,6)
        n=12
        for i in range(n):
            a,b=tau*i/n,tau*(i+1)/n
            p,q=(x+1.84*cos(a),y+1.84*sin(a),2.55),(x+1.84*cos(b),y+1.84*sin(b),2.55)
            m.face([(x,y,3.11),p,q],canvas if i%3==0 else col)
            m.face([p,(*p[:2],2.415),(*q[:2],2.415),q],col)
        for s in [-1,1]:
            cyl(x+s*1.01,y,.457,.049,.049,.399,iron,6)
            cyl(x+s*1.01,y,.668,.27,.27,.07,ash,8)
            if occupied:
                person(x+s*1.01,y,.256,-s,True)

    # All strips have independent clearance checks. Side selection responds
    # to the actual island instead of baking in a particular river bend.
    sx,space,side = max(((*site(-4,7.8,s),s) for s in [-1,1]),key=lambda p:p[1])
    if space>=5:
        bandstand(sx,-4,side,min(10.9,space))
    ox,width=site(-4,7.8,-side)
    if width>=4.6:
        connect(ox,-4,7.36,-side)
        box(ox-side*2.2,-4,.201,4.4,14.72,.082,flag)
        for i in [-1,0,1]:
            seat(ox-side*2.6,-4+i*4,.242,side)
        if width>9.6:
            for i in [-1,1]:
                maple(ox-side*7.14,-4+4.2*i,6)

    stalls = [-85,-63]
    coffee = max([-1,1],key=lambda s:sum(site(y,4.7,s)[1] for y in stalls))
    for j,y in enumerate(stalls):
        x,width=site(y,4.7,coffee)
        if width>6.6:
            kiosk(x,y,coffee,[poppy,teal][j])
    for s,center,n in [(-coffee,-73,3),(coffee,-74,2),(-coffee,-24,2)]:
        x,w=site(center,2.47*n,s)
        if w<5.4:
            continue
        connect(x,center,2.44*n,s)
        box(x+s*2.6,center,.211,5.2,4.88*n,.09,pale)
        for i in range(n):
            table(x+s*2.65,center+(i-(n-1)/2)*4.85,[teal,poppy,buff][i],i!=1)

    for s in [-1,1]:
        for y in [-105,-97,-90,-76,-60,-55,-34,-23,-15,6,16]:
            x,width=site(y,2.5,s)
            if width<4.7:
                continue
            # Step trees behind the cafes and above the perennial gardens.
            first=0
            if -91<=y<=-55 or -29<=y<=-19:
                first=7.1
            if width>=first+4.7:
                maple(x+s*(first+2.36),y,5.6+rng.random()*2.7)
        for y in [-101,-92,-55,-30,11]:
            x,w=site(y,1.86,s)
            if w>3.1 and not (y==-55 and s==coffee):
                connect(x,y,1.82,s)
                box(x+s*1.29,y,.194,2.58,3.64,.079,pale)
                seat(x+1.55*s,y,.234,-s,occupied=(y==-92 or (s==side and y!=-55)))
        for y in [-100,-87,-66,-30,-17,10]:
            x,w=site(y,3.8,s)
            if w>14.6:
                beds(x+s*13.28,y,7)
    for s in [-1,1]:
        for y in [-109,-95,-79.6,-57.5,-35,-14,2.8,18.8]:
            x,width=site(y,.46,s)
            if width>1.12:
                lamp(x-.26*s,y)
    return m.finish()
