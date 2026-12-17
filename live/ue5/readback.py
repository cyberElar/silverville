"""Import the actual delivered assets with Blender in an empty background process."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np

BASE=Path(__file__).resolve().parents[2]/'output/UE5/Base'


def load(name):
    return json.loads((BASE/name).read_text(encoding='utf-8'))


def check(entry,tiles):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    file=BASE/entry['file']
    state=bpy.ops.import_scene.gltf(filepath=str(file),merge_vertices=False,import_shading='NORMALS')
    assert 'FINISHED' in state
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    objects=[o for o in scene.objects if o.type=='MESH']
    meshes={ob.data for ob in objects}
    counts={mesh:len(mesh.loop_triangles)for mesh in meshes}
    n=sum(counts[obj.data]for obj in objects)
    assert len(objects)==entry['nodes'],(file.name,len(objects),entry['nodes'])
    assert len(meshes)==entry['meshes'],(file.name,len(meshes),entry['meshes'])
    assert n==entry['placedTriangles'],(file.name,n,entry['placedTriangles'])
    assert sum(counts.values())==entry['storedTriangles']
    assert all(i.has_data or i.packed_file or Path(bpy.path.abspath(i.filepath)).is_file()
               for i in bpy.data.images if i.source=='FILE')
    assert all(all(m.material for m in ob.material_slots)for ob in objects)
    expected=np.array([tiles[k]['aabb_blender_m']for k in entry['modules']])
    expected=np.stack((expected[:,0].min(axis=0),expected[:,1].max(axis=0)))
    lo=np.full(3,np.inf)
    hi=-lo
    groups={}
    for ob in objects:
        groups.setdefault(ob.data,[]).append(np.asarray(ob.matrix_world))
    for mesh,matrices in groups.items():
        values=np.empty(len(mesh.vertices)*3,np.float32)
        mesh.vertices.foreach_get('co',values)
        points=values.reshape(-1,3).astype(np.float64)
        trans=np.array(matrices)
        for j in range(0,len(trans),24):
            subset=trans[j:j+24]
            for dim in range(3):
                v=np.einsum('vi,ni->nv',points,subset[:,dim,:3])+subset[:,dim,3,None]
                lo[dim]=min(lo[dim],v.min())
                hi[dim]=max(hi[dim],v.max())
    actual=np.stack((lo,hi))
    error=np.max(np.abs(actual-expected))
    assert error<.002,(entry['file'],error,actual,expected)
    result=dict(file=file.name,objects=len(objects),meshes=len(meshes),triangles=n,materials=len(bpy.data.materials),
                images=len(bpy.data.images),boundsBlenderM=actual.tolist(),maxBoundsErrorM=float(error))
    print('READBACK',result,flush=True)
    return result


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError('Use background --factory-startup without loading a project')
    layers=load('layers.json')
    tiles=load('validation.json')['tiles']
    demo=layers['example']
    obj=tiles[demo['replaces']]
    sample=dict(file=demo['file'],nodes=obj['nodes'],meshes=obj['meshes'],storedTriangles=obj['unique_triangles'],
                placedTriangles=obj['instanced_triangles'],modules=[demo['replaces']])
    results=[check(entry,tiles)for entry in [sample,*layers['layers']]]
    report=dict(ok=True,reader='Blender '+bpy.app.version_string,engineTested=False,imports=results)
    (BASE/'readback.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
