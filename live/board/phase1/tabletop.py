"""Temporary at-scale desk references for the workshop cover. Never saved into the .blend."""
import math
import bpy
from mathutils import Vector

def render(scene,path,material):
    root=scene.collection
    studio=bpy.data.collections.new('Desk reference')
    root.children.link(studio)
    ivory=material('White ceramic',(.96,.965,.93))
    green=material('Pencil',(.015,.207,.154))
    ink=material('Ink',(.017,.08,.076))
    lead=material('Graphite',(.016,.017,.019))
    brass=material('Brass',(.71,.418,.099))
    wood=material('Pencil wood',(.844,.585,.289))
    desk=material('Ash veneer',(.7,.54,.35))
    coffee=material('Tea',(.096,.032,.012))
    light=material('Grid',(.53,.58,.48))
    neon=material('Ruler',(.878,.783,.349))
    node=desk.node_tree.nodes
    def add(kind):return node.new('ShaderNode'+kind)
    uv=add('TexCoord');mult=add('VectorMath');mult.operation='MULTIPLY'
    mult.inputs[1].default_value=(3,100,1)
    noise=add('TexNoise')
    noise.inputs['Scale'].default_value=3
    noise.inputs['Detail'].default_value=3
    ramp=add('ValToRGB')
    ramp.color_ramp.elements[0].color=(.39,.222,.111,1)
    ramp.color_ramp.elements[1].color=(.78,.58,.372,1)
    for a,b in [(uv.outputs['Generated'],mult.inputs[0]),(mult.outputs[0],noise.inputs['Vector']),
        (noise.outputs['Fac'],ramp.inputs[0]),(ramp.outputs[0],node.get('Principled BSDF').inputs['Base Color'])]:
        desk.node_tree.links.new(a,b)
    def mesh(name,vertices,faces,m):
        data=bpy.data.meshes.new(name)
        data.from_pydata(vertices,[],faces);data.update();data.materials.append(m)
        o=bpy.data.objects.new(name,data);studio.objects.link(o)
        return o
    def cube(x,y,z,w,d,h,m,bevel=0):
        pts=[(x+dx*w/2,y+dy*d/2,z+dz*h/2)for dz in (-1,1)for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        o=mesh('board',pts,[(3,2,1,0),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)],m)
        if bevel:
            mod=o.modifiers.new('edge','BEVEL')
            mod.width=bevel;mod.segments=3
        return o
    def text(x,y,z,s,size,m):
        t=bpy.data.curves.new('print',type='FONT')
        t.body=s;t.align_x='CENTER';t.align_y='CENTER';t.size=size
        t.materials.append(m)
        ob=bpy.data.objects.new('label',t);studio.objects.link(ob);ob.location=(x,y,z)
    cube(-90,0,-28,2200,1900,44,desk)
    # A4 printout, 210 mm wide. The grid is 10 mm.
    cube(-540,-38,-5.87,210,297,.26,ivory)
    for x in range(-630,-449,10):cube(x,-54,-5.72,.2,130,.02,light)
    for y in range(-119,12,10):cube(-540,y,-5.72,180,.2,.02,light)
    for x in [-581,-499]:cube(x,-54,-5.65,81,121.5,.08,light)
    for x in [-581,-499]:cube(x,-54,-5.58,79,119.5,.04,ivory)
    for x,name in [(-581,'West'),(-499,'East')]:text(x,-54,-5.52,name,13,green)
    text(-540,84,-5.5,'Silverville',20,green)
    text(-540,48,-5.5,'1 : 1200',31,ink)
    text(-540,-143,-5.5,'A4     210 x 297 mm',12,ink)
    text(-540,-163,-5.5,'2 boards    800 x 600 mm',10,ink)
    cube(-540,67,-5.55,165,1,.04,green)
    # A 30 cm school ruler. Marks use 1 mm increments.
    cube(88,-341,-4.25,310,30,3.5,neon,1.1)
    for j in range(301):
        h=9 if j%10==0 else 6 if j%5==0 else 3.1
        cube(j-62,-327-h/2,-2.46,.39,h,.04,ink)
        if j%10==0:text(j-62,-344,-2.42,str(j//10),5.8,ink)
    text(89,-351,-2.42,'S I L V E R V I L L E    /    30 cm',4.3,ink)
    def cone(x,a,b,d,m,n=24):
        bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=a,radius2=b,depth=d,location=(x,-338,-2.1),rotation=(0,math.pi/2,0))
        bpy.context.object.data.materials.append(m)
    cone(-180,4,4,146,green,6);cone(-100,4,1,14,wood,6)
    cone(-91,1,.06,4,lead);cone(-258,4,4,10,brass);cone(-266.5,3.93,3.93,7,ivory)
    # Open ceramic cup with a rolled lip and a separate tea surface.
    profile=[(0,-6),(32,-6),(36,-3),(41,76),(40,79),(38,79),(37,76),(33,1),(0,1)]
    pos=[]
    for r,z in profile:
        for i in range(96):
            a=math.tau*i/96
            pos.append((-542+r*math.cos(a),210+r*math.sin(a),z))
    cup=mesh('cup',pos,[(a*96+j,a*96+(j+1)%96,(a+1)*96+(j+1)%96,(a+1)*96+j)
            for a in range(len(profile)-1) for j in range(96)],ivory)
    for f in cup.data.polygons:f.use_smooth=True
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=36.57,depth=2,location=(-542,210,65))
    bpy.context.object.data.materials.append(coffee)
    bpy.ops.mesh.primitive_torus_add(major_radius=23,minor_radius=5,location=(-579,210,39),rotation=(math.pi/2,0,0))
    bpy.context.object.data.materials.append(ivory)
    # Camera and desk are created after verification, so the portable model stays clean.
    lens=bpy.data.cameras.new('Desk');lens.type='ORTHO';lens.ortho_scale=1220;lens.clip_end=4000
    cam=bpy.data.objects.new('Desk',lens);studio.objects.link(cam)
    cam.location=(-204,-974,1310)
    cam.rotation_euler=(Vector((-95,-12,0))-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.camera=cam
    scene.render.resolution_x=2052
    scene.render.resolution_y=1322
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=93
    scene.cycles.samples=10
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True,layer=scene.view_layers[0].name)
