"""Street-facing urban architecture. Local -Y is the entrance; dimensions in metres."""
from math import cos, sin, hypot
from random import Random

from urban_utils import Urban, mat


def _palette():
    def series(name, colours, rough, metal, emission=0):
        return [mat('City '+name+' '+str(i), '#'+c, rough=rough, metal=metal, emit=emission)
                for i,c in enumerate(colours.split())]
    return {
        'pane':series('glass','355166 456876 234252 5a7b83 355b5b 47515c 2e3d50 536466',.15,.58),
        'frame':series('frame','26363b 65747d cabda4 d2d3cb 876448 384456 928f7c',.33,.48),
        'stone':series('stone','beb6a6 ddd8cd 9e9486 c7c4bd 878581 bbb8b0 82766d',.67,.04),
        'clay':series('masonry','9f6552 7f4337 b78564 c4a582 95594a 6e605b',.87,.01),
        'paint':series('awning','264b4d 973d31 c59a4d d2c2a4 34455a 5d7567',.69,.05),
        'lamp':series('room','e0b695 f3ce98 f5dcb9 edc191 b0bec4 e8dcc7',.22,.21,.53),
        'plant':series('plant','36533a 5d733f 72884b 446344',.95,.0),
        'roof':series('roof','54565a 696764 747c7b 404d52',.62,.21),
    }


