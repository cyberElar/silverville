"""Silverville Live. Hand-directed movement corridors, by-the-street parcelling.
All dimensions in metres, map x = east, y = north. Deterministic across builds.
Requires Shapely 2.1+, numpy. The Blender runtime only reads the resulting JSON."""
from pathlib import Path
import sys,math as m,random,json,collections
from math import cos,sin,atan2,pi,hypot,exp,sqrt,dist
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tmp'/'live-py'))
import shapely as sh
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import substring
import numpy as np

out=root/'tmp'/'live'
out.mkdir(exist_ok=True,parents=True)
rng=random.Random(7784)
rn=rng.uniform
def spline(points,step=3):
    # chord length parameterised cubic Hermite, C1 at each control.
    P=np.array(points,dtype=float); d=np.linalg.norm(P[1:]-P[:-1],axis=1)
    tang=np.vstack(((P[1]-P[0])/d[0],(P[2:]-P[:-2])/(d[1:,None]+d[:-1,None]),(P[-1]-P[-2])/d[-1]))
    curve=[]
    for k,r in enumerate(d):
        u=np.arange(0,1,1/m.ceil(r/step))[:,None]
        v=P[k]*(1+2*u)*(1-u)**2+P[k+1]*(3-2*u)*u*u+tang[k]*r*u*(1-u)**2+tang[k+1]*r*u*u*(u-1)
        curve.extend(v.tolist())
    return curve+[P[-1].tolist()]

def channel(y):
    mid=76*sin(y/159)+11*sin((y+39)/63)+28*sin(y/498)
    broad=exp(-((y+36)/101)**2)
    half=34.5+3*sin(y/42)+32*broad+16*sin(y/180)**2 +14*exp(-((y+490)/105)**2)
    return (mid-half,mid+half)
def isle(y):
    l,r=channel(y); mid=.34*(l+r)-6+2.8*sin(y/21)
    d=27.4*sqrt(max(0,1-((y+46)/86)**2))*(1+.115*sin(.054*y))
    return mid-d,mid+d
def strip(func,start,end,step):
    return [[func(y)[0],y,func(y)[1]] for y in range(start,end+1,step)]
def poly(strip):return Polygon([(x,y) for x,y,r in strip]+[(r,y) for x,y,r in reversed(strip)])
river=strip(channel,-1700,1700,4)
island=strip(isle,-132,40,2)
walkway=[[(a+b)/2 +4.5*sin((y+53)*.057),y]for a,y,b in island if -112<=y<=22]
water=poly(river);greenIsland=poly(island)
# Riverbanks are the spine. Minor streets terminate against quays instead of running into the water.
rail=spline([(-1580,-119),(-955,-104),(-692,23),(-460,166),(-331,240),(-290,247),(-228,247),(-100,247),(287,247),(344,250),(524,331),(806,410),(1240,385),(1570,446)],4)
for p in rail:
    if -290<p[0]<287:p[1]=247
quays=[]
for side in (0,1):
    sign=side*2-1
    quays.append([(channel(y)[side]+sign*(31+7*sin(y/53+.85*side)+11*exp(-((y+180)/76)**2)),y) for y in range(-1100,1121,4)])
roads=[]
def street(name,points,width=7,sw=2.3,curved=True,paths=True):
    path=LineString(spline(points,5) if curved else points).simplify(.18)
    roads.append(dict(name=name,line=path,w=width,sw=sw,paths=paths))
    return path
