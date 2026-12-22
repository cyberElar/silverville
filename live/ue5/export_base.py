"""Background-only, read-only-source export for the riverfront Silverville Closeup."""
from collections import defaultdict
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from gltf import Module, I, clean, sha, transformed, unit, write_json
from materials import Materials

ROOT=HERE.parents[1]
OUT=ROOT/'output/UE5/Base'
SOURCE=ROOT/'output/models/Silverville-Closeup.blend'
SOURCE_HASH=(HERE/'closeup.sha256').read_text(encoding='ascii').strip()
SCENE='01 • Silverville | Floodplain'
SURFACE='Silverville surface'


def read(items,field,n=1,dtype=np.int32):
    raw=np.empty(len(items)*n,dtype)
    items.foreach_get(field,raw)
    return raw if n==1 else raw.reshape(-1,n)


def translation(v):
    m=I.copy()
    m[:3,3]=v
    return m


def perpendicular(normals):
    axis=np.zeros_like(normals)
    axis[np.arange(len(normals)),np.argmin(np.abs(normals),axis=1)]=1.
    return unit(np.cross(axis,normals))


def streams(obj,graph,matrix,*,tile=0):
    """Return material-separated streams from evaluated geometry.

    Atomic units of partition are polygons, including their complete triangles.
    Do not clip them to tiles or round their coordinates at tile boundaries.
    """
    evaluated=obj.evaluated_get(graph)
    mesh=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=graph)
    try:
        mesh.calc_loop_triangles()
        if not mesh.loop_triangles:
            return
        layer=mesh.uv_layers.get(SURFACE) or mesh.uv_layers.active
        normals=read(mesh.corner_normals,'vector',3,np.float32)
        loops=mesh.loops
        vertex=read(loops,'vertex_index')
        attributes=np.zeros((len(loops),12),np.float32)
        vertices=read(mesh.vertices,'co',3,np.float32)
        xyz=transformed(vertices,matrix)
        attributes[:,:3]=xyz[vertex]
        linear=matrix[:3,:3]
        inverse=np.linalg.inv(linear)
        flipped=np.linalg.det(linear)<0
        if len(normals)==len(loops):
            normals=unit(normals@inverse)
        else:
            normals=unit(np.repeat(read(mesh.polygons,'normal',3,np.float32)@inverse,
                                   read(mesh.polygons,'loop_total'),axis=0))
        bad=np.linalg.norm(normals,axis=1)<.01
        normals[bad]=(0,0,1)
        attributes[:,3:6]=normals
        if layer is not None:
            uv=read(layer.uv,'vector',2,np.float32)
            attributes[:,6]=uv[:,0]
            attributes[:,7]=1.-uv[:,1]
            try:
                mesh.calc_tangents(uvmap=layer.name)
                tan=read(mesh.loops,'tangent',3,np.float32)@linear.T
                handed=read(mesh.loops,'bitangent_sign',dtype=np.float32)
                # Invert V for glTF. Mirrored transforms reverse handedness again.
                attributes[:,11]=np.where(handed<0,1,-1)*(-1 if flipped else 1)
                tan-=np.einsum('ij,ij->i',tan,normals)[:,None]*normals
                bad=(np.linalg.norm(tan,axis=1)<1e-6)|(~np.isfinite(tan).all(axis=1))
                tan[bad]=perpendicular(normals[bad])
                attributes[:,8:11]=unit(tan)
            except RuntimeError as exc:
                # Text ngons without tangent support use their local face basis.
                print('Tangent fallback',obj.name,str(exc)[:130],flush=True)
                attributes[:,8:11]=perpendicular(normals)
                attributes[:,11]=1.
        faces=read(mesh.loop_triangles,'loops',3)
        if flipped:
            faces=faces[:,[0,2,1]]
        source=read(mesh.loop_triangles,'polygon_index')
        slots=read(mesh.polygons,'material_index')
        keys=slots[source].astype(np.int64)
        if tile:
            # Group by original polygon, not loop triangle. Sign offset keeps
            # names and keys stable around zero in the legacy world.
            centers=transformed(read(mesh.polygons,'center',3,np.float32),matrix)
            address=np.floor(centers[:,:2]/tile).astype(np.int64)
            assert abs(address).max()<250 and keys.max()<65536
            codes=(address[:,0]+256)*512+(address[:,1]+256)
            keys+=codes[source]*65536
        order=np.argsort(keys,kind='stable')
        ordered=keys[order]
        starts=np.r_[0,np.flatnonzero(np.diff(ordered))+1,len(order)]
        for a,b in zip(starts[:-1],starts[1:]):
            code,slot=divmod(int(ordered[a]),65536)
            cell=(code//512-256,code%512-256) if tile else None
            ma=evaluated.material_slots[slot].material if evaluated.material_slots else None
            row=attributes[faces[order[a:b]].ravel()]
            yield cell,(obj.name,ma,layer is not None,row)
    finally:
        evaluated.to_mesh_clear()


def tag(x):
    return ('p' if x>=0 else 'm')+f'{abs(x):02d}'


def vec(v):
    return [float(x) for x in v]


class Export:
    def __init__(self,scene):
        self.scene=scene
        self.modules=[]
        self.mats=Materials(OUT)
        self.static=set()
        self.visited=set()
        self.groups=sorted(list(scene.collection.children),key=lambda c:c.name)
        self.omitted={}
        self.lighting=[]
        self.markers=[]
        self.library=set()
        self.cameras=[]
        # All changes are confined to this one background process. No .blend
        # file is saved. Use render visibility, including real trees and bevels.
        self.stage=bpy.data.collections.new('_Static_Export_Evaluation')
        scene.collection.children.link(self.stage)
        self.prepared=set()
        for group in self.groups:
            if group.hide_render or group.name.startswith(('Movement •','Water trail •')):
                self.omitted[group.name]=len(group.objects)
                continue
            group.hide_viewport=False
            for obj in group.objects:
                if obj.hide_render:
                    self.omitted[obj.name]=1
                    continue
                if obj.type in ('MESH','FONT','EMPTY'):
                    self.static.add(obj.name)
                if obj.instance_collection:
                    self.link(obj.instance_collection)
                self.prepare(obj)
        scene.frame_set(121)
        bpy.context.view_layer.update()
        self.graph=bpy.context.evaluated_depsgraph_get()
        for obj in sorted(scene.objects,key=lambda o:o.name):
            if obj.type=='CAMERA':
                self.cameras.append(dict(name=obj.name,worldBlenderM=np.array(obj.matrix_world).tolist(),
                                    lensMM=obj.data.lens,sensorMM=obj.data.sensor_width))
            if obj.type=='LIGHT' and not obj.hide_render:
                self.lighting.append(dict(name=obj.name,kind=obj.data.type,energy=obj.data.energy,
                                      linearRGB=vec(obj.data.color),matrixBlenderM=np.array(obj.matrix_world).tolist(),
                                      radiusM=getattr(obj.data,'shadow_soft_size',None)))
        for marker in sorted(scene.timeline_markers,key=lambda m:m.frame):
            if marker.camera:
                self.markers.append(dict(frame=marker.frame,camera=marker.camera.name))

    def prepare(self,obj):
        if obj.name in self.prepared:
            return
        self.prepared.add(obj.name)
        obj.hide_viewport=False
        for mod in obj.modifiers:
            mod.show_viewport=mod.show_render
        if obj.type=='MESH' and obj.data.uv_layers:
            # MikkTSpace in Blender accepts only triangles and quads.
            # Triangulate only n-gons after the render-only bevels. Put this
            # on the temporary in-memory stack, never on the saved file.
            mod=obj.modifiers.new('glTF tangent preparation','TRIANGULATE')
            mod.min_vertices=5
            mod.keep_custom_normals=True

    def link(self,proto):
        if proto.name in self.library:
            return
        self.library.add(proto.name)
        for ob in proto.objects:
            if ob.hide_render:
                continue
            if ob.instance_collection:
                self.link(ob.instance_collection)
            elif ob.type in ('MESH','FONT') and ob.name not in self.stage.objects:
                self.stage.objects.link(ob)
                self.prepare(ob)

    def select(self,prefixes):
        return [ob for c in self.groups if c.name.startswith(prefixes)
                for ob in c.objects if ob.name in self.static]

    def module(self,key,role):
        return Module(OUT,key,role,self.mats)

    def finish(self,module):
        report=module.write()
        if report:
            self.modules.append(report)

    def single(self,key,role,objects):
        module=self.module(key,role)
        for ob in objects:
            self.visited.add(ob.name)
            transform=np.array(ob.matrix_world)
            parts=[p for _,p in streams(ob,self.graph,I)]
            mesh=module.mesh(ob.name,parts)
            module.add(mesh,ob.name,transform)
        self.finish(module)

    def batch(self,key,role,objects,tile=0):
        # The source has large batches of unconnected buildings. Separate
        # these by spatial cell. Each node retains its offset in world metres.
        cells=defaultdict(list)
        for ob in objects:
            self.visited.add(ob.name)
            for cell,part in streams(ob,self.graph,np.asarray(ob.matrix_world),tile=tile):
                cells[cell].append(part)
        for cell,parts in sorted(cells.items()):
            name=key if not tile else key+'_'+tag(cell[0])+'_'+tag(cell[1])
            module=self.module(name,role)
            if tile:
                anchor=np.array([(cell[0]+.5)*tile,(cell[1]+.5)*tile,0.])
                for _,_,_,row in parts:
                    row[:,:3]-=anchor
            else:
                anchor=np.zeros(3)
            mesh=module.mesh(name,parts)
            module.add(mesh,name,translation(anchor))
            self.finish(module)

    def instanced(self,key,role,objects):
        module=self.module(key,role)
        by_type=defaultdict(list)
        for ob in objects:
            self.visited.add(ob.name)
            proto=ob.instance_collection
            by_type[proto.name if proto else ob.data.name].append(ob)
        for name,items in sorted(by_type.items()):
            sample=items[0]
            if sample.instance_collection:
                parts=list(self.flatten(sample.instance_collection,I))
            else:
                parts=[p for _,p in streams(sample,self.graph,I)]
            mesh=module.mesh(name,parts)
            assert mesh is not None, name
            for obj in items:
                module.add(mesh,obj.name,np.array(obj.matrix_world))
        self.finish(module)

    def flatten(self,proto,base):
        base=base@translation(-np.asarray(proto.instance_offset))
        assert not proto.children
        for child in proto.objects:
            if child.hide_render:
                continue
            tr=base@np.array(child.matrix_world)
            if child.instance_collection:
                yield from self.flatten(child.instance_collection,tr)
            else:
                assert child.type in ('MESH','FONT')
                yield from (part for _,part in streams(child,self.graph,tr))

    def run(self):
        land=self.select('02   Land')
        self.single('Ground','ground',[o for o in land if o.name in ('Lawn west','Lawn east','Island green','yard')])
        self.single('Water','water',[o for o in land if o.name=='Running water']+self.select('Plain |'))
        self.single('Streets','roads',[o for o in land if o.name in ('asphalt','pavement','kerb','promenade','plaza')])
        self.single('Riverbanks','riverbanks',self.select(('Banks •','02b  ','Water table |')))
        self.single('Crossings','connections',self.select(('Silverville | Silver Creek crossings','Silver Creek | Regional rail')))
        self.single('Parks','parks',self.select(('Island •','East bank •')))
        self.batch('Avenues','avenues',self.select('Avenues •'),768)
        self.batch('Houses','residential',self.select('Riverside |'),384)
        self.batch('City','commercial',self.select('Silverville | Architecture'),512)
        for ob in self.select('01   Landmarks'):
            if not ob.get('rotor'):
                self.single('Landmark_'+clean(ob.name),'landmarks',[ob])
        self.single('Turbines','rotors',[o for o in self.select('01   Landmarks') if o.get('rotor')])
        for c in self.groups:
            if c.name.startswith('Quayside / '):
                name=c.name.split(' / ')[1]
                obs=self.select((c.name,'Ironmongery / '+name))
                self.batch('Shop_'+clean(name),'shopfronts',obs)
        self.instanced('Fixtures','furniture',self.select(('Close-up | Avenues','Close-up | Playing fields')))
        self.instanced('Transit','shelters',self.select('Close-up | Public transport'))
        self.instanced('Visitors','visitors',self.select(('Close-up | Waiting passengers','Close-up | Riverside visitors')))
        self.instanced('Park_Furniture','park_fixtures',[o for o in self.select('Close-up | Riverside')
                           if o.users_collection[0].name=='Close-up | Riverside'])
        self.instanced('Displays','displays',self.select('Close-up | Shopfronts'))
        self.instanced('Hedges','greenery',self.select('Street planting'))
        self.instanced('Trees','woodland',self.select('Silverville | Woodland'))
        self.single('Habitat','habitat',self.select('Silverville | Riparian'))
        # F1/F2 are numbered city sites. Keep both nodes available without
        # loading the optional distant plain, and never repeat them there.
        farms=self.select('Floodplain | Upstream farm ')
        self.single('Farms','farms',farms)
        self.batch('Plain','hinterland',[o for o in self.select('Floodplain |') if o not in farms],4096)
        assert self.static==self.visited, self.static-self.visited
        assert len(set(m['module'] for m in self.modules))==len(self.modules)
        write_json(OUT/'lights.json',self.lighting)
        write_json(OUT/'cameras.json',dict(cameras=self.cameras,markers=self.markers),pretty=True)
        used=sorted({texture for m in self.modules for texture in m['textures']})
        textures=[dict(file=f,size=(OUT/f).stat().st_size,sha256=sha(OUT/f))for f in used]
        combined={k:sum(m[k]for m in self.modules)for k in ('meshes','nodes','primitives','storedTriangles',
                  'placedTriangles','droppedDegenerates','bytes')}
        combined.update(textureBytes=sum(t['size']for t in textures),materials=len({m['name']
            for r in self.modules for m in json.loads((OUT/r['file']).read_text(encoding='utf8'))['materials']}))
        report=dict(schema=1,source='output/models/'+SOURCE.name,sourceSHA256=SOURCE_HASH,
                    scene=SCENE,layout='legacy-closeup-348',revision='riverfront',frame=self.scene.frame_current,
                    basis='Blender metres East North Up -> glTF metres East Up South (x,z,-y)',
                    worldOriginBlenderM=[0,0,0],coveredSourceObjects=len(self.visited),
                    omitted=self.omitted,lights=len(self.lighting),cameras=len(self.cameras),
                    modules=self.modules,textures=textures,totals=combined)
        write_json(OUT/'manifest.json',report,pretty=True)
        print('Complete',len(self.modules),'tiles',len(textures),'maps',combined,flush=True)


if __name__=='__main__':
    assert bpy.app.background and bpy.context.scene.name==SCENE
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    assert sha(SOURCE)==SOURCE_HASH, 'Closeup changed, confirm the input before rebuilding'
    OUT.mkdir(parents=True,exist_ok=True)
    Export(bpy.context.scene).run()
    assert sha(SOURCE)==SOURCE_HASH
