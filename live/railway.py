"""Silver Creek regional line. Plan coordinates are XY metres with Z up."""
from math import atan2, cos, hypot, pi, sin
from bisect import bisect_right
from random import Random

from urban_utils import Urban, mat


def _paint():
    def c(name, color, rough=.44, metal=.15, emit=0.):
        return mat('Regional / '+name, color, rough, metal, emit)
    return {
        'shell':c('Frost enamel','#e1e7e3',.28,.53),
        'alloy':c('Satin alloy','#abb7b8',.3,.7),
        'track':c('Polished rail','#a3a59d',.24,.87),
        'rubber':c('Rubber','#181f24',.77,.0),
        'dark':c('Carbon','#28363c',.37,.56),
        'teal':c('Pacific teal','#008b90',.25,.39),
        'green':c('Apple trim','#d4ed48',.34,.3,.12),
        'tint':c('Slate glass','#112b3a',.12,.64),
        'glass':c('Roof glazing','#4c8197',.14,.59),
        'white':c('LED','#ebfbff',.3,.0,4.7),
        'red':c('Tail lamps','#ff392d',.3,.0,4.7),
        'led':c('Destination','#ffb53a',.25,.0,2.5),
        'light':c('Station lights','#ffdb9d',.3,.0,3.5),
        'a':c('Warm compartment','#f9d89e',.53,.05,1.04),
        'b':c('Cool compartment','#b7d8e1',.41,.08,.81),
        'c':c('Blinds','#64777e',.45,.18,.35),
        'plaza':c('Pavement','#c2bfb4',.85,.0),
        'concrete':c('Cast concrete','#9a9b94',.84,.0),
        'roof':c('Pearl roofing','#c8d0ce',.26,.58),
        'timber':c('Red cedar','#ac7042',.6,.0),
        'yellow':c('Safety edging','#f5c04c',.6,.0),
    }


def _chain(points):
    xy, lengths = [], []
    for x,y in points:
        if xy:
            gap=hypot(x-xy[-1][0], y-xy[-1][1])
            if gap<1e-5:
                continue
            lengths.append(lengths[-1]+gap)
        else:
            lengths.append(0.)
        xy.append((x,y))
    if len(xy)<2:
        raise ValueError('The railway needs two distinct points')
    def point(s):
        s=max(0.,min(s,lengths[-1]))
        i=min(len(xy)-2,bisect_right(lengths,s)-1)
        a,b=xy[i:i+2]
        t=(s-lengths[i])/(lengths[i+1]-lengths[i])
        return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
    def pose(s):
        xa,ya=point(s-2)
        xb,yb=point(s+2)
        return (*point(s),atan2(yb-ya,xb-xa))
    return lengths[-1],pose


def _pt(loc,d,h):
    x,y,t=loc
    return (x-sin(t)*d,y+cos(t)*d,h)


def _strip(m,frames,profile,surfaces):
    """Extrude a continuous, laterally offset section around each bend."""
    rings=[[_pt(f,d,h) for d,h in profile] for f in frames]
    for j,material in enumerate(surfaces):
        if material is None:
            continue
        for a,b in zip(rings,rings[1:]):
            m.face([a[j],b[j],b[j+1],a[j+1]],material)


def _banks(river):
    if not river:
        return lambda y:(17.,123.)
    rows=sorted(river,key=lambda p:p[1])
    ys=[p[1] for p in rows]
    def limits(y):
        i=bisect_right(ys,y)
        if i==0 or i==len(ys):
            r=rows[0 if i==0 else -1]
            return r[0],r[2]
        a,b=rows[i-1:i+1]
        t=(y-a[1])/(b[1]-a[1])
        return tuple(a[k]+t*(b[k]-a[k]) for k in (0,2))
    return limits