def q(s,y):return (channel(y)[s]+(s*2-1)*(31+7*sin(y/53+.85*s)+11*exp(-((y+180)/76)**2)),y)
west=street('west bank',quays[0],8.5,3.1,False)
east=street('east bank',quays[1],8.5,3.1,False)
# Crossings are at the narrow parts of the stream. Bridge civil works are generated from intersections.
north=street('arch',[(-1370,480),(-899,297),(-700,176),(-538,137),(-412,82),(-303,47),(-197,56),(-103,89),(-57,96),(172,125),(252,142),(395,206),(516,222),(700,223),(926,173),(1400,106)],11.8,3.6)
south=street('south bridge',[(-1350,-740),(-922,-635),(-692,-595),(-546,-482),(-418,-397),(-320,-334),(-212,-303),(-170,-301),(8,-333),(68,-343),(190,-326),(299,-281),(473,-261),(636,-296),(853,-410),(1340,-745)],10.8,3.1)
# Former mill trail and two crooked high streets, a ridge road, apartment crescent.
wmain=street('market street',[(-171,-1030),(-193,-718),(-293,-538),(-320,-334),(-276,-187),(-264,-82),(-219,13),(-197,56),(-150,146),(-119,209),(-98,310),(-134,441),(-147,605),(-89,910)],10.6,3.4)
ering=street('university street',[(521,-1100),(360,-696),(240,-480),(190,-326),(153,-232),(139,-105),(164,-19),(223,62),(252,142),(267,195),(292,335),(360,494),(418,580),(442,720),(331,1080)],10.6,3.2)
whill=street('hillside',[(-777,-1050),(-610,-668),(-523,-528),(-480,-402),(-462,-263),(-408,-162),(-394,-71),(-412,82),(-401,199),(-358,323),(-354,440),(-390,590),(-586,940)],9.4,2.8)
eouter=street('orchard',[(852,-980),(601,-663),(515,-520),(434,-375),(409,-266),(396,-184),(420,-96),(438,5),(395,206),(398,266),(461,375),(592,493),(911,617)],9,2.8)
wouter=street('foothill boulevard',[(-1170,-610),(-892,-457),(-740,-287),(-623,-174),(-574,-51),(-538,137),(-540,247),(-602,424),(-702,707)],9.2,2.9)
epark=street('parkway',[(587,-870),(723,-633),(774,-464),(787,-269),(696,-121),(608,10),(611,131),(700,223),(731,324),(702,467),(651,600),(634,917)],9.2,3.1)
def near(path,p):
    k=path.interpolate(path.project(Point(p)))
    return k.x,k.y
def branch(a,b,*p,width=6.7):
    start,finish=near(a,p[0]),near(b,p[-1])
    return street('lane %02d'%len(roads),[start,*p[1:-1],finish],width,2.2)
# The old river ward has a fan of short lanes; new developments follow the rail and the valley rim.
w0=branch(west,wouter,(-80,193),(-151,149),(-268,160),(-388,187),(-547,258),width=8)
w1=branch(west,whill,(-113,-41),(-196,-64),(-282,-66),(-391,-33))
w2=branch(west,wouter,(-149,-176),(-174,-193),(-278,-190),(-344,-167),(-431,-126),(-513,-121),(-640,-159))
w3=branch(west,whill,(-166,-226),(-248,-245),(-338,-266),(-466,-302))
wc=branch(south,whill,(-346,-354),(-382,-322),(-389,-267),(-424,-203))
w4=branch(wmain,whill,(-210,20),(-298,-36),(-307,-96),(-352,-151),(-407,-162))
w5=branch(whill,wouter,(-425,-194),(-508,-213),(-583,-225),(-699,-247))
w6=branch(wouter,whill,(-572,4),(-518,-14),(-467,24),(-409,82))
w7=branch(wmain,whill,(-211,41),(-286,73),(-320,139),(-364,202),(-381,263),(-353,326))
w8=branch(west,wouter,(-20,325),(-167,320),(-300,346),(-432,374),(-604,414),width=8.4)
w9=branch(wmain,wouter,(-129,433),(-242,424),(-357,443),(-551,513),(-650,569))
w10=branch(west,whill,(-21,470),(-107,509),(-209,528),(-321,511),(-387,565))
w11=branch(west,whill,(-102,-415),(-208,-402),(-283,-417),(-407,-475),(-525,-517))
w12=branch(wouter,south,(-692,-247),(-604,-292),(-573,-388),(-545,-473))
w13=branch(whill,south,(-460,-263),(-516,-302),(-569,-332),(-650,-373),(-705,-471),(-689,-590))
w14=branch(wouter,whill,(-550,329),(-456,280),(-392,228))
w15=branch(w0,w10,(-253,162),(-267,224),(-255,320),(-207,398),(-219,520),width=6.9)
w16=branch(wmain,west,(-280,-485),(-197,-488),(-109,-524),(-40,-532))
e0=branch(east,epark,(112,-48),(193,-83),(260,-144),(421,-187),(573,-184),(720,-139),width=8.4)
e1=branch(east,eouter,(-15,-202),(97,-174),(167,-158),(299,-168),(396,-193))
e2=branch(east,eouter,(122,2),(216,0),(289,42),(393,91),(427,106))
e3=branch(ering,eouter,(226,74),(312,72),(381,135),(412,149))
e4=branch(ering,eouter,(163,-234),(247,-235),(327,-208),(396,-189))
e5=branch(e0,north,(287,-161),(306,-97),(317,-2),(329,69),(310,151))
e6=branch(east,eouter,(131,309),(226,299),(304,299),(398,279))
e7=branch(east,epark,(118,430),(200,409),(304,392),(418,381),(541,369),(723,348),width=8.1)
e8=branch(east,epark,(76,524),(174,531),(291,536),(414,567),(620,568))
e9=branch(east,eouter,(3,-479),(152,-440),(275,-413),(374,-410),(473,-441))
e10=branch(eouter,epark,(430,-358),(531,-371),(654,-420),(756,-462))
e11=branch(eouter,epark,(428,-58),(496,-84),(603,-112),(697,-118))
e12=branch(eouter,epark,(433,41),(523,91),(609,113))
e13=branch(e10,north,(519,-366),(500,-269),(518,-171),(562,-85),(549,17),(520,80),(504,202))
e14=branch(e13,eouter,(523,-165),(492,-112),(476,-40),(431,37))
e15=branch(e13,epark,(495,-270),(592,-230),(663,-256),(762,-315))
e16=branch(ering,epark,(198,-342),(294,-357),(432,-375),(560,-344),(715,-342))
# Secondary streets further from the river split up former agricultural strips.
for s,inner,outer in [(-1,wouter,whill),(1,epark,eouter)]:
    border=street('rim '+str(s),[(s*(1025+75*cos(y/157)),y) for y in range(-1024,1025,128)],8.0,2.0)
    for j in range(-3,4):
        y=j*180+(70 if s==1 else -46)
        start=near(inner,(s*745,y)); dest=near(border,(s*1100,y+rn(-68,68)))
        if dist(start,dest)>170:
            branch(inner,border,start,((start[0]+dest[0])/2+rn(-31,31),y+rn(-37,37)),dest)
    for yy in [-740,-581,692,870]:
        branch(east if s>0 else west,border,(78*s,yy),(s*300,yy+rn(-66,66)),(s*540,yy+rn(-40,40)),(s*730,yy+rn(-50,50)),(s*1000,yy+rn(-70,70)),width=8)

