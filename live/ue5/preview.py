"""Small Blender integration image from the delivered glTFs, no source .blend."""
from pathlib import Path
import json

import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'output/UE5/Base'


def main():
    assert bpy.app.background and not bpy.data.filepath
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    for file in ('Try_NorthQuay.glb','SVB_Ground.gltf','SVB_Streets.gltf','SVB_Fixtures.gltf',
                 'SVB_Displays.gltf','SVB_City_m01_p00.gltf','SVB_Avenues_m01_p00.gltf'):
        assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(BASE/file),import_shading='NORMALS')
    views=json.loads((BASE/'cameras.json').read_text(encoding='utf-8'))
    q1=next(c for c in views['cameras'] if c['name'].startswith('Q1 '))
    cam=bpy.data.objects.new('Q1',bpy.data.cameras.new('Lens'))
    sc.collection.objects.link(cam)
    cam.matrix_world=Matrix(q1['worldBlenderM'])
    cam.data.lens=q1['lensMM']
    cam.data.sensor_width=q1['sensorMM']
    cam.data.clip_end=1000
    sc.camera=cam
    for row in json.loads((BASE/'lights.json').read_text(encoding='utf-8')):
        transform=Matrix(row['matrixBlenderM'])
        if row['kind']!='SUN' and (transform.translation-cam.location).length>32:
            continue
        lamp=bpy.data.lights.new(row['name'],row['kind'])
        lamp.color=row['linearRGB']
        lamp.energy=row['energy']
        if row['kind']=='POINT':
            lamp.shadow_soft_size=row['radiusM']
        obj=bpy.data.objects.new(row['name'],lamp)
        sc.collection.objects.link(obj)
        obj.matrix_world=transform
    sc.world=bpy.data.worlds.new('Neutral test sky')
    sc.world.color=(.18,.225,.309)
    sc.render.engine='CYCLES'
    sc.cycles.device='GPU'
    sc.cycles.samples=12
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=5
    sc.cycles.transparent_max_bounces=12
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.5
    sc.render.resolution_x=1280
    sc.render.resolution_y=720
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.quality=96
    sc.render.filepath=str(BASE/'Blender-Readback.jpg')
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main()
