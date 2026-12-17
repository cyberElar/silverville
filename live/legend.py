"""Physical Powerville exhibit, independently linked from the full city scene."""
import json
from math import cos, sin, tau, pi, hypot, atan2
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector
from urban_utils import Urban, mat


def _xy(x,y):
    return .4*x, .4*(y-52.5)


def _clip(poly):
    """Clip the actual polygons, including mitres, to the edges of the plywood."""
    for k,sign,limit in ((0,-1,300),(0,1,300),(1,-1,225),(1,1,225)):
        if not poly:
            break
        out=[]
        p=poly[-1]
        for q in poly:
            a,b=p[k]*sign-limit,q[k]*sign-limit
            if a*b<0:
                t=a/(a-b)
                out.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
            if b<=0:
                out.append(q)
            p=q
        poly=out
    return poly


class _Parts(Urban):
    # Urban's default constructor links to bpy.context.scene. Supply the
    # destination collection explicitly and never change the active scene.
    def __init__(self, parent, name):
        self.collection=bpy.data.collections.new(name)
        parent.children.link(self.collection)
        self.name=name
        self.verts,self.faces,self.idx,self.mats=[],[],[],{}

    def patch(self, points, z, color):
        pts=_clip(points)
        if len(pts)>=3:
            self.face([(x,y,z) for x,y in pts],color)

    def ribbon(self, points, width, z, color):
        pts=[_xy(*p[:2]) for p in points]
        tangents=[]
        for (a,b),(x,y) in zip(pts,pts[1:]):
            d=max(.001,hypot(x-a,y-b))
            tangents.append(((b-y)/d,(x-a)/d))
        last=None
        for j,(x,y) in enumerate(pts):
            ax,ay=tangents[max(0,j-1)]
            bx,by=tangents[min(j,len(tangents)-1)]
            r=width*.5/max(1.,1+ax*bx+ay*by)
            dx,dy=(ax+bx)*r,(ay+by)*r
            p,q=(x-dx,y-dy),(x+dx,y+dy)
            if last:
                self.patch([last[0],p,q,last[1]],z,color)
            last=p,q

    def text(self,name,body,x,y,z,size,color,align='LEFT',tilt=0.):
        curve=bpy.data.curves.new(name,'FONT')
        curve.body=body
        curve.size=size
        curve.align_x=align
        curve.align_y='CENTER'
        curve.resolution_u=4
        curve.materials.append(color)
        obj=bpy.data.objects.new(name,curve)
        obj.location=(x,y,z)
        obj.rotation_euler.x=tilt
        self.collection.objects.link(obj)
        return obj


def _palette():
    hexes=dict(D='e9a568',R='bd5b48',A='526dab',water='67b8cc',park='8ebe76',
        school='ce964a',civic='356e8d',energy='d6a33f',paper='fffcf3',ink='163748',
        dark='1d4454',teal='147576',road='84908f',walk='eee4cd',base='c2d5a3',
        grass='9fc585',oak='cfa775',pine='e9c895',edge='976746',face='f7ead2',
        roof='d7ccaf',glass='416176',red='c44836',rail='354f5a',trunk='87684b',
        bus='178581',grid='e4841c',riverEdge='4295a9',ball='45975e',line='d3d8cb',
        bark='775133',flat='e2dcc7',print='fffdf4',blue='335990',clay='c86e43',
        tree0='578558',tree1='789c4c',tree2='397556',tree3='729553',tree4='3f805f',
        soil='986f42',crop='86a044',grain='d6b647',asphalt='485963')
    return {k:mat('Studio / '+k,c,.76,0,.19 if k=='print' else .08 if k=='grid' else 0)
            for k,c in hexes.items()}


