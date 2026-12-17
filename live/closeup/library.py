"""Normalise glTF assets once. The city builder reads the packed prototype meshes."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fetch import check, DEST, MODELS

PACK = DEST/'library.blend'
# Physical heights for people and lengths for vehicles. All face +X.
DIMENSIONS={
    'man-in-raincoat':1.80, 'woman-in-casual-clothes':1.67,
    'young-man-in-leather-jacket':1.76, 'realistic-young-woman-in-hoodie':1.69,
    'korean-man-in-casual-clothes':1.78, 'man-in-casual-clothes':1.75,
    'tourist-with-camera':1.73, 'man-drinking-coffee':1.79, 'woman-in-raincoat':1.66,
    'woman-with-shopping-bags':1.72, 'man-sitting-on-chair':1.354,
    'old-man-sitting-on-bench':1.325, 'hiker-with-backpack':1.83,
    'walking-pedestrian-man':1.82, 'electric-taxi-car':4.35,'city-transit-bus':10.15
}


def emission(material, power):
    tree=material.node_tree
    p=next((n for n in tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not p:
        return
    for channel, value in [('Emission Color',(1.,.51,.189,1.)),('Emission Strength',power)]:
        for link in list(p.inputs[channel].links):
            tree.links.remove(link)
        p.inputs[channel].default_value=value


def build():
    assert bpy.app.background
    check()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name,item in MODELS.items():
        single=item['source']=='Mint'
        src=DEST/name/(name+('.glb' if single else '.gltf'))
        prior=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(src),import_shading='NORMALS')
        parts=[o for o in bpy.data.objects if o not in prior and o.type=='MESH']
        assert parts and (not single or len(parts)==1)
        for ob in parts:
            key=name if single else ob.name
            mesh=ob.data
            mesh.name='Asset / '+key
            mesh['origin']=item['url']
            if single:
                scale=DIMENSIONS[name]/max(ob.dimensions)
                matrix=Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Scale(scale,4)@ob.matrix_world
                if name=='city-transit-bus':
                    matrix=Matrix.Diagonal((1,.80,.842,1))@matrix
                if name=='electric-taxi-car':
                    matrix=Matrix.Diagonal((1,.90,.96,1))@matrix
                mesh.transform(matrix)
                z=min(v.co.z for v in mesh.vertices)
                mesh.transform(Matrix.Translation((0,0,-z)))
                for m in mesh.materials:
                    m.name='Portrait / '+name
                for p in mesh.polygons:
                    p.use_smooth=True
            elif name.startswith('street_lamp'):
                for m in mesh.materials:
                    if m.name.endswith('_glass'):
                        emission(m,3.65)
                    if m.name.endswith('_bulb'):
                        emission(m,7.2)
            if not single and name!='metal_trash_can':
                # Preserve the assembled kit transforms including the backrest rake.
                mesh.transform(ob.matrix_world)
            elif name=='metal_trash_can' and not key.endswith('lid'):
                mesh.transform(ob.matrix_world)
            ob.parent=None
            ob.matrix_world=Matrix.Identity(4)
            ob.name=key
            mesh.update()
    for im in bpy.data.images:
        if im.source!='FILE':
            continue
        if not im.packed_file:
            im.pack()
        if not im.packed_file:
            raise ValueError(im.name)
        im.filepath='//'+im.name
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(PACK),compress=True)


def load():
    with bpy.data.libraries.load(str(PACK),link=False) as (src,dst):
        dst.meshes=[k for k in src.meshes if k.startswith('Asset / ')]
    data={m.name[8:]:m for m in dst.meshes}
    assert set(DIMENSIONS).issubset(data)
    return data


if __name__=='__main__':
    build()
