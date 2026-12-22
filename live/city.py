"""Generate a new full-size and animated Silverville, independent of the scale model file."""
import bpy, math,sys,random,os,json,time
from math import sin,cos,pi,hypot
from mathutils import Vector,Matrix
from pathlib import Path
from bisect import bisect
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'live'),str(root/'blender')]
from urban_utils import Urban,mat
from animate import curves,actor_animation,prototypes,FPS,END
from lighting import compositor
from trees import add_trees
from banks import add_banks
from ridge import add_landscape
from railway import build_line
from neighborhood import build_neighborhood
from facades import build_facades
from promenade import add_promenade
from park import add_park
from crossings import build_crossings
from avenues import build_avenues
from pack_live import bake
from valley import build_valley
from riverfront.nuclear import add_station, retire_yard
tmp=root/'tmp/live'
data=json.loads((tmp/'plan.json').read_text())
ground=json.loads((tmp/'ground.json').read_text())
motion=json.loads((tmp/'movement.json').read_text())
lots=data['lots']
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='01 • Silverville Live | 银溪河谷'
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1;sc.unit_settings.length_unit='METERS'
sc.render.engine='CYCLES';sc.render.fps=FPS;sc.frame_end=END
sc.sync_mode='FRAME_DROP'
sc.cycles.device='GPU'
sc.cycles.samples=24
sc.render.preview_pixel_size='2'
sc.cycles.preview_samples=8
sc.cycles.use_preview_denoising=True
sc.cycles.preview_denoising_start_sample=2
sc.cycles.preview_denoiser='AUTO'
sc.cycles.use_denoising=True;sc.cycles.max_bounces=4
sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=3
sc.cycles.sample_clamp_indirect=3
sc.cycles.adaptive_threshold=.035;sc.render.resolution_percentage=100
sc.render.resolution_x=1920;sc.render.resolution_y=1080
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.52
sc.render.image_settings.file_format='PNG'
sc.render.use_persistent_data=True
sc.render.use_motion_blur=False
sc.render.filepath='//renders/live-'
sc.world=bpy.data.worlds.new('placeholder')
sc['Geometry']='Organic plan • metres • transport animation at 24fps'
rng=random.Random(1823)
def folder(name):
    c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
def aim(ob,at,target):
    ob.location=at;ob.rotation_euler=(Vector(target)-Vector(at)).to_track_quat('-Z','Y').to_euler()
def geom(coll,name,vs,fs,material):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vs,[],fs); mesh.update()
    ob=bpy.data.objects.new(name,mesh);coll.objects.link(ob)
    mesh.materials.append(material)
    return ob
def flag_all(collection,key,value=True):
    for ob in collection.all_objects:ob[key]=value
def uv(ob,scale=1.):
    mesh=ob.data
    coords=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get('co',coords)
    idx=np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get('vertex_index',idx)
    if len(idx):
        layer=mesh.uv_layers.new(name='SurfaceUV')
        layer.uv.foreach_set('vector',np.ravel(coords.reshape(-1,3)[idx,:2]/scale))
def slab(name,tris,z,material,base):
    vs=[];fs=[]; ix={}
    for points in tris:
        face=[]
        for x,y in points:
            if (x,y) not in ix:ix[x,y]=len(vs);vs.append((x,y,z))
            face.append(ix[x,y])
        if len(set(face))==3:fs.append(face)
    ob=geom(base,name,vs,fs,material);uv(ob)
    ob['surface']=name
    return ob
def land_strip(name,points,z,material):
    vs=[(x,y,z) for l,y,r in points for x in [l,r]]
    faces=[(i,i+1,i+3,i+2) for i in range(0,len(vs)-2,2)]
    ob=geom(surface,name,vs,faces,material)
    uv(ob);ob['surface']=name
    return ob
# Reuse only the individual public buildings. The enclosed urban plan and its
# presentation board are not loaded. Each new location follows a different frontage.
names=['office','market','city','hospital','sports','campus','utility','industry']
with bpy.data.libraries.load(str(root/'output/models/Silverville.blend'),link=False) as (src,dst):
    dst.objects=list(names)
    dst.materials=['Meadow · a6cb73','Meadow · 97c665','Sandstone · e5decb','Water · water']
    dst.worlds=['Evening | 金色时刻','Valley daylight']
sc.world=dst.worlds[0]
dst.worlds[1].use_fake_user=True
buildings=folder('01   Landmarks   •   公共建筑')
marks=[]
for obj in dst.objects:
    d=next(l for l in lots[:8] if l['type']==obj.name)
    obj.location=(d['x'],d['y'],.145);obj.rotation_euler.z=d['a']
    obj.scale=(d['scale'],)*3
    for mod in obj.modifiers:mod.show_viewport=False
    buildings.objects.link(obj)
    for k in ['module_width_mm','module_depth_mm']:
        if k in obj:del obj[k]
    marks.append([obj.name,d['x'],d['y'],d['h']*d['scale']])
