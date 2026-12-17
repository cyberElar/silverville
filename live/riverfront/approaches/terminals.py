"""Blender 后台只读检测。按 crossings 的独立构件生成上层端封三角形指纹。"""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import gzip
import json
import struct
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT/'blender'), str(ROOT/'live')]
import crossings
from urban_utils import Urban


class EndParts(Urban):
    """复用 Urban 的 box、beam、cyl 顶点顺序。只在内存中暂存终端。"""
    def __init__(self, top):
        self.top = top
        self.groups = {'upper': ([], []), 'lower': ([], [])}

    def add(self, vs, fs, material):
        z = [p[2] for p in vs]
        if min(z) < self.top <= max(z):
            raise ValueError('有终端构件跨越铺装标高，请重新分组')
        verts, faces = self.groups['upper' if min(z) >= self.top else 'lower']
        offset = len(verts)
        verts.extend(vs)
        faces.extend(tuple(i+offset for i in f) for f in fs)


def key(triangle):
    return tuple(sorted(tuple(v) for v in triangle))


def part_keys(vertices, faces):
    mesh = bpy.data.meshes.new('terminal-check')
    try:
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        mesh.calc_loop_triangles()
        xyz = np.array([v.co[:] for v in mesh.vertices])
        mm = np.rint(xyz[:, [0, 2, 1]] * [1000, 1000, -1000]).astype('<i4')
        return [key(mm[list(t.vertices)]) for t in mesh.loop_triangles]
    finally:
        bpy.data.meshes.remove(mesh)


def expected(plan):
    for code, spec in plan['riverfront']['bridges'].items():
        road = next(r for r in plan['roads'] if r['name'] == spec['road'])
        parts = {k: k for k in ('steel', 'rib', 'ochre', 'satin', 'stop', 'go', 'light')}
        for sign, end in [(-1, 'W'), (1, 'E')]:
            sink = EndParts(crossings._ROAD + spec['deckRise'])
            deck = crossings._Deck(sink, parts, road, plan['river'], spec)
            crossings._terminal(deck, sign)
            for group, data in sink.groups.items():
                yield code+end, group, part_keys(*data)


def layers(path):
    with gzip.open(path, 'rb') as f:
        while header := f.read(12):
            size, n, m = struct.unpack('<III', header)
            desc = json.loads(f.read(size))
            raw = f.read(16*n + 12*m)
            if desc['kind'] == 0 and desc['name'].startswith('Silverville | Silver Creek crossings'):
                pts = np.frombuffer(raw, '<i4', 3*n).reshape(-1, 3)
                faces = np.frombuffer(raw, '<u4', 3*m, offset=16*n).reshape(-1, 3)
                yield desc['name'], sha256(raw).hexdigest(), pts[faces]


def ranges(indices):
    result = []
    for i in indices:
        if not result or i != result[-1][1]:
            result.append([i, i+1])
        else:
            result[-1][1] += 1
    return result


def lookup(plan):
    tags = {}
    for code, group, keys in expected(plan):
        for k in keys:
            if k in tags:
                raise ValueError('重复终端三角形')
            tags[k] = (code, group)
    return tags


def preview_polygons(plan, objects):
    """给原生 Blender 网格副本分组，返回对象名、端点和多边形序号，不修改对象。"""
    tags = lookup(plan)
    found = Counter()
    result = {}
    for obj in objects:
        if obj.type != 'MESH' or not obj.name.startswith('Silverville | Silver Creek crossings'):
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        xyz = np.array([(obj.matrix_world @ v.co)[:] for v in mesh.vertices])
        mm = np.rint(xyz[:, [0, 2, 1]] * [1000, 1000, -1000]).astype('<i4')
        ids = {}
        for t in mesh.loop_triangles:
            k = key(mm[list(t.vertices)])
            if k in tags:
                found[k] += 1
                code, group = tags[k]
                if group == 'upper':
                    ids.setdefault(code,set()).add(t.polygon_index)
        result[obj.name] = {c: sorted(a) for c, a in ids.items()}
    if not tags or found != Counter(tags.keys()):
        raise ValueError('Blender 终端不唯一或源版本不符')
    return result


def detect(plan, path):
    tags = lookup(plan)
    found = Counter()
    result = []
    for name, digest, tris in layers(path):
        ids = {}
        for i, t in enumerate(tris):
            k = key(t)
            if k in tags:
                found[k] += 1
                code, group = tags[k]
                ids.setdefault(code, {'upper': [], 'lower': []})[group].append(i)
        result.append(dict(name=name, payloadSHA256=digest, triangles=len(tris),
                           hideUpper={c: ranges(a['upper']) for c, a in ids.items()},
                           keepLower={c: ranges(a['lower']) for c, a in ids.items()}))
    if not tags or found != Counter(tags.keys()):
        raise ValueError(f'终端未能唯一匹配，禁止套用面号 ({len(found)}/{len(tags)})')
    return result


if __name__ == '__main__':
    src, geo, out = map(Path, sys.argv[sys.argv.index('--')+1:])
    records = detect(json.loads(src.read_bytes()), geo)
    print(records)
    out.write_text(json.dumps(records, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
