"""1∶1600 成品装配与摄影。从已验证的独立 3MF 读回彩色实物网格。

& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P live/board/print1600/assembly.py

-- --draft 先在暂存目录渲染低分辨率校样。-- --only 02 03 仅渲染这些机位。
正常构建不覆盖已有成果。明确重建时用 -- --replace。
"""
import argparse
import base64
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
TMP=ROOT/'tmp/scratch/print1600'
WORK=TMP/'blender'
OUT=ROOT/'output/Silverville-Print-1600'
MODEL=OUT/'Silverville-Assembly-1600.blend'
FRAMES=OUT/'Preview'
WORK.mkdir(exist_ok=True,parents=True)
WIDTH,DEPTH,SEAM=760.,570.,380.
GROUPS={'Buildings':'主体 · Buildings','Houses':'独栋 · Houses','Bridges':'桥梁 · Bridges',
        'Railway':'城铁 · Rail','Riverside':'滨水 · Riverside','Shelters':'站亭 · Bus'}
SIDES={'上游':'01  上游 · Upstream','下游':'02  下游 · Downstream','合板':'03  合板 · Removable'}
EXPECTED={'Buildings':73,'Houses':200,'Bridges':20,'Railway':20,'Riverside':4,'Shelters':20}
RES=(2700,1800)


def options():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--draft',action='store_true')
    p.add_argument('--replace',action='store_true')
    p.add_argument('--only',nargs='+')
    p.add_argument('--no-render',action='store_true')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else [])


def rgb(hexcode):
    values=bytes.fromhex(hexcode.lstrip('#'))
    def linear(k):
        u=k/255.
        return u/12.92 if u<=.04045 else ((u+.055)/1.055)**2.4
    return (*map(linear,values[:3]),1.)


def collection(parent,name):
    c=bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def material(name,color,rough=.57,spec=.28,rounding=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=rgb(color)
    m.roughness=rough
    tree=m.node_tree
    bsdf=tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value=m.diffuse_color
    bsdf.inputs['Roughness'].default_value=rough
    bsdf.inputs['Specular IOR Level'].default_value=spec
    if rounding:
        # Soft die edges in Cycles affect the reflection only. Do not bevel,
        # remesh, weld or otherwise alter the actual manufactured mesh.
        bevel=tree.nodes.new('ShaderNodeBevel')
        bevel.location=(-350,-100)
        bevel.inputs['Radius'].default_value=rounding
        bevel.samples=3
        tree.links.new(bevel.outputs['Normal'],bsdf.inputs['Normal'])
    return m


def palette(kit):
    colors={}
    for code,(cn,hexcode)in kit['palette'].items():
        rough,spec={'Solar':(.28,.39),'Slate':(.55,.27),'Stone':(.62,.24),
                    'Ivory':(.51,.31),'Clay':(.66,.23)}.get(code,(.56,.28))
        m=material(code+' / '+cn,hexcode,rough,spec,.055)
        m['Palette']=code
        m['sRGB']=hexcode
        colors[code]=m
    return colors


def mesh_object(layer,name,v,f):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],f)
    mesh.update()
    ob=bpy.data.objects.new(name,mesh)
    layer.objects.link(ob)
    return ob


