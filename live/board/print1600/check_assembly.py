"""Read the *saved* 1∶1600 assembly in a separate Blender process.

& $blender -b --factory-startup --disable-autoexec output/Silverville-Print-1600/Silverville-Assembly-1600.blend --python-exit-code 1 -P live/board/print1600/check_assembly.py
"""
import base64
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np


ROOT=Path(__file__).resolve().parents[3]
TMP=ROOT/'tmp/scratch/print1600'
WORK=TMP/'blender'
OUT=ROOT/'output/Silverville-Print-1600'
MODEL=OUT/'Silverville-Assembly-1600.blend'
FRAMES=OUT/'Preview'
CAMERAS=('01-Board','02-NorthBridge','03-Station','04-Island','05-SouthBridge',
         '06-Riverside','07-MarketStreet','08-Power','09-RailBridge','10-CivicSquare')
GROUPS={'Houses':200,'Buildings':73,'Bridges':20,'Railway':20,'Riverside':4,'Shelters':20}
JOINT={'P1-A','P1-B','P1-C','B2'}


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def read(values,field,width,dtype):
    data=np.empty((len(values),width),dtype=dtype)
    values.foreach_get(field,data.ravel())
    return data


def close(a,b,tag,tol=.00007):
    a,b=np.asarray(a),np.asarray(b)
    assert a.shape==b.shape,(tag,a.shape,b.shape)
    err=float(abs(a-b).max())
    assert err<=tol,(tag,err)
    return err


def source_geometry(r,kit):
    """Independent 3MF XML check, deliberately ignoring print bed translation."""
    key=r['id']
    path=OUT/'Single_3MF'/r['fileGroup']/(key+'.3mf')
    assert path.read_bytes()==base64.b64decode(kit['files'][key]['3mf']),key
    with ZipFile(path)as z:
        assert z.testzip()is None
        root=ET.fromstring(z.read('3D/3dmodel.model'))
    assert root.get('unit')=='millimeter'
    colors=[(node.get('name'),node.get('displaycolor'))for node in root.findall('.//{*}base')]
    meshes={e.get('id'):e for e in root.findall('.//{*}object')}
    job,=root.findall('.//{*}item')
    assert job.get('partnumber')==key
    assembly=meshes[job.get('objectid')]
    coords=[]
    faces=[]
    indices=[]
    shades=[]
    offset=0
    for i,part in enumerate(assembly.findall('.//{*}component')):
        assert part.get('transform')is None
        mesh=meshes[part.get('objectid')]
        shade,h=colors[int(mesh.get('pindex'))]
        assert h==kit['palette'][shade][1]+'FF'
        shades.append(shade)
        points=np.array([[float(v.get(k))for k in 'xyz']for v in mesh.findall('.//{*}vertex')])
        tri=np.array([[int(t.get(k))for k in ('v1','v2','v3')]for t in mesh.findall('.//{*}triangle')])
        coords.append(points)
        faces.append(tri+offset)
        indices.append(np.full(len(tri),i))
        offset+=len(points)
    assert shades==r['shades'],key
    return np.vstack(coords),np.vstack(faces),np.concatenate(indices)


