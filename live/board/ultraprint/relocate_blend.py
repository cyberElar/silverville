"""Rigorous C3 relocation in a *copy* of the approved 348-address Ultra scene.

& $blender -b --factory-startup --disable-autoexec output/models/Silverville-Ultra.blend --python-exit-code 1 -P live/board/ultraprint/relocate_blend.py

Run civic_site.py first. The project uses metres, the classroom insert uses
1:2500, and the new production drawings use 1:2000. Never mix their ordinates.
The checked copy is published under a new name only after a successful reopen.
"""
from pathlib import Path
import gzip
import hashlib
import importlib.util
import json
import math
import sys
import uuid

import bmesh
import bpy
from mathutils import Vector
import numpy as np

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=ROOT/'output/models/Silverville-Ultra.blend'
TMP=ROOT/'tmp/scratch/ultraprint'
SCRATCH=TMP/'blendcity'
OUT=SCRATCH/'Silverville-Ultra-Civic.blend'
SCRATCH.mkdir(exist_ok=True,parents=True)
SITE=TMP/'civic-site.json'
if not SITE.is_file():
    SITE=HERE/'civic-site.json'
PACKED=ROOT/'assets/closeup/civic-site.json.gz'
PLAN=json.loads((HERE/'civic-location.json').read_text(encoding='utf8'))
BASE_SHA='5ba32df2ae25975e1402d86dfdd5576a74ecc3db7c8075eb00f221047b3ce467'
FULL='01 • Silverville | Floodplain'
TOUR='Ultra • 24 特写 | Detail tour'
DESK='02 • Classroom | 课堂沙盘'
ANNEX='C3 • Jail | 支路 33'
PAVING='Civic • 旧址广场与 C3 院落'
YARD='Classroom • Civic grounds'
BLOCK='08 • Civic models'
PINS='09 • Printed location pins'
PLANTS='07 • Context buildings and trees.001'
PREVIEW='Preview • light trees'
LEVELS=tuple(f'U{i} • C3 • civic_annex'for i in range(3))
TREES={'Fir 03 · 2458':(13.,-26.),'Maple 02 · 3028':(-29.,2.)}
FLOOR=.145+.76*.36
CENTER=np.array([PLAN['world']['x'],PLAN['world']['y']],dtype=float)
ANGLE=PLAN['world']['a']
OLD_ANGLE=PLAN['former']['a']
ORIGINAL=np.array([29.,11.])
PINSTART=np.array([.4*175.47,.4*(49.18-52.5)])
SPEC=importlib.util.spec_from_file_location('ultra_audit',ROOT/'live/detail/blender.py')
AUDIT=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


def digest(path):
    with path.open('rb')as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def turn(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[c,-s],[s,c]])


def model(xy):
    return .4*(xy-np.array([0.,52.5]))


def vertices(ob):
    return AUDIT.read_array(ob.data.vertices,'co',np.float32,3).reshape(-1,3).astype(float)


def replace(ob,v):
    assert np.isfinite(v).all() and len(v)==len(ob.data.vertices)
    ob.data.vertices.foreach_set('co',np.asarray(v,dtype='f').ravel())
    ob.data.update()


def world(ob):
    # matrix_basis also works for tiers hidden from the current depsgraph.
    assert ob.parent is None
    m=np.array(ob.matrix_basis)
    return vertices(ob)@m[:3,:3].T+m[:3,3]


def facet_hash(ob):
    mesh=ob.data
    attrs=[AUDIT.read_array(mesh.loops,'vertex_index',np.int32),
           AUDIT.read_array(mesh.polygons,'material_index',np.int32)]
    for uv in mesh.uv_layers:
        attrs.append(AUDIT.read_array(uv.uv,'vector',np.float32,2))
    if 'sv_part'in mesh.attributes:
        attrs.append(AUDIT.read_array(mesh.attributes['sv_part'].data,'value',np.int32))
    return AUDIT.digest(*attrs).hex()