def build_line(points,river,clear=None):
    """Build the static viaduct without vehicles. clear(x,y,r) means free land."""
    m=Urban('Silver Creek | Regional rail')
    p=_paint()
    length,pose=_chain(points)
    bank=_banks(river)
    # Reuse support footprints only after checking the projected pier base.
    def land(loc):
        x,y,t=loc
        for off in (-3.,0.,3.):
            lo,hi=bank(y+off)
            if lo-3.2<x<hi+3.2:
                return False
        return clear is None or bool(clear(x,y,3.35))
    sections=[pose(0.)]
    s=0.
    while s<length:
        x=sections[-1][0]
        step=4 if -430<x<480 else 12 if -950<x<950 else 23
        s=min(length,s+max(step,length/430))
        sections.append(pose(s))
    # Midway between the tracks is a protected zone for the contact-line masts.
    g=p['concrete']; e=p['plaza']; a=p['alloy']; d=p['dark']
    profile=[(-4.68,16.13),(4.68,16.13),(4.68,15.63),(3.67,15.52),
             (3.13,13.92),(-3.13,13.92),(-3.67,15.52),(-4.68,15.63),(-4.68,16.13)]
    _strip(m,sections,profile,[g,e,g,g,g,g,g,e])
    for end,f in enumerate((sections[0],sections[-1])):
        m.face([_pt(f,y,h) for y,h in profile[:-1][::(-1 if end else 1)]],g)
    for sign in (-1,1):
        track=sign*2.1
        _strip(m,sections,[(track-1.26,16.13),(track-1.26,16.28),
                          (track+1.26,16.28),(track+1.26,16.13)],[g,d,g])
        for offset in (-.7175,.7175):
            y=track+offset
            _strip(m,sections,[(y-.07,16.28),(y-.07,16.5),(y+.07,16.5),
                               (y+.07,16.28)],[a,p['track'],a])
        wall=[(4.24,16.13),(4.24,16.94),(4.71,16.94),(4.71,16.21),
              (4.71,16.08),(4.71,15.85)]
        for part in ([f for f in sections if f[0]<-239], [f for f in sections if f[0]>-111]):
            if len(part)<2:
                continue
            outline=[(y*sign,h) for y,h in wall]
            mats=[g,d,e,p['teal'],a]
            _strip(m,part,outline[::sign],mats[::sign])

    piers=[]
    s=8.
    while s<length:
        f=pose(s)
        if land(f):
            x,y,t=f
            piers.append((s,f))
            m.box(x,y,.58,3.58,4.89,1.43,g,t)
            m.box(x,y,6.61,2.42,3.55,11.04,g,t)
            m.box(x,y,13.04,3.21,7.8,1.44,e,t)
            m.box(x,y,13.8,2.78,5.85,.24,d,t)
            if abs(x)<560:
                for k in [-1,1]:
                    m.beam(_pt(f,1.12*k,9.5),_pt(f,2.98*k,12.9),.82,g,6)
            s+=32
        else:
            s+=3

    # A continuous haunched below-deck river span leaves the skyline unobscured.
    # Longer spans introduced by crossings receive the same tapered section.
    for (s0,f0),(s1,f1) in zip(piers,piers[1:]):
        if s1-s0<45:
            continue
        def soffit(k,t):
            return _pt(pose(s0+t*(s1-s0)),k*3.04,
                       13.21-min((s1-s0)*.037,4.42)*(2*t-1)**4)
        for i in range(16):
            t0,t1=i/16,(i+1)/16
            u,v=pose(s0+t0*(s1-s0)),pose(s0+t1*(s1-s0))
            for k in (-1,1):
                x0,x1=soffit(k,t0),soffit(k,t1)
                m.face([x0,x1,_pt(v,3.04*k,13.94),_pt(u,3.04*k,13.94)][::-k],g)
            m.face([soffit(-1,t0),soffit(1,t0),soffit(1,t1),soffit(-1,t1)],g)

    # Wire alignment follows the track normal continuously, including curves.
    for side in (-1,1):
        c=2.1*side
        _strip(m,sections,[(c-.032,21.61),(c+.032,21.61),(c+.032,21.67),
                           (c-.032,21.67),(c-.032,21.61)],[d,d,d,d])
    mast_count=max(1,round(length/42.))
    for j in range(mast_count+1):
        s=length*j/mast_count
        f=pose(s)
        x,y,t=f
        m.box(x,y,19.36,.19,.21,6.46,d,t)
        m.box(x,y,22.13,.13,5.33,.13,a,t)
        if abs(x)>620:
            continue
        for side in (-1,1):
            m.beam(_pt(f,0.,20.71),_pt(f,1.76*side,22.1),.071,d,5)
            m.cyl(*_pt(f,side*2.1,21.88),.083,.075,.49,e,6)
            if j<mast_count:
                mid=_pt(pose(s+.5*length/mast_count),side*2.1,21.76)
                m.beam(_pt(f,side*2.1,22.39),mid,.038,d,4)
                m.beam(mid,_pt(pose(s+length/mast_count),side*2.1,22.39),.038,d,4)
    _station(m,p)
    return m.finish()