def _bridge(root,plan,code,name,p):
    # Use the street model's bank intersections and skew, in metres until placement.
    from crossings import _Deck
    road=next(r for r in plan['roads'] if r['name']==name)
    spec=plan['riverfront']['bridges'][code]
    assert (spec.get('road',name),spec.get('decks',2),spec.get('lanesPerDeck',4))==(name,2,4)
    m=_Parts(root,'02 • '+code+' double-decker')
    d=_Deck(m,p,road,plan['river'],spec)
    for level,z in [('Lower',0.),('Upper',d.rise)]:
        m.name=code+' / '+level+' / 2 + 2'
        d.band(0,d.length,0,2*d.half,z-d.depth,d.depth,'rail')
        d.stripe(0,d.length,0,12,z+.01,'asphalt')
        d.stripe(0,d.length,0,.43,z+.05,'energy')
        for side in (-1,1):
            d.band(0,d.length,side*(d.half+6)/2,d.half-6,z,.18,'walk')
            d.band(0,d.length,side*(d.half-.32),.64,z+.18,.75,'paper')
            for i in range(14):
                s=d.length*(i+.5)/14
                d.stripe(s-2,s+2,side*3,.32,z+.05,'paper')
            for fraction in (.23,.77):
                for lane in (1.5,4.5):
                    m.face([d.point(fraction*d.length-side*u,side*(lane-v),z+.07)
                            for u,v in [(-3,-.23),(.5,-.23),(.5,-.85),(3,0),
                                        (.5,.85),(.5,.23),(-3,.23)]],p['paper'])
        m.flush()
    m.name=code+' / Frame'
    for side in (-1,1):
        v=side*(d.half-.32)
        last=None
        for i in range(25):
            s=i*d.length/24
            if i%3==0:
                m.beam(d.point(s,v,0),d.upper(s,v,0),.42,p['civic'])
                if not d.arch and i:
                    a,b=(0,d.rise) if i%6 else (d.rise,0)
                    m.beam(d.point(s-d.length/8,v,a),d.point(s,v,b),.38,p['paper'])
            if d.arch:
                top=d.upper(s,v,.85+23*sin(pi*i/24))
                if last:
                    m.beam(last,top,.96,p['paper'])
                if i%3==0:
                    m.beam(d.upper(s,v,0),top,.32,p['face'])
                last=top
    for ob in m.finish().objects:
        ob.scale=(.4,)*3
        ob.location=(0,-21,.66)
    return d.route(d.length/2)


