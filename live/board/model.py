"""Build the two view layers from a common address book in Blender 5.x."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / "tmp/live/board"
sys.path[:0] = [str(ROOT / "live"), str(ROOT / "blender")]

import facades
import neighborhood
from legend import _Parts
from pack_live import bake
from urban_utils import mat

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Silverville · 2 × A2"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = .001
scene.unit_settings.length_unit = "MILLIMETERS"
scene.view_settings.view_transform = "Standard"
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x, scene.render.resolution_y = 2304, 1280
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

layout = json.loads((TMP / "layout.json").read_text(encoding="utf-8"))
lots = json.loads((TMP.parent / "plan.json").read_text())["lots"]
types = {cat["key"]: cat for cat in layout["categories"]}
home_colors = neighborhood._palette()
office_colors = facades._palette()


def collection(parent, name):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group


# Isolate the separately addressed buildings on the civic campuses. Use local
# extents in metres so the same faced, glazed geometry works at board scale.
areas = {
    "S1": ("campus", -39, -1, 3, 25), "S2": ("campus", 2, 39, -14, 29),
    "S3": ("sports", -33, 32, 13, 31),
    "C1": ("city", -16, 16, -1, 27), "C2": ("city", -41, -17, -7, 18),
    "C3": ("city", 18, 40, -1, 22),
    "E1": ("utility", -13, 13, 14, 31), "E2": ("utility", -40, 15, -29, 9),
    "G1": ("utility", 19, 41, -29, 9),
    "E3": ("industry", -40, -19, 7, 30), "E4": ("industry", 2, 40, 5, 31),
    "B3": ("industry", -38, 0, -28, -4),
}
whole = {"B1": "market", "B2": "office", "C4": "hospital"}
with bpy.data.libraries.load(str(ROOT / "output/models/Silverville.blend"), link=False) as (source, dest):
    dest.objects = sorted({region[0] for region in areas.values()} | set(whole.values()))
original = {o.name: o for o in dest.objects}


def landmark(code):
    if code in whole:
        return original[whole[code]].data.copy()
    name, x0, x1, y0, y1 = areas[code]
    mesh = original[name].data
    faces = []
    indices = []
    lookup = {}
    for poly in mesh.polygons:
        x, y, z = poly.center
        if z < .42 or not (x0 < x < x1 and y0 < y < y1):
            continue
        vertices = [mesh.vertices[i].co for i in poly.vertices]
        if any(v.x < x0 - 1 or v.x > x1 + 1 or v.y < y0 - 1 or v.y > y1 + 1 for v in vertices):
            continue
        faces.append([lookup.setdefault(i, len(lookup)) for i in poly.vertices])
        indices.append(poly.material_index)
    out = bpy.data.meshes.new(code)
    out.from_pydata([tuple(mesh.vertices[i].co) for i in lookup], [], faces)
    for material in mesh.materials:
        out.materials.append(material)
    out.polygons.foreach_set("material_index", indices)
    out.update()
    return out


def station(builder):
    roof = mat("Rail / zinc", "d4ded9")
    pane = mat("Rail / glazed", "296078")
    steel = mat("Rail / rib", "384c51")
    light = mat("Rail / skylights", "84bdd1")
    builder.box(0, 0, .6, 60, 14, 1.2, steel)
    builder.box(0, 0, 3.7, 56, 12, 5, pane)
    for x in range(-27, 28, 3):
        for y in (-6, 6):
            builder.box(x, y, 3.6, .48, .45, 5.8, roof)
    for i in range(-14, 15):
        x = i * 2
        z = 8.85 - abs(i % 4 - 2) * .53
        builder.box(x, 0, z, 2.02, 14, .56, light if i % 4 == 0 else roof)
        for side in (-1, 1):
            builder.box(x, side * 6, (z + 6) / 2, 2, .3, z - 6, pane)
    for y in (-6.9, 6.9):
        builder.box(0, y, 5.85, 59, 2, .46, steel)


def fit(mesh, b):
    """Match the exact centre, heading and bounding box of the plain block."""
    xyz = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get("co", xyz.ravel())
    lo, hi = xyz.min(axis=0), xyz.max(axis=0)
    assert np.all(hi - lo > .1), b["id"]
    xyz -= lo
    xyz /= hi - lo
    xyz -= np.array([.5, .5, 0])
    xyz *= np.array([b["w"], b["d"], b["h"]])
    mesh.vertices.foreach_set("co", xyz.ravel())
    mesh.update()


def detail(b, builder):
    code = b["id"]
    builder.name = code
    if code in areas or code in whole:
        obj = bpy.data.objects.new(code, landmark(code))
        builder.collection.objects.link(obj)
    else:
        if code == "T1":
            station(builder)
        else:
            lot = dict(lots[b["source"]], x=0, y=0, a=0)
            if b["key"] in ("D", "R", "A"):
                house = neighborhood._Lot(builder, home_colors, lot)
                if b["key"] == "A":
                    house.apartment()
                else:
                    house.house(b["key"] == "R", gardens=False)
            else:
                facades._building(builder, lot, office_colors)
        builder.flush()
        obj = builder.collection.objects[-1]
    fit(obj.data, b)
    return obj


def scenery(parent):
    relief = json.loads((TMP / "relief.json").read_text())
    green = [mat("Canopy " + tone, tone) for tone in
             ["3e7855", "49834c", "559052", "72a255", "86b553", "96bc66"]]
    parks = _Parts(parent, "绿地 / Planted areas")
    for name, land in relief.items():
        parks.name = "@park " + name
        vertices = [(x - 420, 297 - y, h) for x, y, h in land["vertices"]]
        for face in land["faces"]:
            coords = [vertices[i] for i in face]
            x, y, _ = coords[0]
            h = sum(v[2] for v in coords) / 3
            tone = int(h + .8 * math.sin(x * .23) + .65 * math.cos(y * .15))
            parks.face(coords, green[max(0, min(len(green) - 1, tone))])
        parks.flush()
    span = _Parts(parent, "桥梁 / Crossings")
    chalk = mat("Bridge ivory", "f9efcf")
    stone = mat("Bridge asphalt", "63717a")
    wood = mat("Pedestrian bridge", "bf824d")
    for zone in layout["zones"]:
        if zone["key"] != "bridge":
            continue
        span.name = "@bridge " + zone["id"]
        line = zone["lines"][0]
        x, y = line[0]
        end_x, end_y = line[-1]
        length = math.hypot(end_x - x, end_y - y)
        width = zone["width"]
        a = math.atan2(y - end_y, end_x - x)

        def point(u, v, h):
            return (x - 420 + u * math.cos(a) - v * math.sin(a),
                    297 - y + u * math.sin(a) + v * math.cos(a), h)

        walkway = zone["id"] == "T3"
        arch = zone["id"] == "T2"
        span.box(*point(length / 2, 0, .28), length, width, .56, wood if walkway else stone, a)
        if not walkway:
            for i in range(3, int(length) - 2, 5):
                span.box(*point(i, 0, .58), 2, .22, .04, chalk, a)
        for side in [-1, 1]:
            off = side * (width / 2 - .17)
            span.box(*point(length / 2, off, .75), length, .42, .7, chalk, a)
            if arch:
                for i in range(33):
                    pt = point(length * i / 32, off, 1 + 10 * math.sin(i * math.pi / 32))
                    if i:
                        span.beam(prev, pt, .41, chalk, 8)
                    if i % 2 == 0 and 0 < i < 32:
                        span.beam(point(length * i / 32, off, .85), pt, .105, chalk)
                    prev = pt
        span.flush()


def add_parts(parent, detailed):
    buckets = {}
    for key, cat in types.items():
        items = [b for b in layout["blocks"] if b["key"] == key]
        if not items:
            continue
        title = f'{cat["cn"]} / {cat["en"]} · {len(items)}'
        buckets[key] = _Parts(parent, ("成品 " if detailed else "搭建 ") + title)
    parts = {}
    for b in layout["blocks"]:
        builder = buckets[b["key"]]
        cat = types[b["key"]]
        code = b["id"]
        if detailed:
            obj = detail(b, builder)
        else:
            builder.name = code + " Block"
            paint = mat("Board " + cat["en"], cat["color"])
            builder.box(0, 0, b["h"] / 2, b["w"], b["d"], b["h"], paint)
            builder.flush()
            obj = builder.collection.objects[-1]
            obj["skip_web"] = True
            mod = obj.modifiers.new("Soft cut edge", "BEVEL")
            mod.width = min(.3, b["w"] / 16)
            mod.segments = 2
        obj.name = code + "  " + b.get("cn", cat["cn"]) + (" · Finish" if detailed else " · Build")
        obj.location = b["x"] - 420, 297 - b["y"], 0
        obj.rotation_euler.z = b["a"]
        obj["Address"] = code
        obj["Type"] = cat["en"]
        obj["Panel"] = "West" if b["x"] < 420 else "East"
        obj["Centre mm from NW"] = [round(b["x"], 2), round(b["y"], 2)]
        obj["Cut mm"] = [b["w"], b["d"], b["h"]]
        if "units" in b:
            obj["Households"] = b["units"]
        if "row" in b:
            obj["Cut strip"] = b["row"]
        parts[code] = obj
    return parts


def sheet(parent, texture, w=840, h=594, x=0):
    label = "A4 key" if texture == "key" else "A2 / " + texture
    paint = mat(label, "ffffff")
    nodes = paint.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(TMP / (texture + ".png")))
    tex.image.pack()
    tex.location = (-530, 240)
    paint.node_tree.links.new(tex.outputs["Color"], nodes.get("Principled BSDF").inputs["Base Color"])
    nodes.active = tex
    mesh = bpy.data.meshes.new(label)
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    mesh.from_pydata([(x + (u - .5) * w, (v - .5) * h, -.015) for u, v in uv], [], [(0, 1, 2, 3)])
    uv_layer = mesh.uv_layers.new()
    for i, pt in enumerate(uv):
        uv_layer.data[i].uv = pt
    mesh.materials.append(paint)
    obj = bpy.data.objects.new(label, mesh)
    parent.objects.link(obj)
    obj.hide_select = True


def studio():
    stand = _Parts(scene.collection, "底板与图例 / Base and key")
    paper = mat("Foam core", "f8f5e9")
    dark = mat("Base rim", "9ea493")
    for x in (-210, 210):
        stand.box(x, 0, -3.05, 419.9, 594, 6, paper)
        stand.box(x, 0, -6.45, 419.9, 594, .8, dark)
    stand.box(0, 0, -.006, .4, 594, .01, dark)
    stand.box(544, 0, -2.55, 210, 297, 5, paper)
    stand.finish()
    sheet(stand.collection, "key", 210, 297, 544)
    camera = bpy.data.objects.new("A2 overview", bpy.data.cameras.new("A2 overview"))
    stand.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1120
    camera.data.clip_end = 5000
    camera.location = (115, -690, 1270)
    camera.rotation_euler = (Vector((115, 0, 1)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    for obj in stand.collection.objects:
        obj.hide_select = True


def shading(settings):
    settings.light = "STUDIO"
    settings.studio_light = "paint.sl"
    settings.color_type = "TEXTURE"
    settings.show_cavity = True
    settings.cavity_type = "BOTH"
    settings.show_specular_highlight = False
    settings.show_shadows = True
    settings.show_object_outline = False
    settings.background_type = "VIEWPORT"
    settings.background_color = (.68, .72, .71)


simple = collection(scene.collection, "01   搭建版 / Build")
full = collection(scene.collection, "02   成品版 / Finish")
plain = add_parts(simple, False)
models = add_parts(full, True)
bpy.context.view_layer.update()
for code in plain:
    assert plain[code].matrix_world == models[code].matrix_world, code
    assert (plain[code].dimensions - models[code].dimensions).length < .001, code

# Live's indexed web format includes local facade colours and pane emissivity.
scenery(full)
bpy.context.view_layer.update()
bake(TMP / "models.gz", scene, {})
sheet(simple, "build")
sheet(full, "finish")
studio()
build_layer = scene.view_layers[0]
build_layer.name = "01 搭建版 · Build"
finish_layer = scene.view_layers.new("02 成品版 · Finish")
build_layer.layer_collection.children[full.name].exclude = True
finish_layer.layer_collection.children[simple.name].exclude = True
bpy.context.window.view_layer = build_layer
shading(scene.display.shading)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.clip_end = 7000
            space.clip_start = .15
            space.overlay.show_overlays = False
            space.shading.type = "SOLID"
            shading(space.shading)
            view = space.region_3d
            view.view_perspective = "ORTHO"
            view.view_location = (112, 0, 0)
            view.view_distance = 811
            view.view_rotation = scene.camera.rotation_euler.to_quaternion()
bpy.context.preferences.filepaths.save_version = 0
scene.render.filepath = "//Silverville-A2-preview"
print("Verified matching address pairs:", len(models), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "output/models/Silverville-A2.blend"), compress=True)
