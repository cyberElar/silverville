"""Upstream business district. Distances are in model millimetres (city metres)."""
from math import sin, cos, pi, atan2, hypot, tau
from random import Random
from urban_utils import Urban, mat


def add_downtown():
    rng = Random(55835)
    m = Urban('Northbank | 上城商务区')
    def paint(name, colour, rough=.55, metal=0, emit=0):
        return mat('Northbank · '+name, colour, rough=rough, metal=metal, emit=emit)
    glass = [paint('Glass '+str(i), c, .14, .59) for i, c in enumerate(
        ['#284456','#416370','#294043','#456670','#636566','#475463','#38687a','#22374b'])]
    masonry = [paint('Wall '+str(i),c,.55,.09) for i,c in enumerate(
        ['#c1b6a6','#948d89','#bdc2bd','#94897b','#ad795e','#787870','#e2dbd2'])]
    fins = [paint('Frame '+str(i),c,.33,.47) for i,c in enumerate(
        ['#787f84','#d8d4c8','#615445','#ca9e66','#252f36','#9ea09a'])]
    asphalt = paint('Street','#3b4145',.65)
    plaza = paint('Granite','#919188',.68)
    parapet = paint('Cast stone','#b8b9b4')
    plat = paint('Utility screen','#787e7e',.53,.23)
    roofing = paint('Roof','#505b60',.6)
    park = paint('Roof planting','#47653e',.94)
    stem = paint('Linden trunks','#674732')
    leaf = [paint('Linden '+str(i),c,.94) for i,c in enumerate(('#416238','#56763d','#5e7634','#396452'))]
    lamp = [paint('Office '+str(i),c,.2,.26,s) for i,(c,s) in enumerate(
        [('#edc79c',.58),('#dedac8',.41),('#ffcb88',.86),('#b3c9d0',.38),('#c7a582',.33),('#f3dcb9',.68)])]
    strip = paint('Bronze trim','#be9e72',.27,.53)
    ice = paint('Pale trim','#a6bbc2',.24,.48)
    fixture = paint('Road lamp','#ffd59e',.33,.04,1.32)
    headlight = paint('Headlamp','#d3e4ec',.23,.04,1.)
    red = paint('Beacon','#ff4c36',.23,.04,5)
    lane = paint('Road stripe','#c3b896')
    car = [paint('Vehicle '+str(i),c,.23,.48) for i,c in enumerate(
        ('#e9dbcd','#6f7582','#2c3949','#b2babc','#973831','#d69333'))]

    # Intersecting curvilinear streets roughly follow the sweep of the river.
    def grid(i,j):
        return (-435+60.8*i + sin(pi*i/6)*(-15.2+4*sin(1.28*j-.5)),
                305+62.7*j+sin(pi*j/5)*(9.8+5.4*cos(1.4*i+.25)))

    def linden(x,y,h=6,base=.17):
        m.cyl(x,y,base+h*.29,.16,.12,h*.58,stem,6)
        m.cyl(x,y,base+h*.63,h*.31,h*.23,h*.42,rng.choice(leaf),7)
        m.cyl(x,y,base+h*.90,h*.23,h*.08,h*.19,rng.choice(leaf),7)

    def avenue(start,end,slices,w):
        a,b=start
        u,v=end
        steps=[grid(a+(u-a)*k/slices,b+(v-b)*k/slices) for k in range(slices+1)]
        for segment,((x,y),(p,q)) in enumerate(zip(steps,steps[1:])):
            dx,dy=p-x,q-y
            length=hypot(dx,dy)
            angle=atan2(dy,dx)
            m.box((x+p)/2,(y+q)/2,.035,length+.28,w,.07,asphalt,angle)
            m.box((x+p)/2,(y+q)/2,.09,4,.15,.028,lane,angle)
            if segment%5 in (1,2,3) and rng.random()<.39:
                side = rng.choice((-1,1))
                cx=(x+p)/2-sin(angle)*w*.24*side
                cy=(y+q)/2+cos(angle)*w*.24*side
                coating=rng.choice(car)
                m.box(cx,cy,.75,4.6,1.82,.96,coating,angle)
                m.box(cx,cy,1.44,2.95,1.73,.56,glass[0],angle)
                m.box(cx,cy,1.75,2.65,1.67,.08,coating,angle)
                for edge in (-.55,.55):
                    m.box(cx+side*2.31*cos(angle)-edge*sin(angle),
                          cy+side*2.31*sin(angle)+edge*cos(angle),.78,.07,.26,.15,headlight,angle)
    for i in range(7):
        avenue((i,0),(i,5),25,11.6 if i in (2,4) else 8.2)
    for j in range(6):
        avenue((0,j),(6,j),30,11.8 if j in (1,3) else 8.2)

    def interp(a,b,t):
        return tuple(u+(v-u)*t for u,v in zip(a,b))

    def curtain(a,b,c,d,n,sill,head,frame,panes,half_post,edge_post,depth):
        """Tessellate the actual face. Windows, reveals and jambs share one grid.

        a,b and c,d are the lower and upper edges of a single facade facet.
        Both edges follow the building's local perimeter counter-clockwise.
        """
        bottom=interp(a,c,sill),interp(b,d,sill)
        top=interp(a,c,head),interp(b,d,head)
        dx,dy=b[0]-a[0],b[1]-a[1]
        span=min(hypot(p[0]-q[0],p[1]-q[1]) for p,q in (bottom,top))
        # Extrude normal to this exact wall, including its vertical tilt.
        # A horizontal extrusion cuts across a sloping reveal on tapered towers.
        rise=c[2]-a[2]
        nx,ny,nz=dy*rise,-dx*rise,dx*(c[1]-a[1])-dy*(c[0]-a[0])
        scale=-depth/hypot(nx,ny,nz)
        rx,ry,rz=nx*scale,ny*scale,nz*scale
        left=(bottom[0],top[0])
        for col,surface in enumerate(panes):
            lo=col/n+(edge_post if col==0 else half_post)/span
            hi=(col+1)/n-(edge_post if col==n-1 else half_post)/span
            assert 0 < lo < hi < 1 and 0 < sill < head < 1
            p,q=interp(*bottom,lo),interp(*bottom,hi)
            r,s=interp(*top,lo),interp(*top,hi)
            m.face([left[0],p,r,left[1]],frame)
            rim=(p,q,s,r)
            inset=[(px+rx,py+ry,pz+rz) for px,py,pz in rim]
            m.face(inset,surface)
            for u in range(4):
                m.face([rim[u-1],rim[u],inset[u],inset[u-1]],frame)
            left=q,s
        m.face([left[0],bottom[1],top[1],left[1]],frame)
        m.face([a,b,bottom[1],bottom[0]],frame)
        m.face([top[0],top[1],d,c],frame)

    # South riverfront is shorter. Two offset peaks leave a view corridor.
    levels=[[7,12,8,18,9,5],[13,22,30,44,15,9],[10,34,23,29,37,14],
            [17,24,38,18,27,20],[7,12,17,28,11,8]]
    styles=['terrace','blade','drum','cut','steps','hotel','copper']
    for j,row in enumerate(levels):
        for i,floors in enumerate(row):
            major=(i,j)==(3,1)
            style='summit' if major else styles[(j*4+i*3+j*i)%len(styles)]
            if (i,j)==(4,2):style='drum'
            x,y=grid(i+.5,j+.5)
            corner=[grid(i,j),grid(i+1,j),grid(i+1,j+1),grid(i,j+1)]
            inner=[(x+.764*(a-x),y+.764*(b-y),.146) for a,b in corner]
            m.face(inner,plaza)
            dx,dy=grid(i+.95,j+.5)
            angle=atan2(dy-grid(i+.5,j+.5)[1],dx-grid(i+.5,j+.5)[0])*.75
            if (i,j) in ((4,2),(2,3),(1,2)):angle+=.205
            ca,sa=cos(angle),sin(angle)
            def pt(a,b,z):return (x+a*ca-b*sa,y+a*sa+b*ca,z)
            def box(a,b,z,w,d,h,surface):
                m.box(*pt(a,b,z),w,d,h,surface,angle)
            dark=rng.choice(glass)
            wall=rng.choice(masonry)
            rail=rng.choice(fins)
            trim=strip if rng.random()<.68 else ice
            podium=2 if floors<20 or rng.random()<.55 else 3
            floor_z=4.75+(podium-1)*3.62
            pw,pd=rng.uniform(36,39),rng.uniform(34,38)
            # A recessed shopfront occupies the gap between each pair of piers.
            # Keep the original random sequence for all downstream footprints.
            shops={side:[rng.choice(lamp) if rng.random()<.54 else dark
                         for k in range(8)] for side in (-1,1)}
            for side in (-1,1):
                for k in range(podium):
                    z0=0 if k==0 else 4.67+(k-1)*3.62
                    z1=4.67+k*3.62
                    sill,head=(.2,.824) if k==0 else (.15,.865)
                    def window_line(sign,z):
                        return pt(-sign*side*4*4.22,side*pd/2,z)
                    curtain(window_line(-1,z0),window_line(1,z0),
                            window_line(-1,z1),window_line(1,z1),
                            8,sill,head,wall,shops[side] if k==0 else [dark]*8,.37,.37,.071)
                for sign in (-1,1):
                    a=pt(sign*16.88,side*pd/2,0)
                    b=pt(sign*pw/2,side*pd/2,0)
                    if sign==side:a,b=b,a
                    m.face([a,b,(*b[:2],floor_z),(*a[:2],floor_z)],wall)
                a=pt(side*pw/2,-side*pd/2,0)
                b=pt(side*pw/2,side*pd/2,0)
                m.face([a,b,(*b[:2],floor_z),(*a[:2],floor_z)],dark)
            for k in range(podium):
                z=4.67+3.62*k
                box(0,0,z,pw+.76,pd+.76,.56,wall)
            for side in (-1,1):
                for k in range(-4,5):
                    box(k*4.22,side*pd/2,floor_z*.5,.65,.69,floor_z,wall)
                    box(side*pw/2,k*3.95,floor_z*.5,.69,.56,floor_z,wall)
                box(0,side*(pd/2+.95),4.1,pw*.64,2.1,.28,rail)
                box(0,side*(pd/2+1.97),4.05,pw*.64,.05,.09,trim)
            box(0,0,floor_z+.24,pw-.48,pd-.48,.24,roofing)
            for k in range(4):
                a,b,_=pt(-15+10*k,-22.6,0)
                linden(a,b,rng.uniform(4.7,6.8))
                if k%2==0:
                    a,b,_=pt(21.35,-14+8*k,0)
                    m.cyl(a,b,2.6,.12,.1,5.2,plat,6)
                    m.cyl(a,b,5.2,.4,.34,.58,fixture,8)
            for side in (-1,1):
                box(0,side*(pd*.48),floor_z+.72,pw*.81,1.1,.86,park)
            pitch=3.54 if major else rng.uniform(3.25,3.8)
            w,d=(32,31) if major else (rng.uniform(23.2,31),rng.uniform(21.8,29.1))
            # Cross sections are lofted from consecutive floor plates.
            shape=[(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]
            if style=='drum':
                shape=[(.5*cos(k*tau/20),.5*sin(k*tau/20)) for k in range(20)]
            if style in ('summit','cut','copper'):
                shape=[(-.39,-.5),(.39,-.5),(.5,-.39),(.5,.39),(.39,.5),(-.39,.5),(-.5,.39),(-.5,-.39)]
            if style=='blade':w+=2;d-=4
            N=floors-podium
            def plate(k,extra=0,zextra=0):
                t=k/N
                scale=1.
                shift=0
                if style=='summit':scale=1-.19*t**2;shift=2.2*t
                if style=='drum':scale=.91+.09*sin(t*pi)
                if style=='steps':
                    tier=int(t>.52)+int(t>.78)
                    scale=1-tier*.12;shift=tier*1.56
                if style=='terrace':
                    tier=int(t>.36)+int(t>.65)+int(t>.84)
                    scale=1-.092*tier;shift=-tier*1.15
                if style=='blade':scale=1-.16*max(t-.5,0)*2
                return [pt(a*(w*scale+extra)+shift,b*(d*scale+extra),floor_z+pitch*k+zextra) for a,b in shape]
            def sleeve(bottom,top,surface):
                for k in range(len(bottom)):
                    m.face([bottom[k-1],bottom[k],top[k],top[k-1]],surface)
            first_plate=plate(0)
            def bays(ring,k):
                p,q=ring[k-1],ring[k]
                return max(1,round(hypot(q[0]-p[0],q[1]-p[1])/3.07))
            divisions=[bays(first_plate,k) for k in range(len(shape))]
            for level in range(N):
                bottom=plate(level)
                top=plate(level+1)
                terrace=style in ('terrace','hotel')
                delta=1.59 if terrace else .48
                thickness=.41 if terrace else .25
                if style in ('hotel','copper'):thickness=.74
                belt=level>1 and level%12==0
                sleeve(plate(level,delta),plate(level,delta,zextra=thickness),wall if terrace else rail)
                if belt or (level+1==N and floors>25):
                    sleeve(plate(level,delta+.02,zextra=thickness),plate(level,delta+.02,zextra=thickness+.16),trim)
                # Independent lighting samples retain the original seed for
                # subsequent towers without changing their massing or height.
                reference=plate(level,.115)
                for k in range(len(shape)):
                    samples=[]
                    for q in range(1 if style=='drum' else bays(reference,k)):
                        p=rng.random()
                        if p<.17:
                            material=rng.choice(lamp)
                        elif p<.46:
                            material=rng.choice(glass)
                        else:material=dark
                        samples.append(material)
                    n=divisions[k]
                    panes=[samples[q] if q<len(samples) else dark for q in range(n)]
                    if style=='hotel' and k%2==0:
                        for q in range(round(n*.45)):panes[q]=wall
                    # Stepped transitions are sloped opaque shoulders. No
                    # glazing may project past the edge of the terrace above.
                    a,b,c,d1=bottom[k-1],bottom[k],top[k-1],top[k]
                    if style in ('steps','terrace') and a[:2]!=c[:2]:
                        m.face([a,b,d1,c],roofing)
                        continue
                    sill=max(.19,(thickness+.27)/pitch)
                    curtain(a,b,c,d1,n,sill,.897,rail,panes,
                            .144 if style=='blade' else .078,.215,.045)
            height=floor_z+N*pitch
            m.face(plate(N),roofing)
            sleeve(plate(N,.31),plate(N,.31,1.21),rail)
            if style in ('summit','blade','copper'):
                base=plate(N,.19)
                peak=[(a,b,c+(3.4+5.6*(a-x)/w if style!='summit' else 8.7+9.5*(a-x)/w)) for a,b,c in base]
                sleeve(base,peak,glass[0])
                for k in range(len(peak)):
                    m.beam(peak[k-1],peak[k],.18,trim,6)
                    m.beam(base[k],peak[k],.16,rail,4)
            box(0,0,height+1.62,w*.48,d*.48,3.18,plat)
            box(0,0,height+3.32,w*.51,d*.51,.31,rail)
            for a in (-1,1):
                for b in (-1,1):
                    m.cyl(*pt(a*w*.119,b*d*.116,height+3.71),1.51,1.51,.54,parapet,12)
                    m.cyl(*pt(a*w*.119,b*d*.116,height+4.),1.25,1.25,.11,roofing,12)
            if major or floors>=32:
                mast=15.2 if major else 8.4
                m.cyl(x,y,height+3.45+mast*.5,.39,.12,mast,rail,8)
                m.cyl(x,y,height+3.6+mast,.28,.22,.44,red,8)
                for sign in (-1,1):
                    m.beam((x,y,height+3.45+.61*mast),pt(3.7*sign,0,height+3.5),.04,rail,5)
    return m.finish()