def _station(m,p):
    b=m.box
    rng=Random(8815)
    slate,pearl,glass=p['dark'],p['roof'],p['glass']
    # The broad platforms connect to a pair of stairways and a lift on each side.
    for side in (-1,1):
        def Y(d):
            return 247+side*d
        def at(x,y,z,w,d,h,c):
            b(x,Y(y),z,w,d,h,c)
        at(-175,6.46,16.92,128,5.48,1.44,p['plaza'])
        at(-175,4.16,17.66,127,.34,.039,p['yellow'])
        at(-175,8.89,15.73,128,.54,1.14,p['concrete'])
        at(-175,9.19,16.82,128,.1,.56,p['teal'])
        at(-175,9.27,17.2,128,.092,.103,p['light'])
        at(-175,11, .12,111,8.7,.24,p['plaza'])
        # A faceted, gently rising train-shed roof with longitudinal skylights.
        for j in range(16):
            start=-239+8*j
            x=start+4
            z=22.89+1.13*sin(pi*(j+.5)/16)
            at(x,7.13,z,7.92,4.71,.23,pearl)
            at(x,4.13,z-.042,7.87,1.25,.12,glass)
            at(x,9.59,z-.07,8,.31,.33,slate)
            at(x,9.64,z-.29,7.61,.096,.11,p['light'])
            at(x,6.38,z-.19,6.3,.21,.085,p['light'])
            at(x,8.32,17.64+(z-17.64)*.5,.244,.35,z-17.64,slate)
            for k in [-1,1]:
                m.beam((x,Y(8.32),20.51),(x+3.42*k,Y(8.32),z-.17),.139,pearl,6)
            m.beam((x,Y(8.32),20.52),(x,Y(3.91),z-.17),.115,p['timber'],6)
            if j not in (1,2,7,8,13,14):
                at(x,8.86,18.96,7.83,.07,2.64,glass)
                at(x,8.925,19.48,7.9,.049,.072,p['alloy'])
            if j in (0,5,10,15):
                # Backlit chevrons and an amber line diagram behind each bench.
                at(x,8.94,20.93,6.54,.21,1.36,slate)
                at(x,9.055,20.89,4.52,.066,.109,p['led'])
                for q in range(6):
                    at(x-2.11+q*.85,9.101,20.89,.21,.056,.21,p['white'])
                at(x,7.19,18.12,4.24,.61,.12,p['timber'])
                for k in [-1,1]:
                    at(x+k*1.52,7.19,17.87,.13,.52,.46,slate)
                    m.beam((x+2.99,Y(9.07),20.9),(x+2.59,Y(9.07),20.9+k*.42),.074,p['white'],5)
        # Elevator atrium. The marker above it is a stylised geometric S.
        at(-175,11.15,11,6.28,4.22,21.82,glass)
        for x in [-178,-176,-174,-172]:
            at(x,13.29,11,.21,.33,21.82,pearl)
        for i in range(5):
            at(-175,13.35,3.54+i*3.57,6.26,.31,.31,slate)
        at(-175,13.49,1.72,3.14,.28,3.1,slate)
        at(-175,11.3,22.04,7.1,5.38,.55,pearl)
        at(-175,13.4,15.12,3.21,.42,3.21,p['teal'])
        for dz in [-.88,0,.88]:
            at(-175,13.64,15.12+dz,1.69,.13,.265,p['white'])
        for k in [-1,1]:
            at(-175+k*side*.71,13.64,15.12+k*.45,.265,.13,.92,p['white'])
        for k in [-1,1]:
            # The outer landings meet the platform, the inner ones open onto the concourse.
            origin=-175+12*k
            rise=(17.64-.24)/6
            for i in range(6):
                z0=.24+rise*i
                start=origin+i*k*6.25
                for j in range(16):
                    at(start+k*(j+.5)*.29,10.8,z0+rise*(j+1)/16-.117,
                       .297,2.91,.234,p['plaza'])
                xend=start+k*4.64
                at(xend+k*.805,10.8,z0+rise-.12,1.62,3.46,.24,p['plaza'])
                for y in [9.45,12.15]:
                    for z,rad,col in [(-.13,.139,slate),(1.05,.058,pearl)]:
                        m.beam((start,Y(y),z0+z),(xend,Y(y),z0+rise+z),rad,col,5)
                    if i!=5:
                        at(xend+k*.805,y,z0+rise+1.05,1.61,.095,.095,pearl)
                    at(xend,y,z0+rise+.52,.095,.095,1.05,slate)
                if i in (1,3,5):
                    at(xend+k*.8,10.8,(z0+rise)/2,.67,1.68,z0+rise-.26,p['concrete'])
        for _ in range(22):
            x,y=rng.uniform(-236,-114),rng.uniform(4.98,6.53)
            at(x,y,18.061,.305,.215,.84,slate)
            at(x,y,18.803,.412,.25,.66,rng.choice([p['shell'],p['teal'],p['timber'],slate]))
            m.cyl(x,Y(y),19.28,.149,.131,.297,p['rubber'],7)


