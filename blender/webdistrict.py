"""Bake the city outside the teaching model into indexed, quantized scenery."""
import bpy, numpy as np, gzip, struct
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'assets'/'metro.bin.gz'
parts=[]
for co in bpy.data.collections:
    if not co.name.startswith(('Northbank |','06   Basin','Silverville | Silver Creek Line')):continue
    for o in co.objects:
        mesh=o.data
        mesh.calc_loop_triangles()
        pos=np.empty((len(mesh.vertices),3),np.float32);mesh.vertices.foreach_get('co',pos.ravel())
        palette=[]
        for s in mesh.materials:
            p=s.node_tree.nodes.get('Principled BSDF')
            rgb=list(s.diffuse_color[:3])
            strength=p.inputs['Emission Strength'].default_value
            if s.name.startswith('Water'):rgb=[.026,.18,.21]
            palette.append([int(255*min(c,1)**(1/2.2)) for c in rgb]+[min(255,int(strength*80))])
        indices=np.empty(len(mesh.polygons),np.int32);mesh.polygons.foreach_get('material_index',indices)
        faces=np.empty((len(mesh.loop_triangles),3),np.int32);mesh.loop_triangles.foreach_get('vertices',faces.ravel())
        pidx=np.empty(len(faces),np.int32);mesh.loop_triangles.foreach_get('polygon_index',pidx)
        # Urban primitives never share vertices with primitives of another material.
        rgba=np.zeros((len(pos),4),dtype=np.uint8)
        rgb=np.array(palette,np.uint8)[indices[pidx]]
        for j in (0,1,2):rgba[faces[:,j]]=rgb
        pt=(pos[:,[0,2,1]]*[16,16,-16]).round().astype('<i2')
        parts.append((pt,rgba,faces.astype('<u4')))
with gzip.open(out,'wb',compresslevel=5) as f:
    for p,c,t in parts:
        f.write(struct.pack('<II',len(p),len(t)))
        f.write(p.tobytes());f.write(c.tobytes());f.write(t.tobytes())
print(len(parts),sum(len(t) for p,c,t in parts),'triangles',out.stat().st_size,'bytes')
print('Missing packed textures:',[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and im.filepath])

