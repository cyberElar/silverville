"""Street-level extras for the full-size residential and business districts."""
import math
import random

import bpy
from mathutils import Vector
from urban_utils import Urban, mat


def point(group, name, xyz, watts, radius=.35, color=(1., .55, .27)):
    source = bpy.data.lights.new(name, 'POINT')
    source.energy = watts
    source.shadow_soft_size = radius
    source.color = color
    obj = bpy.data.objects.new(name, source)
    obj.location = xyz
    group.objects.link(obj)


class Gardens:
    """Each hedge is a row of linked, irregular leaf clusters."""
    def __init__(self):
        self.random = random.Random(504)
        self.rail = mat('Balcony glazing', '486975', .17, .49)
        self.light = mat('Porch light', 'ffcc88', .32, 0, 3.8)
        self.group = bpy.data.collections.new('Street planting')
        bpy.context.scene.collection.children.link(self.group)
        self.leaves = [mat('Box leaf '+c, c, .72) for c in ('485e32','69813c','43512c','859243','394629')]
        self.sprays = [self.cluster(i) for i in range(4)]

    def cluster(self, index):
        rng = self.random
        group = Urban('Privet %d'%index)
        for i in range(50):
            a = i * 2.4
            u = rng.uniform(-.71, 1)
            v = math.sqrt(1-u*u)
            axis = Vector((math.cos(a)*v, math.sin(a)*v, u))
            origin = axis*rng.uniform(.18,.265)
            tangent = Vector((-math.sin(a),math.cos(a),0))
            for j in range(9):
                base = origin.lerp(origin*.48, j/11)
                length = rng.uniform(.055,.112)
                direction = (axis+tangent*(1.5 if j%2 else -1.5)+Vector((0,0,rng.uniform(-1,1)))).normalized()
                side = direction.orthogonal().normalized()*length*.36
                mid = base+direction*length*.52
                tip = base+direction*length
                group.face((base,mid+side,tip,mid-side), rng.choice(self.leaves))
        mesh = bpy.data.meshes.new(group.name)
        mesh.from_pydata(group.verts, [], group.faces)
        for ma in group.mats:
            mesh.materials.append(ma)
        mesh.polygons.foreach_set('material_index',group.idx)
        mesh.update()
        bpy.data.collections.remove(group.collection)
        return mesh

    def hedge(self, home, x, y, z, width, depth, height):
        r = self.random
        length, thickness = max(width,depth), min(width,depth)
        count = max(1, round(length/.34))
        for i in range(count):
            o = bpy.data.objects.new('Privet', r.choice(self.sprays))
            u = ((i+.5)/count - .5)*length
            dx,dy = (u,0) if width>depth else (0,u)
            o.location = home.pt(x+dx+r.uniform(-.042,.042), y+dy+r.uniform(-.043,.043),
                                 z+height*r.uniform(-.031,.052))
            o.scale = (1.13, min(1.59, thickness*2.41), height*r.uniform(1.91,2.21))
            o.rotation_euler.z = home.a+(0 if width>depth else math.pi/2)+r.uniform(-.35,.35)
            self.group.objects.link(o)

    def door(self, home, at, mid, low, head, width, tall):
        trim, handle = home.c['frame'], home.c['zinc']
        # The doorway is always on the street-facing side.
        def panel(x, offset, center, w, d, h, m):
            home.box(*at(x,center,offset),w,d,h,m)
        for sign in (-1,1):
            panel(mid+sign*(width/2+.041),-.025,(low+head)/2,.087,.1,head-low+.12,trim)
        panel(mid,-.023,head+.056,width+.19,.14,.11,trim)
        panel(mid,-.125,low-.047,width+.23,.42,.094,home.c['stoop'])
        panel(mid,.093,head-.34,width-.18,.028,.51,self.light if self.random.random()<.34 else self.rail)
        panel(mid,.046,head-.34,.048,.06,.516,trim)
        panel(mid+width*.33,.039,low+.96,.049,.093,.31,handle)
        if not tall:
            for j in range(2):
                panel(mid,.093,low+.34+.57*j,.68*width,.043,.44,home.c['timber'])
        panel(mid,.063,low+.109,width-.025,.023,.216,trim)
        lamp = mid+width/2+.243
        panel(lamp,-.118,low+1.84,.16,.27,.32,trim)
        panel(lamp,-.19,low+1.84,.17,.202,.221,self.light)
        panel(lamp,-.19,low+1.96,.205,.259,.034,trim)
        panel(lamp,-.19,low+1.72,.205,.259,.034,trim)
        if self.random.random()<.81:
            point(self.group, 'Porch', home.pt(*at(lamp,low+1.83,-.385)), 29, .185)
        if not tall:
            for sign in (-1,1):
                panel(mid+sign*.61,-.31,head-.076,.061,.53,.124,home.c['timber'])

    def sill(self, home, at, mid, low, head, width, dx, dy):
        home.model.box(*home.pt(*at(mid,low-.041,-.05)),
                       width+.205,.31,.094,home.c['stoop'],home.a+math.atan2(dy,dx))