def city_mask(v):
    # Selected against src/civic.js lines 133–139 via closeup/uses/civic.mjs.
    # 19 boxes: walls, roof, six panes and dividers, and the whole portico.
    u,t=v[:,0],v[:,1]
    return (u>19)&(u<39)&(t>-2)&(t<21)


def trim(ob,delete):
    mesh=ob.data
    assert mesh.users==1
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        selected=[p for p in bm.verts if delete[p.index]]
        bmesh.ops.delete(bm,geom=selected,context='VERTS')
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()


def mapped_faces(ob):
    """Every remaining triangle, its winding, material, and both UV sets."""
    mesh=ob.data
    assert len(mesh.loops)==3*len(mesh.polygons)
    ii=AUDIT.read_array(mesh.loops,'vertex_index',np.int32)
    co=vertices(ob)[ii]
    uv=[AUDIT.read_array(layer.uv,'vector',np.float32,2).reshape(-1,2)for layer in mesh.uv_layers]
    mat=AUDIT.read_array(mesh.polygons,'material_index',np.int32)
    merged=np.column_stack([co,*uv]).reshape(len(mat),-1)
    return np.column_stack([merged,mat])


def move_base(group,record):
    city=bpy.data.objects['city']
    old_angle=city.rotation_euler.z
    scale=city.scale.x
    anchor=np.array((city.matrix_basis@Vector((29.,11.,0.)))[:2])
    assert abs(old_angle-OLD_ANGLE)<1e-5 and abs(scale-.76)<1e-6
    assert np.allclose(anchor,[175.47,49.18],rtol=0,atol=.002)
    v=vertices(city)
    sel=city_mask(v)
    faces=AUDIT.read_array(city.data.loops,'vertex_index',np.int32).reshape(-1,3)
    membership=sel[faces]
    assert membership.all(1).sum()==membership.any(1).sum()==228
    assert sum(sel)==152 and len(faces)==2488 and len(city.data.uv_layers)==2
    ref=mapped_faces(city)
    ann=city.copy()
    ann.data=city.data.copy()
    ann.name=ann.data.name=ANNEX
    group.objects.link(ann)
    trim(ann,~sel)
    trim(city,sel)
    assert np.array_equal(mapped_faces(city),ref[~membership[:,0]])
    assert np.array_equal(mapped_faces(ann),ref[membership[:,0]])
    v=vertices(ann)
    v[:,:2]-=ORIGINAL
    replace(ann,v)
    ann.rotation_euler.z=ANGLE
    ann.location=(*CENTER,.145)
    ann['Code']='C3'
    ann['Source']='city / 228 triangles, 19 boxes'
    ann['Placement']='Support floor 0.4186 m, entrance toward lane 33'
    record.update(oldXY=anchor.tolist(),newXY=CENTER.tolist(),radians=ANGLE,
                  oldCityTriangles=2488,retainedCityTriangles=len(city.data.polygons),
                  movedCityTriangles=len(ann.data.polygons),entryElevationM=FLOOR)
    assert abs(world(ann)[:,2].min()-FLOOR)<1e-6
    return anchor


def move_tiers(anchor,record):
    # Three Ultra meshes were translated to the parent civic lot and their
    # yaw was baked into the vertices. Make the new C3 centre their pivot.
    results=[]
    for tier,name in enumerate(LEVELS):
        o=bpy.data.objects[name]
        assert o['sv_level']==tier and o['sv_site']=='C3' and o['sv_lot']==2
        assert len(o.users_collection)==1 and o.data.users==1
        before=world(o)
        fingerprint=facet_hash(o)
        local=(before[:,:2]-anchor)@turn(OLD_ANGLE)
        assert abs(local[:,0]).max()<8 and abs(local[:,1]).max()<10.5
        replace(o,np.column_stack((local,before[:,2]-.145)))
        o.location=(*CENTER,.145)
        o.rotation_euler.z=ANGLE
        o['sv_source_lot']=o['sv_lot']
        del o['sv_lot']
        o['Placement']='C3 • Lane 33 / independent site'
        bucket=f'U{tier} • 200 m • X{math.floor(CENTER[0]/200):+d} Y{math.floor(CENTER[1]/200):+d}'
        old=o.users_collection[0]
        assert old.name.endswith('X+0 Y+0')
        bpy.data.collections[bucket].objects.link(o)
        old.objects.unlink(o)
        expected=local@turn(ANGLE).T+CENTER
        assert np.allclose(world(o)[:,:2],expected,rtol=0,atol=5e-5) and facet_hash(o)==fingerprint
        results.append(dict(tier=tier,triangles=len(o.data.polygons),group=bucket))
    record['tiers']=results


