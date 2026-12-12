from pathlib import Path
from math import pi, radians
from mathutils import Vector
import bpy

def evening(scene,collection,materials,root,skyPath=None,angle=0):
    s=scene
    evening_world=bpy.data.worlds.new('Evening | 金色时刻')
    evening_world.use_nodes=True
    nt=evening_world.node_tree
    bg=nt.nodes.get('Background')
    hdr=nt.nodes.new('ShaderNodeTexEnvironment')
    path=skyPath or (Path(bpy.utils.resource_path('LOCAL'))/'datafiles/studiolights/world/sunset.exr')
    hdr.image=bpy.data.images.load(str(path),check_existing=True)
    hdr.image.pack()
    hdr.location=(-520,160)
    tc=nt.nodes.new('ShaderNodeTexCoord');tc.location=(-980,160)
    mp=nt.nodes.new('ShaderNodeMapping');mp.location=(-750,160)
    mp.inputs[2].default_value[0]=radians(-9)
    mp.inputs[2].default_value[2]=radians(angle)
    nt.links.new(tc.outputs['Generated'],mp.inputs[0])
    nt.links.new(mp.outputs[0],hdr.inputs[0])
    nt.links.new(hdr.outputs[0],bg.inputs[0])
    bg.inputs[1].default_value=.325
    for code,mat in list(materials.items()):
        tree=mat.node_tree
        f=tree.nodes.get('Principled BSDF')
        if mat.name.startswith('Glass'):
            f.inputs['Roughness'].default_value=.11
            f.inputs['Metallic'].default_value=.69
        # Only dedicated, frame-bounded panes carry interior light.
        if code in ('ecc17b','ffdbad'):
            f.inputs['Base Color'].default_value=(.04,.12,.17,1)
            f.inputs['Metallic'].default_value=.52
            f.inputs['Roughness'].default_value=.21
            f.inputs['Emission Color'].default_value=(1,.52,.21,1) if code=='ecc17b' else (1,.81,.62,1)
        if code in ('ffce83','ff4535'):
            f.inputs['Emission Color'].default_value=(1,.49,.15,1) if code=='ffce83' else (1,.02,.004,1)
    def point(loc,power,tint=(1,.45,.19),radius=.61):
        light=bpy.data.lights.new('Practical','POINT');light.energy=power;light.color=tint
        light.shadow_soft_size=radius;light.use_shadow=False
        ob=bpy.data.objects.new('Practical',light);collection.objects.link(ob);ob.location=loc
    for x in range(-57,66,12):
        point((x,69.2,2.15),76)
    for x in [-74,-53,-35,4,22,40,58,76]:
        point((x,-86.1,2.73),49)
    for x in [-282,-186,-90,90,186,282]:
        for y in [123,35,-44,-123]:
            point((x-2,y+11,4.5),127)
    for y in [74.5,-4.5,-83.5,-162.5]:
        for x in [-234,-138,138,234]:
            point((x+6,y-2.5,4),90)
    point((-12,-42,6),239)
    for x in [-123,-109,-145]:
        point((x,-53,4.4),110)
    for (x,y,z) in [(-29,75,2),(12,75,3),(54,75,2)]:
        point((x,y-7,z),303,(.35,.58,1))
    def adjust(active):
        for code,mat in materials.items():
            f=mat.node_tree.nodes.get('Principled BSDF')
            if code in ('ecc17b','ffdbad'):
                f.inputs['Emission Strength'].default_value=(.92 if code=='ecc17b' else .62) if active else 0
            if code in ('ffce83','ff4535'):
                f.inputs['Emission Strength'].default_value=5.15 if active else .27
        collection.hide_render=not active;collection.hide_viewport=not active
    return evening_world,adjust

def compositor(sc):
    tree=bpy.data.node_groups.new('Light diffusion','CompositorNodeTree')
    sc.compositing_node_group=tree
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    source=tree.nodes.new('CompositorNodeRLayers');source.location=(-450,100)
    glare=tree.nodes.new('CompositorNodeGlare');glare.location=(-120,100)
    glare.inputs['Type'].default_value='Fog Glow'
    glare.inputs['Threshold'].default_value=1.29
    glare.inputs['Strength'].default_value=.34
    glare.inputs['Size'].default_value=.26
    output=tree.nodes.new('NodeGroupOutput');output.location=(240,100)
    tree.links.new(source.outputs['Image'],glare.inputs['Image'])
    tree.links.new(glare.outputs['Image'],output.inputs[0])