# Geometry is resolved on the ground first. Neither a top-down lattice nor later
# facade offsets decide a building's heading. The frontage follows the local kerb.
railLine=LineString(rail)
station=box(-242,223,-109,271)
walkY=-45.
walkEnds=[near(west,q(0,walkY)),near(east,q(1,walkY))]
walkEnds=[(a,walkY) for a,b in walkEnds]
roadbed=sh.union_all([r['line'].buffer(r['w']/2,quad_segs=3) for r in roads])
paved=sh.union_all([r['line'].buffer(r['w']/2+r['sw'],quad_segs=3) for r in roads])
flows=[LineString([(side[i]+sgn*10,side[1]) for side in river if -820<=side[1]<=840]) for i,sgn in ((0,-1),(2,1))]
banksTrail=sh.union_all([f.buffer(3.2) for f in flows])
riverSpace=water.buffer(15,quad_segs=2)
parks=[Point(-287,-121).buffer(35),Point(367,72).buffer(23),Point(51,-185).buffer(30),Point(196,199).buffer(21),Point(-177,196).buffer(21)]
protected=sh.union_all([paved.buffer(.28),railLine.buffer(8.8),station,riverSpace,LineString(walkEnds).buffer(6),*parks])
sh.prepare(protected);sh.prepare(paved);sh.prepare(roadbed);sh.prepare(water)
def xy(line,s):
    p=line.interpolate(max(0,min(s,line.length)))
    return p.x,p.y
def at(line,s,h=2):
    x,y=xy(line,s)
    a,b=xy(line,s-h);c,d=xy(line,s+h)
    return x,y,atan2(d-b,c-a)
def front(rd,s,side,depth,offset,w=8):
    x,y,a=at(rd['line'],s,max(2,w*.35))
    a+=pi if side<0 else 0
    gap=rd['w']*.5+rd['sw']+offset+depth/2
    return x-sin(a)*gap,y+cos(a)*gap,a
def obb(x,y,a,w,d):
    c,s=cos(a),sin(a)
    return Polygon([(x+u*c-v*s,y+u*s+v*c) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))])
def pos(body,u=0,v=0):
    a=body['a'];return body['x']+cos(a)*u-sin(a)*v,body['y']+sin(a)*u+cos(a)*v
occupied=[]
lots=[]
plotIndex=collections.defaultdict(list)
def cells(geom):
    l,b,r,t=geom.bounds
    for i in range(m.floor(l/41),m.floor(r/41)+1):
        for j in range(m.floor(b/41),m.floor(t/41)+1):yield i,j
def meets(test):
    return any(test.intersects(p) for cell in cells(test) for p in plotIndex[cell])