def _farms(root,farms,p):
    for farm in farms:
        m=_Parts(root,'01 • Upstream farm '+farm['id'])
        ring=[_xy(*pt) for pt in farm['points']]
        m.patch(ring,.16,p['soil'])
        # The two surveyed fields are rectangles, one oblique. Follow their long edges.
        a,b,c,d=ring
        if hypot(b[0]-a[0],b[1]-a[1])>hypot(c[0]-b[0],c[1]-b[1]):
            a,b,c,d=b,c,d,a
        def at(t,u):
            return tuple(x+t*(y-x)+u*(z-x) for x,y,z in zip(a,b,d))
        count=round(hypot(b[0]-a[0],b[1]-a[1])/1.35)
        for j in range(count):
            lo,hi=(j+.13)/count,(j+.87)/count
            m.patch([at(lo,.035),at(hi,.035),at(hi,.965),at(lo,.965)],.19,
                    p[('crop','grain','tree1')[j//3%3]])
        m.finish()


def _ground(root,d,study,move,ground,p):
    m=_Parts(root,'01 • Birch ply and valley')
    for z,h,key in ((-10,2,'oak'),(-8.65,.7,'edge'),(-5.55,5.5,'pine'),(-2.6,.4,'edge'),(-1.5,1.8,'oak'),(-.3,.6,'base')):
        m.box(0,0,z,600,450,h,p[key])
    def strip(rows,z,color):
        for (a,y,b),(c,v,e) in zip(rows,rows[1:]):
            m.patch([_xy(a,y),_xy(b,y),_xy(e,v),_xy(c,v)],z,p[color])
    strip(d['river'],.065,'water')
    for k in (0,2):
        m.ribbon([(r[k],r[1]) for r in d['river']],.53,.079,p['riverEdge'])
    strip(d['island'],.105,'park')
    m.ribbon(d['walkway'],1.56,.135,p['walk'])
    m.finish()
    m=_Parts(root,'02 • Pavement, bus and rail')
    if ground:
        # Pre-unioned road buffers preserve turns, junctions and plazas.
        for key,z,tint in [('yard',.025,'grass'),('plaza',.09,'flat'),('pavement',.121,'walk'),
                           ('asphalt',.13,'road'),('promenade',.125,'walk')]:
            for tri in ground[key]:
                m.patch([_xy(*v) for v in tri],z,p[tint])
    else:
        for rd in d['roads']:
            m.ribbon(rd['points'],.4*(rd['w']+2*rd['sw']),.11,p['walk'])
            m.ribbon(rd['points'],.4*rd['w'],.13,p['road'])
    for rd in d['roads']:
        if rd['w']>=8.5:
            m.ribbon(rd['points'],.18,.149,p['paper'])
        if rd['name'] in ('market street','arch'):
            m.ribbon(rd['points'],1.32,.153,p['bus'])
    for x,y,a,*_ in move['stops']:
        u,v=_xy(x,y)
        if abs(u)<298 and abs(v)<223:
            m.cyl(u,v,.47,1.11,1.11,.62,p['bus'],12)
            m.cyl(u,v,.805,.6,.6,.08,p['paper'],12)
    # Island footbridges stay at ground level, independent of both road decks.
    m.ribbon(d['walkEnds'],2.65,.174,p['oak'])
    for dy in (-1.14,1.14):
        m.box(sum(q[0] for q in d['walkEnds'])*.2,-39+dy,.37,
              (d['walkEnds'][1][0]-d['walkEnds'][0][0])*.4,.23,.45,p['edge'])
    m.ribbon(d['rail'],3.35,5.85,p['roof'])
    m.ribbon(d['rail'],2.12,5.90,p['rail'])
    m.ribbon(d['rail'],.67,5.95,p['walk'])
    for x,y in d['rail'][::8]:
        u,v=_xy(x,y)
        if abs(u)<298 and abs(v)<223:
            m.cyl(u,v,2.92,.52,.69,5.84,p['face'],6)
    x,y=_xy(-175,247)
    for side in (-1,1):
        m.box(x,y+side*3.5,6.2,47,3.5,.8,p['paper'])
        m.box(x,y+side*3.5,7.58,44,2.35,2,p['glass'])
        m.box(x,y+side*3.5,8.75,47,3.65,.47,p['civic'])
    for j in range(5):
        u=x+18+j*8.14
        m.box(u,y,6.53,7.86,1.41,1.05,p['red'])
        m.box(u,y,7.14,7.86,1.45,.27,p['paper'])
    m.finish()
    m=_Parts(root,'03 • Electricity distribution')
    for k,line in enumerate(study['grid']['lines']):
        m.ribbon(line['pts'],1.24,.211+k*.001,p['grid'])
    for node in study['grid']['nodes']:
        x,y=_xy(node['x'],node['y'])
        m.cyl(x,y,.39,1.64,1.64,.29,p['grid'],10)
        m.cyl(x,y,.57,.8,.8,.12,p['paper'],10)
    m.finish()


def _local(m,x,y,angle):
    c,s=cos(angle),sin(angle)
    def box(u,v,z,w,d,h,paint):
        m.box(x+u*c-v*s,y+u*s+v*c,z,w,d,h,paint,angle)
    return box


def _homes(root,d,study,p):
    groups={k:_Parts(root,label) for k,label in [
        ('D','04 • Detached  |  200'),('R','05 • Row houses  |  100'),('A','06 • Apartments  |  6 x 50')]}
    for item in study['homes']:
        lot=d['lots'][item['index']]
        code=item['id']
        kind=code[0]
        m=groups[kind]
        a=lot['a']
        x,y=_xy(lot['x'],lot['y'])
        box=_local(m,0,0,a)
        w,depth=.4*lot['w'],.4*lot['d']
        body=p[kind]
        if kind=='A':
            w*=.78
            depth*=.68
            box(0,0,7.20,w,depth,14,body)
            for f in range(10):
                box(0,0,.92+1.4*f,w+.14,depth+.14,.268,p['paper'])
            box(0,0,14.45,w+.31,depth+.31,.54,body)
            box(w*.22,0,15,w*.24,depth*.42,.65,p['face'])
        else:
            w*=.75 if kind=='D' else .94
            depth*=.64
            h=2.73 if kind=='D' else 3.1
            box(0,0,.15+h*.5,w,depth,h,p['face'])
            box(.24*w,-depth*.5,.84,w*.24,.082,1.38,p['glass'])
            box(-.196*w,-depth*.5,1.7,w*.31,.086,.51,p['glass'])
            c,s=cos(a),sin(a)
            roof=[(u*c-v*s,u*s+v*c,h+.146+z)
                  for v in (-depth*.54,depth*.54) for u,z in ((-w*.53,0),(w*.53,0),(0,1.15))]
            m.add(roof,[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],body)
        m.name='Home '+code
        m.flush()
        ob=m.collection.objects[-1]
        ob.location=(x,y,0)
        ob['Housing ID']=code
        ob['Units']=item['units']
        ob['Print sheet']=item['tile']
        ob['Route to bus (m)']=item['access']


def _green(root,d,ground,p):
    m=_Parts(root,'07 • Context buildings and trees')
    rng=Random(1405)
    for lot in d['lots'][8:]:
        if lot['type'] in ('detached','row','apartment'):
            continue
        x,y=_xy(lot['x'],lot['y'])
        w,depth=lot['w']*.31,lot['d']*.31
        if abs(x)+hypot(w,depth)*.5>299 or abs(y)+hypot(w,depth)*.5>224:
            continue
        box=_local(m,x,y,lot['a'])
        h=lot['h']*.21
        if lot['type']=='spire':
            h*=1.21
        box(0,0,.1+h*.5,w,depth,h,p['face' if rng.random()<.58 else 'flat'])
        if h>9:
            box(0,0,h+.22,w*.82,depth*.82,.32,p['roof'])
            box(w*.14,0,h+.74,w*.44,depth*.55,.78,p['face'])
            for i in range(2,int(h),3):
                box(0,0,i,w+.07,depth+.07,.36,p['roof'])
    trees=ground.get('trees',[]) if ground else []
    for x,y,h,kind,*rest in trees:
        u,v=_xy(x,y)
        if abs(u)+h*.15>299.8 or abs(v)+h*.15>224.8:
            continue
        if hypot(x-62,y+240)<38:
            continue
        height=.44*h
        m.cyl(u,v,.18*height,.22,.16,.36*height,p['bark'],5)
        col=p['tree'+str(rng.randrange(5))]
        if kind:
            m.cyl(u,v,.61*height,.285*height,.028,.78*height,col,7)
        else:
            m.cyl(u,v,.46*height,.145*height,.318*height,.34*height,col,7)
            m.cyl(u,v,.791*height,.318*height,.087*height,.322*height,col,7)
    m.finish()


def _landmarks(root,d,study,p):
    m=_Parts(root,'08 • Civic models')
    for lot in d['lots'][:8]:
        x,y=_xy(lot['x'],lot['y'])
        a=lot['a']
        typ=lot['type']
        box=_local(m,x,y,a)
        def pt(u,v,h):
            return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),h
        def wing(u,v,w,depth,h,tint='civic',storeys=2):
            box(u,v,.26+.5*h,w,depth,h,p['face'])
            for level in range(storeys):
                box(u,v,.25+(level+.52)*h/storeys,w+.094,depth+.094,
                    h*.34/storeys,p['glass'])
            box(u,v,h+.47,w+.41,depth+.41,.54,p[tint])
        box(0,0,.21,.4*lot['w'],.4*lot['d'],.21,p['walk'])
        if typ=='office':
            for u,v,h in [(-6.6,3.6,29),(4,4.2,21),(5.8,-5.2,14)]:
                wing(u,v,8.9,7.8,h,storeys=round(h/2))
                box(u,v,h+1.65,6,5,2.12,p['glass'])
                box(u,v,h+2.78,6.22,5.22,.31,p['civic'])
                box(u,v,h+3,3,2.5,.6,p['glass'])
        elif typ=='market':
            for side in [-1,1]:
                wing(side*7,3,6,9,5.2)
                for j in range(3):
                    u=side*(2.5+3.28*j)
                    box(u,-5,1.6,2.86,3,2.8,p['face'])
                    for k in range(5):
                        box(u-1.28+.64*k,-5,3.2,.64,3.68,.41,p['clay' if k%2==0 else 'paper'])
            m.cyl(*pt(0,2,.5),2.5,2.5,.58,p['water'],16)
        elif typ=='city':
            wing(0,3.95,7.8,8.1,9.4)
            m.cyl(*pt(0,3.95,11.4),3,.8,2.92,p['civic'],12)
            m.cyl(*pt(0,3.95,13.65),.38,.1,2,p['energy'],8)
            wing(-8.82,1.82,6.4,7.2,6.8)
            for j in range(4):
                m.cyl(*pt(-11.16+j*1.54,-2.46,3.8),.33,.33,7,p['paper'],8)
            box(-8.82,-2.38,7.4,6.9,2,.5,p['civic'])
            wing(8.82,3.34,6.2,9.0,5.2)
            for v in range(-3,4):
                box(8.82,v+3.34,6,5.56,.3,.24,p['ink'])
            box(0,-6.5,.41,7.6,5,.21,p['flat'])
        elif typ=='hospital':
            wing(-4.3,2,16,13,11,storeys=5)
            wing(8,4,7,14,7.6,storeys=3)
            wing(0,-8,22,5,4)
            for width,depth in [(2.76,9),(9,2.76)]:
                box(-4.3,2,11.84,width,depth,.42,p['red'])
            m.cyl(*pt(8,4,8.48),3,3,.26,p['paper'],20)
            for side in [-1,1]:
                box(8+side,4,8.67,.54,3,.16,p['red'])
            box(8,4,8.67,2,.54,.16,p['red'])
        elif typ=='campus':
            for u,v,h in [(-7.32,5.12,5.2),(7.69,5.86,7.4)]:
                wing(u,v,11,6.6,h,'school')
                wing(u+4*(1 if u>0 else -1),v-6,3,5.4,h*.84,'school')
            box(-1,-6,.42,15.5,7,.24,p['ball'])
            for j in range(4):
                box(10,-9.5+1.4*j,.54,5.4,.87,.4,p['tree1'])
        elif typ=='sports':
            wing(-1.63,6.26,15.4,4.7,7,'school',3)
            wing(7.88,.66,4,12.3,5.84,'school')
            box(-2.95,-2,.37,13.25,9,.2,p['clay'])
            box(-2.95,-2,.51,10.6,6.2,.13,p['ball'])
        elif typ=='utility':
            for u in (-10.3,0.,10.3):
                m.cyl(*pt(u,8.8,8.7),.59,.33,16.86,p['civic'],10)
                hub=pt(u,8.8,17.1)
                for j in range(3):
                    t=j*tau/3+.42+u*.12
                    shoulder=pt(u+3.86*cos(t),8.8,17.1+3.86*sin(t))
                    m.beam(hub,shoulder,.45,p['paper'],6)
                    m.beam(shoulder,pt(u+4.9*cos(t),8.8,17.1+4.9*sin(t)),.41,p['red'],6)
                m.cyl(*hub,.59,.59,.84,p['energy'],8)
            for i in range(3):
                for j in range(5):
                    u,v=-12.6+3.82*j,-9.2+4.65*i
                    box(u,v,.88,3.44,3.8,1.12,p['blue'])
                    box(u,v,1.48,.104,3.77,.118,p['paper'])
                    box(u,v,1.48,3.4,.11,.12,p['paper'])
            wing(12,-6.08,6.1,7.7,3.76,'energy',1)
        elif typ=='industry':
            wing(8,5.34,10.3,9.3,6.4,'energy',1)
            for u in [7,11.4]:
                m.cyl(*pt(u,7.7,10),1.1,.71,9,p['red'],10)
                m.cyl(*pt(u,7.7,13),.84,.79,1.25,p['paper'],10)
            wing(-6.8,-7.6,14.84,8,4.82,'energy',1)
            for c in range(5):
                box(5.43+c*1.97,-7.64,1.36,1.72,6.53,2.18,p[['civic','clay','energy'][c%3]])
    # Reuse the Live shell and rooftop emblem, linked only to the classroom.
    from riverfront.nuclear import add_station, BASE
    plant=d['riverfront']['nuclear']
    station=add_station(m.collection,d)
    station.name='Classroom / E3'
    station.scale=(.4,)*3
    station.location=(*_xy(plant['x'],plant['y']),.15+.4*BASE)
    for name,(x,y,w,depth,a) in study['park'].items():
        w,depth=w*.4,depth*.4
        box=_local(m,*_xy(x,y),a)
        if name=='site':
            box(0,0,.23,w,depth,.21,p['park'])
            continue
        box(0,0,.42,w,depth,.21,p['ball' if name=='pitch' else 'clay'])
        for side in [-1,1]:
            box(0,side*(depth/2-.43),.58,w-.8,.21,.11,p['paper'])
            box(side*(w/2-.43),0,.58,.21,depth-.8,.11,p['paper'])
        box(0,0,.58,.21,depth-.8,.11,p['paper'])
    for j,(x,y) in enumerate(d['walkway'][::3]):
        if abs(y+45)<6:
            continue
        u,v=_xy(x,y)
        m.cyl(u+(-1)**j*3.72,v,1.83,1.19,.20,3.48,p['tree'+str(j%5)],7)
    m.finish()


def _badges(root,study,p):
    m=_Parts(root,'09 • Printed location pins')
    # The end of the leader remains pinned to the official feature coordinate.
    # Tags fan out from the small schools, city offices and generation sites.
    hubs={
        'C1':(98,11,21),'C2':(90,29,21),'C3':(90,-7,21),'C4':(79,-26,20),
        'B1':(-91,-89,18),'B2':(-64,-6,40),'B3':(246,160,18),
        'S1':(-109,-124,16),'S2':(-155,-86,16),'S3':(56,-136,16),
        'P1':(-17,-22,19),'P2':(27,-142,14),'P3':(-42,-103,14),
        'E1':(191,149,29),'E2':(159,207,19),'E3':(54,-199,18),
        'E4':(242,204,21),'G1':(136,163,15),
        'F1':(-282,191,16),'F2':(-239,176,16),
        'T1':(-69,100,22),'T2':(21,42,22),'T3':(23,-48,14),'T4':(-41,-57,14),
        'T5':(-40,-169,16)}
    tilt=.60
    c,s=cos(tilt),sin(tilt)
    for site in study['sites']:
        code=site['id']
        x,y=_xy(site['x'],site['y'])
        tx,ty,h=hubs[code]
        m.beam((x,y,.3),(x,y,h-6.2),.29,p['ink'],6)
        m.beam((x,y,h-6.2),(tx,ty,h-.32),.30,p['ink'],6)
        m.cyl(x,y,h-6.2,.84,.84,.61,p['paper'],8)
        def plate(w,d,z,col):
            verts=[(tx+u,ty+v*c-t*s,h+v*s+t*c) for t in (z-.32,z)
                   for u,v in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]]
            m.add(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],col)
        plate(17.6,11.25,0,p['paper'])
        plate(16.6,10.25,.32,p['ink'])
        text=m.text('Site '+code,code,tx,ty-.4*s,h+.4*c,8.7,p['print'],'CENTER',tilt)
        text['Location']=site['en']
        text['Print sheet']=site['tile']
    m.finish()