def _car(name,cab,p):
    """Wheel treads touch Z=0, the body's local +X axis points east."""
    m=Urban(name)
    b=m.box
    rng=Random(419+cab)
    shell,teal,frame=p['shell'],p['teal'],p['dark']
    a=p['alloy']
    left=-8.34 if cab==-1 else -9.35
    right=8.34 if cab==1 else 9.35
    width=right-left
    mid=(left+right)/2
    # Urban.beam rotates its 12-section wheel by half a segment around Y.
    # Use the polygon apothem so the lowest tread is exactly at Z=0.
    axle=.354*cos(pi/12)
    for bogie in (-6.37,6.37):
        b(bogie,0,.585,2.88,1.14,.43,frame)
        for dx in (-.964,.964):
            x=bogie+dx
            m.beam((x,-1.07,axle),(x,1.07,axle),.102,frame,8)
            for k in [-1,1]:
                m.beam((x,.582*k,axle),(x,.842*k,axle),.354,p['rubber'],12)
                m.beam((x,.842*k,axle),(x,.856*k,axle),.264,a,12)
        for k in [-1,1]:
            b(bogie,k*.96,.53,2.52,.21,.18,frame)
    b(0,0,.7,8.11,2.31,.38,frame)
    b(mid,0,1.01,width,2.82,.48,a)
    b(mid,0,1.605,width,2.89,.74,shell)
    b(mid,0,2.02,width,2.91,.37,teal)
    b(mid,0,1.783,width,2.913,.098,p['green'])
    b(mid,0,3.59,width,2.87,.45,shell)
    b(mid,0,3.897,width,2.39,.19,a)
    for k in (-1,1):
        m.face([(left,k*1.43,3.78),(right,k*1.43,3.78),
                (right,k*1.18,3.99),(left,k*1.18,3.99)][::-k],shell)
        # Recessed window bays with seating, light strips and grab poles.
        b(mid,k*1.056,2.78,width,.07,1.26,p['tint'])
        b(mid,k*1.439,2.198,width,.047,.098,frame)
        b(mid,k*1.431,3.352,width,.048,.109,frame)
        b(mid,k*1.44,3.598,width,.031,.068,teal)
        rows=[left]+[u for x in (-5.68,0,5.68) for u in (x-.85,x+.85)]+[right]
        for start,end in zip(rows[::2],rows[1::2]):
            n=2 if end-start>2.56 else 1
            bay=(end-start)/n
            for i in range(n):
                x=start+bay*(i+.5)
                b(x,k*1.135,2.779,bay-.13,.08,1.15,rng.choice([p['a'],p['a'],p['b'],p['c']]))
                b(x,k*1.282,3.232,bay-.26,.193,.054,p['light'])
                b(x-.34,k*1.24,2.31,.46,.17,.31,frame)
                b(x+.15,k*1.24,2.31,.46,.17,.31,frame)
                b(x+bay*.28,k*1.328,2.78,.041,.041,1.15,a)
                b(x,k*1.423,2.47,bay,.055,.045,frame)
                b(x-bay/2+.075,k*1.287,2.78,.15,.342,1.142,frame)
                if rng.random()<.66:
                    b(x-.31,k*1.281,2.448,.355,.18,.4,rng.choice([teal,frame,p['timber']]))
                    m.cyl(x-.31,k*1.285,2.779,.125,.117,.257,p['rubber'],7)
            b(end-.06,k*1.284,2.78,.12,.34,1.152,frame)
        for x in (-5.68,0,5.68):
            b(x,1.457*k,2.42,1.7,.055,2.37,teal)
            for q in (-1,1):
                b(x+.398*q,1.495*k,2.78,.66,.023,1.19,p['tint'])
                b(x+.398*q,1.512*k,2.78,.539,.018,1.07,p['b'])
            b(x,1.497*k,2.42,.036,.048,2.31,frame)
            b(x,1.492*k,1.316,1.57,.027,.056,p['yellow'])
            b(x+.755,1.497*k,2.11,.069,.055,.077,p['green'])
        b(3.27,k*1.44,3.536,1.58,.056,.228,frame)
        for j in range(11):
            b(2.61+j*.122,k*1.475,3.527,.083,.032,.112 if j%3 else .09,p['led'])
        for j in range(3):
            b(-3.48+j*.36,k*1.451,1.514,.24,.034,.168,teal)
    for x in (-4.28,4.28):
        b(x,0,4.126,3.42,1.77,.315,p['roof'])
        for i in range(11):
            b(x+(i-5)*.26,0,4.305,.104,1.46,.052,frame)
    if not cab:
        for k in (-1,1):
            m.beam((-1.32,k*.29,4.003),(.48,k*.29,4.588),.058,frame,6)
            m.beam((.48,k*.29,4.588),(-.61,k*.29,5.03),.053,a,6)
        b(-.61,0,5.064,.281,1.53,.086,frame)
    for k in (-1,1):
        if k!=cab:
            b(9.267*k,0,2.402,.166,2.632,2.69,p['rubber'])
            b(9.186*k,0,2.431,.082,2.944,2.63,a)
    if cab:
        # Sloped windshield, swept front corners, marker lamps and destination.
        profile=[(8.34,.82,1.33),(9.14,.959,1.19),(9.35,1.651,1.242),
                 (9.287,2.18,1.284),(8.72,3.48,1.264),(8.497,3.88,1.19),
                 (8.34,3.99,1.174)]
        for (x0,z0,r0),(x1,z1,r1),col in zip(profile,profile[1:],
                [frame,teal,shell,p['tint'],frame,shell]):
            m.face([(cab*x0,-r0,z0),(cab*x0,r0,z0),
                    (cab*x1,r1,z1),(cab*x1,-r1,z1)][::cab],col)
        for side in (-1,1):
            center=(8.34*cab,1.437*side,2.27)
            for j,((x0,z0,r0),(x1,z1,r1)) in enumerate(zip(profile,profile[1:])):
                m.face([center,(cab*x0,side*r0,z0),(cab*x1,side*r1,z1)][::-side*cab],
                       p['tint'] if j==3 else teal)
            b(cab*9.31,side*.806,1.938,.076,.51,.184,frame)
            b(cab*9.332,side*.806,1.938,.036,.39,.104,p['white'] if cab==1 else p['red'])
            m.beam((cab*9.249,.12*side,2.32),(cab*9.085,.81*side,2.681),.035,frame,5)
        b(cab*8.682,0,3.627,.058,1.69,.151,p['led'])
        b(cab*9.221,0,1.214,.144,.86,.226,frame)
    return m.finish()


def make_train():
    """Cars have 18.7 m bodies on a 19.2 m pitch. Each is at its own origin."""
    palette=_paint()
    return {name:_car(name,sign,palette) for name,sign in
            [('railLead',1),('railMid',0),('railTail',-1)]}