def classroom(record):
    # Keep the 1:2500 overview and its 3 x 3 sheet index internally consistent.
    src=bpy.data.objects['city']
    center=model(np.array(src.location[:2]))
    wing=bpy.data.objects[BLOCK]
    v=vertices(wing)
    xy=(v[:,:2]-center)@turn(OLD_ANGLE)
    mask=(xy[:,0]>5.5)&(xy[:,0]<12.2)&(xy[:,1]>-1.4)&(xy[:,1]<8.1)
    assert mask.sum()==88
    local=(xy[mask]-[8.82,3.34])*[.88,.57]
    v[mask,:2]=model(CENTER)+local@turn(ANGLE).T
    replace(wing,v)
    # A pin consists of two six-sided beams, the collar and both faces of
    # the plate. Move all 56 vertices as well as its separate text object.
    pin=bpy.data.objects[PINS]
    p=vertices(pin).reshape(-1,56,3)
    j,=np.flatnonzero(np.linalg.norm(p[:,:6,:2].mean(1)-PINSTART,axis=1)<.001)
    delta=model(CENTER)-PINSTART
    p[j,:,:2]+=delta
    replace(pin,p.reshape(-1,3))
    label=bpy.data.objects['Site C3']
    label.location.x+=delta[0]
    label.location.y+=delta[1]
    assert label['Print sheet']=='B2' and label['Location']=='Jail'
    label['Print sheet']='B3'
    key,=[o for o in bpy.data.scenes[DESK].objects if o.type=='FONT'
          and o.data.body=='B2' and o.location.x==489 and abs(o.location.y-69.8)<.001]
    assert key.data.users==1
    key.data.body='B3'
    record['printKeyObject']=key.name
    record['classroomPin']=int(j)
    record['classroomXY']=model(CENTER).tolist()


def move_trees(record):
    # Replant two intruding trees beyond the new boundary. The detailed
    # instances, both cylinders of each proxy and the classroom crowns and
    # trunks must all move together. Do not cut shared species meshes.
    preview=bpy.data.objects[PREVIEW]
    desk=bpy.data.objects[PLANTS]
    low=vertices(preview).reshape(-1,20,3)
    mini=vertices(desk)
    moves=[]
    for name,local in TREES.items():
        tree=bpy.data.objects[name]
        assert tree.parent is None
        src=np.array(tree.location[:2])
        assert (abs((src-CENTER)@turn(ANGLE))<[22,20]).all()
        target=CENTER+np.array(local)@turn(ANGLE).T
        assert (abs((target-CENTER)@turn(ANGLE))>[24.5,23]).any()
        i,=np.flatnonzero(np.linalg.norm(low[:,:5,:2].mean(1)-src,axis=1)<.001)
        low[i,:,:2]+=target-src
        # In the insert a fir has one crown, a maple has two. Look up by
        # the centre of the base pentagon, not an incidental tree serial.
        candidates=np.flatnonzero((abs(mini[:,2])<1e-6)&(np.linalg.norm(mini[:,:2]-model(src),axis=1)<.28))
        found=[s for s in candidates if np.linalg.norm(mini[s:s+5,:2].mean(0)-model(src))<.001]
        assert len(found)==1,(name,found,src,model(src),mini[candidates])
        k=found[0]
        count=24 if name.startswith('Fir')else 38
        assert np.allclose(mini[k+10:k+17,:2].mean(0),model(src),atol=.001,rtol=0)
        mini[k:k+count,:2]+=.4*(target-src)
        tree.location.x,tree.location.y=target
        moves.append(dict(name=name,origin=src.tolist(),target=target.tolist(),proxy=int(i),desk=int(k)))
    replace(preview,low.reshape(-1,3))
    replace(desk,mini)
    record['trees']=moves

