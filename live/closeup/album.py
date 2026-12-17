"""Check the self-contained high-detail edition, then render its camera album."""
from pathlib import Path
import json
import math
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
scene=bpy.context.scene
out=ROOT/'assets/closeup'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
catalog=json.loads((out/'models.json').read_text(encoding='utf-8'))
assert scene.name=='01 • Silverville | Floodplain'
assert len(bpy.data.libraries)==0
assert not any(c.name.startswith(('07b','Silverville • distant watershed')) for c in scene.collection.children)
assert scene.frame_end==2880
assert len(scene.collection.children['Movement • foot'].objects)==410
assert scene.cycles.device=='GPU'
reported={m['origin'] for m in bpy.data.meshes if m.get('origin')}
missing=[n for n,a in catalog.items() if a['url'] not in reported]
assert not missing,missing
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
bpy.ops.file.report_missing_files()
print('Packed',sum(i.packed_file is not None for i in bpy.data.images),'images',len(reported),'sources',flush=True)
tags=sorted(scene.timeline_markers,key=lambda m:m.camera['gallery'])
assert len(tags)==24
shots=[]
for marker in tags:
    scene.frame_set(marker.frame)
    cam=marker.camera
    assert scene.camera==cam
    direction=cam.matrix_world.to_quaternion() @ Vector((0,0,-1))
    x,y,z=cam.location
    code,title=cam.name.split(' • ')
    shot=dict(id=code,title=title,frame=marker.frame,x=x,y=y,z=z,yaw=cam.rotation_euler.z,
              pitch=math.asin(direction.z),lens=cam.data.lens)
    shots.append(shot)
assert {s['id'] for s in shots}=={letter+str(n) for letter in ('Q','D') for n in range(1,13)}
frames={s['id']:m.camera for s,m in zip(shots,tags)}
for key in ['Quay bench','Sorting station','Touring bicycle','Terrace setting','Hydrant','Latte']:
    c=bpy.data.collections['Detail / '+key]
    def tris(col):
        return sum(len(o.data.loop_triangles) if o.type=='MESH' else tris(o.instance_collection)
                   if o.instance_collection else 0 for o in col.objects)
    print('Base triangles',key,tris(c),flush=True)
if '--verify' not in args:
    preview='--preview' in args
    if preview:
        out=ROOT/'tmp/scratch/detail/proofs'
        scene.render.resolution_percentage=40
        scene.cycles.samples=16
        scene.cycles.adaptive_threshold=.042
    (out/'plates').mkdir(exist_ok=True,parents=True)
    (out/'cameras.json').write_text(json.dumps(shots,indent=2)+'\n',encoding='utf8')
    scene.timeline_markers.clear()
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=96
    # Use the same traffic configuration for all stills, except where a
    # passerby would otherwise cover the photo lens at very close range.
    requested=[s for s in args if not s.startswith('--')]
    order=requested or ['D1','D9','D3','D6','D10','D11','Q3','Q2','Q1','D5','D2',
                        'D4','Q4','Q5','Q6','Q7','Q8','Q9','Q10','Q11','Q12','D7','D8','D12']
    for name in order:
        scene.frame_set(26 if name=='Q2' else 84)
        scene.camera=frames[name]
        scene.render.filepath=str(out/'plates'/(name+'.jpg'))
        bpy.ops.render.render(write_still=True)
