"""Render our own small interiors for the actual window faces in the city."""
import math
import random
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from urban_utils import Urban, mat

OUT = ROOT/'tmp/live/interiors'
OUT.mkdir(exist_ok=True, parents=True)


def room(index, scene):
    r = random.Random(553 + index)
    base = 12 * index
    model = Urban('Interior %02d' % index)

    def box(x, y, z, w, d, h, surface):
        model.box(x+base, y, z, w, d, h, surface)

    def lamp(x, y, z, power, radius, color):
        bulb = bpy.data.lights.new('Soft bulb', 'POINT')
        bulb.energy, bulb.color, bulb.shadow_soft_size = power, color, radius
        ob = bpy.data.objects.new('Light', bulb)
        scene.collection.objects.link(ob)
        ob.location = (x+base, y, z)

    paper = mat('Page', 'e9ddc9')
    shadow = mat('Black trim', '1c1818')
    warm = mat('Light bulb', 'ffe3b8', .5, 0, 3)
    wood = mat('Teak', '754a34')
    brass = mat('Pendant', '775836', .4, .48)
    green = mat('Plant', '325533')
    colors = [mat(v, v) for v in '484335 50676b 8e4e34 455462 968260 746855 723635'.split()]
    cloth = r.choice(colors)
    back = r.choice([paper, paper, mat('Pale sea green', '93aba0'), mat('Taupe', 'c0a88d')])
    box(0, 2, -.06, 5.4, 5, .12, wood)
    box(0, 2, 3.19, 5.4, 5, .12, paper)
    box(0, 4, 1.55, 5.4, .14, 3.2, back)
    for sign in (-1, 1):
        box(sign*2.47, 2, 1.5, .13, 4.5, 3.2, back)
    side = r.choice([1, -1])
    if index % 4 == 0:
        # Library / small office
        for u in (-1.22, 1.22):
            for dx in (-1.18, 1.18):
                box(u+dx, 3.62, 1.4, .07, .49, 2.8, wood)
            for j in range(6):
                z = .33 + .45*j
                box(u, 3.64, z, 2.36, .46, .055, wood)
                for k in range(22):
                    if r.random() < .12:
                        continue
                    h = r.uniform(.2, .4)
                    box(u+(.5+k-11)*.102, 3.6, z+.03+h/2, .095, .23, h, r.choice(colors+[paper]))
        box(0, 1.34, .78, 3.35, .79, .09, wood)
        for x in (-1, .58):
            box(x, 1.41, .92, .08, .1, .38, shadow)
            box(x, 1.4, 1.19, .87, .065, .47, shadow)
    elif index % 4 == 1:
        # Kitchen cabinets and tiled counter
        for j in range(7):
            x = (j-3)*.68
            box(x, 3.65, 2.24, .664, .53, 1.12, cloth)
            box(x+.26, 3.37, 1.83, .02, .045, .17, brass)
        box(0, 3.66, 1.67, 4.6, .39, .03, warm)
        box(0, 3.68, .45, 4.72, .62, .9, wood)
        box(0, 3.59, .926, 4.8, .86, .058, paper)
        box(0, 1.42, .56, 2.63, 1.15, 1.12, wood)
        box(0, 1.36, 1.14, 2.82, 1.35, .069, paper)
        for k in range(15):
            model.cyl(base+r.uniform(-1.91, 1.91), 3.46, 1.085, .064, .047,
                      r.uniform(.23, .32), r.choice(colors+[paper]))
    else:
        # Sofa, picture, and a shaded reading lamp
        box(0, 2.95, .48, 3.25, 1.11, .48, cloth)
        box(0, 3.39, .85, 3.25, .29, .71, cloth)
        for dx in (-1.51, 1.51):
            box(dx, 2.94, .82, .23, 1.14, .38, cloth)
            box(.73*dx, 3.09, .93, .53, .22, .49, r.choice([paper, r.choice(colors)]))
        box(-side*.1, 3.88, 1.97, 1.87, .08, 1.17, shadow)
        box(-side*.1, 3.82, 1.97, 1.79, .06, 1.09, paper)
        for j in range(5):
            box(-side*.1+(j-2)*.313, 3.77, 1.97, .31, .062, r.uniform(.33, .94), r.choice(colors))
        model.cyl(base+side*1.76, 2.4, .87, .026, .025, 1.74, brass)
        model.cyl(base+side*1.76, 2.4, 1.64, .37, .23, .43, warm)
        lamp(side*1.76, 2.4, 1.34, 26, .21, (1, .58, .25))
    # A pot by the window, bud clusters drawn against the lit rear wall
    model.cyl(base-side*1.36, .67, .25, .165, .234, .5, wood)
    for j in range(15):
        a = j*2.4
        p = Vector((base-side*1.36, .67, .455))
        q = p + Vector((math.cos(a)*.49, math.sin(a)*.31, r.uniform(.51, 1.53)))
        model.beam(p, q, .011, green, 4)
        model.face([p.lerp(q, .58), q+Vector((-.14, 0, -.12)), q, q+Vector((.11, 0, -.13))], green)
    if index % 3 != 2:
        for x in ([-.71, .71] if index%4 == 1 else [r.uniform(-.86, .91)]):
            model.cyl(base+x, 1.75, 2.84, .009, .009, .76, shadow, 8)
            model.cyl(base+x, 1.75, 2.44, .31, .097, .21, brass)
            model.cyl(base+x, 1.75, 2.319, .237, .245, .046, warm)
            lamp(x, 1.75, 2.19, 53, .24, (1, .69, .39))
    tint = r.choice([(1, .69, .45), (1, .78, .56), (1, .85, .76), (.83, .93, 1)])
    lamp(-side*.76, 2.56, 2.74, r.uniform(68, 141), .63, tint)
    lamp(0, .67, 2.1, 31, .62, tint)
    # Hang different depths of gathered cloth and blinds inside the frame.
    for s in (-1, 1):
        curtain = paper if index%3 else cloth
        n = r.randint(1, 4) if index%5 else r.randint(5, 10)
        for k in range(n):
            u = 1.76 - k*.103
            v = 1.76 - (k+1)*.103
            model.face([(base+s*u, (k%2)*.123, 0), (base+s*v, (1-k%2)*.123, 0),
                        (base+s*v, (1-k%2)*.123, 3.17), (base+s*u, (k%2)*.123, 3.17)], curtain)
    if index%3 == 2:
        for k in range(r.randint(9, 24)):
            box(0, -.01, 3.06 - k*.086, 3.56, .042, .063, paper)
    for x in [-1.64, 1.64] + ([.41*side] if index%3 else []):
        box(x, -.13, 1.57, .052, .11, 3.2, shadow)
    for z in [.07, 3.05] + ([2.48] if index%2 == 0 else []):
        box(0, -.13, z, 3.48, .11, .052, shadow)
    model.finish()


def render():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.cycles.sample_clamp_indirect = 3
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 1
    camera = bpy.data.objects.new('Inside the window', bpy.data.cameras.new('Glazing'))
    scene.collection.objects.link(camera)
    camera.data.lens = 45
    camera.rotation_euler.x = math.pi/2
    scene.camera = camera
    for i in range(16):
        room(i, scene)
    for i in range(16):
        camera.location = (12*i, -4.26, 1.56)
        scene.render.filepath = str(OUT/f'{i:02d}.png')
        bpy.ops.render.render(write_still=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(OUT/'%02d.png'),
                    '-vf', 'tile=4x4', '-frames:v', '1', '-q:v', '2', '-pix_fmt', 'yuvj444p',
                    str(ROOT/'assets/pbr/rooms.jpg')], check=True)


if __name__ == '__main__' and bpy.app.background:
    render()
