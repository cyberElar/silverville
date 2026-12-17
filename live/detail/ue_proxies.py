"""Read-only Live residential core audit. --export writes a visual study, never UE collision."""
import argparse
import base64
from collections import Counter
from dataclasses import dataclass
import gzip
import json
from math import cos, sin
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'tmp/scratch/ue-proxy-4'
sys.path.insert(0, str(ROOT / 'live/closeup/uses'))
sys.path.append(str(ROOT / 'tmp/scratch/school-kit/deps'))
import numpy as np
import shapely as sh
import baseline
from geometry import digest, header, require
from replay import definitions

SOURCE = 'live/neighborhood.py'
KINDS = {'detached': ('D', 200, 1), 'row': ('R', 100, 1), 'apartment': ('A', 6, 50)}
GROUND = {'yard': .155, 'plaza': .145}
WALL, INSET, HEIGHT = .160, .22, 2.4
STREETS = {'asphalt', 'kerb', 'pavement', 'promenade'}


@dataclass
class Walls:
    edges: set
    upper_vertices: set


def inputs():
    page = (ROOT / 'output/live/Silverville-Live.html').read_bytes()
    match = re.search(rb'<script id="routes"[^>]*>([^<]+)</script>', page)
    require(match, 'Missing Live routes')
    routes = gzip.decompress(base64.b64decode(match[1]))
    district = gzip.decompress((ROOT / 'assets/closeup/district.gz').read_bytes())
    source = (ROOT / SOURCE).read_text(encoding='utf-8')
    for name, data in [('routes', routes), ('district', district)]:
        require(digest(data) == baseline.ASSETS[name], f'Unreviewed {name}')
    require((len(source.splitlines()), digest(source.encode())) == baseline.SOURCES[SOURCE],
            'Unreviewed neighborhood source')
    return json.loads(routes), district, definitions({SOURCE: source}, SOURCE)


def district_geometry(data):
    # Unlike geometry.batches(), keep named surface batches including the yard.
    pos, walls, layers = 0, Walls(set(), set()), {}
    while pos < len(data):
        info, n, count, pos = header(data, pos)
        require(info['kind'] == 0 and info['street'] == 1, 'Unknown district format')
        xyz = np.frombuffer(data, '<i4', 3*n, pos).reshape(n, 3)
        pos += 20*n  # position, RGBA, UV
        finish = np.frombuffer(data, 'u1', n, pos)
        pos += (n+3) & ~3
        if info['baked']:
            pos += (2*n+3) & ~3
        faces = np.frombuffer(data, '<u4', 3*count, pos).reshape(count, 3)
        pos += 12*count
        layer = info['surface']
        if layer in STREETS or layer in GROUND:
            if layer in GROUND:
                require(np.all(xyz[:, 1] == round(GROUND[layer]*1000)), f'Non-planar {layer}')
            layers.setdefault(layer, []).append(xyz[faces])
        elif info['name'].startswith('Riverside | ') and not info['glass']:
            tri = xyz[faces]
            codes = finish[faces[:, 0]]
            low = tri[:, :, 1] == round(WALL*1000)
            finish_mask = np.isin(codes, [7, 8])  # stucco / brick
            mask = (low.sum(1) == 2) & finish_mask
            for a, b in tri[mask][low[mask]].reshape(-1, 2, 3):
                walls.edges.add(tuple(sorted((tuple(a), tuple(b)))))
            points = tri[finish_mask].reshape(-1, 3)
            walls.upper_vertices.update(map(tuple, points[(points[:, 1] > 2600) & (points[:, 1] < 3700)]))
            pads = (tri[:, :, 1] == 182).all(1) & np.isin(codes, [3, 18])
            layers.setdefault('housing_paving', []).append(tri[pads])
    require(set(layers) == STREETS | set(GROUND) | {'housing_paving'}, 'Missing ground layers')

    def index(parts):
        xy = np.concatenate(parts)[:, :, [0, 2]] * [.001, -.001]
        polygons = sh.polygons(xy)
        return sh.STRtree(polygons[sh.area(polygons) > 0])

    return walls, {name: index(parts) for name, parts in layers.items()}