def add(name,xyz,w,d,h,lod=0,road='',tag=None):
    x,y,a=xyz
    base=dict(x=x,y=y,a=a,w=w,d=d,type=name,h=h,seed=rng.randrange(1000000),lod=lod,road=road)
    if tag:base.update(tag)
    poly=obb(x,y,a,w,d);occupied.append(poly)
    for cell in cells(poly):plotIndex[cell].append(poly)
    lots.append(base)
    return base
def feasible(xya,w,d,space=0):
    test=obb(*xya,w+space,d+space)
    return not protected.intersects(test) and not meets(test)
def chooseLot(name,target,sizes,h,extra=0,allowed=None):
    nearest=sorted(roads,key=lambda rd:rd['line'].distance(Point(target)))
    tests=[]
    for rd in nearest[:16]:
        if allowed and rd['name'] not in allowed:continue
        l=rd['line'];s0=l.project(Point(target))
        for w,d,k in sizes:
            for s in np.arange(max(4,s0-191),min(l.length-4,s0+191),5):
                for sign in (1,-1):
                    for offset in [2.2+extra,7+extra,13+extra]:
                        p=front(rd,s,sign,d,offset,w)
                        score=dist(p[:2],target)+offset*.55+80*(1-k)
                        if score<257:tests.append((score,name,p,w,d,k,rd['name']))
    for score,name,xya,w,d,k,streetName in sorted(tests):
        if feasible(xya,w,d,1.9):
            return add(name,xya,w,d,h,0,streetName,{'scale':k})
    raise ValueError('No area for '+name+str(target))

# Civic works are unique buildings retained from the original studio project.
civic={
    'office':((-115,29),108),'market':((-155,-73),18),
    'city':((167,68),39),'hospital':((228,-74),30),
    'campus':((-328,-187),20),'sports':((108,-209),19),
    'utility':((417,498),54),'industry':((557,492),34)}
def anchor_buildings():
    for name,(point,h) in civic.items():
        chooseLot(name,point,[(86*k,69*k,k) for k in (1,.915,.84,.76,.68)],h)
    for target in [(-367,12),(-380,-259),(111,-106),(266,-191),(-285,177),(337,112)]:
        chooseLot('apartment',target,[(30,23,1),(25,21,.96)],35)
    # The highest buildings grow up around transfer points, not along the entire waterfront.
    for target,w,d,h in [((-256,302),39,35,166),((-161,348),32,28,122),((-190,277),31,29,94),((-80,171),32,28,93),((-299,195),28,26,118),((220,187),29,24,71),((-126,-109),22,18,44),((60,-77),19,22,38)]:
        chooseLot('spire' if h>=90 else 'hotel',target,[(w,d,1),(w-4,d-4,.91)],h)
def residential():
    def candidates(centres):
        candidates=[]
        for j,rd in enumerate(roads):
            if j in [0,1] or rd['w']>11:continue
            l=rd['line']
            for sign in (-1,1):
                for s in np.arange(4+rng.random()*9,l.length-1,11.95):
                    x,y=xy(l,s);closest=min(dist((x,y),c) for c in centres)
                    if closest>381:continue
                    rank=closest+rn(-16,16)+max(0,rd['w']-7)*7+20*(j<10)
                    candidates.append((rank,j,sign,s))
        return sorted(candidates)
    for typ,centres,remain in [
            ('row',[(-340,25),(-251,-107),(286,-88),(194,-209),(467,112)],100),
            ('detached',[(-390,-272),(-522,-42),(338,-201),(536,66),(-244,-353),(225,-389)],200)]:
        for rank,j,sgn,s in candidates(centres):
            rd=roads[j]
            if typ=='row':
                step=rn(5.6,6.5);dep=rn(10.8,13.4)
                for n in (5,4,3,2,1):
                    if n>remain or (remain>4 and n<3):continue
                    w=step*n
                    x,y,a=front(rd,s,sgn,dep,2.8,w)
                    if not feasible((x,y,a),w,dep,1.4):continue
                    for j2 in range(n):
                        delta=(j2-(n-1)/2)*step
                        add(typ,(x+cos(a)*delta,y+sin(a)*delta,a),step-.035,dep,9,1,rd['name'])
                    remain-=n
                    break
            else:
                w,d=rn(8.4,10.7),rn(10.5,15.7)
                place=front(rd,s,sgn,d,rn(2.7,6.2),w)
                if feasible(place,w,d,.63):
                    add(typ,place,w,d,8,1,rd['name'])
                    remain-=1
            if not remain:break
        assert not remain,(typ,remain)
