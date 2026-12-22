"""只读复核 T2。仓库根目录运行
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P live/riverfront/arch_check.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'live'), str(ROOT/'blender')]
import crossings as bridge
from urban_utils import Urban
from detail.compile import Kit, source

# check_motion.SIZE, without importing the system Python's Shapely into Blender.
BOATS = {'skiff': (6., 2.216), 'ferry': (13., 4.34)}


def read(name):
    return json.loads((ROOT/'tmp/live'/f'{name}.json').read_bytes())


class Part:
    def __init__(self, vertices, faces, material):
        self.v = np.asarray(vertices, dtype=np.float64)
        self.faces = faces
        self.material = material
        self.xy = self.v[:, :2].mean(axis=0)
        self.low, self.high = self.v[:, 2].min(), self.v[:, 2].max()

    def solid(self):
        # Each directed edge must have its reverse. Check the actual caps,
        # including their winding, before using the outside normals below.
        edges = Counter((a, b) for f in self.faces for a, b in zip(f, (*f[1:], f[0])))
        assert all(n == edges[b, a] == 1 for (a, b), n in edges.items())
        return BVHTree.FromPolygons(self.v.tolist(), self.faces)


class Capture(Urban):
    """走正式 Urban 的 box、beam、cyl 和 sweep，保留分件边界，不写入场景。"""
    def __init__(self):
        self.parts = []

    def add(self, vs, fs, material):
        self.parts.append(Part(vs, fs, material))


def inside(mesh, point):
    hit, normal, _, depth = mesh.find_nearest(Vector(point))
    assert (hit-Vector(point)).dot(normal) > 0, ('outside', point, hit)
    return depth


def clearance(points, segments):
    """Conservative separation of a convex envelope from each segment."""
    centre = points[:, :2].mean(axis=0)
    a, delta = segments[:, 0], segments[:, 1]-segments[:, 0]
    t = ((centre-a)*delta).sum(axis=1)/np.maximum((delta*delta).sum(axis=1), 1e-12)
    normal = a+np.clip(t, 0, 1)[:, None]*delta-centre
    norm = np.linalg.norm(normal, axis=1)
    return (norm-((points[:, :2]-centre)@(normal/norm[:, None]).T).max(axis=0)).min()


def headroom(parts, deck, routes, movement):
    verts, faces = [], []
    for part in parts:
        offset = len(verts)
        verts.extend(part.v.tolist())
        faces.extend(tuple(offset+i for i in f) for f in part.faces)
    tree = BVHTree.FromPolygons(verts, faces)
    gaps = {}
    for name, offsets, height in [('road', np.linspace(-6, 6, 25), 6.),
                                  ('walk', [-8.7, -7, 7, 8.7], 2.5)]:
        for upper in (False, True):
            z = (deck.rise if upper else 0) + (.07 if name == 'road' else .12)
            gap = float('inf')
            for s in np.linspace(0, deck.length, 215):
                for v in offsets:
                    hit = tree.ray_cast(deck.point(s, v, z+.25), (0, 0, 1))[0]
                    if hit is not None:
                        gap = min(gap, hit.z-z)
            assert gap >= height-.001, (name, upper, gap)
            gaps[('upper' if upper else 'lower')+name.title()] = round(gap, 4)
    # Same roof heights as check_motion.boats. Only count routes which
    # actually pass under T2, not the ferry turning north of this crossing.
    for i, actor in routes.items():
        if actor['kind'] != 'water':
            continue
        height = 2.2885 if actor['asset'] == 'skiff' else 4.553
        gap = float('inf')
        for _, x, y, z, *_ in movement['paths'][i]:
            hit = tree.ray_cast((x, y, z), (0, 0, 1))[0]
            if hit is not None:
                gap = min(gap, hit.z-z-height*actor['k'])
        if gap < float('inf'):
            assert gap > 0
            gaps['water'+str(i)] = round(gap, 4)
    assert sum(k.startswith('water') for k in gaps) == 2
    return gaps


def check():
    plan, movement = read('plan'), read('movement')
    road = next(r for r in plan['roads'] if r['name'] == 'arch')
    spec = plan['riverfront']['bridges']['T2']
    capture, palette = Capture(), bridge._paint()
    deck = bridge._Deck(capture, palette, road, plan['river'], spec)
    bridge._vehicle(capture, palette, road, plan['river'], spec, True)
    kit = Kit(plan, 'T2', 'northbridge', None, {})
    source('northbridge').build(kit)
    parts = capture.parts
    detail = [Part(v, f, key) for v, f, key, _ in kit.parts]
    steel = [p for p in parts if p.material == palette['steel']]
    concrete = [p for p in parts if p.material.name.endswith('Bridge • cast concrete')]
    ribs = [p for p in parts if p.material == palette['rib'] and p.high > 20 and len(p.v) > 100]
    cables = [p for p in parts if p.material == palette['cable']]
    sockets = [p for p in parts if p.material == palette['satin'] and len(p.v) == 16
               and abs(p.high-p.low-.81) < 1e-5]
    assert (len(concrete), len(ribs), len(cables), len(sockets)) == (8, 2, 56, 38)
    lines = [r.v.reshape(-1, 12, 3).mean(axis=1) for r in ribs]
    peaks = [line[line[:, 2].argmax()] for line in lines]
    assert abs(peaks[0][2]-peaks[1][2]) > 10 and abs(peaks[0][0]-peaks[1][0]) > 10
    axes = np.vstack(lines)
    starts = np.vstack([line[:-1] for line in lines])
    ends = np.vstack([line[1:] for line in lines])
    strips = np.array([p.v.reshape(2, 6, 3).mean(axis=1) for p in parts
                       if p.material == palette['light'] and len(p.v) == 12])
    # The LED runs 511 mm off the centre of every rib section. The same
    # material also appears on lamps, edge bands and pin caps.
    for a, b in zip(starts, ends):
        distances = np.linalg.norm(strips-[a, b], axis=2)
        assert np.any(np.all(abs(distances-.511) < .0001, axis=1))
    bases = np.array([p.v.mean(axis=0) for p in sockets])
    ends = np.array([p.v.reshape(2, -1, 3).mean(axis=1) for p in cables])
    errors = [np.linalg.norm(ends[:, i, None]-target, axis=2).min(axis=1).max()
              for i, target in enumerate((bases, axes))]
    assert max(errors) < .0001, errors

    routes = {a['route']: a for a in movement['actors'] if a['kind'] in ('foot', 'bike', 'water')}
    paths = {}
    for i in routes:
        line = np.asarray(movement['paths'][i])[:, 1:3]
        paths[i] = np.stack((line[:-1], line[1:]), axis=1)
    paving = np.asarray(read('ground')['promenade'])
    edges = paving[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2, 2)
    lower, = [p for p in steel if abs(p.low+.174) < 1e-5 and np.ptp(p.v[:, 0]) > 90]
    floor = lower.solid()
    corners = []
    for rib in ribs:
        rib.solid()
        for ring in (rib.v[:12], rib.v[-12:]):
            centre = ring.mean(axis=0)
            xy = centre[:2]
            def near(p):
                return np.linalg.norm(p.xy-xy) < .001
            pier, = [p for p in concrete if near(p) and p.high > 0]
            base, = [p for p in concrete if near(p) and p.high < 0]
            shoe, = [p for p in steel if near(p) and p.low < deck.rise and p.high > centre[2]]
            centres = np.vstack([p.v.reshape(-1, 8, 3).mean(axis=1) for p in (base, pier, shoe)])
            offset_xy = np.linalg.norm(centres[:, :2]-xy, axis=1).max()
            assert offset_xy < .001
            beam, = [p for p in steel if p.low > deck.soffit and p.high < deck.rise
                     and np.ptp(p.v[:, 1]) > 18 and np.linalg.norm(p.xy-xy) < 11]
            block, shaft, pad, cap = (p.solid() for p in (shoe, pier, base, beam))
            depth = min(inside(block, v) for v in ring)
            assert depth > .03, depth
            # Require shared volume across the whole load path, not contact
            # at a single face or two overlapping bounding rectangles.
            for a, b, first, second in ((base, pier, pad, shaft), (pier, shoe, shaft, block),
                                        (beam, pier, cap, shaft), (beam, shoe, cap, block)):
                lo, hi = max(a.low, b.low), min(a.high, b.high)
                assert hi-lo > .1
                for offset in ((0, 0), (.3, .3), (-.3, -.3), (.3, -.3), (-.3, .3)):
                    for obj in (first, second):
                        inside(obj, (*(xy+offset), (lo+hi)/2))
            x, y = xy
            banks = [bridge._bank(plan['river'], y, i) for i in (0, 2)]
            wet = bool(banks[0] < x < banks[1])
            grade = -2.6 if wet else 0.
            assert base.high < grade < pier.high and pier.low < base.high
            inside(shaft, (x, y, grade))
            inward = (beam.xy-xy)/np.linalg.norm(beam.xy-xy)
            bearing = (*(xy+.66*inward), -.05)
            inside(shaft, bearing)
            inside(floor, bearing)
            # Include the wider below-grade ring to bound the full pier
            # footprint between the pavement and 2.5 m above the quay.
            profile = pier.v[(pier.v[:, 2] >= -.4) & (pier.v[:, 2] <= 2.7)]
            quay = clearance(profile, edges)
            assert quay > 0, quay
            # Conservative swept discs around the baked paths, using half
            # the diagonal of each vehicle (any heading, including turns).
            gaps = {'water': 1e6, 'bike': 1e6, 'foot': 1e6}
            for i, actor in routes.items():
                kind = actor['kind']
                dims = BOATS[actor['asset']] if kind == 'water' else (
                    (1.95, .8) if kind == 'bike' else (.65, .8))
                footprint = base.v if kind == 'water' else profile
                gap = clearance(footprint, paths[i])-np.linalg.norm(dims)*actor.get('k', 1)/2
                gaps[kind] = min(gaps[kind], gap)
            assert 0 < min(gaps.values()) and max(gaps.values()) < 1e6, gaps
            washers = [p for p in detail if p.material == 'iron' and len(p.v) == 24
                       and np.linalg.norm(p.xy-xy) < 1.1]
            plate, = [p for p in parts if p.material == palette['satin'] and len(p.v) == 32
                      and np.linalg.norm(p.xy-xy) < 1.]
            plate_mesh = plate.solid()
            assert len(washers) == 12
            for washer in washers:
                inside(plate_mesh, washer.v[:12].mean(axis=0))
            corners.append(dict(contact=[x, y, grade], footingBottom=base.low, axisError=offset_xy,
                                bankOffsetX=min(abs(x-u) for u in banks), submerged=wet,
                                ribEmbed=depth, quayEdgeGap=quay, pathGaps=gaps))
    assert sum(c['submerged'] for c in corners) == 2
    return dict(materials=sorted({p.material.name for p in parts}), corners=corners,
                hangerCount=len(cables), maxSocketError=errors[0], maxRibError=errors[1],
                headroom=headroom(parts+detail, deck, routes, movement))


if __name__ == '__main__':
    print(json.dumps(check(), indent=2, default=float, allow_nan=False))
