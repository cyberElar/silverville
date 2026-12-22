"""Build the Silverville scale model from the exact geometry used by the web version."""
import math, os, sys, bpy, json, random, bmesh
from pathlib import Path
from mathutils import Vector
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'blender'))
from trees import add_trees
from banks import add_banks
from ridge import add_landscape
from lighting import evening,compositor
from pbr import apply_surfaces
from math import sin, cos, pi
random.seed(1122)
draft='--draft' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=.001
sc.unit_settings.length_unit='MILLIMETERS'
sc.render.engine='CYCLES'
sc.cycles.samples=6 if draft else 40
sc.cycles.use_denoising=True
sc.cycles.max_bounces=5
sc.cycles.diffuse_bounces=2
sc.cycles.glossy_bounces=3
sc.cycles.sample_clamp_indirect=4
sc.cycles.adaptive_threshold=.055 if draft else .025
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=0
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    if any(d.type=='OPTIX' for d in prefs.devices):
        for d in prefs.devices:d.use=d.type=='OPTIX'
        sc.cycles.device='GPU'
except Exception as e:print(e)

def folder(name):
    ob=bpy.data.collections.new(name)
    sc.collection.children.link(ob)
    return ob
buildings=folder('01   Districts   |   街区')
env=folder('02   River and land   |   地形与水系')
light=folder('03   Cameras and light   |   灯光与机位')
studio=folder('04   Studio   |   展示台')
def col(hexcode):
    return tuple((int(hexcode[i:i+2],16)/255)**2.2 for i in (0,2,4))
surfaces={}
def material(code):
    if code in surfaces:return surfaces[code]
    typ='Limewash'
    color=col(code) if code!='water' else (.01,.17,.17)
    glass=code in '427682 254f61 487f90 326071 387188 548695 41717a 35636e 3d6374 345268 40869b'.split()
    if glass:typ='Glass'
    if code in 'a6cb73 97c665 bad68c 97bc70 65aa63 74b666 78a752 91b65d 749e57 88ae56 88ac62 709756 96b86f'.split():typ='Meadow'
    if code in 'c85b3d cb6c49 c96143 e18357 da7350 c66c4d 537789 466776 638599 cf5c39'.split():typ='Ceramic'
    if code in '858681 a4a59d'.split():typ='Macadam'
    if code in 'daa671 e3b67d 8d6144 c99159 ad8463 eccb99 b89367 ffedc6'.split():typ='Wood'
    if code in 'e5decb e8d9b9 e1d9ca f8e1b3 f6e6c1 e9ddc4 f7ebce e4cb93'.split():typ='Sandstone'
    if code=='water':typ='Water'
    if typ=='Meadow':color=tuple(x*y for x,y in zip(color,(.56,.70,.56)))
    if typ=='Macadam':color=(.108,.118,.126)
    if typ=='Water':color=(.011,.145,.161)
    m=bpy.data.materials.new(typ+' · '+code)
    surfaces[code]=m
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    nt=m.node_tree
    n=nt.nodes.new
    link=nt.links.new
    shader=nt.nodes.get('Principled BSDF')
    def val(key,v):shader.inputs[key].default_value=v
    val('Base Color',(*color,1))
    val('Roughness',.68)
    if typ=='Glass':
        val('Roughness',.153);val('Metallic',.56);val('Coat Weight',.59)
        val('Base Color',(*(v*.58 for v in color),1))
    if typ=='Water':
        val('Roughness',.115);val('IOR',1.336);val('Metallic',.26);val('Coat Weight',.44)
        val('Coat Roughness',.082)
    if typ=='Limewash':
        val('Roughness',.50)
        return m
    uv=n('ShaderNodeTexCoord');uv.location=(-1040,70)
    mul=n('ShaderNodeVectorMath');mul.operation='MULTIPLY';mul.location=(-840,60)
    mul.inputs[1].default_value={'Water':(.19,.84,1),'Glass':(.43,.43,.89),'Wood':(.33,1,5),'Meadow':(.34,.34,.34),'Ceramic':(2.8,1.9,4)}.get(typ,(1,1,1))
    link(uv.outputs['Object'],mul.inputs[0])
    noise=n('ShaderNodeTexNoise');noise.location=(-615,80)
    link(mul.outputs[0],noise.inputs[0])
    noise.inputs['Scale'].default_value=.29 if typ=='Glass' else 1.6
    noise.inputs['Detail'].default_value=5
    noise.inputs['Roughness'].default_value=.56
    ramp=n('ShaderNodeValToRGB');ramp.location=(-360,155)
    a,b=ramp.color_ramp.elements
    low,high={'Water':(.55,1.24),'Meadow':(.49,1.31),'Glass':(.29,1.02),'Wood':(.56,1.13),'Macadam':(.51,1.41)}.get(typ,(.69,1.1))
    a.position=.245;b.position=.752
    a.color=(*(c*low for c in color),1);b.color=(*(c*high for c in color),1)
    link(noise.outputs['Fac'],ramp.inputs[0]);link(ramp.outputs[0],shader.inputs['Base Color'])
    if typ!='Glass':
        bump=n('ShaderNodeBump');bump.location=(-260,-160)
        bump.inputs['Strength'].default_value=.48
        bump.inputs['Distance'].default_value={'Water':.105,'Meadow':.34,'Ceramic':.085,'Wood':.053}.get(typ,.11)
        link(noise.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs[0],shader.inputs['Normal'])
        if typ=='Water':link(bump.outputs[0],shader.inputs['Coat Normal'])
    return m

