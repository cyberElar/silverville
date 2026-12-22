"""Export authored street geometry and Cycles stills from Silverville-After-Rain.blend."""
from pathlib import Path
import json
import math
import sys

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "live"))
from street_export import export_city

scene = bpy.context.scene
assert scene.name.startswith("01 • Silverville After Rain")
out = root / "assets/quay"
out.mkdir(parents=True, exist_ok=True)
bpy.ops.file.report_missing_files()
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE'), 'Missing packed surface'
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 96
shots = []
views = [m.camera for m in scene.timeline_markers
         if m.camera and m.camera.name.startswith('Q')]
views.sort(key=lambda c:c['gallery'])
assert len(views)==12 and len(set(views))==12
# Camera cuts would override the requested view when Cycles evaluates the frame.
# This change is local to the export process.
scene.timeline_markers.clear()
for cam in views:
    # Keep time of day and pedestrian positions consistent between contact shots.
    scene.frame_set(84)
    scene.camera = cam
    direction = cam.matrix_world.to_quaternion() @ Vector((0,0,-1))
    x,y,z = cam.location
    code = cam.name.split()[0]
    shots.append(dict(id=code,title=cam.name.split(' • ')[1],x=x,y=y,z=z,
                      yaw=cam.rotation_euler.z,pitch=math.asin(direction.z),lens=cam.data.lens))
    scene.render.filepath = str(out / (code+'.jpg'))
    if '--surfaces' not in sys.argv:
        bpy.ops.render.render(write_still=True)
(out / 'cameras.json').write_text(json.dumps(shots,indent=2),encoding='utf-8')

if '--photos' not in sys.argv:
    export_city(scene, out)