retire_yard(bpy.data.objects['industry'])
add_station(buildings,data)
# Split rotor triangles from each turbine using connected strips behind its nose.
def turbines():
    ob=bpy.data.objects['utility']
    data=ob.data;ids=[]
    for i,(x,h) in enumerate([(-26.5,38),(0,42),(26.5,38)]):
        def hub(v):
            X,Y,Z=v
            return abs(X-x)<12.9 and abs(Z-h)<12.9 and 17.58<Y<20.025
        selection=[p for p in data.polygons if all(hub(data.vertices[v].co)for v in p.vertices)]
        verts=[];faces=[];mats=[]
        for p in selection:
            ids.append(p.index);face=[]
            for k in p.vertices:
                face.append(len(verts));verts.append(data.vertices[k].co-Vector((x,19.55,h)))
            faces.append(face);mats.append(p.material_index)
        m=bpy.data.meshes.new('Rotor %d'%i);m.from_pydata(verts,[],faces)
        for material in data.materials:m.materials.append(material)
        m.polygons.foreach_set('material_index',mats);m.update()
        o=bpy.data.objects.new(m.name,m);buildings.objects.link(o)
        o.parent=ob;o.location=(x,19.55,h)
        o['rotor']=i+1
        curves(o,[('rotation_euler',1,[1,END+1],[0,2*pi*(29+i)],True)])
    import bmesh
    bm=bmesh.new();bm.from_mesh(data);bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.faces[i]for i in ids],context='FACES')
    bm.to_mesh(data);bm.free();data.update()
turbines()
grass,park,pavement,watermat=dst.materials
# Use the existing packed CC0 material set and actual map dimensions, in metres.
def asphalt():
    a=mat('Clean asphalt','#55565a',.8)
    n=a.node_tree.nodes;link=a.node_tree.links.new
    p=n.get('Principled BSDF')
    tc=n.new('ShaderNodeTexCoord');tc.location=(-1070,40)
    m=n.new('ShaderNodeVectorMath');m.operation='SCALE';m.location=(-855,45);m.inputs['Scale'].default_value=1/4.3
    link(tc.outputs['UV'],m.inputs[0])
    for i,s in enumerate(['diff','nor_gl','rough']):
        tex=n.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(root/'assets/pbr'/('clean_asphalt_'+s+'_1k.jpg')),check_existing=True)
        if i:tex.image.colorspace_settings.name='Non-Color'
        tex.image.pack();tex.location=(-600,390-309*i);link(m.outputs[0],tex.inputs[0])
        if i==1:
            bump=n.new('ShaderNodeNormalMap');bump.location=(-256,-90)
            bump.inputs[0].default_value=.47;link(tex.outputs[0],bump.inputs[1]);link(bump.outputs[0],p.inputs['Normal'])
        else:link(tex.outputs[0],p.inputs['Roughness' if i==2 else 'Base Color'])
    return a
surface=folder('02   Land and avenues   •   河岸与道路')
river=data['river']
island=data['island']
land_strip('Lawn west',[[-1750,y,x] for x,y,_ in river],0,grass)
land_strip('Lawn east',[[x,y,1750] for _,y,x in river],0,grass)
land_strip('Island green',island,.155,park)
water=land_strip('Running water',[[-250,y,250]for _,y,_ in river],-2.6,watermat)
water['skip_web']=True
# Move the ripples smoothly along the current.
nt=watermat.node_tree
scale=next(n for n in nt.nodes if n.type=='VECT_MATH')
translate=nt.nodes.new('ShaderNodeVectorMath');translate.operation='ADD'
translate.location=(-823,321)
nt.links.new(scale.outputs[0],translate.inputs[0])
noise=next(n for n in nt.nodes if n.type=='TEX_NOISE')
nt.links.new(translate.outputs[0],noise.inputs['Vector'])
translate.inputs[1].default_value[1]=0;translate.inputs[1].keyframe_insert(data_path='default_value',index=1,frame=1)
translate.inputs[1].default_value[1]=43.;translate.inputs[1].keyframe_insert(data_path='default_value',index=1,frame=END+1)
for title,z,material in [('asphalt',.07,asphalt()),('pavement',.12,pavement),
    ('kerb',.135,mat('Kerbstone','#e8ddca',.8)),('promenade',.193,pavement),
    ('yard',.155,park),('plaza',.145,pavement)]:
    slab(title,ground[title],z,material,surface)
