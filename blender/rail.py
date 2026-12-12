"""Upstream east-west regional rail. All coordinates are in metres, Z up."""
from random import Random
from math import pi, cos, sin
from urban_utils import Urban, mat


def add_rail():
    m = Urban('Silverville | Silver Creek Line')
    b, tube, post = m.box, m.beam, m.cyl
    rng = Random(26309)
    white = mat('Rail | enamel', '#e7eae6', .26, .27)
    silver = mat('Rail | aluminium', '#b1bcbf', .26, .78)
    slate = mat('Rail | frame', '#324954', .32, .52)
    steel = mat('Rail | polished tracks', '#828785', .21, .77)
    dark = mat('Rail | rubber', '#171e24', .61)
    teal = mat('Rail | jade trim', '#008689', .33, .41)
    lime = mat('Rail | citron', '#d6e344', .37)
    tinted = mat('Rail | insulated glass', '#163640', .12, .63)
    blue = mat('Rail | canopy glass', '#548695', .17, .62)
    roof = mat('Rail | zinc', '#839ba3', .33, .65)
    stone = mat('Rail | viaduct', '#aea99f', .87)
    pale = mat('Rail | edge', '#d1cec5', .81)
    asphalt = mat('Rail | asphalt', '#46494a', .86)
    green = mat('Rail | hedge', '#437445', .85)
    bulbs = mat('Rail | station lamps', '#ffe6b6', .32, .04, 4.6)
    cool = mat('Rail | headlights', '#e1f5ff', .32, .03, 6.3)
    red = mat('Rail | tail lights', '#ff3d26', .38, .04, 3.9)
    orange = mat('Rail | display', '#ffae4a', .48, .01, 2.7)
    inside = [mat('Rail | window %d' % i, color, .24, .18, intensity)
              for i, (color, intensity) in enumerate([
                  ('#a7c4c9', .45), ('#ffe0ab', 1.37), ('#f5e5bd', 1.19),
                  ('#e3d8b9', .85), ('#e1f4fe', .82)])]
    body_paint = [white, silver, teal, slate, dark, mat('Rail | rust', '#ad4935'),
                  mat('Rail | ochre', '#e6a03b'), mat('Rail | marine', '#33659d')]

    # Box girder, flanking service galleries and underside drainage recesses.
    b(0, 264, 16.76, 2200, 10.4, .48, pale)
    b(0, 264, 15.69, 2200, 7.6, 1.66, stone)
    b(0, 264, 14.87, 2200, 7.74, .21, pale)
    for s in [-1, 1]:
        b(0, 264+4.27*s, 16.17, 2200, .47, 1.1, stone)
        b(0, 264+5.18*s, 16.8, 2200, .13, .23, slate)
        b(0, 264+5.27*s, 16.98, 2200, .09, .115, white)
        rail_y = 264+2.25*s
        b(0, rail_y, 17.07, 2200, 2.72, .14, stone)
        for rail in [-.718, .718]:
            b(0, rail_y+rail, 17.236, 2200, .143, .193, steel)
        # Guard walls have an opening where trains call at the side platforms.
        for x0, x1 in [(-1100,-230),(-130,1100)]:
            mid = (x0+x1)/2
            b(mid, 264+5*s, 17.39, x1-x0, .36, .78, pale)
            b(mid, 264+5*s, 17.84, x1-x0, .29, .12, slate)
        for x in range(-1075, 1100, 50):
            if -230 < x < -130:
                continue
            b(x,264+s*5.1,17.98, .47,.26,.15,bulbs)
    # Keep a 118 m channel clear. The approach girders deepen at each bank.
    for left, right in [(-1100, -61), (57, 1100)]:
        count = round((right-left)/34.5)
        for j in range(count+1):
            x = left+(right-left)*j/count
            b(x,264, .68, 4.7, 5.9, 1.48, stone)
            b(x,264, 6.88, 2.9, 3.7, 11.4, stone)
            b(x,264,13.95, 3.1, 8.4, 1.64, pale)
            for s in [-1,1]:
                tube((x,264+s*1.29,9.8),(x,264+s*3.32,13.7),1.01,stone,8)
                b(x,264+s*2.7,14.65,2.45,1.15,.48,slate)
                b(x,264+s*5.11,16.63,.14,.25,.59,slate)
    for s in [-1,1]:
        outline=[(-61,14.87),(57,14.87),(57,10.4),(45,11.8),(30,13.1),
                 (15,13.66),(-19,13.66),(-34,13.1),(-49,11.8),(-61,10.4)]
        m.face([(x,264+s*3.68,z) for x,z in (outline if s==1 else outline[::-1])],stone)
        for (xa,za),(xb,zb) in zip(outline[2:],outline[3:]):
            tube((xa,264+s*3.68,za),(xb,264+s*3.68,zb),.23,slate,6)
            m.face([(xa,260.32,za),(xa,267.68,za),(xb,267.68,zb),(xb,260.32,zb)],pale)

    # Overhead contact wires, droppers, tilted registration arms, insulators.
    for k,x in enumerate(range(-1100,1101,44)):
        post(x,264,20.94,.148,.095,7.88,slate,8)
        for s in [-1,1]:
            y=264+s*2.25
            tube((x,264,24.35),(x,y,23.69),.057,steel)
            tube((x,264,22.1),(x,y,23.69),.049,steel)
            post(x,y,23.43,.085,.086,.5,white,6)
            if x<1100:
                b(x+22,y,23.17,44,.064,.061,dark)
                tube((x,y,23.91),(x+22,y,23.27),.026,dark,5)
                tube((x+22,y,23.27),(x+44,y,23.91),.026,dark,5)
                for off in [11,33]:
                    post(x+off,y,23.38,.021,.022,.42,steel,5)

    # Street-level transfer: stop poles, local bus service and wide crossings.
    def vehicle(x,y,heading,is_bus=False):
        length,width=(11.8,2.57) if is_bus else (rng.uniform(3.85,4.8),1.85)
        half=length*.5
        color=teal if is_bus else rng.choice(body_paint)
        b(x,y,.79,length,width,.85,color)
        b(x,y,1.7 if is_bus else 1.38,length*(.986 if is_bus else .66),
          width-.13,1.19 if is_bus else .55,tinted)
        b(x,y,2.43 if is_bus else 1.68,length*(1 if is_bus else .59),
          width-.22,.27 if is_bus else .09,white if is_bus else color)
        if is_bus:
            b(x,y,2.71,3.5,1.68,.34,roof)
            b(x+heading*(half-.04),y,2.16,.075,1.42,.19,orange)
            for s in [-1,1]:
                b(x,y+s*1.294,1.04,length,.05,.16,lime)
                for col in range(8):
                    b(x-4.84+col*1.39,y+s*1.23,1.78,1.22,.055,.9,rng.choice(inside))
        for s in [-1,1]:
            b(x+heading*half,y+s*.34*width,.82,.065,.42,.13,cool)
            b(x-heading*half,y+s*.34*width,.82,.065,.4,.16,red)
            for sign in [-1,1]:
                px=x+sign*length*.316
                tube((px,y+s*(width/2-.21),.472),(px,y+s*(width/2+.04),.472),.39 if is_bus else .32,dark,10)

    crossings=(-218,-139,-90,89,238)
    for s in [-1,1]:
        cy=264+s*17
        for x1,x2 in [(-1100,-63),(61,1100)]:
            w=x2-x1
            x=(x2+x1)/2
            b(x,cy,.025,w,8,.137,asphalt)
            for side in [-1,1]:
                b(x,cy+side*5,.079,w,2,.24,pale)
                b(x,cy+side*3.72,.103,w,.115,.017,white)
            for i in range(x1+4,x2-3,9):
                if all(abs(i-c)>4.2 for c in crossings):
                    b(i,cy,.105,3.55,.125,.016,white)
            for i in range(x1+12,x2,33):
                if min(abs(i-cross) for cross in crossings)<3:continue
                y=cy+s*4.54
                post(i,y,3.27,.097,.076,6.4,slate,7)
                b(i,y-s*.72,6.42,.22,1.61,.21,slate)
                b(i,y-s*1.36,6.297,.207,.46,.06,bulbs)
            for i in range(x1+12,x2-9,26):
                if all(abs(i-cross)>5 for cross in crossings) and not(-236<i<-122) and rng.random()<.65:
                    vehicle(i,cy+1.85*rng.choice([-1,1]),1 if s<0 else -1)
        for x in crossings:
            for i in range(10):
                b(x,cy-3.51+.78*i,.111,4.0,.46,.02,white)
        # Station forecourt, stairs and equal-access elevator shafts.
        b(-180,264+s*9,.092,102,4,.245,pale)
        b(-180,264+s*6,.092,102,2.2,.245,pale)
        for x in [-218,-139,-90,89,238]:
            b(x,264+s*5.5,.088,4.3,11,.234,pale)
        vehicle(-174,cy-s*1.85,-s,True)
        vehicle(-155,cy+s*1.85,s)
        vehicle(-194,cy+s*1.85,s)
        for x in [-165,-179]:
            b(x,264+s*10.71,1.59,6.9,.145,2.7,blue)
            b(x,264+s*10.99,3.04,8,1.44,.2,slate)
            b(x,264+s*11.56,2.925,7.9,.14,.065,bulbs)
            b(x,264+s*11.08,.63,4.5,.61,.21,teal)
        b(-181,264+s*9,10.46,3.85,3.53,20.52,blue)
        for sign in [-1,1]:
            b(-181+sign*1.79,264+s*9,10.46,.28,3.66,20.52,white)
        b(-181,264+s*9,20.88,4,3.81,.39,slate)
        b(-181,264+s*10.78,1.58,1.99,.12,2.8,silver)
        # Two access stairs per platform with six flights and railings.
        for start,sign in [(-189,-1),(-171,1)]:
            y=264+s*9.77
            for f in range(6):
                base=.19+3.05*f
                x0=start+sign*f*5.81
                for j in range(17):
                    z=base+3.05*(j+1)/17
                    b(x0+sign*(j+.5)*.265,y,z-.115,.275,2.06,.23,pale)
                x1=x0+sign*4.505
                b(x1+sign*.653,y,base+2.937,1.31,2.06,.23,pale)
                for side in [-.995,.995]:
                    for level,r in [(-.14,.118),(1.03,.048)]:
                        tube((x0,y+side,base+level),(x1,y+side,base+3.05+level),r,slate)
                    tube((x1,y+side,base+4.08),(x1+sign*1.31,y+side,base+4.08),.049,slate)
                    post(x1,y+side,base+3.57,.042,.042,1.07,slate,6)
                if f%2==0:
                    b(x1+sign*.6,y,(base+3.05)/2,.54,1.3,base+2.84,stone)
        # Broad platform with yellow tactile strip and cantilevered canopy.
        b(-180,264+s*6.16,17.88,100,4.54,1.22,pale)
        b(-180,264+s*4.34,18.505,99,.37,.03,orange)
        b(-180,264+s*6.42,22.74,94,5.93,.25,roof)
        b(-180,264+s*9.29,22.66,94,.32,.47,teal)
        b(-180,264+s*9.435,22.43,94,.12,.118,bulbs)
        for x in range(-224,-135,8):
            b(x,264+s*7.78,20.53,.24,.23,4.13,slate)
            tube((x,264+s*7.78,21),(x,264+s*4.16,22.57),.087,silver,6)
            b(x,264+s*6.47,22.54,.155,5.78,.18,white)
            b(x+1,264+s*5.63,22.43,3.6,.13,.07,bulbs)
            if x not in (-224,-216,-184,-144):
                b(x+2,264+s*8.31,19.62,6.64,.1,2.23,blue)
        for x in [-212,-194,-166,-148]:
            b(x,264+s*8.41,20.99,6.56,.2,1.21,slate)
            b(x-2.44,264+s*8.535,21,.65,.073,.65,lime)
            b(x+.11,264+s*8.535,21.1,3.69,.073,.164,bulbs)
            b(x+.11,264+s*8.535,20.81,2.54,.073,.085,white)
            b(x+2.42,264+s*8.535,21.01,.65,.073,.099,white)
            for dz in [-.27,.27]:
                tube((x+2.85,264+s*8.56,21),(x+2.57,264+s*8.56,21+dz),.064,bulbs,5)
            b(x,264+s*7.2,18.97,4.9,.67,.18,teal)
            for xx in [-1.8,1.8]:
                b(x+xx,264+s*7.2,18.69,.22,.57,.4,slate)
        for _ in range(26):
            x,y=rng.uniform(-225,-135),264+s*rng.uniform(4.85,6.71)
            b(x,y,18.9,.29,.28,.81,slate)
            b(x,y,19.64,.44,.29,.74,rng.choice(body_paint))
            post(x,y,20.16,.154,.145,.28,dark,7)
    # Public connections across both streets to the river trail and the CBD.
    b(-90,233,.092,4.3,16,.243,pale)
    for x in [-218,-139,-90]:
        b(x,293.5,.092,4.3,13,.243,pale)
    for sign in [-1,1]:
        b(-90+sign*2.92,232,.53,.72,13,1.1,green)

    # Five cars at a 19.3 m pitch with a swept cab and illuminated end markers.
    y=261.75
    for i in range(5):
        x=-39+19.3*i
        b(x,y,17.99,18.28,2.44,.51,slate)
        for bogie in [-6.42,6.42]:
            b(x+bogie,y,17.86,2.96,2.56,.54,dark)
            for dx in [-.91,.91]:
                tube((x+bogie+dx,y-1.14,17.68),(x+bogie+dx,y+1.14,17.68),.35,dark,12)
        b(x,y,18.57,18.96,2.84,.86,silver)
        b(x,y,19.68,18.85,2.854,1.56,tinted)
        b(x,y,20.72,18.86,2.8,.54,white)
        b(x,y,21.07,18.76,2.38,.25,silver)
        for xoff in [-4.07,4.07]:
            b(x+xoff,y,21.34,3.15,1.62,.31,roof)
            for d in [-.96,-.64,-.32,0,.32,.64,.96]:
                b(x+xoff+d,y,21.52,.104,1.33,.064,slate)
        for s in [-1,1]:
            b(x,y+1.444*s,18.98,18.94,.068,.41,teal)
            b(x,y+1.451*s,18.72,18.94,.064,.09,lime)
            b(x,y+1.428*s,20.54,18.94,.064,.074,teal)
            for dx in [-7.75,-3.65,-1.73,1.73,3.65,7.75]:
                b(x+dx,y+1.439*s,19.84,1.54,.042,1.05,rng.choice(inside))
                b(x+dx,y+1.47*s,20.29,1.54,.033,.059,bulbs)
                b(x+dx,y+1.472*s,19.59,1.55,.037,.069,slate)
            for dx in [-5.75,0,5.75]:
                b(x+dx,y+s*1.48,19.48,1.81,.082,2.47,teal)
                for q in [-1,1]:
                    b(x+dx+q*.444,y+s*1.524,19.82,.64,.038,1.06,inside[4])
                b(x+dx,y+s*1.53,19.49,.052,.05,2.46,slate)
        if i<4:
            b(x+9.65,y,19.46,.54,2.56,2.78,dark)
        if i in [1,3]:
            for sign in [-1,1]:
                tube((x-1,y+sign*.31,21.22),(x+.75,y+sign*.31,22.26),.069,slate)
                tube((x+.75,y+sign*.31,22.26),(x-.43,y+sign*.31,23.02),.057,slate)
            b(x-.43,y,23.088,.24,1.82,.13,dark)
        if i in [0,4]:
            sign=1 if i==4 else -1
            cab=[(9.4,18.28),(10.19,18.41),(10.34,19.12),(9.53,20.82),(9.3,20.82)]
            for side in [-1,1]:
                m.face([(x+sign*xx,y+side*1.39,z) for xx,z in cab],teal)
                b(x+sign*10.29,y+side*.95,18.88,.12,.54,.19,cool if i==4 else red)
            for k,((a,za),(c,zc)) in enumerate(zip(cab,cab[1:])):
                m.face([(x+sign*xx,y+sy*1.39,z) for xx,sy,z in
                        [(a,-1,za),(a,1,za),(c,1,zc),(c,-1,zc)]],tinted if k==2 else silver)
            b(x+sign*9.722,y,20.53,.081,1.56,.193,orange)
    return m.finish()
