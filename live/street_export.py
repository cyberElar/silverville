"""Static city export. Retain the Blender material ID and the UV of each corner."""
from dataclasses import asdict
import base64
import gzip
import json
import struct
import subprocess

import bpy
import numpy as np

from pack_live import palette
from surfaces import FINISHES, UV, PBR
from porch_light import bake_frontage

NAMES = ['', *FINISHES, 'room', 'window', 'glass', 'ink', 'glazing']
WORLD = {'Lawn west', 'Lawn east', 'Island green', 'asphalt', 'kerb', 'pavement',
         'yard', 'plaza', 'promenade'}


def read(items, field, width=1, dtype=np.int32):
    raw = np.empty(len(items)*width, dtype)
    items.foreach_get(field, raw)
    return raw if width == 1 else raw.reshape(-1,width)


def cells(name, faces, coords, glass):
    """Partition the largest city-wide batches, keeping a triangle intact."""
    if name.startswith(('Riverside |', 'Silverville | Architecture', 'Avenues •',
                        '02b ', 'Water table |', 'Silver Creek | Regional rail')):
        assert not glass.any()
        centres = coords[faces,:2].mean(axis=1)
        keys = np.floor(centres/236.).astype(np.int32)
        key = 1024*keys[:,1] + keys[:,0]
        order = np.argsort(key, kind='stable')
        for group in np.split(order,np.flatnonzero(np.diff(key[order]))+1):
            yield False, faces[group], int(key[group[0]])
    else:
        for transparent in (False, True):
            if np.any(glass==transparent):
                yield transparent, faces[glass==transparent], None