def part_check(r,ob,kit):
    key=r['id']
    assert ob.name.startswith(key+' • ')and ob.type=='MESH',key
    assert ob.parent is None and not ob.modifiers and ob.data.users==1
    assert not ob.hide_render and not ob.hide_viewport
    assert ob['part']==key and ob['side']==r['side'] and ob['group']==r['group']
    assert ob['units']==r['units']and ob['members']==' '.join(r.get('members',[]))
    assert ob['plate']==r['plate']and ob['job']==r['job']and ob['standardPlate']==r['standard']
    assert bool(ob['removable'])==(key in JOINT)
    assert len(ob.users_collection)==1 and ob.users_collection[0].name.startswith(r['side'])
    w,d,h=r['dims']
    close(list(ob['dimensions_mm']),[w,d,h],key)
    close(list(ob['drawing_mm']),[r['x'],r['y']],key)
    close(tuple(ob.location),(r['x']-380,285-r['y'],r['elevation']),key)
    close(tuple(ob.rotation_euler),(0.,0.,r['angle']),key,1.e-6)
    close(tuple(ob.scale),(1.,1.,1.),key)
    raw,tri,paint=source_geometry(r,kit)
    mesh=ob.data
    assert len(mesh.polygons)==len(tri)and len(mesh.loops)==3*len(tri)
    ids=read(mesh.loops,'vertex_index',1,np.int32).reshape(-1,3)
    tags=read(mesh.polygons,'material_index',1,np.int32).ravel()
    assert np.array_equal(ids,tri) and np.array_equal(tags,paint),key
    assert [ma['Palette']for ma in mesh.materials]==r['shades']
    # Compute the physical assembly independently. Rotate the lying arch
    # around local X before applying the anticlockwise map angle.
    raw[:,:2]-=[w/2,d/2]
    if r.get('arch'):
        assert abs(r['tilt']-math.pi/2)<1.e-6
        raw[:,2]-=h*.5
        raw=raw@np.array([[1,0,0],[0,0,1],[0,-1,0]])
        raw[:,2]+=d/2
    a=r['angle']
    c,s=math.cos(a),math.sin(a)
    expected=raw@np.array([[c,s,0],[-s,c,0],[0,0,1.]])
    expected+=np.array([r['x']-380,285-r['y'],r['elevation']])
    v=read(mesh.vertices,'co',3,np.float32).astype(float)
    m=np.asarray(ob.matrix_world)
    actual=v@m[:3,:3].T+m[:3,3]
    error=close(actual,expected,key)
    assert actual[:,2].min()>=-.0001 and abs(actual[:,0]).max()<380 and abs(actual[:,1]).max()<285,key
    if actual[:,0].min()<0<actual[:,0].max():assert key in JOINT,key
    if r['side']=='上游':assert actual[:,0].max()<=.001,key
    if r['side']=='下游':assert actual[:,0].min()>=-.001,key
    return error,len(raw),len(tri),len(mesh.materials)


def assembly_tables(parts):
    # Check the independent printed address ledger as well as the mesh
    # manifest. Some strips read right to left once rotated on the map.
    def table(name):
        with (OUT/name).open('r',encoding='utf-8-sig',newline='')as f:
            return list(csv.DictReader(f))
    items=table('Parts.csv')
    assert len(items)==len(parts) and {r['件号']for r in items}==set(parts)
    for r in items:
        ob=parts[r['件号']]
        assert ob['side']==r['分工'] and ob['job']==int(r['商家盘'])
        assert ob['members']==r['分户号']
        close([float(r['整图Xmm'])-380,285-float(r['整图Ymm']),float(r['安装底高mm'])],
              list(ob.location),ob.name,.0001)
        assert abs(math.degrees(ob.rotation_euler.z)-float(r['逆时针角度']))<.0001
    homes=table('Addresses.csv')
    assert len(homes)==len({r['地址号']for r in homes})==348
    assert sum(int(r['户数'])for r in homes)==600
    assert {r['件号']for r in homes}=={k for k,ob in parts.items()if ob['group']in ('Houses','Buildings')}
    for r in homes:
        code=r['地址号']
        ob=parts[r['件号']]
        assert ob['side']==r['分工'] and ob['job']==int(r['商家盘'])
        dx=0.
        if code.startswith('R'):
            ids=ob['members'].split()
            assert len(ids)==ob['units']
            dx=ob['dimensions_mm'][0]*((ids.index(code)+.5)/len(ids)-.5)
        else:
            assert ob['part']==code
        ref=ob.matrix_world@Vector((dx,0,0))
        close([380+float(ref.x),285-float(ref.y)],
              [float(r['板面Xmm']),float(r['板面Ymm'])],code,.0002)
    return len(homes)