def install(row,geometry,layer,colors):
    key=row['id']
    offset=0
    coords,faces,slots,indices=[],[],[],[]
    for i,piece in enumerate(geometry):
        v=np.frombuffer(base64.b64decode(piece['xyz'],validate=True),dtype='<f4').reshape(-1,3)
        f=np.frombuffer(base64.b64decode(piece['tri'],validate=True),dtype='<u2').reshape(-1,3)
        assert f.max()<len(v) and np.isfinite(v).all(),key
        coords.append(v)
        faces.append(f.astype('i4')+offset)
        indices.append(np.full(len(f),i,'i4'))
        offset+=len(v)
        slots.append(colors[piece['shade']])
    xyz=np.vstack(coords).astype(float)
    w,d,h=row['dims']
    xyz[:,0]-=w/2
    if row.get('arch'):
        assert abs(row['tilt']-math.pi/2)<1.e-5
        xyz[:,1],xyz[:,2]=h/2-xyz[:,2].copy(),xyz[:,1].copy()
    else:
        assert abs(row.get('tilt',0.))<1.e-5,key
        xyz[:,1]-=d/2
    ob=mesh_object(layer,key+' • '+row['name'],xyz.tolist(),np.vstack(faces).tolist())
    for m in slots:ob.data.materials.append(m)
    ob.data.polygons.foreach_set('material_index',np.concatenate(indices))
    ob.data.update()
    ob.location=(row['x']-SEAM,DEPTH/2-row['y'],row.get('elevation',0))
    ob.rotation_euler.z=row['angle']
    ob['part']=key
    ob['side']=row['side']
    ob['group']=row['group']
    ob['dimensions_mm']=row['dims']
    ob['drawing_mm']=[row['x'],row['y']]
    ob['units']=row['units']
    ob['plate']=row['plate']
    if 'job'in row:ob['job']=row['job']
    if 'standard'in row:ob['standardPlate']=row['standard']
    ob['members']=' '.join(row.get('members',[]))
    ob['removable']=row['side']=='合板'
    if 'span'in row:ob['span']=row['span']
    return ob