def write_batch(dst, desc, pts, rgba, uvs, codes, tri, illumination=None):
    text = json.dumps(desc,separators=(',',':'),ensure_ascii=False).encode()
    text += b' '*(-len(text)%4)
    dst.write(struct.pack('<III',len(text),len(pts),tri.size//3))
    dst.write(text)
    dst.write(pts.tobytes())
    dst.write(rgba.tobytes())
    dst.write(uvs.tobytes())
    dst.write(codes.tobytes())
    dst.write(b'\0'*(-len(pts)%4))
    if illumination is not None:
        dst.write(illumination.tobytes())
        dst.write(b'\0'*(-len(pts)*2%4))
    dst.write(tri.astype('<u4').tobytes())


def pack_layer(dst, chunks, obj, mesh, name, shade=None):
    mesh.calc_loop_triangles()
    triangles = mesh.loop_triangles
    if not triangles:
        return
    positions = read(mesh.vertices,'co',3,np.float32)
    wi = np.asarray(obj.matrix_world)
    xyz = positions @ wi[:3,:3].T + wi[:3,3]
    vertices = read(mesh.loops,'vertex_index')
    codes = np.array([NAMES.index(m.get('finish','')) for m in mesh.materials],np.uint8)
    colors = np.array([palette(obj,m) for m in mesh.materials], np.uint8)
    surfaces = read(mesh.polygons, 'material_index')
    slots = np.repeat(surfaces, read(mesh.polygons, 'loop_total'))
    atlas = np.isin(codes[slots], [NAMES.index(k) for k in ('room','window','ink')])
    coords = np.zeros((len(mesh.loops),2),'<i2')
    if UV in mesh.uv_layers and obj.get('surface') not in WORLD:
        raw = read(mesh.uv_layers[UV].uv, 'vector',2,np.float32)
        # Keep small coordinates near the origin by subtracting an integer
        # tile from each face. This preserves interpolation across UV seams.
        anchor = np.floor(np.minimum.reduceat(raw,read(mesh.polygons,'loop_start'),axis=0))
        packed = raw - np.repeat(anchor,read(mesh.polygons,'loop_total'),axis=0)
        # Very long walls and bridges use a metre-based planar projection.
        large = np.maximum.reduceat(packed.max(axis=1),read(mesh.polygons,'loop_start')) >= 31.99
        packed[np.repeat(large,read(mesh.polygons,'loop_total'))] = -1
        coords[:] = np.rint(packed*1024).astype('<i2')
        assert np.all((raw[atlas]>=0) & (raw[atlas]<=1)), name
        coords[atlas] = np.rint(raw[atlas]*32767).astype('<i2')
    else:
        coords[:] = -1024
    # Split only where a corner changes material or texture coordinates.
    tags = ((vertices.astype(np.int64)*len(colors)+slots)<<32) | coords.view('<u4').ravel()
    _, keep, reverse = np.unique(tags, return_index=True,return_inverse=True)
    source = reverse.ravel()[read(triangles,'loops',3)]
    glazing = codes[surfaces[read(triangles,'polygon_index')]] == NAMES.index('glazing')
    for pane,ids,cell in cells(name,source,xyz[vertices[keep]],glazing):
        chosen, tri = np.unique(ids,return_inverse=True)
        rows = keep[chosen]
        pts = (xyz[vertices[rows]][:,[0,2,1]]*[1000,1000,-1000]).round().astype('<i4')
        rgba = colors[slots[rows]]
        which = codes[slots[rows]]
        # The non-emissive RGB paint for a dark pane should not be overwritten
        # by the neutral emission socket in the Blender shader.
        rgba[which==NAMES.index('window')] = [39,60,78,0]
        if obj.get('surface')=='asphalt':
            rgba[:,:3] = [78,82,86]
        if obj.get('surface') in ('Lawn west','Lawn east','Island green','yard'):
            rgba[:,:3] = [94,123,66]
        desc = dict(name=name,kind=0,surface=obj.get('surface',''),street=1,glass=pane,baked=shade is not None)
        if cell is None:
            write_batch(dst,desc,pts,rgba,coords[rows],which,tri,shade[rows] if shade is not None else None)
        else:
            # Equally shaded static geometry in a cell shares one draw call.
            assert not (pane or desc['surface'] or desc['baked'])
            role = 'Riverside' if name.startswith('Riverside |') else 'City'
            parts = chunks.setdefault((role,cell),[])
            offset = sum(len(part[0]) for part in parts)
            parts.append((pts,rgba,coords[rows],which,tri.ravel()+offset))


def thumbnail(path, size):
    cmd=['ffmpeg','-v','error','-nostdin','-i',str(path),'-vf',f'scale={size}:{size}:flags=lanczos',
         '-frames:v','1','-q:v','3','-pix_fmt','yuvj444p','-c:v','mjpeg','-f','image2pipe','pipe:1']
    return base64.b64encode(subprocess.check_output(cmd)).decode()


def export_city(scene, folder):
    graph = bpy.context.evaluated_depsgraph_get()
    static = ('01 ', '02 ', '02b ', '06 ', 'Silverville | Architecture','Riverside | ',
              'Avenues •', 'Island •','Silver Creek | Regional rail','Silverville | Silver Creek crossings',
              'East bank •','Banks •','Quayside /','Water table |','Ironmongery /')
    with gzip.GzipFile(filename=folder/'district.gz',mode='wb',compresslevel=5,mtime=0) as out:
        chunks = {}
        for group in scene.collection.children:
            if not group.name.startswith(static):
                continue
            baked = {}
            if group.name.startswith('Quayside /'):
                print('Lighting',group.name,flush=True)
                baked = bake_frontage(group)
            for obj in group.objects:
                if obj.get('skip_web') or obj.get('rotor') or obj.hide_render:
                    continue
                key = ('Quay / ' if group.name.startswith('Quayside /') else '')+obj.name
                if obj.type=='FONT':
                    obj.data.bevel_depth=0
                    obj.data.extrude=0
                    obj.data.resolution_u=3
                    bpy.context.view_layer.update()
                    evaluated=obj.evaluated_get(graph)
                    pack_layer(out,chunks,obj,evaluated.to_mesh(),key)
                    evaluated.to_mesh_clear()
                elif obj.type=='MESH':
                    pack_layer(out,chunks,obj,obj.data,key,baked.get(obj.name))
        for (role,cell), parts in chunks.items():
            desc = dict(name=f'{role} | {cell}',kind=0,surface='',street=1,glass=False,baked=False)
            write_batch(out,desc,*(np.concatenate(a) for a in zip(*parts)))
    print('Static surfaces', (folder/'district.gz').stat().st_size,flush=True)
    # Store the physical lamps, not screen-space dots. The viewer rasterises
    # their contribution to the pavement once, on load.
    lights=[[round(o.location.x,3),round(-o.location.y,3),round(o.location.z,2),
             round(o.data.energy,1)] for o in scene.objects
            if o.type=='LIGHT' and o.data.type=='POINT' and o.location.z<7]
    hedges=[[round(o.location.x,3),round(o.location.z,3),round(-o.location.y,3),
             round(o.scale.y,2),round(o.scale.z,2),round(o.rotation_euler.z,3)]
            for o in scene.collection.children['Street planting'].objects if o.type=='MESH']
    tiles={}
    for spec in FINISHES.values():
        image = spec.image
        if image in tiles:
            continue
        paths = [PBR/'streets'/f'{image}_{k}.jpg' for k in ('color','normal','roughness')]
        if image=='leafy_grass':
            paths=[PBR/f'leafy_grass_{s}_1k.jpg' for s in ('diff','nor_gl','rough')]
        tiles[image]=[thumbnail(p,512 if i<2 else 256) for i,p in enumerate(paths)]
    params = {k:asdict(v) for k,v in FINISHES.items()}
    data=dict(names=NAMES,tiles=tiles,params=params,lights=lights,hedges=hedges)
    payload=json.dumps(data, separators=(',',':')).encode()
    (folder/'surfaces.gz').write_bytes(gzip.compress(payload,compresslevel=6,mtime=0))
    print('Web surfaces',len(tiles),'tiles',len(lights),'lights',len(hedges),'hedge sections')