def materials(scene,kit):
    listing={ma['Palette']:ma for ma in bpy.data.materials if 'Palette'in ma}
    assert listing.keys()==kit['palette'].keys()
    for code,(cn,color)in kit['palette'].items():
        mat=listing[code]
        assert mat['sRGB']==color and mat.name==code+' / '+cn
        rgb=mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        encoded=''.join(f'{round(255*(12.92*v if v<.0031308 else 1.055*v**(1/2.4)-.055)):02X}'for v in rgb[:3])
        assert '#'+encoded==color.upper(),code
        close(tuple(mat.diffuse_color),tuple(rgb),code,1e-6)
    images=[im for im in bpy.data.images if im.source=='FILE' and im.users]
    assert len(images)==1 and images[0].packed_file
    im=images[0]
    paper=(TMP/'Terrain.png').read_bytes()
    assert im.packed_file.data==paper==base64.b64decode(kit['terrain'])
    assert sha(paper)==scene['Ground SHA256']
    assert im.size[0]*3==im.size[1]*4
    return im


def paper_check(scene,im):
    panels={ob['board']:ob for ob in scene.objects if 'board'in ob}
    sheets={ob['paper']:ob for ob in scene.objects if 'paper'in ob}
    assert set(panels)=={'上游','下游'} and set(sheets)=={'上游','下游','P1'}
    area=0.
    cutpoints={}
    for side,o in sheets.items():
        m=o.data
        tex=m.materials[0].node_tree.nodes.active
        assert tex.type=='TEX_IMAGE'and tex.image==im
        assert any(link.to_socket.name=='Base Color'for link in tex.outputs[0].links)
        assert len(m.polygons)==1 and len(m.uv_layers)==1 and m.polygons[0].normal.z>.99
        v=read(m.vertices,'co',3,np.float32).astype(float)
        loops=read(m.loops,'vertex_index',1,np.int32).ravel()
        uv=read(m.uv_layers[0].uv,'vector',2,np.float32)
        close(uv,(v[loops,:2]/[760.,570.]+.5),side,1e-6)
        area+=sum(f.area for f in m.polygons)
        m.calc_loop_triangles()
        assert math.isclose(sum(t.area for t in m.loop_triangles),o['paperAreaMM2'],rel_tol=.00001)
        if side=='P1':
            assert o['removable'] and v[:,0].min()<0<v[:,0].max()
            assert o.users_collection[0]==next(q for q in scene.objects if q.get('part')=='P1-A').users_collection[0]
            assert abs(o['paperAreaMM2']-2893.2272)<.01
        else:
            bound=panels[side]
            close(bound.dimensions[:2],(380,570),side)
            x=read(bound.data.vertices,'co',3,np.float32)[:,0]
            close([x.min(),x.max()],(-380,0)if side=='上游'else(0,380),side)
            cutpoints[side]=sorted(v[(abs(v[:,0])<.0001)&(abs(v[:,1])<284),1].tolist())
    close(cutpoints['上游'],cutpoints['下游'],'island cut')
    assert len(cutpoints['下游'])==2
    assert abs(area-760*570)<.08,area
    return round(area,4)


