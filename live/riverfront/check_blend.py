"""只读回查 Closeup / Ultra。仓库根目录 PowerShell 示例

& $blender -b --factory-startup --disable-autoexec $blend --python-exit-code 1 -P $checker -- --plan "$dir/plan.json" --study "$dir/study.json"

使用 Blender 自带的 NumPy。在内存重放建模函数，不运行导出器，不读旧工程
或预先记录的顶点区间。同目录的 plants.json 和 movement.json 用于逐行核对
城区树木和原交通动画。有无清单均检查对应版本的基线摘要。
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "live/city.py").is_file())
HERE = ROOT / "live/riverfront"
sys.path[:0] = [str(HERE), str(ROOT / "live/closeup/uses"), str(ROOT / "live/detail"), str(ROOT / "live")]
import cameras
import compile as detail
import replay
from riverfront.trees import tree_clearance
from views import VIEWS


CITY = "01 • Silverville | Floodplain"
ULTRA = "Ultra • 银溪精修"
TOUR = "Ultra • 24 特写 | Detail tour"
TIERS = ("0 • 主轮廓", "1 • 中等细节", "2 • 近景精密")
OFFICES = (14, 15, 16, 17, 18, 324, 328, 331, 332, 338, 343, 349, 353, 359, 372, 394)
SKYLINE = {"office", "spire", "tower"}
# 858b7b4 两个工程共有的原始公共建筑和打包图像，路径变化不影响摘要。
B2_SHA = "db6bb3d0b9a246ff3b8058db1fd1f7a443e8b4312cd1c364c9f06952cfb9f7a6"
IMAGE_SHA = "ce5ca70c045dc6057244c70dfc223af51b402c5625a9c3e1c85fd596ed84ce43"
OUTER_SHA = "07d3ebe6a83d893b215f9125e01fde330c53cb01a6cac90bd5e947db80cb5c7a"
OLD_PLANTS_SHA = "e58b3fd2fcbd443653e3c19299d880dd9eb3ef266f5558ccb41610c35caa14ab"
PLANTS_SHA = "40f9afed6a5c23d96e8d6a08851eef782e72c3e21b952c1bf5fbeb41ffa39dc0"
ACTORS = {"road": 495, "foot": 410, "bike": 54, "bus": 23, "rail": 20, "water": 3}
OLD_MOTION_SHA = "616c00a64a1185f22232e99e0c72da284e6ce383e428815a828522fb1b9e2e89"
MOTION_SHA = "2a045a633ff082a210e0b283bc1a849691e8d325cea7fa32451e90984602a072"
UPPER = "Movement • upperflow"
# 旧版 2350 棵远景树中，有 27 棵的树干中心落在背景 block/loft 地块内。
# 用远景序号而非全城序号，城区树表长度会随地块调整。
OLD_OVERLAPS = {
    (668, 1385), (717, 2229), (743, 1914), (744, 1723), (799, 1903), (803, 618),
    (804, 268), (807, 838), (824, 2198), (824, 2249), (837, 1045), (841, 1212),
    (841, 2343), (843, 473), (852, 1694), (855, 595), (863, 536), (868, 1866),
    (878, 623), (878, 1237), (878, 2293), (881, 1824), (906, 197), (906, 1357),
    (914, 1139), (915, 394), (916, 887),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close(actual, expected, label, tol=.0001):
    """按绝对误差检查，防止大坐标放宽容差。"""
    a, b = np.asarray(actual), np.asarray(expected)
    require(a.shape == b.shape, f"{label} 形状 {a.shape}，预期 {b.shape}")
    delta = np.abs(a - b)
    if not np.all(delta <= tol):
        i = np.unravel_index(delta.argmax(), delta.shape)[0]
        raise ValueError(f"{label} 索引 {i} 实测 {a[i]}，预期 {b[i]}，最大误差 {delta.max():.6g}")


def read(items, field, width=1, dtype=np.int32):
    values = np.empty(len(items)*width, dtype)
    items.foreach_get(field, values)
    return values if width == 1 else values.reshape(-1, width)


def vertices(obj):
    return read(obj.data.vertices, "co", 3, np.float32)


def addresses(lots, study):
    frozen = json.loads((HERE / "addresses.json").read_bytes())
    homes = study["homes"]
    require(len(lots) == 926 and len(homes) == len(frozen) == len(set(frozen.values())) == 306 and
            [(h["id"], h["index"]) for h in homes] == list(frozen.items()), "地址编号或地块顺序不符")
    types = {"A": "apartment", "D": "detached", "R": "row"}
    require(Counter(l["type"] for l in lots if l["type"] in types.values()) ==
            {"detached": 200, "row": 100, "apartment": 6}, "住宅地块数")
    for h in homes:
        lot, code = lots[h["index"]], h["id"]
        row = min(2, max(0, math.floor((615-lot["y"])/375)))
        col = min(2, max(0, math.floor((lot["x"]+750)/500)))
        require(lot["type"] == types[code[0]] and h["units"] == (50 if code[0] == "A" else 1)
                and h["tile"] == "ABC"[row]+str(col+1), f"{code} 用途、户数或 study 图幅不符")
    skyline = {i for i, lot in enumerate(lots) if lot["type"] in SKYLINE}
    require(lots[0]["type"] == "office" and len(skyline) == 29 and {0, *OFFICES} <= skyline, "写字楼地块不符")
    ids = {i: code for code, i in frozen.items()}
    ids.update({i: f"O{n:02}" for n, i in enumerate(OFFICES, 1)})
    ids[0] = "B2"
    for i in skyline:
        ids.setdefault(i, f"X{i}")
    return ids


def resources(scene):
    data = bpy.data
    require(not data.libraries and not data.movieclips and not data.volumes and
            all(f.filepath == "<builtin>" or f.packed_file for f in data.fonts) and
            all(s.packed_file for s in data.sounds), "存在外部依赖")
    require(len(data.images) == 166 and all(i.packed_file and i.packed_file.size for i in data.images),
            "内嵌图像缺失")
    hashes = sorted(hashlib.sha256(i.packed_file.data).digest() for i in data.images)
    require(hashlib.sha256(b"".join(hashes)).hexdigest() == IMAGE_SHA, "打包图像内容变化")
    classroom = data.scenes["02 • Classroom | 课堂沙盘"]
    require(classroom.camera and len(classroom.objects) >= 425, "课堂相机或场景对象缺失")
    require(len(scene.collection.children["Movement • foot"].objects) == ACTORS["foot"], "行人数量不符")
    print("内嵌图像 166，外链库 0，课堂场景与 410 名行人齐全")


def office_park(scene, lot, study):
    obj = scene.objects["office"]
    mesh = obj.data
    h = hashlib.sha256()
    h.update(vertices(obj))
    h.update(read(mesh.loops, "vertex_index"))
    h.update(read(mesh.polygons, "loop_total"))
    require(h.hexdigest() == B2_SHA and mesh.users == 1 and not obj.hide_render, "B2 网格变动")
    c, s = math.cos(lot["a"])*lot["scale"], math.sin(lot["a"])*lot["scale"]
    close(obj.matrix_world, [[c, -s, 0, lot["x"]], [s, c, 0, lot["y"]],
                             [0, 0, lot["scale"], .145], [0, 0, 0, 1]], "B2 世界变换")
    site = next(x for x in study["sites"] if x["id"] == "B2")
    close([site["x"], site["y"]], [lot["x"], lot["y"]], "B2 study", .0051)
    print("B2 办公园区网格和世界变换通过")


def definitions(name, **hooks):
    return replay.definitions({name: (ROOT / name).read_text(encoding="utf-8")}, name, **hooks)


class Geometry(definitions("blender/urban_utils.py").Urban):
    """只在列表里收集一栋楼的顶点和面，不创建 Blender 数据块。"""
    def __init__(self):
        self.verts, self.faces, self.mats, self.idx = [], [], {}, []

    def flush(self):
        pass


def gardens():
    # 重放 Gardens 的随机序列，截取原本交给 Blender 的绿篱和门灯位置。
    locations = []
    def point(group, name, xyz, *args):
        locations.append(xyz)

    fake = SimpleNamespace(data=SimpleNamespace(objects=SimpleNamespace(
        new=lambda *args: SimpleNamespace(rotation_euler=SimpleNamespace()))))

    class Street(definitions("live/streetscape.py", point=point, bpy=fake).Gardens):
        def __init__(self):
            self.group = SimpleNamespace(objects=SimpleNamespace(link=lambda o: locations.append(o.location)))
            self.light, self.rail = "Porch light", "Balcony glazing"
            self.sprays = range(4)
            self.random = r = random.Random(504)
            # 每个原型有 50 支、每支 9 片叶，消耗与 cluster 相同的随机数。
            for _ in range(4*50):
                r.random()
                r.random()
                for _ in range(9):
                    r.random()
                    r.random()
                    r.randrange(5)
    return Street(), locations


def merged(group):
    """将各段的面索引还原到连续顶点序列，允许单个地块跨对象。"""
    xyz, loops, sizes = [], [], []
    offset = 0
    require(not group.hide_render and not group.hide_viewport, group.name)
    for obj in group.objects:
        mesh = obj.data
        require(obj.type == "MESH" and mesh.users == 1 and not obj.modifiers and
                not obj.hide_render and not obj.hide_viewport and
                "Silverville surface" in mesh.uv_layers, f"{obj.name} 网格、显示或 UV")
        close(obj.matrix_world, np.eye(4), obj.name)
        xyz.append(vertices(obj))
        loops.append(read(mesh.loops, "vertex_index") + offset)
        sizes.append(read(mesh.polygons, "loop_total"))
        offset += len(mesh.vertices)
    return np.concatenate(xyz), np.concatenate(loops), np.concatenate(sizes)


def district(scene, lots, ids, residential):
    name = "Riverside | 河湾住宅" if residential else "Silverville | Architecture"
    xyz, loops, sizes = merged(scene.collection.children[name])
    builder = definitions("live/neighborhood.py" if residential else "live/facades.py")
    palette = builder._palette()
    if residential:
        street, locations = gardens()
    v = f = k = count = 0
    for i, lot in enumerate(lots):
        kind = lot["type"]
        if i < 8 or i in replay.SHOPS or residential != (kind in {"detached", "row", "apartment"}):
            continue
        model = Geometry()
        if residential:
            house = builder._Lot(model, palette, lot, street)
            if kind == "apartment":
                house.apartment()
            else:
                house.house(kind == "row")
        else:
            builder._building(model, lot, palette)
        label = f"{ids.get(i, 'X'+str(i))} lots[{i}] {kind}"
        n, m = len(model.verts), len(model.faces)
        close(xyz[v:v+n], np.float32(model.verts), label)
        indices = np.fromiter((j for face in model.faces for j in face), np.int32)
        require(n and m and np.array_equal(sizes[f:f+m], list(map(len, model.faces))) and
                np.array_equal(loops[k:k+len(indices)], indices+v), f"{label} 面索引或绕序不符")
        v, f, k, count = v+n, f+m, k+len(indices), count+1
    require((v, f, k) == (len(xyz), len(sizes), len(loops)), f"{name} 残余网格")
    if residential:
        planting = scene.collection.children["Street planting"]
        close([o.location[:] for o in planting.objects], locations, "门灯与绿篱")
    print(f"{name} 逐栋通过 {count} 栋，{v} 顶点，{f} 面")


def outer_trees(plan):
    """重放 city.py 的候选序列。净距筛选不得改变后续随机数或旧版基线。"""
    seg = definitions("live/city.py", np=np).segments(plan["roads"])
    start = seg[:, :2]
    delta = seg[:, 2:4] - start
    length2 = (delta*delta).sum(axis=1)
    radius2 = (seg[:, 4]+3)**2
    rng = random.Random(1823)
    candidates = []
    for _ in range(3350):
        x, y = rng.uniform(-1540, 1540), rng.uniform(-1360, 1450)
        d = math.hypot(x, y)
        if d < 790 or abs(x) < 140:
            continue
        if d < 1220:
            rel = [x, y] - start
            t = np.clip((rel*delta).sum(axis=1)/length2, 0, 1)
            gap = rel - t[:, None]*delta
            if np.any((gap*gap).sum(axis=1) <= radius2):
                continue
        candidates.append((x, y, rng.uniform(8, 24), int(rng.random() < .77)))
    require(len(candidates) == 2350 and hashlib.sha256(np.float32(candidates)).hexdigest() == OUTER_SHA,
            "远景候选树数量、位置、高度或树类偏离旧版 SHA")
    return candidates


def trees(scene, plan, path):
    forest = scene.collection.children["Silverville | Woodland"]
    preview = scene.collection.children["Preview • light trees"]
    require(forest.hide_viewport and not forest.hide_render and preview.hide_render and
            not preview.hide_viewport, "树木预览与渲染开关")
    rows = []
    rng = random.Random(832774)  # blender/trees.py 的变种、横向缩放和方位。
    for i, obj in enumerate(forest.objects):
        fir = obj.name.startswith("Fir")
        variety = rng.randrange(5)
        if not fir and rng.random() < .035:
            variety = 5
        species = ("Fir" if fir else "Maple") + f" {variety+1:02}"
        require(obj.type == "MESH" and obj.name == f"{species} · {i:04}" and
                obj.data.name.removeprefix("Street ") == species
                and not obj.parent and not obj.constraints and not obj.hide_render and
                not obj.animation_data and not obj.modifiers and obj.location.z == 0 and
                obj.scale.z > 0 and obj.delta_location[:] == (0, 0, 0) and
                obj.delta_scale[:] == (1, 1, 1) and obj.rotation_mode == "XYZ" and
                obj.delta_rotation_euler[:] == (0, 0, 0), f"树木实例 {i}")
        h = obj.scale.z
        close((*obj.scale[:2], *obj.rotation_euler),
              (h*rng.uniform(.88, 1), h*rng.uniform(.88, 1), 0, 0, rng.uniform(0, math.tau)),
              f"树冠变换 {i}", .000005)
        rows.append((*obj.location[:2], h, int(fir)))
    rows = np.asarray(rows)
    candidates = outer_trees(plan)
    legacy = "riverfront" not in plan
    if legacy:
        outer = candidates
    else:
        clear = tree_clearance(plan)
        outer = [t for t in candidates if clear(*t[:3])]
        for i, (x, y, h, _) in enumerate(rows):
            require(clear(x, y, h), f"树木 {i} 侵入地块、桥面、引道或桥墩净距")
    split = len(rows)-len(outer)
    require(split > 0 and outer and np.isfinite(rows).all(), "林木缺失")
    close(rows[split:], np.float32(outer), "远景树表", 0)
    if path.is_file():
        close(rows[:split], np.float32(json.loads(path.read_bytes())), "城区树表", 0)
    require(hashlib.sha256(np.float32(rows[:split])).hexdigest() ==
            (OLD_PLANTS_SHA if legacy else COMPACT_PLANTS_SHA if compact_plan(plan) else PLANTS_SHA), "城区树与对应版本的基线 SHA 不符")
    prior = set()
    x, y = rows[:, :2].T
    for i, lot in enumerate(plan["lots"]):
        c, s = math.cos(lot["a"]), math.sin(lot["a"])
        dx, dy = x-lot["x"], y-lot["y"]
        inside = np.flatnonzero((abs(dx*c+dy*s) < lot["w"]/2) & (abs(dy*c-dx*s) < lot["d"]/2))
        for j in inside:
            require(legacy and lot["type"] in {"block", "loft"} and (i, j-split) in OLD_OVERLAPS,
                    f"树干 {j} 落入 lots[{i}]")
            prior.add((i, j-split))
    require(not legacy or prior == OLD_OVERLAPS, "旧版背景重合清单不符")
    # city.py 的预览树由上下两个五棱台组成，20 顶点可能跨对象。
    model = Geometry()
    for x, y, h, fir in rows:
        if max(abs(x), abs(y)) <= 825:
            model.cyl(x, y, .53*h, .25*h, (.1 if fir else .235)*h, .65*h, None, 5)
            model.cyl(x, y, .855*h, (.17 if fir else .235)*h, .036*h, .31*h, None, 5)
    for obj in preview.objects:
        close(obj.matrix_world, np.eye(4), obj.name)
    close(np.concatenate([vertices(o) for o in preview.objects]), model.verts, "树木预览")
    print(f"林木 {len(rows)}，城区 {split}，远景 {len(outer)}/{len(candidates)}，"
          f"预览 {len(model.verts)//20}，旧版重合 {len(prior)}，新增 0，"
          + ("已比对 plants.json 和基线 SHA" if path.is_file() else "已比对城区树基线 SHA"))


def bound_curves(obj):
    """只读对象或形态键绑定的通道，排除共享动作、驱动或 NLA 覆盖。"""
    anim = obj.animation_data
    require(anim and anim.action and anim.action.users == 1 and not anim.drivers and
            not anim.nla_tracks and anim.action_influence == 1, f"{obj.name} 动画绑定")
    action = anim.action
    require(action.name == "Movement • "+obj.name and len(action.slots) == len(action.layers) == 1
            and len(action.layers[0].strips) == 1, f"{obj.name} 动作或图层")
    strip = action.layers[0].strips[0]
    require(strip.type == "KEYFRAME" and len(strip.channelbags) == 1 and
            strip.channelbags[0].slot_handle == anim.action_slot_handle, f"{obj.name} 动作槽")
    return strip.channelbags[0].fcurves


def trajectory(obj):
    require(not obj.constraints and not obj.parent and obj.rotation_mode == "XYZ", f"{obj.name} 动画绑定")
    result = {}
    for fc in bound_curves(obj):
        key = fc.data_path, fc.array_index
        points = fc.keyframe_points
        require(key not in result and not fc.mute and fc.is_valid and not fc.modifiers and
                fc.extrapolation == "CONSTANT" and points and np.all(read(points, "interpolation") == 1),
                f"{obj.name} {key} 曲线或线性插值")
        result[key] = read(points, "co", 2, np.float32)
    return result


def compare_curves(name, actual, channels):
    require(len(actual) == len(channels), f"{name} 动画通道数")
    for prop, index, frames, values, loop in channels:
        key = prop, index
        require(not loop and key in actual, f"{name} 缺少 {key}")
        points = np.float32(np.column_stack((frames, values)))
        # Blender 5.3 FCurve.update() 会合并出入场时相距 .004 帧的键。
        # 同组取最后一个值，时间取首键，遇到整帧则优先保留整帧。
        times = points[:, 0]
        adjacent = np.flatnonzero(np.diff(times) <= .01)
        if len(adjacent):
            keep = np.ones(len(times), bool)
            for i in adjacent:
                if times[i+1] != round(times[i+1]):
                    times[i+1] = times[i]
                keep[i] = False
            points = points[keep]
        close(actual[key], points, f"{name} {key}", 0)


def replay_traffic(motion, actors):
    """只截取 animate.actor_animation 传给 curves 的数据，不向场景写入对象。"""
    class Actor(dict):
        def __init__(self, name, mesh):
            self.name = name
            self.rotation_euler = SimpleNamespace()

    def check(actor, channels):
        obj, curves = actors.pop(actor.name)
        require(obj.get("route") == actor["route"] and obj.users_collection[0].name == actor.group,
                f"{actor.name} 路线或集合")
        close(obj.scale, np.float32(actor.scale), actor.name, 0)
        compare_curves(actor.name, curves, channels)

    def collection(name):
        return SimpleNamespace(objects=SimpleNamespace(link=lambda o: setattr(o, "group", name)))

    scene = SimpleNamespace(collection=SimpleNamespace(children=SimpleNamespace(link=replay.ignore)))
    data = SimpleNamespace(objects=SimpleNamespace(new=Actor), collections=SimpleNamespace(new=collection))
    fake = SimpleNamespace(context=SimpleNamespace(scene=scene), data=data)
    animate = definitions("live/animate.py", np=np, bpy=fake, FPS=24, END=2880, curves=check,
                          gait=replay.ignore, instance_walker=replay.ignore)
    library = {a["asset"]+("_0" if a["kind"] == "foot" else ""):
               SimpleNamespace(objects=[SimpleNamespace(data=None)]) for a in motion["actors"]}
    require(Counter(a["kind"] for a in motion["actors"]) == ACTORS, "原交通清单数量")
    animate.actor_animation(motion, library)
    require(not actors, "原交通动画残余对象")


def animation_inventory(scene, motion, legacy):
    """按 walkers.pedestrians 的人物和平均速度分组，逐组检查共享步态。"""
    groups, buckets = set(), {}
    rng = random.Random(128)
    for obj in scene.collection.children["Movement • foot"].objects:
        group = obj.instance_collection
        require(obj.instance_type == "COLLECTION" and group and group.name.startswith("Gait / ")
                and len(group.objects) == 1, f"{obj.name} 步态实例")
        if motion is not None:
            end = motion["paths"][obj["route"]][-1]
            bucket = obj.name.split(" • ")[0], round(end[5]/end[0], 1)
            require(buckets.setdefault(bucket, group) == group, f"{obj.name} 步态分组不符")
        if group in groups:
            continue
        groups.add(group)
        period = rng.uniform(22.5, 25.2)
        rng.random()  # walkers.cycle 的起步相位
        mesh = group.objects[0].data
        require(mesh and mesh.shape_keys, f"{group.name} 步态网格")
        keys = mesh.shape_keys
        curves = bound_curves(keys)
        require(len(curves) == 12 and len(keys.key_blocks) == 13, f"{group.name} 步态通道数")
        for j in range(12):
            block = keys.key_blocks[f"Stride {j:02}"]
            fc = curves.find(block.path_from_id("value"), index=0)
            require(fc and not fc.mute and fc.is_valid and len(fc.modifiers) == 1 and
                    fc.modifiers[0].type == "CYCLES" and not fc.modifiers[0].mute and
                    np.all(read(fc.keyframe_points, "interpolation") == 1), f"{group.name} 步态循环 {j}")
            expected = [(1+period*i/12, int(i % 12 == j)) for i in range(13)]
            close(read(fc.keyframe_points, "co", 2, np.float32), np.float32(expected), group.name, 0)
    # 四条滨岸路线调相后，1.4 m/s 档并入 1.3 档。缺少 movement.json 时仍锁定组数。
    expected = len(buckets) if motion is not None else (24 if legacy else 18)
    require(len(groups) == expected, f"共享步态 {len(groups)} 组，预期 {expected}")

    # 原交通之外还有六套 Live 原型步态、三台风机和一条水面动画。
    for i in range(6):
        keys = bpy.data.meshes[f"person{i}_0"].shape_keys
        require(keys and len(bound_curves(keys)) == 7, f"原型人物 {i} 步态缺失")
    for i in range(3):
        require(len(bound_curves(scene.objects[f"Rotor {i}"])) == 1, f"风机 {i} 动画缺失")
    water = bpy.data.materials["Water · water"].node_tree.animation_data
    require(water and water.action and water.action.name == "Water · waterAction", "水面动画缺失")
    upper = scene.collection.children.get(UPPER)
    count = sum(ACTORS.values()) + len(groups) + 6 + 3 + 1 + (len(upper.objects) if upper else 0)
    require(len(bpy.data.actions) == count, f"动作总数 {len(bpy.data.actions)}，预期 {count}")
    print(f"共享步态 {len(groups)} 组，原型 6 组，风机 3 台，水面 1 处，动作总数 {count}")


def traffic(scene, plan, path, is_ultra):
    actors = {}
    for kind, count in ACTORS.items():
        group = scene.collection.children["Movement • "+kind]
        require(len(group.objects) == count and not group.hide_render and not group.hide_viewport,
                f"{kind} 原交通集合或数量")
        for obj in group.objects:
            require(len(obj.users_collection) == 1 and not obj.hide_render and not obj.hide_viewport
                    and not obj.get("upper_flow"), f"{obj.name} 原交通对象")
            actors[obj.name] = obj, trajectory(obj)
    motion = json.loads(path.read_bytes()) if path.is_file() else None
    if motion is not None:
        replay_traffic(motion, actors.copy())
    digest = hashlib.sha256()
    for name, (obj, curves) in sorted(actors.items()):
        digest.update(f"{name}/{obj.users_collection[0].name}/{obj['route']}".encode())
        digest.update(np.float32(obj.scale))
        for key, points in sorted(curves.items()):
            digest.update(str(key).encode())
            digest.update(points)
    legacy = "riverfront" not in plan
    require(digest.hexdigest() == (OLD_MOTION_SHA if legacy else MOTION_SHA),
            f"原交通动画与对应版本的基线 SHA 不符，实测 {digest.hexdigest()}")
    print(f"原交通 {sum(ACTORS.values())} 个独立动作，已核对" +
          (" movement.json 和基线 SHA" if motion is not None else "基线 SHA"))
    animation_inventory(scene, motion, legacy)

    group = scene.collection.children.get(UPPER)
    tagged = {o.name for o in scene.objects if o.get("upper_flow") or o.name.startswith("Upper • ")}
    if group is None:
        require(not (is_ultra and plan.get("riverfront", {}).get("approaches")) and
                UPPER not in bpy.data.collections and not tagged,
                "上层交通集合缺失或未链接")
        return
    flow_source, flow = upper_reference(plan)
    require(tagged == set(group.objects.keys()) and len(group.objects) == len(flow["clips"]) == 4 and
            not group.children and
            not group.hide_render and not group.hide_viewport and flow["period"] == 120 and
            {c["id"] for c in flow["clips"]} == {"T2Ebound", "T2Wbound", "T5Ebound", "T5Wbound"},
            "上层四辆车或时长不符")
    road = scene.collection.children["Movement • road"]
    models = {o.name.split(" • ")[0]: o.data for o in road.objects}
    require(all(slot.link == "DATA" for o in road.objects for slot in o.material_slots),
            "原车材质被覆盖")
    def check(car, channels):
        require(len(channels) == 8, f"{car.obj.name} 上层动画通道数")
        compare_curves(car.obj.name, trajectory(car.obj), channels)

    upper = replay.definitions({"flow":flow_source}, "flow", np=np, FPS=24, curves=check)
    for code in ("T2", "T5"):
        require(upper._alignment(plan, code) in flow["alignment"][code], f"{code} 线位")
    for clip in flow["clips"]:
        car = group.objects["Upper • "+clip["id"]]
        require(car.get("upper_flow") == clip["id"] and car.get("skip_web") and
                len(car.users_collection) == 1 and car.data == models[clip["asset"]] and
                car.material_slots and all(s.link == "OBJECT" and s.material and
                    s.material != car.data.materials[i] for i, s in enumerate(car.material_slots)),
                f"{car.name} 车身、独立材质或导出标识")
        upper._animate(SimpleNamespace(obj=car), clip["keys"], flow["fade"])
    print("双层桥上层 4 辆车，位置、俯仰、朝向、淡入淡出及显隐曲线通过")


def timeline(scene, plan, sites=None):
    marks = sorted(scene.timeline_markers, key=lambda m: m.frame)
    require((scene.frame_start, scene.frame_end, scene.render.fps, len(marks)) ==
            (1, 2880, 24, 24) and scene.render.fps_base == 1, f"{scene.name} 时间轴")
    if sites is None:
        shots = {q["id"]: q for q in json.loads((ROOT / "assets/closeup/cameras.json").read_bytes())}
        order = "Q3 D1 Q7 D2 Q1 D3 Q8 D4 Q2 D5 Q9 D6 Q4 D7 Q10 D8 Q5 D9 Q11 D10 Q6 D11 Q12 D12".split()
    else:
        order = [f"U{i:02}" for i in range(1, 25)]
    for n, (code, mark) in enumerate(zip(order, marks, strict=True)):
        cam = mark.camera
        require(mark.frame == 1+n*120 and cam and cam.type == "CAMERA" and
                scene.objects.get(cam.name) == cam and cam.name.split(" • ")[0] == code
                and not cam.parent and not cam.constraints and not cam.animation_data,
                f"{code} 切镜或相机绑定")
        if sites is not None:
            site, _, _, a, b, lens = VIEWS[n]
            require(cam.get("sv_site") == site and cam.name in bpy.data.collections["Ultra • 检查机位"].objects,
                    f"{code} 特写场址")
            kit = sites[site]
            eye, aim = (np.asarray(p) @ kit.rot + kit.origin for p in (a, b))
        else:
            shot = shots[code]
            lens = shot["lens"]
            if code in cameras.SHOTS:
                lot = plan["lots"][cameras.SHOTS[code][0]]
                # 旧工程 Q7 保留原构图，新址应对准 R053 正立面。
                original = (lot["x"], lot["y"]) == (314.1895, -122.6027)
                eye, aim = cameras.pose(code, lot, authored=original)
            else:
                eye = np.array([shot[k] for k in "xyz"])
                yaw, pitch = shot["yaw"], shot["pitch"]
                aim = eye + [-math.sin(yaw)*math.cos(pitch), math.cos(yaw)*math.cos(pitch), math.sin(pitch)]
        require(cam.data.lens == lens and cam.data.type == "PERSP", f"{code} 焦距")
        close(cam.matrix_world.translation, eye, f"{code} 眼点", .001)
        close(cam.matrix_world.to_quaternion() @ Vector((0, 0, -1)),
              (Vector(aim)-Vector(eye)).normalized(), f"{code} 光轴")
    print(f"{scene.name} 24 处切镜、眼点、光轴及焦距通过")


def module_for(code):
    if code == "B2":
        return "offices"
    n = int(code[1:])
    return {"D": "detached", "R": "rowhouse", "A": f"apartment{n}", "X": "background_towers",
            "O": f"spire{n}" if n <= 5 else f"office{n}"}[code[0]]


def detail_geometry(kit, objects):
    # 只从已知地址选择仓库模块，不使用工程内字符串加载代码。
    detail.source(kit.module).build(kit)
    for tier, obj in enumerate(objects):
        verts, faces, parts = [], [], []
        offset = 0
        for number, (v, f, _, level) in enumerate(kit.parts):
            if level == tier:
                verts.append(v)
                faces.append(f+offset)
                parts.extend([number]*len(f))
                offset += len(v)
        # 与导入器一样按原顺序压缩掉本档未引用的点。
        used, indices = np.unique(np.concatenate(faces), return_inverse=True)
        close(vertices(obj), np.concatenate(verts)[used] @ kit.rot, obj.name)
        mesh = obj.data
        require(np.array_equal(read(mesh.loops, "vertex_index"), indices.ravel()) and
                np.array_equal(read(mesh.attributes["sv_part"].data, "value"), parts),
                f"{obj.name} 三角面或构件编号")
    kit.parts.clear()


def check_layer(layer):
    """逐层确认场景内没有局部排除或隐藏，保持原开关状态。"""
    require(not layer.exclude and not layer.hide_viewport and not layer.collection.hide_viewport
            and not layer.collection.hide_render, f"{layer.name} 已隐藏或排除")
    for child in layer.children:
        check_layer(child)


def ultra(city, plan, ids):
    tour = bpy.data.scenes[TOUR]
    root = city.collection.children[ULTRA]
    require(tour.collection.children[ULTRA] == root and
            set(root.children.keys()) == {*TIERS, "Ultra • 检查机位"} and not root.objects and
            len(root.children["Ultra • 检查机位"].objects) == 24, "精修总开关或独立机位集合")
    for scene in (city, tour):
        for view in scene.view_layers:
            check_layer(view.layer_collection.children[ULTRA])
    sites, meshes = {}, {}
    triangles = lamps = 0
    for level, name in enumerate(TIERS):
        group = root.children[name]
        require(group.users == 1 and not group.objects, f"{name} 开关")
        for block in group.children:
            require(not block.children and block.users == 1, block.name)
            for obj in block.objects:
                require(len(obj.users_collection) == 1 and not obj.hide_render and not obj.hide_viewport,
                        f"{obj.name} 不能独立切换")
                if obj.type == "LIGHT":
                    lamps += 1
                    continue
                code, i = obj["sv_site"], obj.get("sv_lot")
                mesh = obj.data
                require(obj.type == "MESH" and obj["sv_level"] == level and mesh.users == 1 and
                        not obj.modifiers and not mesh.shape_keys and "SurfaceUV" in mesh.uv_layers and
                        "sv_part" in mesh.attributes and len(mesh.polygons) and
                        len(mesh.loops) == 3*len(mesh.polygons) and mesh.materials and all(mesh.materials),
                        f"{obj.name} 网格、材质或属性")
                triangles += len(mesh.polygons)
                if code not in sites:
                    # 旧 E3 与 E4 共用 7 号公共地块坐标系，新 E3 独立选址。
                    frame = code
                    if code == "E3":
                        legacy = "riverfront" not in plan
                        require((obj["sv_module"], i) == (("digester", 7) if legacy else ("microstation", None)),
                                "E3 场址或模块不符")
                        if legacy:
                            frame = "E4"
                    sites[code] = detail.Kit(plan, frame, obj["sv_module"], i, {})
                    meshes[code] = [None]*3
                kit = sites[code]
                require(kit.index == i and kit.module == obj["sv_module"] and meshes[code][level] is None,
                        f"{obj.name} 档位重复或场址不一致")
                meshes[code][level] = obj
                if i is not None or code == "E3":
                    matrix = np.eye(4)
                    matrix[:3, 3] = kit.origin
                    close(obj.matrix_world, matrix, obj.name)
    require(len(sites) == root["sites"] == 946 and triangles == root["triangles"] and lamps == 6 and
            all(all(group) for group in meshes.values()) and
            {kit.index for kit in sites.values() if kit.index is not None} == set(range(926)),
            "Ultra 场址、三档网格、补光或三角面计数")
    for i, code in ids.items():
        kit = sites[code]
        require(kit.index == i and kit.module == module_for(code), f"{code} 地块或模块不符")
        detail_geometry(kit, meshes[code])
    timeline(tour, plan, sites)
    print(f"Ultra 三档独立网格 {len(sites)*3}，{triangles} 三角面，逐栋重放 {len(ids)} 处住宅及办公")


COMPACT_PLAN_SHA = "1001c14e9de7da4a76dcd1c01aebbe1294be4c27a23fccfdf371159a86ac6458"
COMPACT_PLANTS_SHA = "68fa6167722de0b254a4c40c5a0f531bce70ef0dc8e6364862f0177d700178f6"
COMPACT_FLOW_SHA = "16d24431a4a307d40fcdea4699fdfd41c8cb22b3d83b3fc8143c582eb8ddbdcb"
RIVER_FLOW_SHA = "1891ae655d0629082533e0a5ebe09cc4f4fc414e2d13c42890221b4c6853f77a"

"""注入临时版 check_blend.py 的附加核验，不在独立 Python 中导入。"""


def compact_plan(plan):
    links = plan.get("riverfront", {}).get("approaches", {})
    compact = "turns" in links
    require(compact == ("railScreens" in plan), "近岸立交与铁路屏障版本混用")
    if compact:
        raw = json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        require(hashlib.sha256(raw).hexdigest() == COMPACT_PLAN_SHA,
                "规划与核验基准不符，请先比对 plan.json 和三维工程的版本")
    return compact


def ground_meshes(scene, plan, path):
    """确认模型实际采用新版坡脚铺装、草坪、广场和柱脚开孔。"""
    if not compact_plan(plan):
        return
    require(path.is_file(), "新版立交需要与 plan 同目录的 ground.json")
    data = json.loads(path.read_bytes())
    total = 0
    for name, z in (("asphalt",.07), ("pavement",.12), ("kerb",.135),
                    ("plaza",.145), ("yard",.155), ("promenade",.193)):
        obj = scene.objects[name]
        require(obj.type == "MESH" and not obj.hide_render and not obj.modifiers and
                obj.get("surface") == name, f"{name} 地面对象")
        close(obj.matrix_world, np.eye(4), name)
        xy = np.float32(data[name])
        require(len(obj.data.polygons) == len(xy) and np.all(read(obj.data.polygons, "loop_total") == 3),
                f"{name} 三角面数")
        actual = vertices(obj)[read(obj.data.loops, "vertex_index")].reshape(-1,3,3)
        close(actual[:,:,:2], xy, name, 0)
        require(np.all(actual[:,:,2] == np.float32(z)), f"{name} 地面标高")
        total += len(xy)
    print(f"6 层地面 {total} 个三角面与 ground.json 的坐标、标高和绕序匹配")


def structures(scene, plan):
    """重放桥梁与屏障。Urban.add 的临时网格可分批，比较完整坐标、拓扑和绕序。"""
    screens = "Silver Creek | Regional rail • Screens"
    if not compact_plan(plan):
        require(screens not in scene.collection.children, "旧平面图配有新版声屏障")
        return
    from types import FunctionType
    from riverfront import noise
    sys.path.insert(0, str(ROOT / "blender"))
    import crossings

    class Mesh(definitions("blender/urban_utils.py", Vector=Vector).Urban):
        def __init__(self, name):
            self.name = name
            self.verts, self.faces, self.idx, self.mats = [], [], [], {}

        def flush(self):
            pass

        def finish(self):
            return self

    def compare(mesh):
        group = scene.collection.children[mesh.name]
        require(group.objects and not group.hide_render and not group.hide_viewport,
                f"{mesh.name} 缺失或隐藏")
        vertex = face = 0
        for ob in group.objects:
            require(ob.type == "MESH" and not ob.hide_render and not ob.hide_viewport and
                    not ob.modifiers and not ob.constraints and not ob.parent, f"{ob.name} 网格或可见性")
            close(ob.matrix_world, np.eye(4), ob.name)
            count = len(ob.data.vertices)
            close(vertices(ob), np.float32(mesh.verts[vertex:vertex+count]), ob.name, 0)
            batch = mesh.faces[face:face+len(ob.data.polygons)]
            indices = np.fromiter((i-vertex for poly in batch for i in poly), dtype=np.int32)
            require(np.array_equal(read(ob.data.polygons, "loop_total"), list(map(len, batch))) and
                    np.array_equal(read(ob.data.loops, "vertex_index"), indices),
                    f"{ob.name} 面索引、绕序或数量变化")
            vertex += count
            face += len(batch)
        require((vertex, face) == (len(mesh.verts), len(mesh.faces)), f"{mesh.name} 残余网格")
        print(f"{mesh.name} 实测 {vertex} 顶点、{face} 面，逐项匹配源码")

    # 只替换本次调用的 Urban 和着色器工厂，绝不执行 city.py 或创建 Blender 数据块。
    paint = FunctionType(crossings._paint.__code__, dict(vars(crossings), mat=lambda label, *a: label))
    build = FunctionType(crossings.build_crossings.__code__, dict(vars(crossings), Urban=Mesh, _paint=paint))
    compare(build(plan))
    mesh = Mesh(screens)
    palette = {k:k for k in ("dark", "teal", "roof", "alloy", "glazing", "concrete")}
    report = noise.build_noise(mesh, palette, plan["rail"], plan["river"], plan)
    require(noise.web_screens(report) == plan["railScreens"] and report["households"] == 600 and
            report["screened_households"] == report["selected_households"] > 0,
            "铁路屏障与平面图或住宅投影不符")
    compare(mesh)


def upper_reference(plan):
    # 两套滨水版线位相异，分别使用相应的转向、轨迹及动画定义。
    compact = compact_plan(plan)
    folder = HERE if compact else Path(__file__).resolve().parent / "baseline"
    path = folder / "upperflow.py"
    source = path.read_bytes()
    payload = path.with_suffix(".json").read_bytes()
    require(hashlib.sha256(source+payload).hexdigest() ==
            (COMPACT_FLOW_SHA if compact else RIVER_FLOW_SHA), "四车轨迹来源或定义变化")
    return source.decode("utf8"), json.loads(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--study", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    require(bpy.app.background and bpy.data.filepath, "请先在 Blender 后台打开待核验工程")
    plan, study = (json.loads(path.read_bytes()) for path in (args.plan, args.study))
    lots = plan["lots"]
    ids = addresses(lots, study)
    city = bpy.data.scenes[CITY]
    is_ultra = (ULTRA in bpy.data.collections or TOUR in bpy.data.scenes or
                "ultra" in Path(bpy.data.filepath).stem.lower())
    checks = [(resources, city), (office_park, city, lots[0], study),
              (district, city, lots, ids, True), (district, city, lots, ids, False),
              (trees, city, plan, args.plan.with_name("plants.json")),
              (traffic, city, plan, args.plan.with_name("movement.json"), is_ultra),
              (timeline, city, plan), (structures, city, plan),
              (ground_meshes, city, plan, args.plan.with_name("ground.json"))]
    if is_ultra:
        checks.append((ultra, city, plan, ids))
    errors = []
    for check, *inputs in checks:
        try:
            check(*inputs)
        except (ValueError, KeyError) as exc:
            errors.append(f"{check.__name__} {exc}")
    if errors:
        raise ValueError("核验未通过\n" + "\n".join(errors))
    print(f"PASS {bpy.data.filepath} | {args.plan} | {args.study}", flush=True)


if __name__ == "__main__":
    main()
