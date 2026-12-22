"""Render optional Ultra stills in a background Blender process, without saving scene changes."""
import argparse
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,default=ROOT/'output/images/ultra')
parser.add_argument('--proof',action='store_true')
parser.add_argument('--frame',type=int,default=84)
parser.add_argument('--base',action='store_true',help='Render the source city without the additive detail layer')
parser.add_argument('shots',nargs='*')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
assert bpy.app.background and not bpy.data.libraries
scene=bpy.context.scene
assert scene.name=='01 • Silverville | Floodplain' and 'Ultra • 银溪精修' in scene.collection.children
assert len(scene.timeline_markers)==24 and scene.frame_end==2880
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
scene.timeline_markers.clear()
scene.frame_set(args.frame)
scene.render.engine='CYCLES'
cp=bpy.context.preferences.addons['cycles'].preferences
enabled=False
for mode in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
    try:
        cp.compute_device_type=mode
        cp.get_devices()
    except (TypeError,RuntimeError):
        continue
    if not any(d.type==mode for d in cp.devices):continue
    for d in cp.devices:
        d.use=d.type==mode
        if d.use:print('Device',d.name,mode,flush=True)
    enabled=True
    break
scene.cycles.device='GPU' if enabled else 'CPU'
scene.cycles.samples=8 if args.proof else 64
scene.cycles.adaptive_threshold=.055 if args.proof else .016
scene.cycles.use_denoising=True
scene.render.use_persistent_data=True
# Additional camera exposure only for the stills. The .blend retains its
# evening look, and A/B captures receive identical settings.
exposure=scene.view_settings.exposure
compensation={'U02':1.2,'U05':.62,'U09':1.19,'U10':.92,'U11':.63,'U12':.55,
              'U13':.35,'U15':.4,'U16':.41,'U20':.62,'U21':1.32,'U22':.56,'U23':.82,'U24':.68}
scene.render.resolution_percentage=100
scene.render.resolution_x,scene.render.resolution_y=(896,504) if args.proof else (2560,1440)
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=94 if args.proof else 98
if args.base:
    scene.collection.children['Ultra • 银溪精修'].hide_render=True
shots=json.loads((ROOT/'assets/closeup/detail-views.json').read_text(encoding='utf8'))
requested=args.shots or [s['id'] for s in shots]
byid={s['id']:s for s in shots}
assert all(i in byid for i in requested)
args.out.mkdir(exist_ok=True,parents=True)
cam=bpy.data.objects.new('Temporary proof camera',bpy.data.cameras.new('Temporary proof lens'))
scene.collection.objects.link(cam)
cam.data.clip_start=.035
cam.data.clip_end=9000
scene.camera=cam
for key in requested:
    shot=byid[key]
    scene.view_settings.exposure=exposure+compensation.get(key,0)
    cam.location=(shot['x'],shot['y'],shot['z'])
    cam.rotation_euler=(Vector(shot['target'])-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=shot['lens']
    stored=bpy.data.objects.get(key+' • '+shot['title'])
    if stored and not args.proof:
        assert (stored.location-cam.location).length < .0001
        assert (stored.rotation_euler.to_matrix()@Vector((0,0,-1))).dot(cam.rotation_euler.to_matrix()@Vector((0,0,-1)))>.99999
        assert stored.data.lens==cam.data.lens
    name=key+('-base' if args.base else '')+'.jpg'
    path=(args.out/name).resolve()
    if path.exists():raise FileExistsError(path)
    scene.render.filepath=str(path)
    print('Rendering',name,flush=True)
    bpy.ops.render.render(write_still=True)
    assert path.stat().st_size>10000