def district_mm(world):
    # Mirror the source float32 conversion before rounding to district millimetres.
    xyz = np.asarray(world, dtype='f4').astype('f8')
    return np.rint(xyz[..., [0, 2, 1]] * [1000, 1000, -1000]).astype('i4')


def wall_ring(module, palette, lot, walls, code):
    # Retain the source RNG and actual separate side panels (including low LOD).
    # Furniture and roof output cannot change the already constructed ground walls.
    segments = []

    class Survey(module._Lot):
        def facade(self, start, end, base, h, *args, **kwargs):
            if base == 0:
                self.first_height = h
            super().facade(start, end, base, h, *args, **kwargs)

        def face(self, material, *points):
            if material in palette['plaster'] + palette['brick']:
                a, b = points[:2]
                if a[2] == b[2] == 0:
                    segments.append((a, b))

        def box(self, *args):
            pass

    house = Survey(None, palette, lot)
    if lot['type'] == 'apartment':
        house.apartment()
    else:
        house.house(lot['type'] == 'row', gardens=False)
    require(segments, f'{code}: no ground walls')
    # Match the complete wall base, including thresholds, to actual triangle edges.
    mm = district_mm([[house.pt(*p) for p in segment] for segment in segments])
    for a, b in mm:
        key = tuple(sorted((tuple(a), tuple(b))))
        require(key in walls.edges, f'{code}: missing or reused wall {a} {b}')
        walls.edges.remove(key)
    xy = np.array(segments)[:, :, :2]
    actual = sh.union_all(sh.linestrings(xy))
    bounds = sh.box(*actual.bounds)
    require(sh.hausdorff_distance(actual, bounds.boundary) < 1e-7 and
            abs(actual.length - bounds.length) < 1e-7, f'{code}: incomplete rectangular shell')
    top = district_mm([house.pt(x, y, house.first_height) for x, y in bounds.exterior.coords[:4]])
    require(all(tuple(p) in walls.upper_vertices for p in top), f'{code}: missing first level corners')
    return bounds, xy, mm[:, :, [0, 2]] * [.001, -.001], float(top[0, 1]) / 1000


def rectangle(center, half, basis):
    signs = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
    return sh.Polygon(center + (signs * half) @ basis)


def axes(a):
    return np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])


def core(module, palette, lot, home, walls, layers):
    code = home['id']
    bounds, local, measured, top = wall_ring(module, palette, lot, walls, code)
    a = lot['a']
    basis = axes(a)
    origin = np.array([lot['x'], lot['y']])
    low, high = np.array(bounds.bounds).reshape(2, 2)
    low += INSET
    high -= INSET
    ground = 'plaza' if lot['type'] == 'apartment' else 'yard'
    tree = layers[ground]
    initial = rectangle(origin + (low + high)/2 @ basis, (high - low)/2, basis)
    patch = sh.union_all(tree.geometries[tree.query(initial)])
    trim = None
    if not patch.covers(initial):
        # Trim only the nearest side past the entire unsupported region, plus 2 cm.
        points = (sh.get_coordinates(initial.difference(patch)) - origin) @ basis.T
        cuts = np.r_[points.max(0) - low, high - points.min(0)] + .02
        side = int(cuts.argmin())
        if side < 2:
            low[side] += cuts[side]
        else:
            high[side-2] -= cuts[side]
        trim = dict(side=['left', 'front', 'right', 'back'][side], extraM=round(cuts[side], 6))
    center = origin + (low + high)/2 @ basis
    half = (high - low)/2
    require(np.all(half > 0), f'{code}: nonpositive extent')
    footprint = rectangle(center, half, basis)
    require(rectangle(origin, [lot['w']/2, lot['d']/2], basis).contains(footprint),
            f'{code}: outside lot')
    # Reproject measured vertices to check angle, offset and true minimum clearance.
    delta = np.linalg.norm((measured - origin) @ basis.T - local, axis=2).max()
    require(delta < .001, f'{code}: rotation or position mismatch')
    ring = sh.get_parts(sh.polygonize(sh.linestrings(measured)))
    require(len(ring) == 1 and ring[0].contains(footprint) and GROUND[ground] + HEIGHT < top,
            f'{code}: outside measured first level')
    clearance = footprint.distance(ring[0].boundary)
    require(abs(clearance - INSET) < .001, f'{code}: wall gap {clearance}')
    require(patch.covers(footprint), f'{code}: unsupported base')
    for name, tree in layers.items():
        if name != ground:
            require(not tree.query(footprint, predicate='intersects').size,
                    f'{code}: intersects {name}')
    return footprint, dict(id=code, lotIndex=home['index'], type=lot['type'], units=home['units'],
                           centerM=[*center, GROUND[ground] + HEIGHT/2], halfExtentsM=[*half, HEIGHT/2],
                           ground=ground, bottomM=GROUND[ground], firstLevelTopM=top, trim=trim,
                           yawRad=a, wallLocalBoundsM=list(bounds.bounds),
                           matchedEdges=len(measured), wallClearanceM=round(clearance, 6),
                           maxEndpointErrorM=round(delta, 7))