rim=Urban('02b  Quays and edge courses   •   驳岸')
stone=mat('Basalt riverwall','#837c70',.84)
white=mat('Water edge','#cabc9f')
for contour,hi in [(river,0.),(island,.155)]:
    for s in (0,2):
        for a,b in zip(contour,contour[1:]):
            x1,y1,x2,y2=a[s],a[1],b[s],b[1]
            sign=1 if s==0 else -1
            if contour==island:sign=-sign
            rim.face([(x1,y1,-4),(x2,y2,-4),(x2,y2,hi),(x1,y1,hi)][::sign],stone)
            if abs(y1)<560:rim.beam((x1,y1,hi-.12),(x2,y2,hi-.12),.19,white,5)
# Flush, shallow service entry from the east-bank asphalt to the E3 apron.
rim.face(ground['apronRamp'][::-1],pavement)
for edges in ['edge','side']:
    for ring in ground[edges]:
        for (x1,y1),(x2,y2) in zip(ring,ring[1:]):
            rim.face([(x1,y1,.01),(x2,y2,.01),(x2,y2,.12),(x1,y1,.12)],white)
rim.box(-25.21,-45,.208,44.81,6.39,.036,mat('Stone walkway','#d8c09d',.75))
rim.finish()
build_crossings(data);build_avenues(data);add_promenade(island,data['walkway'],ground['trees'])
build_neighborhood([l for l in lots if l['type'] in ('detached','row','apartment')])
build_facades(lots[14:])

# Piers must never land on a carriageway. Test against the swept widths of all roads.
def segments(roads):
    ans=[]
    for rd in roads:
        v=np.array(rd['points'])
        ans.append(np.column_stack((v[:-1],v[1:],np.full(len(v)-1,rd['w']*.5+rd['sw']))))
    return np.vstack(ans)
seg=segments(data['roads'])
p0=seg[:,:2];diff=seg[:,2:4]-p0;len2=np.sum(diff*diff,axis=1)
def pierclear(x,y,r):
    rel=np.array([x,y])-p0
    delta=rel-np.clip((rel*diff).sum(axis=1)/len2,0,1)[:,None]*diff
    return np.min((delta**2).sum(axis=1)-(seg[:,4]+r)**2)>0
build_line(data['rail'],data['river'],pierclear)
from riverfront.noise import add_noise, web_screens
rail_noise=add_noise(data)
assert data['railScreens']==web_screens(rail_noise), 'Rebuild plan.json before the city'
(tmp/'rail-noise.json').write_text(json.dumps(rail_noise,ensure_ascii=False,indent=2),encoding='utf8')
def detail_stops():
    m=Urban('06   Local transit   •   公交站')
    roof=mat('Stops • enamel','#00777e',.42,.35)
    brass=mat('Stops • rail','#364850',.23,.76)
    pane=mat('Stops • glass','#52787c',.16,.46)
    light=mat('Stops • light','#ffd695',.28,0,3.5)
    seat=mat('Stops • bench','#c98961',.65)
    for x,y,a,i,s in motion['stops']:
        def piece(u,v,z,w,d,h,ma):
            m.box(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z,w,d,h,ma,a)
        piece(0,-.3,3,8.9,2.12,.17,roof)
        piece(0,.66,2.945,8.7,.116,.09,light)
        for off in [-4.05,0,4.05]:
            piece(off,-.98,1.55,.16,.16,2.9,brass)
        for i in (-2,2):
            piece(i,-1,1.68,3.84,.055,2.07,pane)
            piece(i,-.62,.63,3.5,.5,.16,seat)
            for u in (-1,1):piece(i+u,-.6,.345,.16,.23,.53,brass)
        piece(4.89,-.36,1.56,.11,.11,2.94,brass)
        piece(4.91,-.36,3.21,.95,.1,.85,roof)
        piece(4.91,-.3,3.21,.52,.05,.246,light)
    return m.finish()
detail_stops()
from riparian import shore_detail,boatwake,bank_clearance
from riverfront.trees import tree_clearance
shore_detail(data,ground['trees'])
add_park(data,ground['trees'])
clear_tree=tree_clearance(data)
ground['trees']=[t for t in ground['trees'] if not (abs(t[1]+45)<4 and -117<t[0]<74) and clear_tree(*t[:3])]
(tmp/'plants.json').write_text(json.dumps(ground['trees'],separators=(',',':')))
bpy.context.view_layer.update()
library=prototypes()
valley=build_valley(data)
if '--no-web' not in sys.argv:bake(tmp/'geometry.gz',sc,library)
# Keep light-weight plants in the viewport. The high-detail instanced meshes
# only participate in offline renders.
forest=[(x,-y,h,0,k) for x,y,h,k in ground['trees']]
for j in range(3350):
    x,y=rng.uniform(-1540,1540),rng.uniform(-1360,1450)
    d=math.hypot(x,y)
    if d<790 or abs(x)<140:continue
    if d<1220 and not pierclear(x,y,3):continue
    h,style=rng.uniform(8,24),int(rng.random()<.77)
    if clear_tree(x,y,h):forest.append((x,-y,h,0,style))