def _key(root,study,p):
    m=_Parts(root,'10 • English map key')
    m.box(407,0,-10.20,185,439,1.60,p['pine'])
    m.box(407,0,-9.20,185,439,.4,p['paper'])
    def text(x,y,v,size=7.4,col='ink',align='LEFT'):
        m.text('Key / '+v,v,x,y,-8.735,size,p[col],align)
    def stripe(x,y,w,h,col):
        m.box(x,y,-8.907,w,h,.16,p[col])
    stripe(407,218,185,3,'teal')
    text(325,198,'Silverville',26)
    text(325,178,'Powerville    /    1:2500    /    600 x 450 mm',7.9,'teal')
    stripe(407,169,164,.65,'ink')
    text(325,159,'Housing',10.6)
    text(489,159,'600 homes',10.6,'teal','RIGHT')
    for i,(k,name,qty) in enumerate([('D','Detached','200'),('R','Row houses','100'),('A','Apartments','6 x 50')]):
        y=145-12*i
        stripe(330,y,10,8.2,k)
        text(339,y,k+'   '+name,8)
        text(489,y,qty,8.5,'ink','RIGHT')
    stripe(407,111,164,.65,'ink')
    text(325,102,'Map key',10.4)
    text(489,102,'Sheet',7.8,'teal','RIGHT')
    tones={'C':'civic','B':'civic','P':'tree2','T':'teal','E':'energy','G':'energy','S':'school','F':'crop'}
    prev=''
    y=88.
    for site in study['sites']:
        code=site['id']
        if prev and code[0]!=prev:
            y-=1.3
        stripe(326.4,y,2.3,7.1,tones[code[0]])
        text(331,y,code,8.35)
        text(349,y,site['en'],7.9)
        text(489,y,site['tile'],7.9,'teal','RIGHT')
        prev=code[0]
        y-=9.1
    text(325,-154,'T2 / T5    2 + 2 lanes per deck, 8 per bridge',7.4,'teal')
    stripe(407,-161,164,.54,'ink')
    for i,(label,col) in enumerate([('Power grid','grid'),('Bus route','bus'),('Silver Creek','water')]):
        x=326+54*i
        stripe(x+4,-174,8,2.2,col)
        text(x+11,-174,label,6.95)
    for x,sign,title,col in [(327,1,'Wind','teal'),(382,-1,'Water flow','civic')]:
        m.box(x,-195,-8.94,.86,13,.12,p[col])
        m.face([(x+sign*u,-195+sign*v,-8.81) for u,v in [(-3,3.6),(3,3.6),(0,8.2)]],p[col])
        text(x+6,-195,title,7.6)
    text(489,-192,'100 m',7.1,'ink','RIGHT')
    stripe(469,-201,40,1,'ink')
    for x in (449,469,489):
        stripe(x,-201,.63,4.3,'ink')
    m.finish()


