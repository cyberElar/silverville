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


def _guard(m,p,at,length,base,timber=False):
    """Open steel parapets. at(s,z) follows the deck edge, not the vehicle lane."""
    n=ceil(length/2.32)
    if n<1:
        return
    for k in range(n+1):
        s=length*k/n
        m.beam(at(s,base-.07),at(s,base+1.226),.052,p['steel'],6)
        if k%4==0:
            m.beam(at(s,base+1.22),at(s,base+1.31),.069,p['light'],8)
    for h,r,c in ((1.20,.063,p['wood'][1] if timber else p['satin']),
                  (1.106,.023,p['light']),(.81,.023,p['steel']),
                  (.53,.023,p['steel']),(.26,.024,p['steel'])):
        for j in range(0,n,4):
            m.beam(at(j*length/n,base+h),at(min(n,j+4)*length/n,base+h),r,c,6)


def _arch(m,p,point,length,half):
    # Two offset crowns, the taller one seen behind the lower one from downstream.
    def path(t,side):
        u=4*t*(1-t)
        rise=(36.8 if side>0 else 25.8)*u*(1-side*.43*(2*t-1))
        return point(.95+(length-1.9)*t,side*(half-.29-2.41*u*u),.8+rise)
    for sign in (-1,1):
        count=64
        rings=[]
        glow=[]
        for i in range(count+1):
            t=i/count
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
        for j in range(1,20):
            t=j/20
            seat=point(.95+(length-1.9)*t,sign*(half-.235),.48)
            # Paired network hangers, with stainless collars at the deck sockets.
            top=path(t+sign*.066*4*t*(1-t),sign)
            m.beam(seat,top,.075,p['cable'],7)
            if j%2==0:
                m.beam(seat,path(t-sign*.072,sign),.052,p['cable'],6)
            m.cyl(*seat,.165,.127,.81,p['satin'],8)
            m.cyl(seat[0],seat[1],.85,.147,.147,.108,p['ochre'],8)
        for t in (0,1):
            x,y,_=path(t,sign)
            m.cyl(x,y,.455,.791,.622,.813,p['steel'],12)
            m.cyl(x,y,.831,.655,.645,.075,p['light'],12)
    for t in (.205,.34,.49,.64,.80):
        m.beam(path(t,-1),path(t,1),.202,p['rib'],10)
        m.beam(path(t,-1),path(t+.071,1),.075,p['satin'],7)


def _vehicle(m,p,road,river,arch):
    route,knots=_span(road,river)
    length=knots[-1]
    half=road['w']*.5+road['sw']
    def point(s,v,z):
        x,y=route(s)
        a,b=route(s-.001),route(s+.001)
        dx,dy=b[0]-a[0],b[1]-a[1]
        scale=v/hypot(dx,dy)
        return (x-dy*scale,y+dx*scale,z)
    def extrude(profile,paint):
        _sweep(m,[[point(t,v,z) for v,z in profile] for t in knots],paint)
    # Existing street surfaces at .07 and .12. At water level -2.6 the cabin
    # reaches -.311, so put the deep stringers in the parapets above the deck.
    extrude([(-half+.61,-.174),(half-.61,-.174),(half,-.078),
             (half,.036),(-half,.036),(-half,-.078)],p['steel'])
    for sign in (-1,1):
        def band(offset,width,z,h,color):
            v=sign*offset
            extrude([(v-width/2,z),(v+width/2,z),(v+width/2,z+h),(v-width/2,z+h)],color)
        band(half-.17,.34,.018,.231,p['satin'])
        band(half-.088,.235,-.151,.219,p['rib'])
        band(half+.04,.028,-.115,.081,p['light'])
        band(half-.193,.283,.242,.183,p['steel'])
        _guard(m,p,lambda s,z:point(s,sign*(half-.16),z),length,.198)
        # Short mast arms cantilever over the footway, clear of the carriageway.
        for i in range(4):
            s=(i+.52)*length/4
            offset=half-.63
            base=point(s,sign*offset,.125)
            elbow=point(s,sign*(offset-.24),5.246)
            tip=point(s,sign*(offset-1.67),5.47)
            m.beam(base,elbow,.074,p['steel'])
            m.beam(elbow,tip,.093,p['steel'])
            m.beam(point(s,sign*(offset-1.49),5.327),
                   point(s,sign*(offset-.63),5.192),.092,p['light'])
    if arch:
        _arch(m,p,point,length,half)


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
    for k in (2,3):
        _vehicle(mesh,palette,data['roads'][k],data['river'],k==2)
    _walk(mesh,palette,data)
    return mesh.finish()
