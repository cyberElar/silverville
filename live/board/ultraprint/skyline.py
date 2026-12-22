"""Camera checks and aerial stills. Read the delivered city without saving edits."""
from pathlib import Path
import sys
import json
import hashlib

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/Silverville-Ultra-Print'
SRC=OUT/'Silverville-Ultra-Civic.blend'
TMP=ROOT/'tmp/scratch/ultraprint'
audit=json.loads((TMP/'officeblend/audit.json').read_text(encoding='utf8'))
assert bpy.app.background and Path(bpy.data.filepath).samefile(SRC)
with SRC.open('rb')as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()==audit['sha256']
scene=bpy.data.scenes['01 • Silverville | Floodplain']
bpy.context.window.scene=scene
assert len(scene.timeline_markers)==24 and len(bpy.data.images)==audit['images']
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
moved=json.loads(Path(__file__).with_name('waterfront.json').read_text(encoding='utf8'))
locations={r['id']:r['new']for r in moved['moves']}
meshes=[o for o in scene.objects if o.type=='MESH' and o.get('sv_site')in locations and 'sv_level'in o]
assert {(o['sv_site'],o['sv_level'])for o in meshes}=={(k,i)for k in locations for i in range(3)}
for ob in meshes:
    target=locations[ob['sv_site']]
    assert abs(ob.location.x-target['x'])<.0001 and abs(ob.location.y-target['y'])<.0001
print('Verified sites and LOD placements:',len(meshes),flush=True)
assert len(bpy.data.collections['Waterfront • 滨河街区'].objects)==16
bpy.ops.file.report_missing_files()
scene.timeline_markers.clear()
scene.frame_set(84)
preview='--proof' in sys.argv
scene.render.engine='CYCLES'
cp=bpy.context.preferences.addons['cycles'].preferences
scene.cycles.device='CPU'
for mode in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
    try:
        cp.compute_device_type=mode
        cp.get_devices()
    except (TypeError,RuntimeError):continue
    if any(d.type==mode for d in cp.devices):
        for d in cp.devices:d.use=d.type==mode
        scene.cycles.device='GPU';print('Accelerator',mode,flush=True);break
scene.cycles.samples=5 if preview else 36
scene.cycles.adaptive_threshold=.06 if preview else .019
scene.cycles.use_denoising=True
scene.cycles.max_bounces=5
scene.cycles.diffuse_bounces=2
scene.cycles.glossy_bounces=2
scene.render.resolution_percentage=100
scene.render.resolution_x,scene.render.resolution_y=(1024,640) if preview else (2400,1500)
scene.render.use_persistent_data=True
scene.render.use_simplify=True
if hasattr(scene.cycles,'texture_limit_render'):scene.cycles.texture_limit_render='1024'
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=97
brief=bpy.data.cameras.new('Waterfront R2')
cam=bpy.data.objects.new('Waterfront R2',brief)
brief.clip_start=.1;brief.clip_end=8000
scene.collection.objects.link(cam)
scene.camera=cam
folder=TMP/'riverwork'if preview else OUT/'Preview'
angles=[
  ('12-Ultra-River',(93,-699,505),(12,95,10),27,.45),
  ('13-Ultra-Station',(149,-44,246),(-128,244,40),30,.46),
  ('14-Ultra-Market',(34,-292,214),(-132,35,66),31,.55),
  ('15-RiverDay',(138,-631,493),(7,119,0),31,-.12)]
exposure=scene.view_settings.exposure
for label,eye,focus,lens,ev in angles:
    if '--'in sys.argv:
        keys=[i for i in sys.argv[sys.argv.index('--')+1:] if not i.startswith('--')]
        if keys and label not in keys:continue
    cam.location=eye
    cam.rotation_euler=(Vector(focus)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    brief.lens=lens
    if label=='15-RiverDay':
        # A second lighting study to show the residential foreground,
        # only in memory. The original evening scene is never saved.
        scene.world=bpy.data.worlds['Valley daylight']
        for o in scene.objects:
            if o.type=='LIGHT' and o.data.type=='SUN':
                o.data.color=(1.,.91,.77)
                o.data.energy=3.0
                o.data.angle=.066
                o.rotation_euler=Vector((.80,.34,-1.08)).to_track_quat('-Z','Y').to_euler()
    scene.view_settings.exposure=exposure+ev
    scene.render.filepath=str(folder/(label+'.jpg'))
    print('View',label,eye,'EV',scene.view_settings.exposure,flush=True)
    bpy.ops.render.render(write_still=True,scene=scene.name)
