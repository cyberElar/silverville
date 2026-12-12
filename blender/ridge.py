"""Distant terrain for the north-facing river camera. X east, Y upstream, Z up."""
from array import array
from math import cos, hypot, pi, sin
from random import Random

import bpy
from mathutils.noise import noise


def clipped(x):
    return min(1.0, max(0.0, x))


def blend(a, b, weight):
    return tuple(s + (t - s) * weight for s, t in zip(a, b))


def mountain_material():
    material = bpy.data.materials.new('Valley • atmospheric perspective')
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    add = tree.nodes.new
    link = tree.links.new
    geology = add('ShaderNodeVertexColor')
    geology.layer_name = 'Albedo'
    geology.location = (-470, 60)
    surface = add('ShaderNodeBsdfDiffuse')
    surface.location = (-170, 190)
    link(geology.outputs['Color'], surface.inputs['Color'])
    # Atmospheric in-scatter increases towards the foot of each mountain.
    air = add('ShaderNodeEmission')
    air.location = (-170, -90)
    air.inputs['Color'].default_value = (.46, .65, .87, 1)
    air.inputs['Strength'].default_value = .85
    mix = add('ShaderNodeMixShader')
    mix.location = (50, 100)
    link(geology.outputs['Alpha'], mix.inputs[0])
    link(surface.outputs[0], mix.inputs[1])
    link(air.outputs[0], mix.inputs[2])
    output = add('ShaderNodeOutputMaterial')
    output.location = (270, 100)
    link(mix.outputs[0], output.inputs['Surface'])
    return material


def add_landscape():
    """Build the three ridgelines and treeline, returning a single hideable collection."""
    collection = bpy.data.collections.new('Silverville • distant watershed')
    bpy.context.scene.collection.children.link(collection)
    material = mountain_material()
    rng = Random(4385)

    def mesh(name, vertices, faces, colors, smooth=True):
        data = bpy.data.meshes.new(name)
        data.from_pydata(vertices, [], faces)
        data.update()
        if smooth:
            data.polygons.foreach_set('use_smooth', [True] * len(faces))
        layer = data.color_attributes.new('Albedo', 'FLOAT_COLOR', 'POINT')
        layer.data.foreach_set('color', colors)
        item = bpy.data.objects.new(name, data)
        collection.objects.link(item)
        data.materials.append(material)
        return item

    # Outlines are drawn in slopes relative to the river camera. Peaks overlap
    # at different angles, with a shallow pass above the arch bridge.
    ridges = [
        ('Pine foothills', 225.2, 412, 360, 42, .055, [
            (-1.2, .095), (-.6, .082), (-.4, .116), (-.19, .079),
            (-.04, .056), (.175, .031), (.33, .072), (.66, .120), (1.2, .09)]),
        ('Middle • blue ridge', 393, 722, 516, 66, .20, [
            (-1.2, .138), (-.73, .19), (-.46, .115), (-.3, .15),
            (-.184, .198), (-.016, .128), (.115, .108), (.26, .148),
            (.325, .131), (.48, .183), (.68, .165), (1.2, .156)]),
        ('High • snowline', 685, 1220, 824, 100, .36, [
            (-1.2, .166), (-.58, .236), (-.48, .213), (-.32, .26),
            (-.193, .192), (-.073, .228), (-.035, .214), (.067, .29),
            (.119, .241), (.153, .249), (.225, .175), (.302, .229),
            (.395, .275), (.462, .217), (.584, .242), (1.2, .19)])
    ]
    trees, cones, greens = [], [], array('f')

    def pine(x, y, z, height):
        radius = height * rng.uniform(.165, .27)
        color = blend((.024, .075, .054), (.085, .185, .073), rng.random())
        for level in (0, .32):
            root = len(trees)
            for k in range(5):
                theta = k * 2 * pi / 5 + level
                r = radius * (1 - level) * rng.uniform(.8, 1.12)
                trees.append((x + r * cos(theta), y + r * sin(theta),
                              z + height * (level + rng.uniform(-.1, .07))))
                greens.extend((*color, .066))
                cones.append((root + k, root + (k + 1) % 5, root + 5))
            trees.append((x, y, z + height * (.69 + level)))
            greens.extend((color[0] * 1.4, color[1] * 1.35, color[2], .073))

    for level, (name, front, crest, cols, rows, mist, peaks) in enumerate(ridges):
        vertices, faces, colors = [], [], array('f')
        distance = crest + 148
        width = 1.12 * distance
        roughness = (.45, .83, 1.)[level]
        for j in range(rows + 1):
            t = j / rows
            y = front + (crest - front) * t
            for i in range(cols + 1):
                x = width * (2 * i / cols - 1)
                u = x / distance
                # Offset successive layers of vertical fluting to create spurs.
                v = min(1.19, max(-1.19, u + (1 - t) * (.072 * sin(13 * u) + .047 * sin(7 * t))))
                k = next(k for k in range(1, len(peaks)) if peaks[k][0] >= v)
                left, low = peaks[k - 1]
                right, high = peaks[k]
                height = low + (high - low) * (v - left) / (right - left)
                seed = 7.4 + 17.1 * level
                rock = 0
                for f, a in ((11, .044), (27, .021), (58, .011), (139, .005), (287, .002)):
                    rock += (.30 - abs(noise((f * v, f * t * .164, seed)))) * a
                height += rock * roughness
                z = -8 + t ** 1.27 * (25 + distance * height)
                if level == 0:
                    z += 3 * sin(6 * t) * noise((x * .05, y * .03, .5))
                vertices.append((x, y, z))
                if i and j:
                    pivot = j * (cols + 1) + i
                    faces.append((pivot - cols - 2, pivot - cols - 1, pivot, pivot - 1))

                variation = noise((u * 69, t * 18, seed + 2))
                altitude = (z - 17) / (y + 148)
                tone = clipped(.49 + .58 * variation + 7 * rock)
                color = blend((.027, .078, .055), (.127, .237, .119), tone)
                if level:
                    scree = blend((.096, .125, .155), (.39, .395, .376), tone)
                    stone = clipped((altitude - .127 + .024 * variation) * 21)
                    color = blend(color, scree, stone)
                    if level == 2 and i and j:
                        slope = hypot((z - vertices[-2][2]) * cols / (2 * width),
                                      (z - vertices[-cols - 2][2]) * rows / (crest - front))
                        snow = clipped((altitude - .211 - slope * .029 + variation * .044) * 55)
                        color = blend(color, (.86, .92, .96), snow)

                haze = mist + clipped(1 - altitude * 5.4) * (.048, .18, .27)[level]
                colors.extend((*color, haze))
                if level == 0 and j > 7 and abs(u) < .87 and (j == rows or rng.random() < .24):
                    pine(x + rng.uniform(-2, 2), y, z - 1, rng.uniform(4, 10))
        mesh(name, vertices, faces, colors)
    mesh('Spruce treeline', trees, cones, greens, smooth=False)
    return collection
