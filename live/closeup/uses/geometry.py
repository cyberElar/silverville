"""Read the two published mesh formats. All coordinates remain integer millimetres."""
import base64
from dataclasses import dataclass
import gzip
import hashlib
import json
import re
import struct

import numpy as np


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def header(data, pos):
    size, n, count = struct.unpack_from('<III', data, pos)
    pos += 12
    require(0 < size <= len(data)-pos and n and count, f'Invalid mesh header at {pos-12}')
    return json.loads(data[pos:pos+size]), n, count, pos+size


def inputs(root):
    # Same source and ordering as live/studio/bundle.mjs remesh(). No merged page required.
    html = (root / 'output/live/Silverville-Live.html').read_bytes()

    def unpack(key):
        match = re.search(rb'<script id="' + key + rb'"[^>]*>([^<]+)</script>', html)
        require(match, f'Missing Live payload {key!r}')
        return gzip.decompress(base64.b64decode(match[1]))

    raw = unpack(b'meshData')
    dynamic = bytearray()
    start = 0
    while start < len(raw):
        info, n, count, pos = header(raw, start)
        end = pos + 16*n + 12*count
        require(end <= len(raw) and not info.get('street'), 'Unexpected Live mesh format')
        require(info['kind'] in (0, 1, 2), 'Unknown Live mesh kind')
        if info['kind']:
            dynamic.extend(raw[start:end])
        start = end
    require(0 < len(dynamic) < len(raw), 'Expected both dynamic and static Live objects')
    folder = root / 'assets/closeup'
    return dict(dynamic=dynamic, routes=unpack(b'routes'),
                district=gzip.decompress((folder / 'district.gz').read_bytes()),
                surfaces=gzip.decompress((folder / 'surfaces.gz').read_bytes()))


@dataclass
class Batch:
    name: str
    xyz: np.ndarray
    rgba: np.ndarray
    faces: np.ndarray
    finish: np.ndarray


def batches(raw, protected=None):
    groups = {}
    pos = 0
    seen = set()
    while pos < len(raw):
        info, n, count, pos = header(raw, pos)
        name = info['name']
        require(info['kind'] == 0 and info['street'] == 1, f'Unexpected static batch {name}')
        xyz = np.frombuffer(raw, '<i4', 3*n, pos).reshape(n, 3)
        pos += 12*n
        rgba = np.frombuffer(raw, 'u1', 4*n, pos).reshape(n, 4)
        pos += 8*n  # RGBA and two int16 UVs
        codes = np.frombuffer(raw, 'u1', n, pos)
        pos += (n+3) & ~3
        if info['baked']:
            pos += (2*n+3) & ~3
        faces = np.frombuffer(raw, '<u4', 3*count, pos).reshape(count, 3)
        pos += 12*count
        require(faces.max() < n, f'Invalid vertex index in {name}')
        finish = codes[faces]
        require((finish == finish[:, :1]).all(), f'Mixed triangle finishes in {name}')
        if protected is not None and name.startswith(('Trackside | Noise screens',
                                                       'Silverville | Silver Creek crossings')):
            key = name + ('/glass' if info['glass'] else '/opaque')
            require(not info['surface'] and not info['baked'] and key not in groups,
                    f'Duplicate or invalid transport batch {key}')
            require(np.all((codes == 24) == bool(info['glass'])), f'Unexpected glazing in {key}')
            groups[key] = [count, digest(xyz[faces].tobytes())]
        if info['glass'] or info['surface']:
            continue
        require(name not in seen, f'Duplicate opaque batch {name}')
        seen.add(name)
        yield Batch(name, xyz, rgba, faces, finish[:, 0])
    if protected is not None:
        require(groups == protected, 'Bridge or noise screen geometry mismatch')


def encode(batch, labels, tags):
    # A shared GPU vertex must never straddle labels, including unpainted faces (-1).
    f = batch.faces
    vertex = np.full(len(batch.xyz), -1)
    vertex[f.ravel()] = labels.repeat(3)
    require((vertex[f] == labels[:, None]).all(), f'Shared vertex conflict in {batch.name}')
    keep = labels >= 0
    require(not (batch.finish[keep] == 19).any(), f'Grass selected in {batch.name}')
    require(not np.isin(batch.finish[keep], [1,2,3,6,17,18,20,21,22,23,24]).any(),
            f'Ground, planting, sign or glazing selected in {batch.name}')
    require(not batch.rgba[f[keep], 3].any(), f'Emissive face selected in {batch.name}')
    bounds = [0, *(np.flatnonzero(np.diff(labels)) + 1).tolist(), len(f)]
    runs = [[a, b-a, tags[labels[a]]] for a,b in zip(bounds, bounds[1:]) if labels[a] >= 0]
    return dict(triangles=len(f), runs=runs)