def cameras(scene,parts,frames):
    assert scene.camera.name==CAMERAS[0]
    assert sum(1 for q in scene.objects if q.type=='CAMERA')==len(CAMERAS)
    assert scene.frame_start==1 and scene.frame_end==len(CAMERAS)
    assert len(scene.timeline_markers)==len(CAMERAS)
    checks={}
    log=json.loads((WORK/'render.json').read_bytes())if frames else None
    if log:assert log['source']==scene['Kit SHA256']
    names=[None,'T2_U','T1','P1-C','T5_U','A06','B2','E1','T6','C1']
    for i,(name,key)in enumerate(zip(CAMERAS,names),1):
        scene.frame_set(i)
        ob=scene.camera
        assert ob.name==name
        if key is None:coords=[(x,y,0.)for x in (-380,380)for y in (-285,285)]
        else:
            obj=parts[key]
            coords=[obj.matrix_world@Vector(c)for c in obj.bound_box]
        projected=[world_to_camera_view(scene,ob,Vector(v))for v in coords]
        assert all(p.z>0 and 0<p.x<1 and 0<p.y<1 for p in projected),(name,key,projected)
        if frames:
            f=FRAMES/(name+'.jpg')
            assert sha(f.read_bytes())==log['frames'][name]['sha256'],name
            image=bpy.data.images.load(str(f))
            try:
                width,height=image.size
                assert [width,height]==log['resolution']
                pix=np.empty(width*height*4,'f')
                image.pixels.foreach_get(pix)
                sample=pix.reshape(-1,4)[::61,:3]
                assert sample.std()>.04 and .08<sample.mean()<.97
            finally:
                bpy.data.images.remove(image)
            checks[name]=dict(size=[width,height],bytes=f.stat().st_size,**log['frames'][name])
    scene.frame_set(1)
    return checks,log


def main():
    assert bpy.app.background and Path(bpy.data.filepath).samefile(MODEL)
    scene=bpy.context.scene
    assert scene.render.engine=='CYCLES'and scene.unit_settings.length_unit=='MILLIMETERS'
    assert abs(scene.unit_settings.scale_length-.001)<1.e-8
    raw=(TMP/'view.json').read_bytes()
    assert scene['Kit SHA256']==sha(raw)
    kit=json.loads(raw)
    assert kit['rows']==json.loads((TMP/'rows.json').read_bytes())
    rows=kit['rows']
    objs=[o for o in scene.objects if 'part'in o]
    parts={o['part']:o for o in objs}
    assert len(parts)==len(objs)==len(rows)==337 and set(parts)=={q['id']for q in rows}
    assert Counter(o['group']for o in objs)==GROUPS
    count=Counter(o['side']for o in objs)
    assert count=={'上游':195,'下游':138,'合板':4}
    assert {o['part']for o in objs if o['group']=='Railway'}=={
        'T6C','T6D','T6','T6F','T6G',*(f'T6P{i:02}'for i in range(1,16))}
    assert sum(o['units']for o in objs)==600
    assert sum(o['units']for o in objs if o['part'].startswith('L'))==100
    assert sum(o['units']for o in objs if o['part'].startswith('A'))==300
    assert len([o for o in objs if o['part'].startswith('D')])==200
    checked=[part_check(r,parts[r['id']],kit)for r in rows]
    addresses=assembly_tables(parts)
    im=materials(scene,kit)
    area=paper_check(scene,im)
    frames,log=cameras(scene,parts,'--no-render'not in sys.argv)
    bpy.ops.file.report_missing_files()
    result=dict(reopened=True,scale=1600,mmPerUnit=1,objects=len(objs),homes=600,addresses=addresses,groups=GROUPS,
                panelCounts=dict(count),cameras=len(CAMERAS),calibratedBoardMM=[760,570],seamMM=380,
                removableParts=sorted(JOINT),islandPaperRemovable=True,totalPaperAreaMM2=area,
                packedTextures=1,packedTerrainSize=list(im.size),groundSHA256=scene['Ground SHA256'],
                namedMaterials=True,placementChecked=True,verified3MF=len(checked),
                maxVertexDeviationMM=max(s[0]for s in checked),vertices=sum(s[1]for s in checked),
                triangles=sum(s[2]for s in checked),materialSlots=sum(s[3]for s in checked),
                frames=frames,blendSHA256=sha(MODEL.read_bytes()),bytes=MODEL.stat().st_size)
    if log:
        result.update(engine=log['engine'],devices=log['devices'],samples=log['samples'])
    print('Verified',len(objs),'parts, all vertices and materials,',len(frames),'images',flush=True)
    target=WORK/('audit.json'if log else 'geometry.json')
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':main()
