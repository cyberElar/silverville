"""Detailed street surfaces, clipped parcels, riverfront and park infrastructure."""
from plan import *
from riverfront.approaches.mouths import turn_paving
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
    for poly in polygons(g):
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
# At the four upper landings cut through the kerb and sidewalk to reach
# each receiving street. Make the same cut for the E3 service entrance.
approaches=data['riverfront']['approaches']
throats=[]
for arm in approaches['arms'].values():
    line=arm['line']
    throat=LineString([v[1:3] for v in line if v[0]>=line[-1][0]-15])
    throats.append(throat)
e3=data['riverfront']['nuclear']
drive=LineString([pos(e3,v=-e3['d']/2),e3['entrance']]).buffer(e3['driveWidth']/2,cap_style='flat')
openings=sh.union_all([t.buffer(6.12,cap_style='flat') for t in throats]+[drive])
roadbed=roadbed.union(openings.intersection(outer))
sidewalks=sidewalks.difference(openings)
kerb=kerb.difference(openings)
# Meet bridges at grade by taking foot paths to a paved crossing.
walkAxis=LineString(walkEnds)
entrances=[]
for t in (0,1):
    for y in data['bankLinks'][('west bank','east bank')[t]]:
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
# E3 has its own apron and an east-bank service entrance. Neither needs a
# residential ID or an additional through-road in the traffic graph.
nuclear=data['riverfront']['nuclear']
apron=obb(*(nuclear[k] for k in ('x','y','a','w','d')))
access=LineString([pos(nuclear,v=-nuclear['d']/2+.3),nuclear['entrance']])
driveway=access.buffer(nuclear['driveWidth']/2,cap_style='flat')
assert all(driveway.disjoint(poly) and apron.disjoint(poly) for poly in polys)
# Keep the gate transition continuous, from road level .070 to the
# .145 m forecourt. Leave a 3 m tapered strip clear of both flat surfaces.
entry=access.reverse()
lower=substring(entry,0,11).buffer(nuclear['driveWidth']/2,cap_style='flat')
ramp=substring(entry,11,14).buffer(nuclear['driveWidth']/2,cap_style='flat')
upper=substring(entry,14,entry.length).buffer(nuclear['driveWidth']/2,cap_style='flat')
assert ramp.disjoint(outer) and abs(ramp.area-12)<.001
roadbed=roadbed.union(lower)
plaza.extend((apron,upper,station.buffer(3)))
def cross_section(s,z):
    p=entry.interpolate(s)
    a=entry.coords[0];b=entry.coords[-1]
    dx=(b[0]-a[0])/entry.length;dy=(b[1]-a[1])/entry.length
    return [(p.x-dy*w,p.y+dx*w,z) for w in (-2,2)]
apron_ramp=cross_section(11,.07)+cross_section(14,.145)[::-1]
access751=LineString(approaches['walk751']).buffer(1.2,cap_style='flat')
plaza.append(access751)
plaza=sh.union_all(plaza).difference(outer.union(water).union(quay))
lawns=sh.union_all(lawns).difference(plaza).difference(outer)
# Narrow linear parks and continuations of pedestrian lanes beyond the carriageways.
reserve=sh.union_all([outer,plaza.difference(apron.union(driveway)),quay,water,*polys,railLine.buffer(8),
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
# Filter only after procedural scattering, so clearing the new plots does
# not change the random sequence for trees in unrelated neighbourhoods.
extra=sh.union_all([apron,driveway,*[Polygon(f['points']) for f in data['riverfront']['farms']]])
plants=[p for p in plants if extra.distance(Point(p[0],p[1]))>max(.5,p[2]*.18)]
# Finish the old contours before the local boolean operations. Simplifying a
# re-cut city-wide ring would move vertices even on unrelated streets.
rail_reserve=railLine.buffer(8.8)
yards=clean(lawns)
landings=clean(turn_paving(approaches,throats,rail_reserve),.01).difference(yards)
# Cut the top and skirt together. Match the skirt contour tolerance so the
# ends of the 22 cm kerbstones do not triangulate into thin splinters.
kerb_cut=clean(landings.buffer(.03),.12).union(landings).difference(rail_reserve)
# The plaza is an optional apron around buildings. Leave grass at low
# edges below the ramp and a narrow reveal around each concrete post.
plaza_cut=[]
for arm in approaches['arms'].values():
    for group in arm['supports']:
        for xy in group['pads']:
            plaza_cut.append(Point(xy).buffer(.81,quad_segs=3))
    low=[v[1:3] for v in arm['line'] if v[3] < 2.50+.145+.96+.06]
    if len(low)>1:
        plaza_cut.append(LineString(low).buffer(7.55,cap_style='flat'))
plaza_clear=clean(plaza).difference(landings.union(sh.union_all(plaza_cut)))
surfaces={'asphalt':clean(roadbed).union(landings),
          'pavement':clean(sidewalks).difference(landings),
          'kerb':clean(kerb).difference(kerb_cut),
          'plaza':plaza_clear,
          'yard':yards,
          'promenade':clean(quay)}
plants=[p for p in plants if landings.distance(Point(p[:2]))>p[2]*.22+1.9]
skirt_cut=openings.buffer(.03).union(kerb_cut)
def kerb_lines(poly):
    # Cut vertical kerb skirts across all five new entries.
    for line in es(poly):
        for part in sh.get_parts(LineString(line).difference(skirt_cut)):
            if part.geom_type=='LineString' and part.length>.002:
                yield list(part.coords)
result={name:asphalt_mesh(surface) for name,surface in surfaces.items()}
result.update(side=list(kerb_lines(roadbed)),edge=list(kerb_lines(outer)),apronRamp=apron_ramp,trees=plants)
print('Ground',[(k,len(v)) for k,v in result.items()])
(out/'ground.json').write_text(json.dumps(rounded(result),separators=(',',':')))

