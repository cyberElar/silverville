"""Combine one existing UE5 base shop and its precise additions for an offline test import."""
from pathlib import Path
import hashlib
import json
import struct

FOLDER = Path(__file__).resolve().parents[2] / 'output/UE5'


def parse(blob):
    magic, version, total, n, kind = struct.unpack_from('<4sIII4s', blob)
    if (magic, version, total, kind) != (b'glTF', 2, len(blob), b'JSON'):
        raise ValueError('Expected a complete glTF 2 GLB')
    data = json.loads(blob[20:20+n])
    size, kind = struct.unpack_from('<I4s', blob, 20+n)
    if kind != b'BIN\0' or size+28+n != total or len(data['buffers']) != 1:
        raise ValueError('Expected one embedded binary chunk')
    return data, blob[28+n:]


def emit(doc, binary):
    head = json.dumps(doc, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
    head += b' ' * (-len(head)%4)
    binary += b'\0' * (-len(binary)%4)
    return (struct.pack('<4sIII4s', b'glTF', 2, 28+len(head)+len(binary), len(head), b'JSON')
            + head + struct.pack('<I4s', len(binary), b'BIN\0') + binary)


def count(doc):
    return sum(doc['accessors'][p['indices']]['count']//3
               for mesh in doc['meshes'] for p in mesh['primitives'])


def example(folder=FOLDER):
    plan = json.loads((folder/'Detail/placements.json').read_bytes())
    tile, = (a for a in plan['assets'] if a['sites'] == ['M02'])
    raw = (folder/'Detail'/tile['file']).read_bytes()
    if hashlib.sha256(raw).hexdigest() != tile['sha256']:
        raise ValueError('Shop checksum mismatch')
    extra, tail = parse(raw)
    base, block = parse((folder/'Base/Try_NorthQuay.glb').read_bytes())
    if len(base['meshes']) != 1 or len(extra['meshes']) != 1 or 'images' in extra:
        raise ValueError('Shop inputs changed')
    expected = count(base) + count(extra)
    m, a, v = (len(base[k]) for k in ('materials','accessors','bufferViews'))
    for p in extra['meshes'][0]['primitives']:
        p['attributes'] = {k:i+a for k,i in p['attributes'].items()}
        p['indices'] += a
        p['material'] += m
    for accessor in extra['accessors']:
        accessor['bufferView'] += v
    for view in extra['bufferViews']:
        view['byteOffset'] = view.get('byteOffset',0)+len(block)
    x,y,z = tile['origin']
    extra['nodes'][0].update(mesh=1, translation=[x,z,-y])
    for key in ('materials','accessors','bufferViews','meshes','nodes'):
        base[key].extend(extra[key])
    base['buffers'][0]['byteLength'] = len(block)+len(tail)
    base['scenes'][0].update(name='Silverville M02 | North Quay Books', nodes=[0,1])
    content = emit(base,block+tail)
    data,bin_data = parse(content)
    if count(data) != expected or bin_data != block+tail:
        raise ValueError('Sample geometry mismatch')
    dest = folder/'Try_M02_Ultra.glb'
    if dest.exists():
        if dest.read_bytes() != content:
            raise FileExistsError(dest)
    else:
        with dest.open('xb') as stream:
            stream.write(content)
    print(dest.name, 'triangles', expected, 'detail', tile['triangles'],
          'materials',len(data['materials']),'embedded images',len(data['images']))


if __name__ == '__main__':
    example()
