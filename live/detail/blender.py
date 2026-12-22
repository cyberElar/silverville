"""在 Blender 5.3 后台给 Closeup 添加可独立隐藏的精修层。

从仓库根目录运行（目标须为新文件）：
& $blender -b --factory-startup --disable-autoexec output/models/Silverville-Closeup.blend --python-exit-code 1 -P live/detail/blender.py -- --input-dir tmp/live/detail --output-dir output/models

三个集合按 0、0+1、0+1+2 使用。每个场址每档一个网格，面属性
sv_part 保留该站原构件号。SurfaceUV 是米制平铺坐标，不作烘焙光照用。
"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import uuid

import bpy
from mathutils import Matrix, Vector
import numpy as np


CITY = "01 • Silverville | Floodplain"
ROOT = "Ultra • 银溪精修"
TOUR = "Ultra • 24 特写 | Detail tour"
VIEWS = Path(__file__).resolve().parents[2] / "assets/closeup/detail-views.json"
TIERS = ("0 • 主轮廓", "1 • 中等细节", "2 • 近景精密")
UV = "SurfaceUV"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", "--input", type=Path, default=Path("tmp/live/detail"))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--output-dir", type=Path, default=Path("output/models"))
    group.add_argument("--output", type=Path, help="指定新的 .blend 文件")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    path = args.output or args.output_dir / "Silverville-Ultra.blend"
    require(path.suffix.lower() == ".blend", "输出须为 .blend 文件")
    if os.path.lexists(path):
        raise FileExistsError(f"拒绝覆盖 {path}")
    return args.input_dir.resolve(), path.resolve()


def collection(parent, name):
    child = bpy.data.collections.new(name)
    parent.children.link(child)
    return child


def linear_color(value):
    require(len(value) == 7 and value.startswith("#"), f"无效色值 {value}")
    rgb = [c / 255 for c in bytes.fromhex(value[1:])]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb)


def material(index, spec):
    rgb = linear_color(spec["hex"])
    rough, metal, power = (float(spec[k]) for k in ("roughness", "metalness", "emission"))
    require(0 <= rough <= 1 and 0 <= metal <= 1 and 0 <= power < math.inf, spec)
    mat = bpy.data.materials.new(f"Ultra {index:04d} • {spec['name']}")
    mat["sv_material"] = index
    mat.use_fake_user = True  # 保留本次场址子集未用到的调色板项。
    mat.diffuse_color = (*rgb, 1)
    mat.roughness, mat.metallic = rough, metal
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Emission Color"].default_value = (*rgb, 1)
    shader.inputs["Emission Strength"].default_value = power
    return mat


def read_site(folder, site, palette_size):
    path = (folder / site["file"]).resolve()
    require(path.is_relative_to(folder) and path.suffix == ".npz", path)
    require(hashlib.sha256(path.read_bytes()).hexdigest() == site["sha256"], f"构件清单过期：{path}")
    n, m, p = (site[k] for k in ("vertices", "triangles", "primitives"))
    require(0 < n < 2**31 and 0 < p <= m < 2**31 // 3, path)
    layout = {"v": ("f4", (n, 3)), "f": ("u4", (m, 3)), "mat": ("u2", (m,)),
              "level": ("u1", (m,)), "part": ("u4", (m,))}
    with np.load(path, allow_pickle=False) as archive:
        data = {key: archive[key] for key in layout}
    for key, (dtype, shape) in layout.items():
        a = data[key]
        require(a.shape == shape and a.dtype == dtype, f"{path}: {key} {a.shape} {a.dtype}")
    v, f, mat, level, part = data.values()
    require(np.isfinite(v).all() and f.max() < n and mat.max() < palette_size, path)
    require(np.bincount(level, minlength=3).tolist() == site["tierTriangles"], f"{path}: 档位计数")
    require(part.max() < p and np.bincount(part, minlength=p).all(), f"{path}: 构件编号")
    lookup = np.empty(p, dtype=mat.dtype)
    lookup[part] = mat
    require(np.array_equal(lookup[part], mat), f"{path}: 构件材质不一致")
    return v, f, mat, level, part


def surface_uv(vertices, faces, origin):
    """按主法线投影，负向翻转 U。各档共享米制相位，避免大坐标降低精度。"""
    tri = vertices[faces]
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    axis = np.abs(normals).argmax(axis=1)
    tri += np.remainder(origin, 1).astype(np.float32)
    rows = np.arange(len(faces))
    uv = np.empty((len(faces), 3, 2), np.float32)
    uv[:, :, 0] = tri[rows, :, (axis + 1) % 3]
    uv[:, :, 1] = tri[rows, :, (axis + 2) % 3]
    uv[normals[rows, axis] < 0, :, 0] *= -1
    return uv


def digest(*arrays):
    h = hashlib.sha256()
    for a in arrays:
        h.update(np.ascontiguousarray(a).view(np.uint8))
    return h.digest()


def read_array(items, key, dtype, width=1):
    values = np.empty(len(items) * width, dtype)
    items.foreach_get(key, values)
    return values


def build_mesh(group, site, tier, origin, vertices, faces, material_ids, parts, palette):
    name = f"U{tier} • {site['id']} • {site['module']}"
    mesh = bpy.data.meshes.new(name)
    slots, indices = np.unique(material_ids, return_inverse=True)
    indices = indices.astype(np.int32)
    for slot in slots:
        mesh.materials.append(palette[slot])
    # Blender 的属性集合在新增属性时可能重新分配，逐项写完即放弃引用。
    mesh.vertices.add(len(vertices))
    mesh.vertices.foreach_set("co", vertices.ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    starts = np.arange(0, faces.size, 3, dtype=np.int32)
    mesh.polygons.foreach_set("loop_start", starts)
    mesh.update(calc_edges=True)
    mesh.polygons.foreach_set("material_index", indices)
    mesh.attributes.new("sv_part", "INT", "FACE").data.foreach_set("value", parts)
    uv = surface_uv(vertices, faces, origin)
    mesh.uv_layers.new(name=UV, do_init=False).uv.foreach_set("vector", uv.ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    mesh.set_sharp_from_angle(angle=math.radians(48))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    obj["sv_site"], obj["sv_module"], obj["sv_level"] = site["id"], site["module"], tier
    if site["lot"] is not None:
        obj["sv_lot"] = site["lot"]
    group.objects.link(obj)
    return (obj.name, group.name, site["id"], tier, tuple(origin), len(vertices), len(faces),
            tuple(palette[i].name for i in slots), digest(vertices, faces, starts, indices, parts, uv))


def check_mesh(record):
    name, group, code, tier, origin, n, m, slots, expected = record
    obj = bpy.data.collections[group].objects[name]
    mesh = obj.data
    require(obj["sv_site"] == code and obj["sv_level"] == tier and tuple(obj.location) == origin
            and obj.matrix_basis == Matrix.Translation(origin), f"{name}: 场址或变换")
    require((len(mesh.vertices), len(mesh.loops), len(mesh.polygons)) == (n, 3*m, m)
            and tuple(mat.name for mat in mesh.materials) == slots, f"{name}: 拓扑或材质槽")
    actual = digest(read_array(mesh.vertices, "co", np.float32, 3),
                    read_array(mesh.loops, "vertex_index", np.int32),
                    read_array(mesh.polygons, "loop_start", np.int32),
                    read_array(mesh.polygons, "material_index", np.int32),
                    read_array(mesh.attributes["sv_part"].data, "value", np.int32),
                    read_array(mesh.uv_layers[UV].uv, "vector", np.float32, 2))
    require(actual == expected, f"{name}: 顶点、绕序、材质、构件号或 UV 不一致")


def fixtures(group, site, origin, tier, vertices, faces, ids, parts, specs):
    """入口灯笼与雨棚筒灯补光。其他亮面只走发光材质，限制阴影开销。"""
    hall = site["module"] == "cityhall" and tier == 0
    clinic = site["module"] == "clinic" and tier == 2
    if not (hall or clinic):
        return
    for slot in np.unique(ids):
        spec = specs[slot]
        if spec["name"].lower() != "light" or spec["emission"] <= 0:
            continue
        mask = ids == slot
        centers = []
        for number in np.unique(parts[mask]):
            points = vertices[faces[parts == number].ravel()]
            lo, hi = points.min(axis=0), points.max(axis=0)
            # 灯笼下沿另有铜饰。医院只选水平的圆形灯片，排除标识笔画。
            if hall and hi[2] - lo[2] < .35:
                continue
            if clinic and (hi[2] - lo[2] > .04 or min((hi - lo)[:2]) < .16):
                continue
            center = origin + (lo + hi) / 2
            center[2] = origin[2] + lo[2] - (.24 if hall else .035)
            centers.append(center)
        if not centers:
            continue
        # 医院雨棚只留四处补光，其余筒灯仍有自发光。
        for i in np.linspace(0, len(centers)-1, min(4, len(centers)), dtype=int):
            light = bpy.data.lights.new(f"U{tier} • {site['id']} • 灯 {i+1:02d}", "AREA")
            light.shape = "DISK"
            light.size = .32 if hall else .19
            light.color = linear_color(spec["hex"])
            light.energy = 12 if hall else 8
            lamp = bpy.data.objects.new(light.name, light)
            lamp.location = centers[i]
            lamp["sv_site"] = site["id"]
            group.objects.link(lamp)
        break


def import_site(folder, site, tiers, blocks, palette, specs):
    v, f, mat, level, part = read_site(folder, site, len(palette))
    origin = np.asarray(site["origin"], dtype=np.float32)
    require(origin.shape == (3,) and np.isfinite(origin).all(), site["id"])
    x, y = (math.floor(c / 200) for c in origin[:2])
    records = []
    # 同站最多扫描三次。布尔表和稠密索引替代每个顶点一个 Python 字典项。
    remap = np.empty(len(v), np.int32)
    for tier, count in enumerate(site["tierTriangles"]):
        if not count:
            continue
        key = (tier, x, y)
        if key not in blocks:
            blocks[key] = collection(tiers[tier], f"U{tier} • 200 m • X{x:+d} Y{y:+d}")
        mask = level == tier
        faces = f[mask]
        used = np.zeros(len(v), bool)
        used[faces] = True
        vertices = v[used]
        remap[used] = np.arange(len(vertices), dtype=np.int32)
        faces = remap[faces]
        ids, parts = mat[mask], part[mask].astype(np.int32)
        records.append(build_mesh(blocks[key], site, tier, origin, vertices, faces, ids, parts, palette))
        fixtures(blocks[key], site, origin, tier, vertices, faces, ids, parts, specs)
    return records


def inspection_cameras(scene, parent, sites):
    """共享网格和材质。新场景拥有自己的切镜时间轴，原有 24 个机位不变。"""
    ids = {s["id"] for s in sites}
    shots = json.loads(VIEWS.read_text(encoding="utf8"))
    require(len(shots) == 24 and len({s["id"] for s in shots}) == 24, "特写机位清单")
    group = collection(parent, "Ultra • 检查机位")
    cameras = []
    for shot in shots:
        require(shot["site"] in ids, shot["site"])
        label = shot["id"]+" • "+shot["title"]
        data = bpy.data.cameras.new(label)
        data.lens, data.clip_start, data.clip_end = shot["lens"], .035, 9000
        data.display_size = .28
        cam = bpy.data.objects.new(label, data)
        cam.location = (shot["x"], shot["y"], shot["z"])
        cam.rotation_euler = (Vector(shot["target"])-cam.location).to_track_quat("-Z", "Y").to_euler()
        cam["sv_site"] = shot["site"]
        cam["sv_caption"] = shot["en"]
        group.objects.link(cam)
        cameras.append(cam)
    preview = scene.copy()
    preview.name = TOUR
    preview.use_fake_user = True
    preview.timeline_markers.clear()
    for i, cam in enumerate(cameras):
        mark = preview.timeline_markers.new(cam.name, frame=1+i*120)
        mark.camera = cam
    preview.camera = cameras[0]
    preview.frame_set(1)
    require(len(preview.timeline_markers) == len(cameras), "精修场景机位")


def name(item):
    return item.name if item else None


def scene_state(scene):
    return (name(scene.camera), name(scene.world), scene.frame_start, scene.frame_end,
            scene.frame_current, scene.frame_subframe, scene.frame_step, scene.render.fps,
            scene.render.fps_base, scene.render.engine, scene.cycles.device,
            tuple(sorted((m.frame, m.name, name(m.camera)) for m in scene.timeline_markers)))


def action_state(action):
    curves = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    points = curve.keyframe_points
                    curves.append((bag.slot_handle, curve.data_path, curve.array_index,
                                   digest(read_array(points, "co", np.float32, 2)),
                                   tuple(m.type for m in curve.modifiers)))
    return tuple(curves)


def shader_state(mat):
    tree = mat.node_tree
    if not tree:
        return None
    nodes = []
    for node in tree.nodes:
        values = ()
        if node.type == "BSDF_PRINCIPLED":
            values = (tuple(node.inputs["Base Color"].default_value),
                      node.inputs["Roughness"].default_value, node.inputs["Metallic"].default_value,
                      tuple(node.inputs["Emission Color"].default_value),
                      node.inputs["Emission Strength"].default_value)
        nodes.append((node.name, node.type, name(getattr(node, "image", None)), values))
    links = sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                   for l in tree.links)
    return sorted(nodes), links


def inventory():
    """只存值，不跨 open_mainfile 持有原文件的 RNA 引用。"""
    data = bpy.data
    result = {(item.id_type, item.name): None for item in data.all_ids}
    for scene in data.scenes:
        result["SCENE", scene.name] = (scene_state(scene), sorted(o.name for o in scene.objects))
    for col in data.collections:
        result["COLLECTION", col.name] = (col.hide_viewport, col.hide_render,
                                          sorted(c.name for c in col.children),
                                          sorted(o.name for o in col.objects))
    for o in data.objects:
        anim = o.animation_data
        result["OBJECT", o.name] = (name(o.data), name(o.parent), name(o.instance_collection),
                                    name(anim.action) if anim else None, o.hide_render, o.hide_viewport)
    for mesh in data.meshes:
        result["MESH", mesh.name] = (len(mesh.vertices), len(mesh.edges), len(mesh.polygons),
                                      tuple(map(name, mesh.materials)), name(mesh.shape_keys))
    for cam in data.cameras:
        result["CAMERA", cam.name] = (cam.type, cam.lens, cam.clip_start, cam.clip_end)
    for light in data.lights:
        result["LIGHT", light.name] = (light.type, light.energy, tuple(light.color))
    for action in data.actions:
        result["ACTION", action.name] = action_state(action)
    for mat in data.materials:
        result["MATERIAL", mat.name] = shader_state(mat)
    for image in data.images:
        if image.source == "FILE":
            require(image.packed_file, f"贴图未内嵌：{image.name}")
        result["IMAGE", image.name] = (image.source, image.colorspace_settings.name,
                                       tuple(hashlib.sha256(p.packed_file.data).digest()
                                             for p in image.packed_files))
    return result


def verify(path, before, records):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    require(Path(bpy.data.filepath).samefile(path), "未打开新文件")
    after = inventory()
    changed = [key for key, value in before.items() if key not in after or after[key] != value]
    for key in changed:
        if key[0] == "SCENE":
            print("Scene state mismatch", key, before[key][0][:10], after[key][0][:10] if key in after else None,
                  "objects", len(before[key][1]), len(after[key][1]) if key in after else None)
    require(not changed, f"重开后资产缺失或变化 ({len(changed)})：{changed[:10]}")
    bpy.ops.file.report_missing_files()
    scene = bpy.data.scenes[CITY]
    root = scene.collection.children[ROOT]
    require(sum(o.type == "MESH" for o in root.all_objects) == len(records), "精修网格计数")
    for record in records:
        check_mesh(record)
    # 在内存里验证实际切镜，不把测试后的播放位置写回文件。
    preview = bpy.data.scenes[TOUR]
    require(len(preview.timeline_markers) == 24 and preview.collection.children[ROOT] == root, TOUR)
    for marker in preview.timeline_markers:
        preview.frame_set(marker.frame)
        require(marker.camera and preview.camera == marker.camera, f"特写切镜失败：{marker.name}")
    preview.frame_set(1)
    current, subframe = scene.frame_current, scene.frame_subframe
    for marker in scene.timeline_markers:
        if marker.camera:
            scene.frame_set(marker.frame)
            require(scene.camera == marker.camera, f"切镜失败：{marker.name}")
    scene.frame_set(current, subframe=subframe)
    print(f"已核对 {len(before)} 项资产、{len(bpy.data.images)} 张图像、"
          f"{len(scene.timeline_markers)} 处切镜、{len(records)} 个精修网格", flush=True)


def build(folder):
    data = bpy.data
    require(bpy.app.background and bpy.app.version[:2] == (5, 3), "请使用 Blender 5.3 后台模式")
    require(Path(data.filepath).name == "Silverville-Closeup.blend" and CITY in data.scenes
            and ROOT not in data.collections and not data.libraries, "请先打开原始自包含 Closeup")
    scene = data.scenes[CITY]
    original = {s.name: scene_state(s) for s in data.scenes}
    require(scene.frame_end == 2880 and len(scene.timeline_markers) == 24 and len(data.scenes) >= 2,
            "原始场景或时间轴不完整")
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    sites, specs = manifest["sites"], manifest["materials"]
    require(manifest["schema"] == 1 and sites and specs and len({s["id"] for s in sites}) == len(sites),
            "清单版本、场址或材质无效")
    # Closeup 内有未链接的原始道具、材质。仅在新副本中防止 Blender 保存时清理。
    for item in data.all_ids:
        if not item.users:
            item.use_fake_user = True
    root = collection(scene.collection, ROOT)
    tiers = [collection(root, title) for title in TIERS]
    palette = [material(i, spec) for i, spec in enumerate(specs)]
    records, blocks = [], {}
    for i, site in enumerate(sites, 1):
        records.extend(import_site(folder, site, tiers, blocks, palette, specs))
        if i % 25 == 0 or i == len(sites):
            print(f"Ultra {i}/{len(sites)} • {len(records)} meshes", flush=True)
    # Upper-deck cars have a separate 120 s loop. The underlying 1,005
    # actors, timetable and saved animation in Closeup stay untouched.
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from riverfront.upperflow import build_upper_flow
    live_plan=json.loads((folder.parent/'plan.json').read_bytes())
    if live_plan.get('riverfront',{}).get('approaches'):
        group=build_upper_flow(scene,live_plan)
        require(len(group.objects)==4,"上层车辆数量")
    inspection_cameras(scene, root, sites)
    bpy.context.view_layer.update()
    require(original == {s.name: scene_state(s) for s in data.scenes if s.name != TOUR}, "原场景播放设置变化")
    triangles = sum(s["triangles"] for s in sites)
    require(sum(r[6] for r in records) == triangles, "三角形总量不符")
    root["sites"], root["triangles"] = len(sites), triangles
    root["sv_manifest"] = hashlib.sha256((folder / "manifest.json").read_bytes()).hexdigest()
    root["sv_cameras"] = hashlib.sha256(VIEWS.read_bytes()).hexdigest()
    return records


def main():
    folder, output = arguments()
    records = build(folder)
    before = inventory()
    output.parent.mkdir(parents=True, exist_ok=True)
    # 同目录暂存保证 // 相对路径一致。核验通过才发布，同名竞写时也不覆盖。
    stage = output.with_name(f".ultra-{uuid.uuid4().hex}.blend")
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    try:
        result = bpy.ops.wm.save_as_mainfile(filepath=str(stage), copy=True, compress=True,
                                              relative_remap=True, check_existing=False)
        require("FINISHED" in result, "暂存失败")
        verify(stage, before, records)
        if os.name == "nt":
            stage.rename(output)  # Windows 的 rename 遇到现存目标会失败。
        else:
            os.link(stage, output)
    finally:
        stage.unlink(missing_ok=True)
    print(f"Silverville Ultra • {sum(r[6] for r in records):,} triangles • {output}", flush=True)


if __name__ == "__main__":
    main()
