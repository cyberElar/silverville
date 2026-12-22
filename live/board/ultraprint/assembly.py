"""Assemble the actual 3MF component arrays on an identically scaled ground print."""
from pathlib import Path
import json
import base64
import math
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/Silverville-Ultra-Print'
TMP=ROOT/'tmp/scratch/ultraprint'
KIT=json.loads((TMP/'view.json').read_text(encoding='utf8'))
PR=OUT/'Preview'
PR.mkdir(exist_ok=True)


def material(name,hexcolor):
    ma=bpy.data.materials.new(name)
    ma.use_nodes=True
    col=[int(hexcolor[k:k+2],16)/255 for k in (1,3,5)]
    rgba=tuple((t/12.92 if t<=.04045 else ((t+.055)/1.055)**2.4)for t in col)+(1.,)
    ma.diffuse_color=rgba
    bsdf=ma.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value=rgba
    bsdf.inputs['Roughness'].default_value=.63
    bsdf.inputs['Specular IOR Level'].default_value=.28
    return ma


def group(scene,title):
    layer=bpy.data.collections.new(title)
    scene.collection.children.link(layer)
    return layer


def part(row,colors,layer):
    code=row['id']
    coords=[];faces=[];slots=[];weights=[]
    for piece in KIT['meshes'][code]:
        offset=len(coords)
        v=np.frombuffer(base64.b64decode(piece['xyz']),dtype='<f4').reshape(-1,3)
        i=np.frombuffer(base64.b64decode(piece['tri']),dtype='<u2').reshape(-1,3)
        coords.extend(v)
        faces.extend((i.astype(np.int32)+offset).tolist())
        weights.extend([len(slots)]*len(i))
        slots.append(colors[piece['shade']])
    pos=np.array(coords,dtype=np.float64)
    w,d,h=row['dims']
    pos[:,0]-=w/2
    if row.get('arch'):
        pos[:,1],pos[:,2]=h/2-pos[:,2].copy(),pos[:,1].copy()
    else:pos[:,1]-=d/2
    m=bpy.data.meshes.new(code)
    m.from_pydata(pos.tolist(),[],faces)
    for ma in slots:m.materials.append(ma)
    m.polygons.foreach_set('material_index',weights)
    m.update()
    ob=bpy.data.objects.new(code+' • '+row['name'],m)
    layer.objects.link(ob)
    ob.location=(row['x']-380,285-row['y'],row['elevation'])
    ob.rotation_euler.z=row['angle']
    ob['part']=code
    ob['dimensions_mm']=row['dims']
    ob['units']=row['units']
    ob['plate']=row['plate']
    ob['members']=' '.join(row.get('members',[]))
    ob['placement']='mm • 760 × 570 • NW origin'
    return ob


def sheet(layer,name,x,y,z,w,d,h,material):
    m=bpy.data.meshes.new(name)
    m.from_pydata([(x+i*w/2,y+j*d/2,z+k*h) for k in (-1,0) for i,j in
                   ((-1,-1),(1,-1),(1,1),(-1,1))],[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),
                     (1,2,6,5),(2,3,7,6),(3,0,4,7)])
    m.materials.append(material);m.update()
    obj=bpy.data.objects.new(name,m)
    layer.objects.link(obj)
    return obj


