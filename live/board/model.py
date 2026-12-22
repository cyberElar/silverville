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
from riverfront import nuclear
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
plan = json.loads((TMP.parent / "plan.json").read_bytes())
lots = plan["lots"]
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
    "E4": ("industry", 2, 40, 5, 31),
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
    if code == "E3":
        # 成品与城区共用外观，位置、朝向和纸样尺寸统一由 add_parts 和 fit 设置。
        obj = nuclear.add_station(builder.collection, plan)
    elif code in areas or code in whole:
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


def approach(span, arm, deck, stone, chalk, median, steel):
    """同一横断面同时控制路面、边线和坡底。最后一段直接贴到底板。"""
    rows = arm["sections"]
    lane = deck["lane"]

    def point(row, lateral, z):
        x, y, _, nx, ny, _ = row
        return x + nx*lateral - 420, 297 - y - ny*lateral, z

    def ring(row):
        z, width = row[2], row[5]
        bottom = max(0, z - deck["thickness"])
        return [point(row, width, z), point(row, -width, z),
                point(row, -width, bottom), point(row, width, bottom)]

    vertices = [v for row in rows for v in ring(row)]
    faces = []
    for i in range(0, len(vertices)-4, 4):
        for j in range(4):
            a, b = i+j, i+(j+1)%4
            faces.append((a, a+4, b+4, b))
    faces.append(tuple(range(len(vertices)-1, len(vertices)-5, -1)))
    span.add(vertices, faces, stone)

    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        def stripe(v1, v2, w, paint):
            span.face([point(row, v+off, row[2]+.025)
                       for row, v, off in ((a,v1,w), (b,v2,w), (b,v2,-w), (a,v1,-w))], paint)

        stripe(0, 0, .09, median)
        for side in (-1, 1):
            stripe(side*(a[5]-.16), side*(b[5]-.16), .14, chalk)
            if i % 7 < 4:
                stripe(side*lane, side*lane, .07, chalk)

    for group in arm["supports"]:
        row = rows[group["index"]]
        h = row[2] - deck["thickness"]
        pads = group["pads"]
        # 单柱可能偏在路外，横梁需伸至坡底中心。
        a, b = pads[0], pads[1] if len(pads) == 2 else row[:2]
        span.box((a[0]+b[0])/2-420, 297-(a[1]+b[1])/2, h-.14,
                 math.dist(a,b)+.85, .9, .32, steel, math.atan2(a[1]-b[1], b[0]-a[0]))
        for x, y in pads:
            span.box(x-420, 297-y, h/2, .9, .9, h, steel)


