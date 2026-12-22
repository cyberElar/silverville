"""Upstream demonstration plots. World XY in metres, +Y towards the headwaters."""
from math import cos, hypot, sin, tau


FARM_PREFIX = 'Floodplain | Upstream farm '
# Existing tree positions, not farm coordinates. The outer woodland (index
# 1725 of the pinned 2350) is instantiated by city.py *after* the Live bake.
# The other two are the ground footprints of Valley forest stands 799/800.
TREE_WELLS = ((-699.7499, 416.5941, 3.2), (-682.0817, 409.8700, 4.1),
              (-725.4230, 368.3192, 2.7))


def spans(ring, low, high):
    """Runs that fit across the full bed width, including at concave corners."""
    # Within each slab the left and right limits are linear. Intersect the
    # usable intervals at both ends and across all slabs crossed by this bed.
    cuts = sorted({low, high, *(y for x, y in ring if low < y < high)})
    runs = [(-float('inf'), float('inf'))]
    for bottom, top in zip(cuts, cuts[1:]):
        edges = []
        for (x, y), (u, v) in zip(ring, ring[1:] + ring[:1]):
            if y == v or min(y, v) > bottom or max(y, v) < top:
                continue
            slope = (u-x)/(v-y)
            edges.append((x+(bottom-y)*slope, x+(top-y)*slope))
        edges.sort(key=sum)
        runs = [(max(a, *left), min(b, *right))
                for left, right in zip(edges[::2], edges[1::2])
                for a, b in runs if max(a, *left) < min(b, *right)]
    return runs


def soil_surface(model, ring, wells, world, material, grade):
    """Clip around existing tree roots, including wells that cross a plot edge."""
    from mathutils.geometry import delaunay_2d_cdt

    coords = list(ring)
    boundaries = [list(range(len(ring)))]
    for x, y, r in wells:
        boundaries.append(list(range(len(coords), len(coords)+12)))
        coords.extend((x+r*cos(i*tau/12), y+r*sin(i*tau/12)) for i in range(12))
    verts, _, faces, _, _, sources = delaunay_2d_cdt(coords, [], boundaries, 1, 1e-5)
    rim = set()
    for face, source in zip(faces, sources):
        if source != [0]:  # only the farm, no overlapping well
            continue
        model.face([world(*verts[i], grade) for i in face], material)
        for i, j in zip(face, face[1:] + face[:1]):
            if (j, i) in rim:
                rim.remove((j, i))
            else:
                rim.add((i, j))
    for i, j in sorted(rim):
        p, q = verts[i], verts[j]
        model.face([world(*p, -.04), world(*q, -.04),
                    world(*q, grade), world(*p, grade)], material)


def plot(farm, trees):
    from urban_utils import Urban, mat

    points = list(farm['points'])
    if points and points[0] == points[-1]:
        points.pop()
    name = farm['id']
    if len(points) < 3 or min(y for x, y in points) <= 0:
        raise ValueError(f'{name} needs an upstream polygon')
    edges = list(zip(points, points[1:] + points[:1]))
    if sum(x*v-y*u for (x, y), (u, v) in edges) < 0:
        points.reverse()
    # Turn the rows along the long side. The city lawn is at z=0, raised
    # yards at .155. Sink the soil edge through both and seat every row on it.
    (x0, y0), (x1, y1) = max(edges, key=lambda e: hypot(e[1][0]-e[0][0], e[1][1]-e[0][1]))
    length = hypot(x1-x0, y1-y0)
    c, s = (x1-x0)/length, (y1-y0)/length

    def local(x, y):
        return (x-x0)*c+(y-y0)*s, (y-y0)*c-(x-x0)*s

    def world(u, v, z):
        return (x0+c*u-s*v, y0+s*u+c*v, z)

    ring = [local(*p) for p in points]
    xmin, xmax = min(x for x, y in points), max(x for x, y in points)
    ymin, ymax = min(y for x, y in points), max(y for x, y in points)
    wells = [(*local(x, y), r) for x, y, r in trees
             if xmin-r < x < xmax+r and ymin-r < y < ymax+r]
    model = Urban(FARM_PREFIX + name)
    soil = mat('Plain / tilled soil', '80613e', .94)
    bank = mat('Plain / headland', 'c1a668', .92)
    crops = [mat('Plain / crop '+code, code, .87)
             for code in ('487534', '91ab47', '698836', 'd3b650')]
    grade = .19
    soil_surface(model, ring, wells, world, soil, grade)

    lo, hi = min(y for x, y in ring), max(y for x, y in ring)
    count = max(3, round((hi-lo)/2.65))
    pitch = (hi-lo)/count
    for i in range(count):
        berm = i in (0, count-1) or i % 8 == 0
        radius = pitch * (.36 if berm else .43)
        y = lo + (i+.5)*pitch
        tint = (i//4 + (2 if name == 'F2' else 0)) % len(crops)
        height = .22 if berm else (.41 if tint % 2 else .55)
        # Low, sloping shoulders and a broad crown. A lighter earthen bund
        # separates groups of beds, leaving dark furrows between rows.
        profile = [(-1, 0), (1, 0), (.69, height), (-.69, height)]
        runs = spans(ring, y-radius, y+radius)
        for u, v, r in wells:
            if abs(y-v) < radius+r:
                runs = [part for a,b in runs for part in ((a,min(b,u-r)), (max(a,u+r),b))
                        if part[1] > part[0]]
        for a, b in runs:
            if b-a < 2.4:
                continue
            verts = [world(x, y+v*radius, grade+z)
                     for x in (a+.85, b-.85) for v, z in profile]
            model.add(verts, [(3,2,1,0), (4,5,6,7), (1,2,6,5),
                              (2,3,7,6), (3,0,4,7)], bank if berm else crops[tint])
    return model.finish()


def build_farms(scene, data, planting=None):
    # Live bakes these into geometry.gz. Closeup normally inherits the same
    # collections from Live via After Rain, but can also start from an older file.
    if planting is None:
        planting = data.get('trees', [])
    for farm in data.get('riverfront', {}).get('farms', []):
        if FARM_PREFIX + farm['id'] not in scene.collection.children:
            trees = [*TREE_WELLS, *((x, y, 1.6) for x, y, *_ in planting)]
            plot(farm, trees)