def mesh(name,verts,faces,codes,collection,center=(0,0,0),bev=0):
    data=bpy.data.meshes.new(name)
    center=Vector(center)
    data.from_pydata([Vector(v)-center for v in verts],[],faces)
    palette={code:i for i,code in enumerate(dict.fromkeys(codes))}
    for code in palette:data.materials.append(material(code))
    data.polygons.foreach_set('material_index',[palette[c] for c in codes])
    data.update()
    obj=bpy.data.objects.new(name,data);obj.location=center;collection.objects.link(obj)
    if bev>0:
        mod=obj.modifiers.new('Edge highlights','BEVEL')
        mod.width=bev;mod.segments=2;mod.use_clamp_overlap=False
        mod.limit_method='ANGLE';mod.angle_limit=.62
        mod.harden_normals=True
    return obj

layout=json.loads((root/'tmp/geometry.json').read_text(encoding='utf-8'))
blocks={}
for item in layout['meshes']:
    name=item['name']
    c=env if name in ('river','base','green','island','hills') else buildings
    b=0 if name in ['green','river','island','hills','base'] else (.018 if name in ('roads','walk','bridge') else .043)
    codes=item['colors']
    if name in ('office','market','hospital') or name.startswith(('flats','houses','town')):
        codes=['ecc17b' if k=='ffce83' else k for k in codes]
    blocks[name]=mesh(name,item['vertices'],item['faces'],codes,c,item['center'],b)
    if c==buildings and name not in ('bridge','walk','roads'):
        blocks[name]['module_width_mm']=86
        blocks[name]['module_depth_mm']=69
water=mesh('Silver Creek  |  银溪',[(-83,-225,-3.195),(83,-225,-3.195),(83,225,-3.195),(-83,225,-3.195)],[(0,1,2,3)],['004444'],env)
water.data.materials.clear()
water.data.materials.append(material('water'))
wood=add_trees(layout['trees'])
add_banks(layout)
apply_surfaces(root,surfaces,blocks.values())
horizon=add_landscape()
# For modelling, each editable neighbourhood carries its own street vegetation.
for p in wood.objects:
    x,y,_=p.location
    for obj in buildings.objects:
        if 'module_width_mm' not in obj:continue
        if abs(x-obj.location.x)<43 and abs(y-obj.location.y)<34.5:
            p.parent=obj;p.location-=obj.location;break