def block(layer,name,center,size,mat):
    x,y,z=center
    w,d,h=size
    co=[(x+i*w/2,y+j*d/2,z+k*h)for k in (-1,0)for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    ob=mesh_object(layer,name,co,faces)
    ob.data.materials.append(mat)
    return ob


def unwrap(mesh):
    layer=mesh.uv_layers.new(name='Paper')
    for loop in mesh.loops:
        v=mesh.vertices[loop.vertex_index].co
        layer.data[loop.index].uv=(v.x/WIDTH+.5,v.y/DEPTH+.5)


def paper(terrain):
    m=material('纸面 / Silverville 1∶1600','#EAEBD6',.79,.15)
    nt=m.node_tree
    tex=nt.nodes.new('ShaderNodeTexImage')
    image=bpy.data.images.load(str(terrain),check_existing=True)
    assert image.size[0]*3==image.size[1]*4,tuple(image.size)
    image.pack()
    image.filepath='//Terrain.png'
    tex.image=image
    tex.location=(-430,250)
    tex.extension='EXTEND'
    tex.interpolation='Linear'
    tex.select=True
    nt.nodes.active=tex
    nt.links.new(tex.outputs['Color'],nt.nodes['Principled BSDF'].inputs['Base Color'])
    return m


def island_outline(rows):
    # Recover the archived island through the pose of its actual pavilions.
    # No shapely, label-dependent crop or raster tracing is needed in Blender.
    import gzip,re
    raw=gzip.decompress((ROOT/'assets/closeup/studio-board.gz').read_bytes())
    atlas=json.loads(re.search(rb'<script id="data"[^>]*>([^<]+)',raw)[1])
    ring=next(z for z in atlas['zones']if z['id']=='P1')['lines'][0]
    a=rows['P1-A']
    old=a['sourcePose']
    angle=a['angle']-old['angle']
    c=math.cos(angle)*1.25
    s=math.sin(angle)*1.25
    def project(x,y):
        dx,dy=x-old['x'],y-old['y']
        return a['x']-380+dx*c+dy*s,285-a['y']+dx*s-dy*c
    for key in ('P1-B','P1-C'):
        r=rows[key]
        pos=project(r['sourcePose']['x'],r['sourcePose']['y'])
        assert np.allclose(pos,(r['x']-380,285-r['y']),atol=.00005,rtol=0)
    pts=[project(380+(x-420)*.9,285+(y-297)*.9)for x,y,*_ in ring]
    if math.dist(pts[0],pts[-1])<.0001:pts.pop()
    return pts


def island_notch(pts,side):
    # The outline straddles the join once. Make the two loose paper skins
    # and the removable island share exactly the same two cut intersections.
    inside=lambda p: p[0]<0 if side=='上游' else p[0]>0
    entry,=[i for i,p in enumerate(pts)if inside(p)and not inside(pts[i-1])]
    path=pts[entry:]+pts[:entry]
    finish=next(i for i,p in enumerate(path)if not inside(p))
    def cross(a,b):
        return 0.,a[1]-a[0]*(b[1]-a[1])/(b[0]-a[0])
    segment=[cross(path[-1],path[0]),*path[:finish],cross(path[finish-1],path[finish])]
    if (segment[0][1]<segment[-1][1])!=(side=='上游'):segment.reverse()
    return segment


def print_skin(layer,name,points,skin):
    area=sum(x*v-y*u for (x,y),(u,v)in zip(points,points[1:]+points[:1]))*.5
    if area<0:points=list(reversed(points))
    # Use a single planar face. Blender's triangulation preserves the outline.
    ob=mesh_object(layer,name,[(x,y,-.002)for x,y in points],[tuple(range(len(points)))])
    ob.data.materials.append(skin)
    ob['paperAreaMM2']=abs(area)
    unwrap(ob.data)
    total=sum(f.area for f in ob.data.polygons)
    assert math.isclose(total,abs(area),rel_tol=.00001)
    return ob


def boards(layers,terrain,rows,loose):
    edge=material('底板切面 / Paper edge','#DED6BE',.83)
    skin=paper(terrain)
    water=material('岛下衬色 · Water','#C3DCD2',.76,.16)
    pts=island_outline(rows)
    paper_pieces=[]
    for i,side in enumerate(('上游','下游')):
        sheet=collection(layers[side],side+' 00 · 彩印底板')
        x=(-1 if not i else 1)*190.
        ob=block(sheet,side+' · 380 × 570 mm',(x,0.,-.104),(380.,570.,4.),edge)
        ob['board']=side
        ob['board_size_mm']=[380.,570.]
        ob.data.materials.append(water)
        ob.data.polygons[1].material_index=1
        cut=island_notch(pts,side)
        if not i:
            frame=[(-380.,-285.),(0.,-285.),*cut,(0.,285.),(-380.,285.)]
        else:
            frame=[(0.,-285.),(380.,-285.),(380.,285.),(0.,285.),*cut]
        surface=print_skin(sheet,side+' · 沿岛裁切',frame,skin)
        surface['paper']=side
        paper_pieces.append(surface)
    island=print_skin(loose,'P1 · 可拆河心岛纸面',pts,skin)
    island['paper']='P1'
    island['removable']=True
    paper_pieces.append(island)
    assert abs(sum(p['paperAreaMM2']for p in paper_pieces)-760*570)<.01
    # The join ends at the island contour and resumes on its opposite bank.
    seam=collection(layers['合板'],'合板 00 · 板缝')
    tint=material('拼缝','#697775',.85)
    for j,(lo,hi) in enumerate([(-285.,cut[-1][1]),(cut[0][1],285.)]):
        block(seam,'X = 380 mm · 中缝 '+str(j+1),(0.,(lo+hi)/2,-.0004),(.19,hi-lo,.002),tint)


def lighting(studio):
    # Fixed product-photography setup, consistent shadows across the series.
    table=block(studio,'摄影台 · Matte slate',(0,0,-4.115),(5000,5000,8),
                material('暖灰绿 / Studio table','#657A76',.83,.15))
    table.hide_viewport=True
    for title,source,strength,tint,width in (
        ('主光 · Window',(-.88,-.65,1.34),2.28,(1,.896,.745),.112),
        ('轮廓 · Skyline',(.51,.69,.95),.60,(.75,.87,1.),.30)):
        data=bpy.data.lights.new(title,'SUN')
        data.energy=strength
        data.color=tint
        data.angle=width
        lamp=bpy.data.objects.new(title,data)
        lamp.location=Vector(source)*600
        lamp.rotation_euler=(-Vector(source)).to_track_quat('-Z','Y').to_euler()
        studio.objects.link(lamp)
    # Two broad sources soften tower shadows. The camera uses millimetres
    # directly, so Cycles' inverse-square light power accounts for 1000².
    for title,source,tint,power,w,h in (
        ('柔光 · Warm softbox',(-355,-328,625),(1,.896,.745),570000,460,580),
        ('补光 · Cool softbox',(245,315,520),(.77,.89,1),435000,700,230)):
        data=bpy.data.lights.new(title,'AREA')
        data.shape='RECTANGLE'
        data.energy=power
        data.size=w
        data.size_y=h
        data.color=tint
        lamp=bpy.data.objects.new(title,data)
        lamp.location=Vector(source)
        lamp.rotation_euler=(-Vector(source)).to_track_quat('-Z','Y').to_euler()
        studio.objects.link(lamp)


def device(scene):
    addon=bpy.context.preferences.addons.get('cycles')
    if addon:
        prefs=addon.preferences
        for backend in ('OPTIX','CUDA','HIP','ONEAPI','METAL'):
            try:
                prefs.compute_device_type=backend
                prefs.refresh_devices()
                machines=[d.name for d in prefs.devices if d.type==backend]
                if not machines:continue
                for d in prefs.devices:d.use=d.type==backend
                scene.cycles.device='GPU'
                return backend,machines
            except (TypeError,RuntimeError):
                pass
    scene.cycles.device='CPU'
    return 'CPU',['CPU']


def studio_settings(scene,draft):
    scene.name='Silverville • 1∶1600 · 长边河谷'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.001
    scene.unit_settings.length_unit='MILLIMETERS'
    scene.world=bpy.data.worlds.new('Studio • Soft daylight')
    scene.world.color=(.305,.375,.465)
    scene.render.engine='CYCLES'
    scene.cycles.samples=6 if draft else 56
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=5
    scene.cycles.diffuse_bounces=3
    scene.cycles.glossy_bounces=3
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.053 if draft else .013
    scene.cycles.preview_samples=10
    scene.cycles.sample_clamp_indirect=3.
    scene.render.resolution_x,scene.render.resolution_y=RES
    scene.render.resolution_percentage=33 if draft else 100
    scene.render.use_persistent_data=True
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=96
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.41
    scene.render.filepath='//Preview/'
    scene['Source']='Silverville • long-axis board • one named mesh per printable 3MF part'
    scene['Scale']='1:1600 • 760 × 570 mm • seam X=380 • 1 mm = 1.6 m'
    scene['Placement']='Paper X right, Y down. World X=x−380, Y=285−y. North points left and 4.5° down.'
    scene['Transport']='先隐藏或取下「03 合板」，再分上游、下游。'
    scene['Use']='供装配与对色。实际生产读取 3MF 排盘。'
    scene['Calibration']='Backing shown at 4 mm. Paper and joint marks are visual guides.'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.clip_start=.04
                view.clip_end=7600
                view.shading.type='SOLID'
                view.shading.color_type='TEXTURE'
                view.overlay.show_overlays=False
                view.region_3d.view_perspective='CAMERA'
                view.region_3d.view_distance=880
                view.region_3d.view_camera_zoom=5
    return device(scene)

def camera(layer,key,target,ray,width,lens=70.):
    data=bpy.data.cameras.new(key)
    data.display_size=.9
    data.clip_start=.03
    data.clip_end=6500
    data.sensor_width=36
    data.sensor_fit='HORIZONTAL'
    if lens:
        data.type='PERSP'
        data.lens=lens
        distance=lens*width/data.sensor_width
    else:
        data.type='ORTHO'
        data.ortho_scale=width
        distance=1250.
    ob=bpy.data.objects.new(key,data)
    layer.objects.link(ob)
    ob.location=Vector(target)+Vector(ray).normalized()*distance
    ob.rotation_euler=(-Vector(ray)).to_track_quat('-Z','Y').to_euler()
    ob['focus_mm']=list(target)
    ob['field_mm']=width
    ob.data.dof.focus_distance=distance
    return ob


def compositions(layer):
    # The plate is not north-up. These targets are in physical millimetres
    # relative to its centre, with positive Y towards the top of the page.
    return [
        camera(layer,'01-Board',(0,0,1),(.069,-1,1.66),856,0),
        camera(layer,'02-NorthBridge',(-64,39,11),(.86,.63,.82),142),
        camera(layer,'03-Station',(-143,-105,21),(1,-.32,.63),190),
        camera(layer,'04-Island',(39,-3,4),(-.32,-1,1.7),177),
        camera(layer,'05-SouthBridge',(209,-29,2),(1,.33,.79),200),
        camera(layer,'06-Riverside',(196,-101,8),(-.47,.87,1.03),128),
        camera(layer,'07-MarketStreet',(-11,-97,22),(-.52,1,.65),193),
        camera(layer,'08-Power',(-314,232,10),(-.46,-.87,.47),144),
        camera(layer,'09-RailBridge',(-143,35,6),(1,-.49,.72),169),
        camera(layer,'10-CivicSquare',(-52,103,9),(-.57,-1,1.27),126),
    ]


def make(kit,terrain,draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    backend=studio_settings(scene,draft)
    rows={r['id']:r for r in kit['rows']}
    assert len(rows)==len(kit['rows'])==337
    assert sum(q['units']for q in rows.values())==600
    assert Counter(q['group']for q in rows.values())==EXPECTED
    assert {k for k,r in rows.items()if r['side']=='合板'}=={'B2','P1-A','P1-B','P1-C'}
    colors=palette(kit)
    groups={side:collection(scene.collection,label)for side,label in SIDES.items()}
    layers={}
    for j,(name,label)in enumerate(GROUPS.items(),1):
        for side,group in groups.items():
            n=sum(r['side']==side and r['group']==name for r in rows.values())
            if n:
                title=label
                if side=='合板':title='B2 · 办公园区'if name=='Buildings'else 'P1 · 河心公园'
                layers[side,name]=collection(group,f'{side} {j:02} · {title} / {n}')
    for key,r in rows.items():
        install(r,kit['meshes'][key],layers[r['side'],r['group']],colors)
    boards(groups,terrain,rows,layers['合板','Riverside'])
    studio=collection(scene.collection,'04  摄影 · Studio')
    lighting(studio)
    cameras=compositions(studio)
    scene.camera=cameras[0]
    scene.frame_start=1
    scene.frame_end=len(cameras)
    for i,cam in enumerate(cameras,1):
        mark=scene.timeline_markers.new(cam.name,frame=i)
        mark.camera=cam
    scene.frame_set(1)
    scene['Cameras']=f'1–{len(cameras)} • 在时间轴切换装配机位'
    scene['Parts']=len(rows)
    scene['Homes']=sum(r['units']for r in rows.values())
    bpy.context.view_layer.update()
    return scene,cameras,backend


def main():
    assert bpy.app.background and not bpy.data.filepath
    opts=options()
    view=TMP/'view.json'
    terrain=TMP/'Terrain.png'
    kit=json.loads(view.read_bytes())
    assert base64.b64decode(kit['terrain'])==terrain.read_bytes()
    output=WORK/'draft' if opts.draft else FRAMES
    output.mkdir(exist_ok=True,parents=True)
    if MODEL.exists() and not(opts.draft or opts.replace):
        raise FileExistsError(MODEL)
    scene,cameras,(engine,gpus)=make(kit,terrain,opts.draft)
    scene['Kit SHA256']=hashlib.sha256(view.read_bytes()).hexdigest()
    scene['Ground SHA256']=hashlib.sha256(terrain.read_bytes()).hexdigest()
    if opts.only:
        assert all(any(c.name==q or c.name[:2]==q for c in cameras)for q in opts.only)
    print('Cycles',engine,gpus,flush=True)
    if not opts.draft:
        bpy.context.preferences.filepaths.file_preview_type='NONE'
        bpy.context.preferences.filepaths.save_version=0
        result=bpy.ops.wm.save_as_mainfile(filepath=str(MODEL),compress=True,check_existing=False)
        assert 'FINISHED'in result
    if opts.no_render:return
    log={'engine':engine,'devices':gpus,'frames':{},'samples':scene.cycles.samples,
         'resolution':list(RES),'source':scene['Kit SHA256']}
    target=WORK/('draft.json'if opts.draft else'render.json')
    if opts.only and target.is_file():
        prev=json.loads(target.read_bytes())
        if prev['source']==log['source']:log['frames']=prev['frames']
    for i,cam in enumerate(cameras,1):
        if opts.only and cam.name not in opts.only and cam.name[:2]not in opts.only:continue
        path=output/(cam.name+'.jpg')
        if path.exists() and not(opts.draft or opts.replace):
            raise FileExistsError(path)
        scene.frame_set(i)
        assert scene.camera==cam
        scene.render.filepath=str(path)
        start=time.monotonic()
        assert 'FINISHED'in bpy.ops.render.render(write_still=True)
        log['frames'][cam.name]={'seconds':round(time.monotonic()-start,3),
                                 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        target.write_text(json.dumps(log,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
        print('Rendered',path,flush=True)


if __name__=='__main__':main()