def audit():
    model, data, module = inputs()
    lots, homes = model['lots'], model['study']['homes']
    ids = {f'{prefix}{i:0{2 if prefix == "A" else 3}d}': (kind, units)
           for kind, (prefix, count, units) in KINDS.items() for i in range(1, count+1)}
    require(len(homes) == len(ids) and {h['id'] for h in homes} == ids.keys(),
            'Missing or duplicate home IDs')
    require({h['index'] for h in homes} == {i for i, l in enumerate(lots) if l['type'] in KINDS}
            and len({h['index'] for h in homes}) == len(homes), 'Invalid residential lot mapping')
    lots_index = sh.STRtree([rectangle([l['x'], l['y']], [l['w']/2, l['d']/2], axes(l['a']))
                             for l in lots])
    walls, layers = district_geometry(data)
    palette, boxes, footprints = module._palette(), [], []
    for h in homes:
        lot = lots[h['index']]
        require(ids[h['id']] == (lot['type'], h['units']), f"Invalid address {h['id']}")
        shape, box = core(module, palette, lot, h, walls, layers)
        hits = lots_index.query(shape, predicate='intersects')
        require(hits.tolist() == [h['index']], f"{h['id']}: intersects other lots {hits}")
        boxes.append(box)
        footprints.append(shape)
    require(not walls.edges, 'Unassigned residential wall edges')
    i, j = np.triu_indices(len(boxes), 1)
    polygons = np.asarray(footprints)
    gaps = sh.distance(polygons[i], polygons[j])
    closest = gaps.argmin()
    require(gaps.min() > 0, 'Touching or overlapping cores')
    summary = dict(lots=len(lots), supported=Counter(b['type'] for b in boxes),
                   unsupported=Counter(l['type'] for l in lots if l['type'] not in KINDS),
                   boxes=len(boxes), units=sum(b['units'] for b in boxes),
                   matchedEdges=sum(b['matchedEdges'] for b in boxes),
                   maxEndpointErrorM=max(b['maxEndpointErrorM'] for b in boxes),
                   minWallClearanceM=min(b['wallClearanceM'] for b in boxes),
                   ground=Counter(b['ground'] for b in boxes),
                   trims=Counter(b['trim']['side'] for b in boxes if b['trim']),
                   pairs=len(gaps), minGapM=round(gaps.min(), 6),
                   closestPair=[boxes[k[closest]]['id'] for k in (i, j)])
    return dict(schema='silverville.residential-cores.v1', collisionConfigured=False,
                notes=[
                    '只供旧版 Live 步行查错。每栋首层一个实心核心，未配置碰撞，不支持进屋。',
                    '米制东、北、上。yawRad 自东向北为正。局部 -Y 临街。glTF 为 (东, 上, -北)。',
                    'centerM 是世界中心，halfExtentsM 为局部半宽、半深、半高。lotIndex 从 0 开始。',
                    'wallLocalBoundsM 相对地块原点，依次为左、前、右、后。trim 为基本内缩之外的单边收缩。',
                    'bottomM 来自完整覆盖盒底的地面。仅检查列明的铺装、地块、住宅墙脚和盒间距离。'],
                sourceSHA256=dict(routes=baseline.ASSETS['routes'], district=baseline.ASSETS['district'],
                                  neighborhoodLF=baseline.SOURCES[SOURCE][1]),
                insetM=INSET, checkedPaths=sorted(STREETS | {'housing_paving'}),
                summary=summary, boxes=boxes)