# For street trees and far forestry use truly instanced high and low variants.
woods=add_trees(forest)
woods.hide_viewport=True
flag_all(woods,'skip_web')
proxies=Urban('Preview • light trees')
leaf=[mat('Tree '+str(i),c)for i,c in enumerate(['#51794d','#407654','#587f35','#86a342','#43724a'])]
for x,y,h,g,style in forest:
    if abs(x)>825 or abs(y)>825:continue
    proxies.cyl(x,-y,.53*h,.25*h,.1*h if style else .235*h,.65*h,rng.choice(leaf),5)
    proxies.cyl(x,-y,.855*h,.17*h if style else .235*h,.036*h,.31*h,rng.choice(leaf),5)
cheap=proxies.finish();cheap.hide_render=True
# River-edge vegetation and stones.
reeds=add_banks({'banks':[(x,-y,r)for x,y,r in river if abs(y)<310],'island':[(x,-y,r)for x,y,r in island]},clear=bank_clearance(data))
reeds.hide_viewport=True
valley.hide_viewport=True
ridge=add_landscape()
for ob in ridge.objects:
    ob.scale=(2.65,1.49,1.95);ob.location.y+=1130
ridge.hide_viewport=True
# Small distant tree islands on both ends of the valley.
poles=folder('07   Evening lights   •   灯光')
def point(x,y,z,power,radius=.8,col=(1,.465,.16)):
    lamp=bpy.data.lights.new('Lamp','POINT')
    lamp.energy=power;lamp.color=col;lamp.shadow_soft_size=radius;lamp.use_shadow=False
    obj=bpy.data.objects.new('Street lantern',lamp);obj.location=(x,y,z);poles.objects.link(obj)
for x,y,a,i,s in motion['stops']:point(x,y,2.72,90)
for x in range(-34,132,17):point(x,102+x*.134,2.4,102)
for x in range(-100,67,15):point(x,-47.73,1.93,86)
for x,y in data['walkway'][::9]:point(x,y,3.68,95)
for x,y in [(-39,-84),(-44,-67),(-16,-6),(-5,-12)]:point(x,y,3.24,152)
for l in lots:
    if l['type'] in ('hotel','spire','office','shop','market') and l['lod']<2:
        r=.5*l['d']+1.35
        point(l['x']+r*sin(l['a']),l['y']-r*cos(l['a']),3.44,161)
for x in range(-220,206,24):point(x,242,18.2,94,1.,(.45,.72,1))
sun=bpy.data.lights.new('Raking sun','SUN');sun.energy=1.34;sun.angle=.057;sun.color=(1,.56,.269)
sunob=bpy.data.objects.new('Afternoon sun',sun);poles.objects.link(sunob);aim(sunob,(402,751,332),(0,0,0))
for lamp in poles.objects:lamp.hide_select=True
compositor(sc)
def camera(name,at,to,lens):
    obj=bpy.data.objects.new(name,bpy.data.cameras.new(name))
    sc.collection.objects.link(obj)
    obj.data.clip_end=10500;obj.data.clip_start=.2;obj.data.lens=lens
    aim(obj,at,to)
    return obj
cameras=[
    camera('01 • River bend', (94,-258,81),(-52,72,34),25.5),
    camera('02 • Silver Market', (-66,-198,20),(-96,79,37),24),
    camera('03 • Footbridge',(-57,-142,11),(-9,36,11),24),
    camera('04 • Station', (74,157,31),(0,247,22),32),
    camera('05 • Across town',(-384,-90,175),(-28,14,12),26),
    camera('06 • Overhead plan',(0,0,1275),(0,0,0),42),
]
sc.camera=cameras[0]
from legend import classroom_overlay
classroom=classroom_overlay(sc,tmp)
classroom.cycles.device='GPU'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            s=area.spaces.active;s.clip_end=10000;s.clip_start=.38
            s.overlay.show_overlays=False
            s.shading.type='SOLID';s.shading.color_type='MATERIAL'
            s.region_3d.view_distance=900
            s.region_3d.view_perspective='CAMERA';s.region_3d.view_camera_zoom=3
sc.frame_set(1)
print('LIVE static scene ready',len(sc.objects),'objects',flush=True)
actors=actor_animation(motion,library)
for ob in actors['water'].objects:
    boatwake(ob,'ferry' in ob.name)
sc.frame_set(1)
bpy.context.view_layer.update()
print('LIVE animated objects',[(key,len(gr.objects))for key,gr in actors.items()],flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'output/models/Silverville-Live.blend'),compress=True)


