"""Verify a saved assembly in a fresh background Blender process."""
from collections import Counter
from pathlib import Path
import json
import math

import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/Silverville-Ultra-Print'
ROOTFILE=OUT/'Silverville-Assembly.blend'
assert bpy.app.background and Path(bpy.data.filepath).samefile(ROOTFILE)
scene=bpy.context.scene
rows=json.loads((ROOT/'tmp/scratch/ultraprint/rows.json').read_text(encoding='utf8'))
parts=[o for o in scene.objects if o.get('part')]
codes={o['part']:o for o in parts}
assert len(parts)==len(codes)==len(rows)==356
assert abs(scene.unit_settings.scale_length-.001)<1e-8
assert scene.unit_settings.length_unit=='MILLIMETERS'
assert sum(int(ob['units']) for ob in parts)==600
assert Counter(o.users_collection[0].name[:2] for o in parts)=={'01':178,'02':95,'03':20,'04':39,'05':4,'06':20}
plane=bpy.data.objects['760 × 570 mm']
assert np.allclose(plane.dimensions[:2],[760,570]) and len(plane.data.uv_layers)==1
packed=[im for im in bpy.data.images if im.source=='FILE' and im.users]
assert len(packed)==1 and packed[0].packed_file
assert list(packed[0].size)==[3800,2850],list(packed[0].size)
assert len([o for o in scene.objects if o.type=='CAMERA'])==11
assert scene.camera.name=='01-Board'
for r in rows:
    key=r['id']
    obj=codes[key]
    expect=[r['x']-380,285-r['y'],r['elevation']]
    assert np.allclose(obj.location,expect,rtol=0,atol=.00004),key
    assert abs(obj.rotation_euler.z-r['angle'])<.00001,key
    assert obj['plate']==r['plate']
    assert [m.name.split(' / ')[0]for m in obj.data.materials]==r['shades']
    assert set(i.material_index for i in obj.data.polygons)==set(range(len(r['shades']))),key
    w,d,h=r['dims']
    if r.get('arch'):d,h=h,d
    bounds=np.array([tuple(p) for p in obj.bound_box])
    assert np.allclose(bounds.min(0),[-w/2,-d/2,0],atol=.00004),key
    assert np.allclose(bounds.max(0),[w/2,d/2,h],atol=.00004),key
result=dict(objects=len(codes),homes=600,cameras=11,packedTextures=len(packed),mmPerUnit=1,
            namedMaterials=True,placementChecked=True)
p=OUT/'Checks.json'
checks=json.loads(p.read_text(encoding='utf8'))
checks['assembly']=result
p.write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('OK',result)