def _building(m,lot,p):
    ox,oy,w,d,H,angle,lod=(lot[k] for k in ('x','y','w','d','h','a','lod'))
    kind=lot['type']
    rng=Random(lot['seed'])
    pick=rng.choice
    ca,sa=cos(angle),sin(angle)
    def pt(x,y,z):
        return (ox+ca*x-sa*y,oy+sa*x+ca*y,z)

    # Collect each building in local lots. Thin jambs and whole panes are
    # actual pieces of the facade skin. No coplanar lit material overlays.
    faces=[]
    boxes=[]
    def box(x,y,z,sx,sy,sz,material):
        boxes.append((*pt(x,y,z),sx,sy,sz,material,angle))
    def face(vs,material):
        faces.append((vs,material))

    high=kind in ('spire','tower','office','hotel')
    old=kind=='loft' or (kind in ('block','shop') and rng.random()<.47)
    shop=kind in ('shop','loft')
    stone=pick(p['clay' if old else 'stone'])
    pane=pick(p['pane'])
    metal=pick(p['frame'])
    roof=pick(p['roof'])
    accent=pick(p['paint'])
    hedge=pick(p['plant'])
    curtain=high and kind!='hotel'
    frame=metal if curtain else stone
    mode=pick(('fold','recede','slab','cut','chisel')) if high else pick(('slab','recede','court'))
    if kind=='spire':mode=pick(('chisel','fold','cut'))
    if lod==2 and mode in ('fold','cut'):mode='chisel'
    slant=mode in ('fold','chisel')
    trim=pick(p['stone']) if not curtain else pick(p['frame'])
    front=1.74 if lod!=2 else .55
    W=w-(1.58 if lod!=2 else .54)
    D=d-front-.66
    cy=(front-.66)*.5
    height=H-.16
    roof_depth=min(height*.12, rng.uniform(2.4,5.) if high else rng.uniform(.83,2.4))
    roof_z=H-roof_depth
    lobby=min(roof_z-.16,4.86 if high else 3.95)
    n=max(0,round((roof_z-.16-lobby)/rng.uniform(3.4,4.02)))
    if n==0:lobby=roof_z-.16
    base=.16+lobby
    floors=min(n,(50,26,3)[lod])
    lt=rng.uniform(.085,.208)
    tint=rng.uniform(.07,.22)
    thickness=rng.uniform(.028,.074) if curtain else rng.uniform(.092,.175)
    if not high and old:thickness=max(thickness,.132)
    sign=pick((-1,1))
    # Cutting two corners produces six distinct planar bays on chamfered
    # buildings. Each one gets its own window alignment from the same ring.
    plan=[(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]
    if mode in ('fold','cut'):
        cut=rng.uniform(.17,.37)
        plan=[(-.5+cut,-.5),(.5,-.5),(.5,.5-cut),(.5-cut,.5),(-.5,.5),(-.5,-.5+cut)]
    elif mode=='court' and lod!=2:
        plan=[(-.5,-.5),(.5,-.5),(.5,.5),(.02,.5),(.02,.27),(-.5,.27)]
    taper=rng.uniform(.14,.34) if slant else 0.

    def axis(z,offset=0,scale=1,dx=0,dy=0):
        return [pt(x*(W*scale+offset)+dx,y*(D*scale+offset)+cy+dy,z) for x,y in plan]

    def profile(t):
        inset=t*t*taper
        if mode=='recede':
            inset=.145*(t>.46)+.165*(t>.76)
        if mode=='cut':inset=.1*(t>.82)
        return (1-inset,inset*W*.35*sign,inset*D*.16)

    def mix(a,b,t):
        return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t)

    def ring(a,b,material):
        for k in range(len(a)):
            face([a[k-1],a[k],b[k],b[k-1]],material)

    # At reduced detail one bay can represent several storeys or rooms.
    # Restrict its lit area to a single office, including at the skyline.
    split_limit=(28,16,3)[lod]
    def facade(a,b,c,e,ncol,ground,side,storey):
        nonlocal split_limit
        # Subdivide this true lofted face, including any taper. Its lamp
        # surface is exactly the glass cell itself. Keep the sill & upper
        # wall unlit even for the entry and roof penthouse.
        bottom=.085 if ground else (.12 if curtain else .225)
        top=.755 if ground else (.905 if curtain else .824)
        bl,br=mix(a,c,bottom),mix(b,e,bottom)
        tl,tr=mix(a,c,top),mix(b,e,top)
        border=stone if ground else frame
        sill=trim if storey>0 and storey%9==0 else border
        face([a,b,br,bl],sill)
        face([tl,tr,e,c],border)
        previous=(bl,tl)
        gap=.052 if ground else thickness
        for j in range(ncol):
            entry=ground and side==0 and j==ncol//2
            left=(j+gap)/ncol
            right=(j+1-gap)/ncol
            u,v=mix(bl,br,left),mix(bl,br,right)
            r,s=mix(tl,tr,left),mix(tl,tr,right)
            face([previous[0],u,r,previous[1]],border)
            shade=rng.random()
            opening=pane
            if entry:
                opening=p['pane'][2]
            elif shade<(lt if not ground else .32):
                opening=pick(p['lamp'])
            elif shade<lt+tint:
                opening=pick(p['pane'])
            if entry and lod!=2:
                # Split the door rather than drawing bars through a pane.
                z1,z2=mix(u,v,.479),mix(u,v,.521)
                z3,z4=mix(r,s,.479),mix(r,s,.521)
                face([u,z1,z3,r],opening)
                face([z1,z2,z4,z3],metal)
                face([z2,v,s,z4],opening)
            elif opening in p['lamp'] and (
                max(hypot(v[0]-u[0],v[1]-u[1]),hypot(s[0]-r[0],s[1]-r[1]))>4.2
                or r[2]-u[2]>3.9):
                if split_limit:
                    split_limit-=1
                    w_max=max(hypot(v[0]-u[0],v[1]-u[1]),hypot(s[0]-r[0],s[1]-r[1]))
                    dx=min(.76,3.22/w_max)
                    dy=min(.87,2.74/(r[2]-u[2]))
                    lower=(1-dy)*(.25+.25*((j+storey)%3))
                    start=(1-dx)*(.2+.3*((side+storey)%3))
                    ul,vl=mix(u,r,lower),mix(v,s,lower)
                    uh,vh=mix(u,r,lower+dy),mix(v,s,lower+dy)
                    al,bl=mix(ul,vl,start),mix(ul,vl,start+dx)
                    ah,bh=mix(uh,vh,start),mix(uh,vh,start+dx)
                    face([u,v,vl,ul],pane)
                    face([uh,vh,s,r],pane)
                    face([ul,al,ah,uh],pane)
                    face([bl,vl,vh,bh],pane)
                    face([al,bl,bh,ah],opening)
                else:
                    face([u,v,s,r],pane)
            else:
                face([u,v,s,r],opening)
            previous=v,s
        face([previous[0],br,tr,previous[1]],border)

    def frontage(target):
        return [max(1,round(hypot(W*(x-plan[i-1][0]),D*(y-plan[i-1][1]))/target))
                for i,(x,y) in enumerate(plan)]
    cols=frontage((2.62 if curtain else 3.12,4.28,99)[lod])
    budget=(10000,2500,230)[lod]
    reserve=(1400,505,48)[lod]
    def count():
        return (floors+1)*sum(4*k+6 for k in cols)
    # A minimum of one separate glass cell and a frame per side.
    while count()>budget-reserve:
        if max(cols)>1 and (lod==0 or sum(cols)>len(cols)*2):
            j=cols.index(max(cols))
            cols[j]-=1
        else:
            floors-=1
    for k in range(1+floors):
        if k==0:
            bottom=axis(.16)
            top=axis(base)
        else:
            before=(k-1)/floors
            after=k/floors
            z0=base+(roof_z-base)*before
            z1=base+(roof_z-base)*after
            s0=profile(before)
            s1=profile(after)
            if not slant and s0!=s1:
                # A flat setback terrace at this slab, never a sloping
                # illuminated wall across a step.
                ring(axis(z0,0,*s0),axis(z0,0,*s1),roof)
                s0=s1
            bottom=axis(z0,0,*s0)
            top=axis(z1,0,*s1)
        for j in range(len(plan)):
            end=(j+1)%len(plan)
            facade(bottom[j],bottom[end],top[j],top[end],cols[end],k==0,j,k)

    final=profile(1) if floors else (1,0,0)
    scale,dx,dy=final
    rw,rd=W*scale,D*scale
    tx,ty=dx,cy+dy
    if mode=='court':
        # Keep equipment off the cutaway court.
        ty-=rd*.113
        rd*=.75
    if slant and high:
        cap=[pt(x*rw+tx,y*rd+ty,roof_z+roof_depth*(.5+sign*x)) for x,y in plan]
        # Raise the low edge slightly to avoid degenerate roof corners.
        cap=[(x,y,max(roof_z+.12*roof_depth,z)) for x,y,z in cap]
        ring(top,cap,metal)
        face(cap,roof)
    else:
        face(top,roof)
        box(tx,ty,H-roof_depth/2,rw*.465,rd*.434,roof_depth,trim)
    def triangles():
        return 12*len(boxes)+sum(len(v)-2 for v,_ in faces)
    if lod==2:
        if triangles()+12<=budget and not slant:
            box(tx+rw*.313,ty,H-roof_depth*.71,rw*.096,rd*.28,roof_depth*.58,metal)
    else:
        # Split the entrance into shelter, fascia and logo, all above
        # the shop windows. No overlays across the glazed opening.
        y0=cy-D*.5
        awn=W*(.51 if high else .74)
        ent=(plan[0][0]+plan[1][0])*W*.5
        awn=min(awn,W*(plan[1][0]-plan[0][0])*.87)
        box(ent,y0-.68,.16+lobby*.806,awn,1.38,lobby*.059,accent if shop else metal)
        if lod==0:
            box(ent,y0-1.35,.16+lobby*.807,awn,.075,lobby*.056,trim)
            if shop or rng.random()<.47:
                # Three-fold angled shop mark anchored on the lintel.
                cy0=.16+lobby*.865
                for i in range(3):
                    x=ent+(i-1)*.61
                    face([pt(x-.35,y0-.04,cy0),pt(x-.084,y0-.04,cy0),
                          pt(x+.22,y0-.04,cy0+lobby*.112),pt(x-.065,y0-.04,cy0+lobby*.112)],accent)
            for side in (-1,1):
                cx=ent+side*awn*.406
                box(cx,y0-.67,.33,1.04,.74,.34,trim)
                box(cx,y0-.67,.739,.92,.65,.48,hedge)
        if not slant:
            # Low mechanical housings, louvres, and rooftop gardens.
            for j in range(3):
                box(tx-rw*.331,ty+(j-1)*rd*.195,roof_z+roof_depth*.215,
                    rw*.098,rd*.148,roof_depth*.43,metal)
            if lod==0:
                for j in range(4):
                    box(tx,ty-rd*.22,roof_z+roof_depth*(.2+j*.18),
                        rw*.386,.12,min(.14,roof_depth*.09),roof)
            if rd>6:
                box(tx,ty-rd*.349,roof_z+roof_depth*.086,
                    rw*.765,rd*.118,roof_depth*.172,hedge)
        if floors and mode not in ('fold','cut','recede','chisel'):
            # Front-facing balconies sit within the opaque sill band.
            rise=(roof_z-base)/floors
            if not curtain:
                for k in range(floors):
                    if triangles()+48>budget:break
                    reach=W*(.33 if kind=='hotel' else .46)
                    cx=W*(.211 if (k//3)%2==0 else -.211)
                    zz=base+k*rise
                    box(cx,y0-.685,zz+.066*rise,reach,1.38,.095*rise,trim)
                    box(cx,y0-1.313,zz+.159*rise,reach,.105,.091*rise,metal)
                    if lod==0 and k%3==0:
                        box(cx+reach*.34,y0-1.24,zz+.157*rise,.18*reach,.24,.1*rise,hedge)
            elif lod==0:
                for k in range(3,floors,6):
                    if triangles()+12>budget:break
                    box(0,cy,base+(k+.05)*rise,W+.48,D+.48,.074*rise,trim)
    assert triangles()<=budget, (kind,lod,triangles())
    for points,surface in faces:
        m.face(points,surface)
    for args in boxes:
        m.box(*args)


def build_facades(lots):
    layers=_palette()
    m=Urban('Silverville | Architecture')
    for lot in lots:
        _building(m,lot,layers)
    return m.finish()