def light_roads(scene):
    # Put the light directly under each real lamp head, following curved roads.
    group = next(c for c in scene.collection.children if c.name.startswith('Avenues •'))
    count = 0
    for obj in list(group.objects):
        if obj.type != 'MESH':
            continue
        for face in obj.data.polygons:
            if (face.normal.z < -.95 and
                    obj.data.materials[face.material_index].name.endswith('Street / LED')):
                spot = obj.matrix_world @ face.center
                point(group, 'Avenue light', spot-Vector((0,0,.092)), 187, .36, (1,.76,.48))
                count += 1
    print('Avenue lights:',count)


def margins(scene):
    # Fill the open vertical edges between concrete, turf and the lower terrain.
    pieces = Urban('Water table | retaining edges')
    stone = mat('Riverside · Stone trim','dfdbcd')
    soil = mat('Potting soil', '382d23')
    for name in ('yard', 'plaza', 'promenade'):
        obj = scene.objects[name]
        outer = set()
        for face in obj.data.polygons:
            outer.symmetric_difference_update(face.edge_keys)
        for i,j in sorted(outer):
            a, b = [obj.matrix_world @ obj.data.vertices[v].co for v in (i,j)]
            pieces.face([a,b,(b.x,b.y,-.01),(a.x,a.y,-.01)], soil if name=='yard' else stone)
    pieces.finish()


def foliage(scene):
    # Break the large diamond-shaped maple leaves up into sprays. One refined
    # mesh per cultivar serves every instance in the valley.
    woods = scene.collection.children['Silverville | Woodland']
    rng = random.Random(22)
    detail = {}
    for obj in woods.objects:
        old = obj.data
        if not old.name.startswith('Maple'):
            continue
        if old in detail:
            obj.data = detail[old]
            continue
        verts = []
        indices = []
        faces = []
        for f in old.polygons:
            if f.material_index == 0:
                verts.extend([old.vertices[i].co.copy() for i in f.vertices])
                faces.append(tuple(range(len(verts)-len(f.vertices), len(verts))))
                indices.append(0)
            elif f.vertices[1] == f.vertices[0]+1:
                i = f.vertices[0]
                origin, left, tip, right = [old.vertices[i+k].co for k in range(4)]
                span = right-left
                axis = tip-origin
                for k in range(5):
                    sign = 1 if k%2 else -1
                    root = origin+axis*(.11+k*.135)
                    end = root+axis*rng.uniform(.26,.47)+sign*span*rng.uniform(.13,.46)
                    side = (end-root).cross(Vector((0,0,1))).normalized()*axis.length*.137
                    mid = root.lerp(end,.45)
                    a = len(verts)
                    verts.extend([root,mid-side,end,mid+side+Vector((0,0,.003))])
                    faces.extend([(a,a+1,a+2),(a,a+2,a+3)])
                    indices.extend([f.material_index]*2)
        mesh = bpy.data.meshes.new('Street '+old.name)
        mesh.from_pydata(verts,[],faces)
        for m in old.materials:
            mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',indices)
        mesh.update()
        detail[old] = mesh
        obj.data = mesh


def diffuse_sky(scene):
    # Mix a little cool air perspective at mid-distance. Preserve the existing
    # HDR sky, exposure and bright foreground pools.
    scene.view_layers[0].use_pass_mist = True
    fog = scene.world.mist_settings
    fog.start = 14
    fog.depth = 710
    fog.falloff = 'LINEAR'
    comp = scene.compositing_node_group
    passes = next(n for n in comp.nodes if n.type == 'R_LAYERS')
    glow = next(n for n in comp.nodes if n.type == 'GLARE')
    output = next(n for n in comp.nodes if n.type == 'GROUP_OUTPUT')
    passes.location = (-900,200)
    glow.location = (-522,280)
    glow.inputs['Strength'].default_value = .42
    glow.inputs['Threshold'].default_value = 1.24
    glow.inputs['Size'].default_value = .31
    mist = comp.nodes.new('ShaderNodeValToRGB')
    mist.label = 'Haze along the river'
    mist.location = (-546, -172)
    ramp = mist.color_ramp
    ramp.elements[0].color = (0,0,0,1)
    ramp.elements[1].color = (.012,.012,.012,1)
    ramp.elements.new(.58).color = (.113,.113,.113,1)
    screen = comp.nodes.new('ShaderNodeMix')
    screen.data_type = 'RGBA'
    screen.location = (-82,202)
    screen.inputs[7].default_value = (.148,.209,.282,1.)
    comp.links.new(passes.outputs['Mist'],mist.inputs[0])
    comp.links.new(mist.outputs[0],screen.inputs[0])
    comp.links.new(glow.outputs['Image'],screen.inputs[6])
    comp.links.new(screen.outputs[2],output.inputs[0])