def railway(parent, zone):
    rail = _Parts(parent, "城铁与隔音屏 / Railway")
    rail.name = "@rail T6"
    steel = mat("Rail / rib", "384c51")
    trim = mat("Rail / zinc", "d4ded9")
    panel = mat("Rail / acoustic panel", "116ba5")
    glass = mat("Rail / upper panel", "86d9eb")
    base = zone["railBase"]

    def strip(a, b, z0, z1, width, color, offset=0):
        x, y = a
        u, v = b
        angle = math.atan2(y-v, u-x)
        rail.box((x+u)/2 - 420 - offset*math.sin(angle), 297 - (y+v)/2 + offset*math.cos(angle),
                 (z0+z1)/2, math.dist(a,b), width, z1-z0, color, angle)

    for x, y in zone["piers"]:
        rail.cyl(x-420, 297-y, (base-.65)/2, .78, .62, base-.65, steel)
    track, = zone["lines"]
    for a, b in zip(track, track[1:]):
        strip(a, b, base-.65, base, 5.4, steel)
        for offset in (-1.15, 1.15):
            strip(a, b, base, base+.1, .22, trim, offset)

    for screen in zone["railScreens"]:
        pts, z = screen["points"], screen["base"]
        for a, b, top in zip(pts[:-1], pts[1:], screen["tops"], strict=True):
            if screen["mount"] == "platform":
                # 站台边比轨道外挑，补到轨道梁的托板，出口处不延长屏障。
                strip(a, b, base-.35, z, 3.1, trim, -screen["side"]*1.4)
            sill = z + (top-z)*.55
            strip(a, b, z, sill, .18, panel)
            strip(a, b, sill, top-.09, .12, glass)
            strip(a, b, top-.09, top, .2, panel)
        for i, (x, y) in enumerate(pts):
            top = max(screen["tops"][max(0,i-1):i+1])
            rail.box(x-420, 297-y, (top+z)/2, .12, .2, top-z, steel)
    rail.flush()
    obj = rail.collection.objects[-1]
    obj["Noise screens"] = len(zone["railScreens"])
    obj["Screen bays"] = sum(len(s["tops"]) for s in zone["railScreens"])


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
    median = mat("Bridge centre line", "ffca56")
    steel = mat("Bridge piers", "42606a")
    wood = mat("Pedestrian bridge", "bf824d")
    for zone in layout["zones"]:
        if zone["id"] == "T6":
            railway(parent, zone)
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
        offsets = [-width / 2 + .21, width / 2 - .21]
        rise = 0 if walkway else zone["deck"]["rise"]
        ground = .56 if walkway else zone["deck"]["ground"]
        for level in range(zone.get("decks", 1)):
            top = ground + level * rise
            thickness = zone["deck"]["thickness"] if level else ground
            span.box(*point(length / 2, 0, top - thickness / 2), length, width, thickness,
                     wood if walkway else stone, a)
            for off in offsets:
                span.box(*point(length / 2, off, top + .29), length, .42, .64, chalk, a)
            if walkway:
                continue
            lane = zone["deck"]["lane"]
            span.box(*point(length / 2, 0, top + .02), length, .18, .04, median, a)
            for side in (-1, 1):
                for u in range(2, int(length) - 1, 4):
                    span.box(*point(u, side * lane, top + .02), 1.9, .13, .04, chalk, a)
                # 中线两侧各两条同向车道，箭头在上下层都可见。
                for j in range(zone["lanesPerDirection"]):
                    v = side * (j + .5) * lane
                    u = length / 2 - side * length / 4
                    span.box(*point(u, v, top + .02), 2, .14, .04, chalk, a)
                    tip = point(u - side * 1.4, v, top + .05)
                    for dv in (-.37, .37):
                        span.beam(point(u - side * .6, v + dv, top + .05), tip, .08, chalk)
        if not walkway:
            for arm in zone["arms"]:
                approach(span, arm, zone["deck"], stone, chalk, median, steel)
            for px, py in zone.get("archFeet", []):
                seat = ground + rise + .44
                span.box(px-420, 297-py, seat/2, 1.1, .85, seat, steel, a)
                span.box(px-420, 297-py, .14, 1.4, 1.2, .28, steel, a)
                span.box(px-420, 297-py, seat-.1, 1.15, .95, .32, median, a)
            for off in offsets:
                for t in ((.34, .66) if "archFeet" in zone else (.03, .34, .66, .97)):
                    span.box(*point(length * t, off, ground + rise / 2), .95, .54, rise, steel, a)
                if zone["id"] == "T2":
                    for i in range(33):
                        u = length * i / 32
                        pt = point(u, off, ground + rise + .44 + 10 * math.sin(i * math.pi / 32))
                        if i:
                            span.beam(prev, pt, .41, chalk, 8)
                        if i % 2 == 0 and 0 < i < 32:
                            span.beam(point(u, off, ground + rise + .29), pt, .105, chalk)
                        prev = pt
        span.flush()
        if not walkway:
            obj = span.collection.objects[-1]
            obj["Decks"] = zone["decks"]
            obj["Lanes per deck"] = zone["lanesPerDeck"]
            obj["Lanes per direction per deck"] = zone["lanesPerDirection"]
            obj["Upper approaches"] = ", ".join(a["id"] + " / " + a["road"] for a in zone["arms"])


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