def towers():
    # Fit frontage series to streets. Taller blocks step back from the river; take
    # short retail bays on the inside of a bend, and deep blocks at wider corners.
    candidates=[]
    for idx,rd in enumerate(roads):
        line=rd['line']
        for sign in (1,-1):
            s=rn(8,24)
            while s<line.length-4:
                x,y=xy(line,s)
                core=min(hypot(x+175,(y-272)*.93),hypot(x+158,y-60)*1.45+57,hypot(x-224,y-12)*1.48+108)
                reach=hypot(x*.83,(y-47))
                close=reach<440
                density=.94 if reach<360 else .76 if reach<540 else .53 if reach<820 else .32
                if reach<1120 and rng.random()<density:
                    candidates.append((reach*.5+core*.48+rn(-140,140),idx,s,sign,core,reach))
                s+=rn(13.4,24.3) if close else rn(22,37)
    for score,j,s,sign,core,reach in sorted(candidates):
        rd=roads[j];nearWater=j<2
        if reach>560 and len(lots)>790:break
        if nearWater and len(lots)>420 and rng.random()<.29:continue
        height=rn(52,119) if core<156 else rn(28,78) if core<250 else rn(16,39) if core<400 else rn(8,27)
        tall=height>41 and rng.random()>.35
        if nearWater and core>90:height=min(height,26)
        if nearWater or (not tall and rng.random()<.39 and reach<510):
            typ= rng.choice(['shop','loft']);w,d=rn(14,22),rn(13.6,19.4);height=rn(9,21)
        elif tall:
            typ=rng.choice(['tower','hotel','office']);w,d=rn(22,35),rn(19,29)
        else:
            typ=rng.choice(['block','loft','block']);w,d=rn(14,28),rn(13,25)
            height=min(height,35)
        tries=[2,4,9] if not tall else [4,9,14]
        for gap in tries:
            p=front(rd,s,sign,d,gap,w)
            if not feasible(p,w,d,1 if not tall else 3.8):continue
            lod=0 if (reach<211 or core<125) and len(lots)<366 else 1 if reach<410 and len(lots)<477 else 2
            add(typ,p,w,d,height,lod,rd['name'])
            break
    # Peripheral neighbourhoods, deliberately uneven; open parks and tapered strips.
    for rd in roads[6:]:
        for s in np.arange(22,rd['line'].length,44):
            x,y=xy(rd['line'],s)
            if not (516<dist((0,0),(x,y))<1230) or rng.random()<.57:continue
            p=front(rd,s,rng.choice([1,-1]),21,4)
            if feasible(p,25,21,2):add('block',p,25,21,rn(10,39),2,rd['name'])
def rounded(a):
    if isinstance(a,(int,str,bool)):return a
    if isinstance(a,(float,np.floating)):return round(float(a),4)
    if isinstance(a,list) or isinstance(a,tuple):return [rounded(b)for b in a]
    if isinstance(a,dict):return {k:rounded(b) for k,b in a.items()}
    return a
def intersections():
    ans=[]
    for r in roads:
        line=r['line'];bands=[]
        for other in roads:
            if r is other or not other['line'].intersects(line):continue
            I=line.intersection(other['line'].buffer(other['w']/2+other['sw']+1.3))
            for part in sh.get_parts(I):
                if part.length<.001:continue
                a,b=sorted((line.project(Point(part.coords[0])),line.project(Point(part.coords[-1]))))
                bands.append([a,b])
        merged=[]
        for a,b in sorted(bands):
            if merged and a<merged[-1][1]+9:merged[-1][1]=max(merged[-1][1],b)
            else:merged.append([a,b])
        ans.append(merged)
    return ans
def main():
    anchor_buildings();residential();towers()
    print('Civic sites',[(d['type'],round(d['x']),round(d['y']),round(d['a']*180/pi),d.get('scale')) for d in lots[:22]])
    print('Counts',collections.Counter(u['type'] for u in lots),collections.Counter(u['lod'] for u in lots))
    print('Streets',len(roads),round(sum(r['line'].length for r in roads)/1000,2),'km')
    print('Angle classes 10 deg',collections.Counter(int((l['a']*180/pi%90)//10) for l in lots))
    spatial=sh.STRtree(occupied)
    for i,p in enumerate(occupied):
        assert not protected.intersects(p)
        assert all(i==j for j in spatial.query(p,predicate='intersects')),(i,lots[i])
    plan=rounded(dict(lots=lots,river=river,island=island,walkway=walkway,rail=rail,junctions=intersections(),
        roads=[dict(name=u['name'],w=u['w'],sw=u['sw'],points=list(u['line'].coords)) for u in roads],
        riverside=[list(t.coords) for t in flows],walkEnds=walkEnds))
    (out/'plan.json').write_text(json.dumps(plan,separators=(',',':')))
    return plan
if __name__=='__main__':main()