world=bpy.data.worlds.new('Valley daylight')
world.use_nodes=True;sc.world=world
wn=world.node_tree;bg=wn.nodes.get('Background')
sky=wn.nodes.new('ShaderNodeTexSky');sky.sky_type='MULTIPLE_SCATTERING'
sky.sun_disc=False;sky.sun_elevation=math.radians(36);sky.sun_rotation=math.radians(46)
sky.location=(-520,50)
bg.inputs['Strength'].default_value=.22
wn.links.new(sky.outputs[0],bg.inputs[0])
def aim(ob,pos,look):
    ob.location=pos;ob.rotation_euler=(Vector(look)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
def camera(name,pos,target,lens):
    cam=bpy.data.cameras.new(name)
    cam.clip_end=10000;cam.clip_start=.15;cam.lens=lens
    obj=bpy.data.objects.new(name,cam);light.objects.link(obj);aim(obj,pos,target)
    return obj
main=camera('01   Model   |   总览',(502,-1040,962),(0,0,7),58)
main.data.type='ORTHO';main.data.ortho_scale=835
low=camera('02   Waterfront   |   河心公园',(11,-162,10),(-51,35,30),21.5)
street=camera('03   Retail district   |   商业步道',(-85,-130,9),(-153,27,43),21.4)
sun=bpy.data.lights.new('Afternoon','SUN');sun.energy=4.1;sun.angle=.099
sun.color=(1,.858,.687)
sunobj=bpy.data.objects.new('Golden hour',sun);light.objects.link(sunobj);aim(sunobj,(-480,-334,600),(0,0,0))
stage=mesh('Surface',[(-2200,-2200,-14.86),(2200,-2200,-14.86),(2200,2200,-14.86),(-2200,2200,-14.86)],[(0,1,2,3)],['e5edf2'],studio)
night,toggle=evening(sc,folder('05   Evening lights   |   夜景'),surfaces,root,root/'assets/sky/qwantani_sunset_puresky_2k.hdr',angle=-131)
compositor(sc)
night.use_fake_user=True
world.use_fake_user=True
# Keep the two cameras and their environments accessible in the saved file.
def pose(aerial):
    sc.world=world if aerial else night
    toggle(not aerial)
    sun.energy=4.1 if aerial else .57
    sun.color=(1,.858,.687) if aerial else (1,.43,.163)
    aim(sunobj,(-480,-334,600) if aerial else (413,871,173),(0,0,0))
    sc.camera=main if aerial else low
    horizon.hide_render=aerial;horizon.hide_viewport=aerial
    studio.hide_render=not aerial;studio.hide_viewport=not aerial
    sc.view_settings.exposure=.03 if aerial else .23
    if aerial:sc.render.resolution_x,sc.render.resolution_y=(1050,740) if draft else (2520,1780)
    else:sc.render.resolution_x,sc.render.resolution_y=(1152,648) if draft else (2560,1440)
    sc.render.filepath=str(root/('tmp' if draft else 'output/images')/('Silverville-'+('aerial' if aerial else 'river')+'.png'))
    bpy.context.view_layer.update()
pose(True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.clip_end=11000
            space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
            space.region_3d.view_distance=720
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=5
sc['Model']='Silverville | APES • 600 × 450 mm'
sc['Cameras']='01 = aerial with staging collection 04. For camera 02, enable distant landscape and hide 04.'
bpy.context.preferences.filepaths.save_version=0
for aerial in ([False] if draft else [True,False]):
    pose(aerial)
    if not draft:
        name='Silverville-model.blend' if aerial else 'Silverville.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'output/models'/name),compress=True)
    bpy.ops.render.render(write_still=True)
    if not aerial:
        sc.camera=street
        sc.render.filepath=str(root/('tmp' if draft else 'output/images')/'Silverville-street.png')
        bpy.ops.render.render(write_still=True)