def landscape(layer):
    base=material('Board / cut edges','#E6E3D7')
    surface=material('Bank artwork / 1:2000','#E8ECD8')
    plane=sheet(layer,'760 × 570 mm',0,0,-.002,760,570,4,base)
    plane.data.materials.append(surface)
    plane.data.polygons[1].material_index=1
    uv=plane.data.uv_layers.new(name='Paper')
    for loop in plane.data.loops:
        v=plane.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(v.x/760+.5,v.y/570+.5)
    nt=surface.node_tree
    tex=nt.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(TMP/'Terrain.png'))
    tex.image.pack()
    tex.image.filepath='//Surface.png'
    tex.extension='EXTEND'
    tex.location=(-385,240)
    nt.links.new(tex.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
    sheet(layer,'Board joint',0,0,-.0006,.27,570,.001,material('Joint','#748377'))
    table=sheet(layer,'Studio',0,0,-4.02,4400,4400,6,material('Studio grey','#B8C7C5'))
    table.hide_viewport=True


def camera(layer,key,eye,target,size):
    data=bpy.data.cameras.new(key)
    data.type='ORTHO'
    data.ortho_scale=size
    data.clip_end=6500
    obj=bpy.data.objects.new(key,data);layer.objects.link(obj)
    obj.location=eye
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj


def make():
    assert bpy.app.background and not bpy.data.filepath
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Silverville • 滨河街区 R2 • 1∶2000'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.001
    scene.unit_settings.length_unit='MILLIMETERS'
    scene.world=bpy.data.worlds.new('Studio')
    scene.world.color=(.62,.69,.78)
    scene.render.engine='CYCLES'
    scene.cycles.device='GPU'
    scene.cycles.samples=32
    scene.cycles.max_bounces=4
    scene.cycles.use_denoising=True
    scene.render.resolution_x=2100
    scene.render.resolution_y=1410
    scene.render.resolution_percentage=100
    scene.render.use_persistent_data=True
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=96
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    colors={name:material(name+' / '+cn,hx)for name,(cn,hx) in KIT['palette'].items()}
    piles={k:group(scene,title)for k,title in [('西','01 西岸 · West / 178'),('东','02 东岸 · East / 95'),
                 ('桥梁','03 桥梁 · Bridges / 20'),('城铁','04 高架城铁 · Rail / 39'),
                 ('滨水','05 滨水 · Shores / 4'),('站亭','06 公交 · Shelters / 20')]}
    table=group(scene,'07 地面图 · Ground')
    studio=group(scene,'08 摄影 · Studio')
    made={}
    for row in KIT['rows']:
        ob=part(row,colors,piles[row['side']])
        made[row['id']]=ob
    assert len(made)==356
    landscape(table)
    for angle,vector,intensity,colour in [('Window',(-1,-.8,1.55),2.03,(1,.925,.797)),
                                           ('Bounce',(.6,.32,1.12),.55,(.78,.89,1))]:
        data=bpy.data.lights.new(angle,'SUN')
        data.energy=intensity
        data.color=colour
        data.angle=.105
        ob=bpy.data.objects.new(angle,data)
        ob.rotation_euler=(-Vector(vector)).to_track_quat('-Z','Y').to_euler()
        studio.objects.link(ob)
    shots=[camera(studio,'01-Board',(71,-674,959),(0,0,1.5),859),
           camera(studio,'02-NorthBridge',(89,-62,87),(29,32,7.5),141),
           camera(studio,'03-Riverside',(-145,-88,138),(-58,17,11),180),
           camera(studio,'04-Power',(292,130,262),(224,219,6),133),
           camera(studio,'05-Station',(-129,12,66),(-61,100,6),151),
           camera(studio,'06-RailBridge',(111,-22,91),(38,100,5),173),
           camera(studio,'07-EastCourt',(79,-126,148),(146,-43,4),158),
           camera(studio,'08-Island', (86,-116,113),(-11,-44,1),132),
           camera(studio,'09-RiverDistrict',(78,-584,392),(5,34,9),446),
           camera(studio,'10-StationSkyline',(47,3,107),(-70,124,21),185),
           camera(studio,'11-MarketStreet',(11,-160,128),(-92,-11,13),195)]
    scene.camera=shots[0]
    scene['Source']='Ultra 348 / Waterfront R2 / printable assembly / all dimensions in mm'
    scene['Use']='Print individual 3MF or plates. This .blend is for assembly and colour reference.'
    scene.render.filepath='//Preview/'
    bpy.context.view_layer.update()
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.clip_start=.08;view.clip_end=6800
                view.shading.type='SOLID';view.shading.color_type='TEXTURE'
                view.overlay.show_overlays=False
                view.region_3d.view_perspective='CAMERA'
                view.region_3d.view_distance=880
                view.region_3d.view_camera_zoom=4
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Silverville-Assembly.blend'),compress=True)
    only=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for cam in shots:
        if only and cam.name not in only:continue
        scene.camera=cam
        scene.render.filepath=str(PR/(cam.name+'.jpg'))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':make()