def _studio(scene):
    studio=_Parts(scene.collection,'11 • Studio and cameras')
    desk=mat('Studio / Natural maple','b89977',.75)
    nodes=desk.node_tree.nodes
    links=desk.node_tree.links
    if not nodes.get('Maple grain'):
        coords=nodes.new('ShaderNodeTexCoord')
        stretch=nodes.new('ShaderNodeVectorMath')
        stretch.operation='MULTIPLY'
        stretch.inputs[1].default_value=(.005,.18,.08)
        links.new(coords.outputs['Object'],stretch.inputs[0])
        texture=nodes.new('ShaderNodeTexNoise')
        texture.name='Maple grain'
        texture.inputs['Scale'].default_value=.82
        texture.inputs['Detail'].default_value=3.8
        links.new(stretch.outputs[0],texture.inputs['Vector'])
        tone=nodes.new('ShaderNodeValToRGB')
        tone.color_ramp.elements[0].color=(.225,.141,.079,1)
        tone.color_ramp.elements[1].color=(.637,.465,.293,1)
        links.new(texture.outputs['Fac'],tone.inputs[0])
        links.new(tone.outputs[0],nodes.get('Principled BSDF').inputs['Base Color'])
    studio.box(0,0,-16.1,2200,1800,10,desk)
    studio.finish()

    def place(name,data,where,target):
        ob=bpy.data.objects.new(name,data)
        studio.collection.objects.link(ob)
        ob.location=where
        ob.rotation_euler=(Vector(target)-Vector(where)).to_track_quat('-Z','Y').to_euler()
        return ob

    for name,pos,power,size,rgb in (
            ('Window',(-358,262,675),1690000,265,(1.,.91,.79)),
            ('Softbox',(577,-187,650),465000,646,(.78,.92,1.))):
        lamp=bpy.data.lights.new(name+' / studio','AREA')
        lamp.energy=power
        lamp.color=rgb
        lamp.shape='DISK'
        lamp.size=size
        place(name+' / studio',lamp,pos,(70,0,0))
    for name,tilt,scale in (
            ('Classroom • Desk',.592,862),
            ('Classroom • Plan',0.,958)):
        cam=bpy.data.cameras.new(name)
        cam.type='ORTHO'
        cam.ortho_scale=scale
        cam.clip_start=.25
        cam.clip_end=4000
        ob=place(name,cam,(100,-1200*sin(tilt),1200*cos(tilt)),(100,0,0))
        if tilt:
            scene.camera=ob