def add_grounds(group,record):
    if SITE.is_file():
        payload=SITE.read_bytes()
    elif PACKED.is_file():
        payload=gzip.decompress(PACKED.read_bytes())
    else:
        raise FileNotFoundError('请先运行 civic_site.py')
    source=json.loads(payload)
    if PACKED.is_file():
        assert source==json.loads(gzip.decompress(PACKED.read_bytes())),'网页与打印地坪数据不一致'
    desk=bpy.data.collections.new(YARD)
    bpy.data.scenes[DESK].collection.children.link(desk)
    totals=0
    objects=[]
    for spec in source['objects']:
        name=spec['name']
        rgb=AUDIT.linear_color(spec['color'])
        mat=bpy.data.materials.new('C3 / '+name)
        mat.diffuse_color=(*rgb,1)
        shader=mat.node_tree.nodes.get('Principled BSDF')
        assert shader
        shader.inputs['Base Color'].default_value=(*rgb,1)
        shader.inputs['Roughness'].default_value=.44 if name in ('Civic Copper','Civic Charcoal')else .74
        if name in ('Civic Copper','Civic Verdigris'):
            shader.inputs['Metallic'].default_value=.52
        if name=='Civic Light':
            shader.inputs['Emission Color'].default_value=(*rgb,1)
            shader.inputs['Emission Strength'].default_value=1.8
        points=np.asarray(spec['vertices'],dtype=float)
        tris=np.asarray(spec['faces'],dtype=int)
        assert tris.min()==0 and tris.max()<len(points) and tris.shape[1]==3
        assert np.isfinite(points).all()
        at_new=points[:,0]>260
        assert not np.any(np.ptp(at_new[tris].astype(int),axis=1))
        if name=='Civic Pearl':
            # All C3 bottom vertices sit on the 15.2 × 16.9 m podium.
            rel=(points[at_new,:2]-CENTER)@turn(ANGLE)
            flat=rel[np.abs(points[at_new,2]-FLOOR)<.00001]
            assert len(flat)>=4 and np.allclose(flat.max(0),[7.6,7.4],atol=.0001)
            assert np.allclose(flat.min(0),[-7.6,-9.5],atol=.0001)
            base=world(bpy.data.objects[ANNEX])
            contacts=(base[abs(base[:,2]-FLOOR)<.00001,:2]-CENTER)@turn(ANGLE)
            assert (contacts.min(0)>=flat.min(0)).all() and (contacts.max(0)<=flat.max(0)).all()
        for small,layer in ((False,group),(True,desk)):
            vs=points.copy()
            if small:
                vs[:,:2]=model(vs[:,:2])
                vs[:,2]=np.where(at_new,.26,.315)+(vs[:,2]-FLOOR)*.4
                # Ground in the classroom is flat at Z=0. Seal its underside.
                vs[(points[:,2]<0)&at_new,2]=-.004
            key=('Desk / 'if small else 'C3 / ')+name
            assert key not in bpy.data.objects
            mesh=bpy.data.meshes.new(key)
            mesh.from_pydata(vs.tolist(),[],spec['faces'])
            mesh.materials.append(mat)
            mesh.update()
            assert not mesh.validate(clean_customdata=False),key
            obj=bpy.data.objects.new(key,mesh)
            layer.objects.link(obj)
            if not small:
                totals+=len(tris)
                objects.append(key)
    record.update(grounds=objects,groundTriangles=totals,siteSHA256=hashlib.sha256(payload).hexdigest())


