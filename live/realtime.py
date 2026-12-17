"""Prepare an EEVEE edition from Silverville-Live.blend, runnable without add-ons."""
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from urban_utils import Urban, mat

scene = bpy.context.scene


def crown(mesh, far, seed):
    """Keep scattered leaf clusters in their real branch positions at street scale."""
    rng = random.Random(seed)
    bm = bmesh.new()
    fir = mesh.name.startswith('Fir')
    trunk = bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=.022,
                                  radius2=.009, depth=.68)['verts']
    for vertex in trunk:
        vertex.co.z += .34
    if far:
        if fir:
            for radius, height, z in ((.21, .57, .16), (.145, .59, .41)):
                vertices = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=radius,
                                                radius2=.005, depth=height)['verts']
                for vert in vertices:
                    vert.co.z += z + height / 2
                for face in {f for vert in vertices for f in vert.link_faces}:
                    face.material_index = 1 if z < .2 else 2
        else:
            vertices = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)['verts']
            for vert in vertices:
                u, v, t = vert.co * rng.uniform(.92, 1.1)
                vert.co = (.32*u, .32*v, .64+.36*t)
            for face in {f for vert in vertices for f in vert.link_faces}:
                face.material_index = 1 + int(face.calc_center_median().z > .5)
                face.smooth = True
    else:
        # trees.py folds each leaf into a pair of triangles with a shared midrib.
        # Sample entire pairs and widen the blades to retain crown coverage.
        blades = [p for p in mesh.polygons if p.material_index and len(p.vertices) == 3]
        stride = 10 if fir else 7
        for start in range(0, len(blades), 2 * stride):
            i = start + 2 * rng.randrange(min(stride, (len(blades) - start) // 2))
            front, back = blades[i:i+2]
            ids = list(front.vertices) + [back.vertices[2]]
            a, b, c, d = [mesh.vertices[k].co for k in ids]
            centre = (a + c) * .5
            scale = 2.65 if fir else 2.2
            p, q, r, t = [bm.verts.new(centre + (v - centre) * scale) for v in (a,b,c,d)]
            bm.faces.new((p,q,r)).material_index = front.material_index
            bm.faces.new((p,r,t)).material_index = back.material_index
        # Irregular, opaque cores limit sparkle through the outer leaf clusters.
        for i in range(5):
            vertices = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)['verts']
            for vert in vertices:
                u, v, t = vert.co
                if fir:
                    size = .139 - .02 * i
                    vert.co = (size*u, size*v, .29+i*.138+.145*t)
                else:
                    angle = i * 2.4
                    vert.co = (.103*math.cos(angle)+.153*u, .103*math.sin(angle)+.15*v,
                               .487+.075*i+.144*t)
            for face in {f for vert in vertices for f in vert.link_faces}:
                face.material_index = 1 if i < 3 else 2
                face.smooth = True
    reduced = bpy.data.meshes.new(mesh.name + (' / ridge' if far else ' / district'))
    bm.to_mesh(reduced)
    bm.free()
    for mat in mesh.materials:
        reduced.materials.append(mat)
    reduced.update()
    return reduced


def woodland():
    source = bpy.data.collections['Silverville | Woodland']
    trees = list(source.objects)
    # Collection Info indexes prototype objects alphabetically.
    originals = sorted({obj.data for obj in trees}, key=lambda mesh: mesh.name)
    count = len(originals)
    assets = bpy.data.collections.new('Trees / near, district, ridge')
    for i, mesh in enumerate(originals):
        for level, shape in enumerate([mesh, crown(mesh, False, i), crown(mesh, True, i)]):
            name = f'Tree {i + count * level:03} / {mesh.name}'
            assets.objects.link(bpy.data.objects.new(name, shape))
    points = bpy.data.meshes.new('Tree origins')
    points.from_pydata([tuple(o.location) for o in trees], [], [])
    scale = points.attributes.new('tree_scale', 'FLOAT_VECTOR', 'POINT')
    scale.data.foreach_set('vector', np.array([o.scale[:] for o in trees], np.float32).ravel())
    angles = points.attributes.new('tree_heading', 'FLOAT_VECTOR', 'POINT')
    angles.data.foreach_set('vector', np.array([o.rotation_euler[:] for o in trees], np.float32).ravel())
    species = points.attributes.new('cultivar', 'INT', 'POINT')
    species.data.foreach_set('value', np.array([originals.index(o.data) for o in trees], np.int32))
    obj = bpy.data.objects.new('River valley • camera detail', points)
    scene.collection.objects.link(obj)
    scene.collection.children.unlink(source)
    scene.collection.children.unlink(bpy.data.collections['Preview • light trees'])
    graph = bpy.data.node_groups.new('Tree detail by projected size', 'GeometryNodeTree')
    for direction in ('INPUT', 'OUTPUT'):
        graph.interface.new_socket(name='Geometry', in_out=direction, socket_type='NodeSocketGeometry')
    link = graph.links.new

    def node(kind, x, y):
        item = graph.nodes.new(kind)
        item.location = (x, y)
        return item

    def field(name, data_type, x, y):
        item = node('GeometryNodeInputNamedAttribute', x, y)
        item.data_type = data_type
        item.inputs['Name'].default_value = name
        return item.outputs['Attribute']

    def op(operation, a, b, x, y):
        item = node('ShaderNodeMath', x, y)
        item.operation = operation
        for i, arg in enumerate([a, b]):
            if isinstance(arg, (int, float)):
                item.inputs[i].default_value = arg
            else:
                link(arg, item.inputs[i])
        return item.outputs[0]

    camera = node('GeometryNodeInputActiveCamera', -1590, 100)
    transform = node('GeometryNodeObjectInfo', -1400, 100)
    info = node('GeometryNodeCameraInfo', -1400, -250)
    link(camera.outputs[0], transform.inputs['Object'])
    link(camera.outputs[0], info.inputs['Camera'])
    position = node('GeometryNodeInputPosition', -1400, 300)
    dist = node('ShaderNodeVectorMath', -1170, 200)
    dist.operation = 'DISTANCE'
    link(transform.outputs['Location'], dist.inputs[0])
    link(position.outputs[0], dist.inputs[1])
    scale = field('tree_scale', 'FLOAT_VECTOR', -1170, -490)
    height = node('ShaderNodeSeparateXYZ', -945, -380)
    link(scale, height.inputs[0])
    # Projected height as a fraction of frame width, for the 36 mm camera gate.
    pixels = op('MULTIPLY', height.outputs['Z'], info.outputs['Focal Length'], -750, -210)
    span = op('MULTIPLY', dist.outputs['Value'], 36, -750, 120)
    ratio = op('DIVIDE', pixels, span, -560, 40)
    mid = op('LESS_THAN', ratio, .075, -365, 130)
    far = op('LESS_THAN', ratio, .014, -365, -70)
    level = op('ADD', mid, far, -175, 65)
    offset = op('MULTIPLY', level, count, 10, 65)
    index = op('ADD', offset, field('cultivar', 'INT', 10, -110), 210, 65)
    models = node('GeometryNodeCollectionInfo', 195, 385)
    models.inputs['Collection'].default_value = assets
    models.inputs['Separate Children'].default_value = True
    models.inputs['Reset Children'].default_value = True
    instance = node('GeometryNodeInstanceOnPoints', 455, 360)
    instance.inputs['Pick Instance'].default_value = True
    link(node('NodeGroupInput', 200, 550).outputs[0], instance.inputs['Points'])
    link(models.outputs[0], instance.inputs['Instance'])
    link(index, instance.inputs['Instance Index'])
    link(field('tree_heading', 'FLOAT_VECTOR', 205, -185), instance.inputs['Rotation'])
    link(scale, instance.inputs['Scale'])
    link(instance.outputs[0], node('NodeGroupOutput', 690, 360).inputs[0])
    obj.modifiers.new('Camera detail', 'NODES').node_group = graph
    print('Camera trees', len(trees), 'species', count)


def architecture():
    """Rebuild depth cues on the broad, low-detail faces of outlying blocks."""
    details = Urban('Daylight • rooftop equipment and mullions')
    steel = mat('Steel / satin', '879598', .42, .38)
    frame = mat('Aluminium / dark', '414f50', .45, .32)
    panel = mat('Photovoltaic / roof array', '23425a', .26, .35)
    caps = mat('Cap flashing', 'd6d3c5')
    vent = mat('Fan grille', '34414a')
    rng = random.Random(2005)
    for obj in bpy.data.collections['Silverville | Architecture'].objects:
        mesh = obj.data
        glass = {i for i,m in enumerate(mesh.materials) if 'City glass' in m.name}
        roofs = {i for i,m in enumerate(mesh.materials) if 'City roof' in m.name}
        for face in mesh.polygons:
            if face.area < 14 or face.center.xy.length > 660 or len(face.vertices) != 4:
                continue
            if face.material_index in glass:
                a, b, c, d = [mesh.vertices[k].co for k in face.vertices]
                normal = face.normal
                if abs(normal.z) > .2 or abs(a.z - b.z) > .01:
                    continue
                # Strips interpolate the actual window edges including tapered walls.
                for x, y, u, v, pitch, width, tint, offset in [
                        (a, b, d, c, 2.9, .11, frame, .025),
                        (a, d, b, c, 3.4, .37, steel, .05)]:
                    size = (y - x).length
                    cells = round(size / pitch)
                    if cells < 2:
                        continue
                    pad = width / (size * 2)
                    for j in range(1, cells):
                        t = j / cells
                        points = [x.lerp(y, t-pad), x.lerp(y, t+pad), u.lerp(v, t+pad), u.lerp(v, t-pad)]
                        if x == a and y == d:
                            points.reverse()
                        details.face([p + normal * offset for p in points], tint)
            elif face.material_index in roofs and face.area > 144 and face.normal.z > .99999:
                a, b, c, d = [mesh.vertices[k].co for k in face.vertices]
                w, depth = (b-a).length, (d-a).length
                if min(w, depth) < 10:
                    continue
                centre = face.center
                axis = (b - a).normalized()
                side = (d - a).normalized()
                angle = math.atan2(axis.y, axis.x)
                for sign in (-1, 1):
                    at = centre + sign * axis * (w / 2 - .14)
                    details.box(at.x, at.y, at.z + .2, .28, depth, .4, caps, angle)
                    at = centre + sign * side * (depth / 2 - .14)
                    details.box(at.x, at.y, at.z + .2, w - .56, .28, .4, caps, angle)
                if rng.random() < .62:
                    for j in range(4):
                        at = centre + axis * ((j-1.5) * w * .183) + side * (.35 * depth)
                        details.box(at.x, at.y, at.z + .28, w * .17, depth * .166, .2, panel, angle)
                        details.box(at.x, at.y, at.z + .1, w * .158, depth * .135, .2, steel, angle)
                for j in range(2):
                    at = centre + axis * (.35 * w) + side * (j * 2 - 1)
                    details.box(at.x, at.y, at.z + .57, 1.66, 1.79, 1.14, steel, angle)
                    details.cyl(at.x, at.y, at.z + 1.2, .62, .62, .14, vent, 10)
    details.finish()


def daylight():
    sun = bpy.data.objects['Afternoon sun']
    sun.data.energy = 4.4
    sun.data.angle = .02
    sun.data.color = (1., .835, .645)
    sun.data.shadow_maximum_resolution = .16
    sun.rotation_euler = (-Vector((420, -130, 331))).to_track_quat('-Z', 'Y').to_euler()
    nt = scene.world.node_tree
    sky = nt.nodes['Background']
    image = nt.nodes.get('Environment Texture')
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MIX'
    mix.inputs[0].default_value = .62
    mix.inputs[2].default_value = (.44, .83, 1.4, 1)
    nt.nodes['Mapping'].inputs['Rotation'].default_value.z += 1.38
    mix.location = (-265, 255)
    nt.links.new(image.outputs['Color'], mix.inputs[1])
    nt.links.new(mix.outputs[0], sky.inputs[0])
    # Let the visible sky stay bright while shaded facades have softer skylight.
    ray = nt.nodes.new('ShaderNodeLightPath')
    ray.location = (-650, -210)
    intensity = nt.nodes.new('ShaderNodeMath')
    intensity.location = (-240, -115)
    intensity.operation = 'MULTIPLY_ADD'
    intensity.inputs[1].default_value = .46
    intensity.inputs[2].default_value = .24
    nt.links.new(ray.outputs['Is Camera Ray'], intensity.inputs[0])
    nt.links.new(intensity.outputs[0], sky.inputs[1])
    scene.view_settings.exposure = .28
    scene.view_settings.look = 'AgX - Medium High Contrast'
    for o in scene.objects:
        if o.type == 'LIGHT' and o.data.type == 'POINT':
            o.hide_render = o.hide_viewport = True
    for material in bpy.data.materials:
        if not material.node_tree:
            continue
        shader = material.node_tree.nodes.get('Principled BSDF')
        if not shader:
            continue
        emit = shader.inputs['Emission Strength']
        if 'City room' in material.name or 'Riverside ·' in material.name or 'Glass' in material.name:
            emit.default_value *= .16
        if 'City room' in material.name:
            shader.inputs['Base Color'].default_value = (.099, .156, .19, 1.)
        if 'City glass' in material.name:
            shader.inputs['Roughness'].default_value = .23
            shader.inputs['Metallic'].default_value = .38
    water = bpy.data.materials['Water · water'].node_tree
    water.nodes['Principled BSDF'].inputs['Metallic'].default_value = .08
    water.nodes['Principled BSDF'].inputs['Roughness'].default_value = .21


def setup():
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.preview_pixel_size = '1'
    eevee = scene.eevee
    eevee.taa_samples = 1
    eevee.taa_render_samples = 32
    eevee.use_taa_reprojection = True
    eevee.shadow_ray_count = 1
    eevee.shadow_step_count = 4
    eevee.shadow_pool_size = '256'
    eevee.shadow_resolution_scale = .65
    eevee.use_raytracing = False
    eevee.use_fast_gi = False
    scene.render.use_compositing = False
    scene.render.filepath = '//renders/day-'
    scene.render.use_persistent_data = False
    for group in scene.collection.children:
        if 'watershed' in group.name or 'Riparian habitat' in group.name or 'Water trail' in group.name:
            group.hide_viewport = False
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != 'VIEW_3D':
                continue
            space = area.spaces.active
            space.shading.type = 'SOLID'
            space.shading.light = 'STUDIO'
            space.shading.studio_light = 'paint.sl'
            space.shading.show_object_outline = False
            space.shading.show_specular_highlight = False
            space.shading.use_compositor = 'DISABLED'
            space.shading.type = 'RENDERED'
            space.region_3d.view_perspective = 'CAMERA'
            space.region_3d.view_camera_zoom = 7
            space.clip_end = 10000


if __name__ == '__main__':
    assert scene.name.startswith('01') and 'Silverville | Woodland' in bpy.data.collections
    scene.name = '01 • Silverville Realtime | 银溪河谷'
    setup()
    woodland()
    architecture()
    daylight()
    scene.frame_set(144)
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'output/models/Silverville-Realtime.blend'), compress=True)
