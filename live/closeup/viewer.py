"""Build portable WebGL street props from the same Blender collections as the stills."""
from pathlib import Path
import gzip
import json
import math
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'live/closeup'),str(ROOT/'live'),str(ROOT/'blender')]
from street_export import export_city, read
from riverfront.farms import FARM_PREFIX

scene=bpy.context.scene
assert scene.name=='01 • Silverville | Floodplain'
out=ROOT/'assets/closeup'
image_cache={}


def diffuse(material):
    """Use the original glTF colour map, sampled at mesh vertices."""
    if not material or not material.node_tree:
        return None
    p=next((n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not p or not p.inputs['Base Color'].is_linked:
        return None
    node=p.inputs['Base Color'].links[0].from_node
    if node.type!='TEX_IMAGE' or not node.image:
        return None
    image=node.image
    if image.name not in image_cache:
        width,height=image.size
        buf=np.empty(len(image.pixels),np.float32)
        image.pixels.foreach_get(buf)
        image_cache[image.name]=buf.reshape(height,width,-1)[::max(1,height//384),::max(1,width//384),:3].copy()
    return image_cache[image.name]


def colours(mesh):
    slots=read(mesh.polygons,'material_index')
    out=np.zeros((len(mesh.vertices),4),np.float32)
    verts=read(mesh.loops,'vertex_index')
    mats=np.repeat(slots,read(mesh.polygons,'loop_total'))
    if mesh.uv_layers.active:
        uv=read(mesh.uv_layers.active.uv,'vector',2,np.float32)%1.
    for j,material in enumerate(mesh.materials):
        keep=mats==j
        if not keep.any():
            continue
        rgb=np.array(material.diffuse_color[:3])
        image=diffuse(material)
        if image is not None and mesh.uv_layers.active:
            sample=uv[keep]
            w,h=image.shape[1],image.shape[0]
            rgb=image[(sample[:,1]*h).astype(int)%h,(sample[:,0]*w).astype(int)%w]
        p=next((n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if material.node_tree else None
        luminous=p.inputs['Emission Strength'].default_value if p else 0
        if luminous>.1:
            rgb=p.inputs['Emission Color'].default_value[:3]
        out[verts[keep],:3]=rgb
        out[verts[keep],3]=min(1.,luminous*.29)
    return out


def primitive(mesh,mat):
    mesh.calc_loop_triangles()
    tri=read(mesh.loop_triangles,'vertices',3)
    if not len(tri):
        return None
    if any(ma.name.endswith('Stop screen') for ma in mesh.materials):
        tags=read(mesh.polygons,'material_index')
        ignore=np.array([ma.name.endswith('Stop screen') for ma in mesh.materials])[tags]
        tri=tri[~ignore[read(mesh.loop_triangles,'polygon_index')]]
    xyz=read(mesh.vertices,'co',3,np.float32)
    world=np.array(mat)
    pts=xyz@world[:3,:3].T+world[:3,3]
    return pts,colours(mesh),tri


def pieces(group,mat=Matrix.Identity(4)):
    for obj in group.objects:
        # matrix_basis works even for prototype objects outside the scene.
        wrld=mat@obj.matrix_basis
        if obj.instance_collection:
            yield from pieces(obj.instance_collection,wrld)
        elif obj.type=='MESH':
            layer=primitive(obj.data,wrld)
            if layer is not None:
                yield layer
        elif obj.type=='FONT':
            # Convert the static lettering in an evaluated temporary copy.
            tmp=obj.copy()
            tmp.data=obj.data.copy()
            tmp.data.bevel_depth=tmp.data.extrude=0
            tmp.data.resolution_u=3
            scene.collection.objects.link(tmp)
            graph=bpy.context.evaluated_depsgraph_get()
            res=tmp.evaluated_get(graph)
            layer=primitive(res.to_mesh(),wrld)
            res.to_mesh_clear()
            scene.collection.objects.unlink(tmp)
            if layer is not None:
                yield layer


def simplify(vs,cs,tri,tolerance):
    # Snap tiny facets for the viewer only. Blender keeps the complete hardware.
    cell=np.rint(vs/tolerance).astype(np.int32)
    _,inv=np.unique(cell,axis=0,return_inverse=True)
    inv=inv.ravel()
    count=np.bincount(inv)
    def mean(values):
        return np.stack([np.bincount(inv,weights=q)/count for q in values.T],axis=1)
    faces=inv[tri]
    i,j,k=faces.T
    faces=faces[(i!=j)&(i!=k)&(k!=j)]
    return mean(vs),mean(cs),faces


def write_parts(path):
    groups={}
    for parent in scene.collection.children:
        if not parent.name.startswith('Close-up |'):
            continue
        for obj in parent.objects:
            proto=obj.instance_collection
            if not proto or obj.name.startswith(('weed_plant','flower_gazania')):
                continue
            x,y,z=obj.location
            groups.setdefault(proto,[]).append([round(x,4),round(z,4),round(-y,4),
                                            round(obj.rotation_euler.z,4),round(obj.scale.x,4)])
    with gzip.GzipFile(filename=path,mode='wb',compresslevel=6,mtime=0) as fp:
        for group,poses in sorted(groups.items(),key=lambda row:row[0].name):
            pos=[];col=[];tri=[]
            norm=0
            for p,c,t in pieces(group):
                pos.append(p);col.append(c);tri.append(t+norm)
                norm+=len(p)
            name=group.name.split(' / ')[-1]
            q=.003
            if name in ('Terrace setting','Latte','Breakfast plate','Reading stack'):
                q=.001
            elif name in ('Philodendron','Bibliography'):
                q=.011
            elif name.startswith(('street_lamp','Hydrant','Faded','Shelter','industrial_wall')):
                q=.006
            vs,cs,ix=simplify(np.concatenate(pos),np.concatenate(col),np.concatenate(tri),q)
            assert len(vs)<65536 and ix.min()>=0 and ix.max()<len(vs)
            xyz=np.rint(vs[:,[0,2,1]]*[2500,2500,-2500])
            assert np.max(abs(xyz))<32767
            rgba=np.clip(cs,0,1)
            rgba[:,:3]=rgba[:,:3]**(1/2.2)
            extent=max(np.ptp(vs,axis=0))
            radius=max(12,min(200,extent*30))
            if name.startswith('Shelter'):
                radius=340
            if name=='Sorting station':
                radius=54
            desc=json.dumps(dict(name=name,poses=poses,range=round(radius,1)),separators=(',',':')).encode()
            desc+=b' '*(-len(desc)%4)
            fp.write(struct.pack('<III',len(desc),len(vs),ix.size))
            fp.write(desc)
            fp.write(xyz.astype('<i2').tobytes())
            fp.write(np.rint(rgba*255).astype(np.uint8).tobytes())
            fp.write(ix.astype('<u2').tobytes())
            print('Props',name,len(poses),len(ix),flush=True)
    print('Props file',len(groups),path.stat().st_size,flush=True)


def wetlands():
    """Transfer original lowland pools and hedgerows without duplicating dense foliage."""
    plain=scene.collection.children['Floodplain | meadow, oxbows and fields']
    trees=[]
    pools=[]
    for obj in plain.objects:
        mesh=obj.data
        coords=read(mesh.vertices,'co',3,np.float32)
        idx=read(mesh.polygons,'material_index')
        names=[mat.name.split(' / ')[-1] for mat in mesh.materials]
        starts=read(mesh.polygons,'loop_start')
        verts=read(mesh.loops,'vertex_index')
        counts=read(mesh.polygons,'loop_total')
        for i,name in enumerate(names):
            if name=='water':
                for start in starts[(idx==i)&(counts==4)]:
                    pts=coords[verts[start:start+4],:2]
                    pools.append([round(float(v),2)for v in pts.ravel()])
            if name=='poplar trunk':
                faces=np.flatnonzero((idx==i)&(counts==5))
                for j in faces:
                    if mesh.polygons[j].normal.z>-.91:
                        continue
                    pts=coords[verts[starts[j]:starts[j]+5]]
                    p=pts.mean(axis=0)
                    h=np.linalg.norm(pts[0]-p)/.023
                    trees.append([round(float(v),2) for v in (p[0],p[2],-p[1],h)])
    assert len(pools)==24*32
    # Studio replaces Live's static meshes with district.gz. Carry the two
    # farm meshes with the landscape, outside the building face/use table.
    farms=[]
    for group in scene.collection.children:
        if group.name.startswith(FARM_PREFIX):
            for obj in group.objects:
                xyz,rgba,tri=primitive(obj.data,obj.matrix_world)
                mm=np.rint(xyz[:,[0,2,1]]*[1000,1000,-1000]).astype(np.int32)
                rgb=np.rint(rgba[:,:3]**(1/2.2)*255).astype(np.uint8)
                farms.append(dict(name=obj.name,positions=mm.ravel().tolist(),
                                  colors=rgb.ravel().tolist(),indices=tri.ravel().tolist()))
    data=json.dumps(dict(trees=trees,pools=pools,farms=farms),separators=(',',':')).encode()
    (out/'wetlands.gz').write_bytes(gzip.compress(data,mtime=0))
    print(len(trees),'buffer trees,',len(pools)//32,'pools')


if '--wetlands' not in sys.argv:
    if '--parts' not in sys.argv:
        export_city(scene,out)
    write_parts(out/'items.gz')
wetlands()
