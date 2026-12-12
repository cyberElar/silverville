"""A compact shared geometry payload. No web requests needed to play."""
import gzip,json,struct
import bpy,numpy as np
from mathutils import Matrix

def palette(obj,material):
    color=list(material.diffuse_color[:3])
    strength=0
    if material.use_nodes:
        p=material.node_tree.nodes.get('Principled BSDF')
        if p:
            strength=p.inputs['Emission Strength'].default_value
            if strength>.01:
                rgb=p.inputs['Emission Color'].default_value[:3]
                color=list(rgb)
    if obj.get('surface') in ('Lawn west','Lawn east','Island green'):color=[.185,.304,.098]
    if obj.get('surface')=='asphalt':color=[.108,.12,.135]
    return [*(min(255,round(v**(1/2.2)*255)) for v in color),min(255,round(60*strength))]

def bake(path,scene,library):
    static=[(o.name,o)for o in scene.objects if o.type=='MESH' and not o.get('skip_web') and not o.get('rotor')]
    actors=[(name,list(coll.objects)[0]) for name,coll in library.items()]
    spin=[(o.name,o) for o in scene.objects if o.get('rotor')]
    count=0
    with gzip.open(path,'wb',compresslevel=4) as dest:
        for role,container in enumerate((static,actors,spin)):
            for name,obj in container:
                mesh=obj.data
                mesh.calc_loop_triangles()
                if not mesh.loop_triangles:continue
                pos=np.empty((len(mesh.vertices),3),np.float32)
                mesh.vertices.foreach_get('co',pos.ravel())
                if role==0:
                    m=np.array(obj.matrix_world)
                    pos=pos@m[:3,:3].T+m[:3,3]
                colors=np.array([palette(obj,m) for m in mesh.materials],np.uint8)
                indices=np.empty(len(mesh.polygons),np.int32)
                mesh.polygons.foreach_get('material_index',indices)
                faces=np.empty((len(mesh.loop_triangles),3),np.int32)
                mesh.loop_triangles.foreach_get('vertices',faces.ravel())
                pidx=np.empty(len(faces),np.int32)
                mesh.loop_triangles.foreach_get('polygon_index',pidx)
                # Split on material boundaries, preserve even narrow lit panes.
                mat=indices[pidx]
                tags=(faces.astype(np.int64)*len(colors)+mat[:,None]).ravel()
                unique,reverse=np.unique(tags,return_inverse=True)
                pts=(pos[unique//len(colors)][:,[0,2,1]]*[1000,1000,-1000]).round().astype('<i4')
                rgba=colors[unique%len(colors)]
                desc={'name':name,'kind':role,'surface':obj.get('surface','')}
                if role==2:
                    xyz=obj.matrix_world.translation
                    desc.update(x=xyz.x,y=xyz.z,z=-xyz.y,heading=obj.parent.rotation_euler.z,k=obj.parent.scale.x)
                lab=json.dumps(desc,separators=(',',':'),ensure_ascii=False).encode('utf8')
                lab+=b' '*(-len(lab)%4)
                dest.write(struct.pack('<III',len(lab),len(pts),len(faces)))
                dest.write(lab);dest.write(pts.tobytes());dest.write(rgba.tobytes())
                dest.write(reverse.astype('<u4').tobytes())
                count+=len(faces)
    print('LIVE export:',len(static),'layers',len(actors),'actor meshes',count,'triangles',path.stat().st_size,'bytes',flush=True)