def validate(record):
    data=bpy.data
    assert len(data.scenes)==3
    city=data.objects['city']
    assert not city_mask(vertices(city)).any()
    assert len(city.data.polygons)==2260 and len(city.data.vertices)==1348
    annex=data.objects[ANNEX]
    assert len(annex.data.polygons)==228 and len(annex.data.vertices)==152
    assert abs(world(annex)[:,2].min()-FLOOR)<.00001
    for n in (ANNEX,*LEVELS):
        ob=data.objects[n]
        assert np.allclose(ob.location[:2],CENTER,atol=2e-5,rtol=0)
        assert abs(ob.rotation_euler.z-ANGLE)<1.e-6
        xy=(world(ob)[:,:2]-CENTER)@turn(ANGLE)
        assert abs(xy[:,0]).max()<8 and abs(xy[:,1]).max()<10.5
        assert ob.name in data.scenes[FULL].objects and ob.name in data.scenes[TOUR].objects
        assert ob.name not in data.scenes[DESK].objects
    for r in record['tiers']:
        ob=data.objects[LEVELS[r['tier']]]
        assert ob.users_collection[0].name==r['group'] and len(ob.data.polygons)==r['triangles']
        assert ob.get('sv_source_lot')==2 and 'sv_lot' not in ob
    for sc in (data.scenes[FULL],data.scenes[TOUR]):
        assert sc.collection.children[PAVING]==data.collections[PAVING]
        assert all(n in sc.objects for n in record['grounds'])
    assert len(data.collections[YARD].objects)==len(record['grounds'])
    assert sum(len(data.objects[n].data.polygons)for n in record['grounds'])==record['groundTriangles']
    assert data.objects['Site C3']['Print sheet']=='B3'
    assert data.objects[record['printKeyObject']].data.body=='B3'
    pin=vertices(data.objects[PINS]).reshape(-1,56,3)
    p=pin[record['classroomPin'],:6,:2].mean(0)
    assert np.allclose(p,model(CENTER),rtol=0,atol=.0001)
    assert sum(o['Units']for o in data.scenes[DESK].objects if 'Housing ID'in o)==600
    assert len(data.scenes[TOUR].timeline_markers)==24
    proxies=vertices(data.objects[PREVIEW]).reshape(-1,20,3)
    mini=vertices(data.objects[PLANTS])
    for tree in record['trees']:
        t=np.array(tree['target'])
        assert np.allclose(data.objects[tree['name']].location[:2],t,atol=.0001,rtol=0)
        assert np.allclose(proxies[tree['proxy'],:5,:2].mean(0),t,atol=.0001,rtol=0)
        i=tree['desk']
        assert np.allclose(mini[i:i+5,:2].mean(0),model(t),atol=.0001,rtol=0)
    for tree in data.collections['Silverville | Woodland'].objects:
        xy=(np.array(tree.location[:2])-CENTER)@turn(ANGLE)
        assert not (abs(xy)<[22.,20.]).all(),tree.name
    assert [o for o in data.images if o.source=='FILE'and not o.packed_file]==[]


def signed_meshes():
    objects=bpy.data.objects
    names=[ANNEX,'city',*LEVELS,BLOCK,PINS,PREVIEW,PLANTS]
    # Keep the other civic U0/U1/U2 vertices, face IDs and UVs byte-identical.
    names.extend(o.name for o in objects if o.type=='MESH'and o.get('sv_site') in ('C1','C2'))
    names.extend(o.name for o in bpy.data.collections[PAVING].objects)
    names.extend(o.name for o in bpy.data.collections[YARD].objects)
    return {name:(AUDIT.digest(vertices(objects[name])).hex(),facet_hash(objects[name]))for name in names}