def classroom_overlay(sc,tmp):
    """Add a sibling to sc without selecting it, even in background mode."""
    folder=Path(tmp)
    def read(k):
        return json.loads((folder/(k+'.json')).read_text(encoding='utf-8'))
    plan,study,motion=read('plan'),read('study'),read('movement')
    ground=read('ground') if (folder/'ground.json').exists() else {}
    assert len({h['id'] for h in study['homes']})==306
    assert sum(h['units'] for h in study['homes'])==600
    assert [sum(h['id'].startswith(k) for h in study['homes']) for k in 'DRA']==[200,100,6]
    old_size=len(sc.objects)
    scene=bpy.data.scenes.new('02 • Classroom | 课堂沙盘')
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.001
    scene.unit_settings.length_unit='MILLIMETERS'
    scene.world=bpy.data.worlds.new('Classroom • daylight')
    scene.world.use_nodes=True
    sky=scene.world.node_tree.nodes.get('Background')
    sky.inputs[0].default_value=(.88,.93,1.,1.)
    sky.inputs[1].default_value=.34
    scene.render.engine='CYCLES'
    scene.cycles.samples=36
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.cycles.diffuse_bounces=2
    scene.cycles.preview_samples=6
    scene.render.resolution_x=3200
    scene.render.resolution_y=1600
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.62
    scene.render.filepath='//renders/classroom-'
    scene.render.image_settings.file_format='PNG'
    scene['Model scale']='1:2500 | 600 x 450 mm'
    scene['Housing']='200 detached + 100 row + 6 apartment buildings x 50 = 600 homes'
    scene['Placement']='x = 0.4 X, y = 0.4 (Y - 52.5) mm'
    p=_palette()
    root=scene.collection
    _ground(root,plan,study,motion,ground,p)
    # Keep extra area labels local to this print scale and preserve every existing ID.
    labels={s['id']:s.copy() for s in study['sites']}
    front=plan['riverfront']
    plant=front['nuclear']
    assert all(abs(plant[k]-labels['E3'][k])<.01 for k in ('x','y')), 'Rebuild grid and study for E3'
    def pin(code,name,x,y):
        tile='ABC'[int((615-y)//375)]+str(1+int((750+x)//500))
        labels.setdefault(code,dict(id=code,x=x,y=y,tile=tile))['en']=name
    for code,road,name in [('T2','arch','North double-decker'),('T5','south bridge','South double-decker')]:
        pin(code,name,*_bridge(root,plan,code,road,p))
    _farms(root,front['farms'],p)
    for farm in front['farms']:
        pin(farm['id'],'Upstream farm',*(sum(axis)/len(axis) for axis in zip(*farm['points'])))
    study['sites']=list(labels.values())
    _green(root,plan,ground,p)
    _homes(root,plan,study,p)
    _landmarks(root,plan,study,p)
    _badges(root,study,p)
    _key(root,study,p)
    _studio(scene)
    assert len(sc.objects)==old_size, 'Classroom content linked to live scene'
    return scene
