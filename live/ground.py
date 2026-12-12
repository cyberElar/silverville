"""Detailed street surfaces, clipped parcels, riverfront and park infrastructure."""
from plan import *
from shapely.geometry import MultiPolygon
data=json.loads((out/'plan.json').read_text())
movement=json.loads((out/'movement.json').read_text())
lots=data['lots']
rng=random.Random(2017)
polys=[obb(l['x'],l['y'],l['a'],l['w'],l['d']) for l in lots]
def polygons(g):
    for child in sh.get_parts(g):
        if child.geom_type=='Polygon' and child.area>.02:yield child
def clean(g,t=.035):
    return sh.make_valid(g.simplify(t,preserve_topology=True))
def asphalt_mesh(g):
    triangles=[]
    for poly in polygons(clean(g)):
        result=sh.constrained_delaunay_triangles(sh.orient_polygons(poly))
        for tri in sh.get_parts(result):
            p,q,r=list(tri.exterior.coords)[:3]
            area=(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
            if abs(area)>.003:triangles.append((p,q,r) if area>0 else (p,r,q))
    return triangles
def es(g):
    result=[]
    for poly in polygons(clean(g,.12)):
        for ring in [poly.exterior,*poly.interiors]:
            result.append(list(ring.coords))
    return result
# Ease the corners where two streets meet. Polygon subtraction ensures the new
# intersections share a single continuous surface; no stacked street quads.
roadbed=roadbed.buffer(1.85,quad_segs=3).buffer(-1.85,quad_segs=3)
outer=paved.buffer(3.4,quad_segs=3).buffer(-3.4,quad_segs=3)
sidewalks=outer.difference(roadbed)
edge=outer.difference(roadbed)
kerb=roadbed.buffer(.22,quad_segs=2).difference(roadbed)
embankment=sh.union_all([line.buffer(2.85,quad_segs=3) for line in flows])
# Meet bridges at grade by taking foot paths to a paved crossing.
walkAxis=LineString(walkEnds)
entrances=[]
for t in (0,1):
    for y in (-455,-210,-118,-45,13,164,338,444):
        entrances.append(LineString([q(t,y),near(flows[t],q(t,y))]).buffer(1.9,quad_segs=2))
quay=sh.union_all([embankment,*entrances]).difference(outer)
plaza,lawns=[],[]
for l,p in zip(lots,polys):
    inner=l['lod']<2
    if l['type'] in ('row','detached'):
        lawns.append(p.buffer(.64,quad_segs=2))
        drive=LineString([pos(l,v=-.4*l['d']),pos(l,v=-.5*l['d']-8)])
        plaza.append(drive.buffer(1.04,quad_segs=2))
    else:
        # A recessed street edge still opens directly onto a pavement.
        wide=l['w']+(6 if inner else 2)
        plaza.append(obb(*pos(l,v=-3.5),l['a'],wide,l['d']+12.8))
        if inner:plaza.append(p.buffer(4.2,quad_segs=2))
plaza.append(station.buffer(3))
plaza=sh.union_all(plaza).difference(outer.union(water).union(quay))
lawns=sh.union_all(lawns).difference(plaza).difference(outer)
# Narrow linear parks and continuations of pedestrian lanes beyond the carriageways.
reserve=sh.union_all([outer,plaza,quay,water,*polys,railLine.buffer(8),
                      station,walkAxis.buffer(5)])
sh.prepare(reserve)
spatial=sh.STRtree(polys)
def allowed(x,y,r):
    p=Point(x,y)
    if reserve.intersects(p):return False
    return not spatial.query(p,predicate='dwithin',distance=r).size
plants=[]
zones=collections.defaultdict(list)
def sapling(x,y,h,style=None,away=1.9):
    if not allowed(x,y,h*.27):return
    if water.distance(Point(x,y))<1.1 or roadbed.distance(Point(x,y))<h*.22+1.9:return
    key=(int(x//12),int(y//12))
    for a in range(key[0]-1,key[0]+2):
        for b in range(key[1]-1,key[1]+2):
            if any((u-x)**2+(v-y)**2<(away+.135*(h+z))**2 for u,v,z in zones.get((a,b),[])):return
    zones[key].append([x,y,h])
    if style is None:style=1 if rng.random()<.18 else 0
    plants.append([x,y,h,style])
for f in flows:
    for s in np.arange(168,f.length-180,8.9):
        x,y,a=at(f,s)
        if abs(y+45)<7:continue
        for sign in (-1,1):
            rr=sign*(5.4+rn(-1,1))
            if rng.random()<.32:continue
            sapling(x-rr*sin(a),y+rr*cos(a),rn(5.9,13.7))
for i,rd in enumerate(roads):
    l=rd['line']
    for s in np.arange(9,l.length-12,10.5 if i<10 else 16):
        x,y,a=at(l,s)
        if x*x+y*y>744**2:continue
        for side in [-1,1]:
            gap=side*(rd['sw']+.5*rd['w']+rn(1.7,3.5))
            sapling(x-sin(a)*gap,y+cos(a)*gap,rn(5.3,11.8),0)
for i in range(3400):
    x,y=rn(-566,566),rn(-570,590)
    sapling(x,y,rn(6,13.7))
for p in parks:
    for i in range(160):
        x,y=p.centroid.coords[0]
        sapling(rn(-32,32)+x,rn(-32,32)+y,rn(7,18),away=.38)
# Station plinth and canopy placed north of the lanes.
result={'asphalt':asphalt_mesh(roadbed),'pavement':asphalt_mesh(sidewalks),'kerb':asphalt_mesh(kerb),
        'plaza':asphalt_mesh(plaza),'yard':asphalt_mesh(lawns),'promenade':asphalt_mesh(quay),
        'side':es(roadbed),'edge':es(outer),'trees':plants}
print('Ground',[(k,len(v)) for k,v in result.items()])
(out/'ground.json').write_text(json.dumps(rounded(result),separators=(',',':')))