def main():
    assert bpy.app.background and Path(bpy.data.filepath).samefile(BASE)
    assert digest(BASE)==BASE_SHA
    assert np.allclose(CENTER,[352,-63.2]) and abs(ANGLE+1.66822)<1e-6
    assert np.allclose([PLAN['new']['x'],PLAN['new']['y']],(380+CENTER[0]/2,308.4-CENTER[1]/2))
    dry='--check-only'in sys.argv
    if not dry and OUT.exists():
        raise FileExistsError(f'已有副本，拒绝覆盖 {OUT}')
    before=AUDIT.inventory()
    source_detail={o.name:(facet_hash(o),AUDIT.digest(vertices(o)))for o in bpy.data.objects
                   if o.type=='MESH'and o.get('sv_site') in ('C1','C2')}
    group=bpy.data.collections.new(PAVING)
    for sc in (FULL,TOUR):
        bpy.data.scenes[sc].collection.children.link(group)
    record=dict(source=BASE.name,sourceSHA256=BASE_SHA)
    anchor=move_base(group,record)
    move_tiers(anchor,record)
    classroom(record)
    move_trees(record)
    add_grounds(group,record)
    group['C3 placement']=json.dumps(record,ensure_ascii=False)
    group['Anchor']='X 352.0 m, Y -63.2 m, a -1.66822 rad'
    for scene in (FULL,TOUR,DESK):
        bpy.data.scenes[scene]['C3']='Lane 33 • 352.0, -63.2 m • old site → public square'
    bpy.context.view_layer.update()
    validate(record)
    for name,stamp in source_detail.items():
        ob=bpy.data.objects[name]
        assert stamp==(facet_hash(ob),AUDIT.digest(vertices(ob)))
    for item in bpy.data.all_ids:
        if not item.users:item.use_fake_user=True
    prepared=AUDIT.inventory()
    assert not set(before)-set(prepared)
    delta=[k for k,v in before.items()if prepared[k]!=v]
    for k,name in delta:
        if k=='COLLECTION':
            assert name.startswith(('U0 • 200 m','U1 • 200 m','U2 • 200 m')),name
        elif k=='SCENE':
            assert before[k,name][0]==prepared[k,name][0]
            assert set(before[k,name][1])<=set(prepared[k,name][1])
        else:
            assert (k,name)==('MESH','city'),(k,name)
    stamped=signed_meshes()
    print('Updated assets:',delta,flush=True)
    print('C3 relocation:',record,flush=True)
    if dry:return
    stage=SCRATCH/(uuid.uuid4().hex+'.blend')
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.context.preferences.filepaths.save_version=0
    # All images are packed. The published copy is a sibling of models/;
    # keep the original portable // paths independent of the staging folder.
    result=bpy.ops.wm.save_as_mainfile(filepath=str(stage),copy=True,compress=True,
                                       relative_remap=False,check_existing=False)
    assert 'FINISHED'in result
    bpy.ops.wm.open_mainfile(filepath=str(stage),load_ui=False,use_scripts=False)
    assert Path(bpy.data.filepath).samefile(stage)
    after=AUDIT.inventory()
    changed=[k for k,v in prepared.items()if after.get(k)!=v or k not in after]
    assert not changed,changed[:8]
    assert stamped==signed_meshes()
    validate(record)
    assert digest(BASE)==BASE_SHA
    bpy.ops.file.report_missing_files()
    record.update(reopened=True,images=len(bpy.data.images),materials=len(bpy.data.materials),
                  assetsChecked=len(prepared),signedMeshes=len(stamped),checkedCivicTiers=len(source_detail),
                  objects=len(bpy.data.objects),cameras=len(bpy.data.cameras),sha256=digest(stage))
    OUT.parent.mkdir(exist_ok=True,parents=True)
    if OUT.exists():raise FileExistsError(OUT)
    stage.rename(OUT)
    (SCRATCH/'audit.json').write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(f'OK {OUT} / {len(prepared)} datablocks / {len(stamped)} mesh checksums / {record["sha256"]}')


if __name__=='__main__':main()