def visual_glb(boxes):
    """Three coloured meshes share one indexed unit cube with flat outward normals."""
    vertices, normals, indices = [], [], []
    for axis in range(3):
        for sign in (-1, 1):
            n = np.eye(3)[axis] * sign
            u = np.eye(3)[(axis+1) % 3]
            v = np.cross(n, u)
            indices.extend(len(vertices) + k for k in (0, 1, 2, 0, 2, 3))
            vertices.extend((n + x*u + y*v)/2 for x, y in [(-1,-1), (1,-1), (1,1), (-1,1)])
            normals.extend([n]*4)
    binary = bytearray()
    views, accessors = [], []
    for i, array in enumerate((vertices, normals, indices)):
        vec = i < 2
        raw = np.array(array, dtype='<f4' if vec else '<u2').tobytes()
        views.append(dict(buffer=0, byteOffset=len(binary), byteLength=len(raw),
                          target=34962 if vec else 34963))
        accessors.append(dict(bufferView=i, componentType=5126 if vec else 5123,
                              count=len(array), type='VEC3' if vec else 'SCALAR'))
        binary.extend(raw)
    accessors[0].update(min=[-.5]*3, max=[.5]*3)
    nodes, meshes, materials = [], [], []
    colors = {'detached': [.07, .54, .89], 'row': [.95, .36, .04], 'apartment': [.12, .76, .36]}
    for i, (kind, color) in enumerate(colors.items()):
        materials.append(dict(name=kind, pbrMetallicRoughness=dict(
            baseColorFactor=color + [1], metallicFactor=0, roughnessFactor=.8)))
        meshes.append(dict(name=kind, primitives=[dict(
            attributes=dict(POSITION=0, NORMAL=1), indices=2, material=i)]))
    for box in boxes:
        x, y, z = box['centerM']
        w, d, h = box['halfExtentsM']
        a = box['yawRad']/2
        nodes.append(dict(name='Study_' + box['id'], mesh=list(colors).index(box['type']),
                          translation=[x, z, -y], rotation=[0, sin(a), 0, cos(a)],
                          scale=[2*w, 2*h, 2*d]))
    doc = dict(asset=dict(version='2.0', generator='Silverville visual study only'),
               scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes,
               materials=materials, meshes=meshes, accessors=accessors, bufferViews=views,
               buffers=[dict(byteLength=len(binary))])
    raw = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode()
    raw += b' ' * (-len(raw) % 4)
    return (struct.pack('<4sIII4s', b'glTF', 2, 28+len(raw)+len(binary), len(raw), b'JSON')
            + raw + struct.pack('<I4s', len(binary), b'BIN\0') + binary)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--export', action='store_true', help='Write cores.glb and cores.json to scratch')
    args = parser.parse_args()
    report = audit()
    print(json.dumps(report['summary'], indent=2))
    if args.export:
        glb = visual_glb(report['boxes'])
        report['preview'] = dict(file='cores.glb', sha256=digest(glb), nodePrefix='Study_')
        manifest = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'cores.glb').write_bytes(glb)
        (OUT / 'cores.json').write_bytes(manifest.encode())
        print(f'Visual study only: {OUT}')
    else:
        print('Read-only check passed. No UE collision configured.')


if __name__ == '__main__':
    main()
