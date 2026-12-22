"""对齐 348 编号城区中随建筑迁移的 Q/D 镜头，不改几何、动画和切镜。

在已迁移几何的 Blender 工程里调用 align_cameras(scene, before, after)。
两份输入可为 plan 字典或按原下标排列的 lots 列表。命令行示例

    blender -b candidate.blend --python-exit-code 1 -P live/riverfront/cameras.py -- --before old.json --after new.json --output tmp/scratch/aligned.blend

省略 --output 时只在内存中检查与对齐。另存只接受新文件名。
"""
import argparse
import json
import math
from pathlib import Path
import sys


# quayside.make 和 city_details.portraits 中的局部取景。D1、D2、D9 的
# 基点是道路上的街具，不能随最近的商铺走。桥、车站、河道及 Live 同理。
# 地块下标、眼点、原注视点。Q7 由 R053 定位，原光轴穿过 R056 前院。
SHOTS = {
    "Q1": (335, (-10, -8, 1.5), (0, .1, 2.75)),
    "Q2": (358, (7.7, -4.25, 1.54), (-1.7, .34, 2.03)),
    "Q3": (465, (-14, -6.5, 1.23), (6, -.4, 3.24)),
    "Q4": (335, (5.8, -2.38, 1.62), (1, -.25, 1.61)),
    "Q5": (386, (-7, -19, 3.1), (0, 1, 5.85)),
    "Q6": (330, (-10, -3.7, 1.58), (9, -.36, 2.73)),
    "Q7": (35, (-12, -6, 1.61), (8, 1, 3.8)),
    "Q12": (386, (6, -3, 1.53), (-2, 3, 1.6)),
    "D3": (358, (.43, -1.91, 1.2), (0, -1.207, .797)),
    "D4": (335, (-4.107, -1.29, 1.31), (-3.921, .63, 1.038)),
    "D7": (335, (-3.5, -2.39, 1.417), (1.141, -1.16, 1.285)),
    "D8": (358, (-1.74, -3.16, 1.5), (-4.2, -1.35, 1.4)),
    "D12": (358, (-8, -5, 1.70), (-2, 1, 1.94)),
}


def pose(code, lot, *, authored=False):
    """返回 Blender 世界坐标眼点和目标点，单位为米。"""
    c, s = math.cos(lot["a"]), math.sin(lot["a"])
    _, eye, aim = SHOTS[code]
    if code == "Q7" and not authored:
        # 原光轴实际落在另一段的 R093，分段搬迁后会拍空。
        # neighborhood._Lot.house 的联排进深是地块的 65%，对准 R053 正立面。
        aim = (0, (1 - .65) * lot["d"] / 2, aim[2])

    def world(x, y, z):
        if code == "Q7":
            y -= lot["d"] / 2
        else:
            # Frontage 以退入地块 0.54 m 的店面为原点，早餐桌在左一跨。
            y -= (lot["d"] - 1.08) / 2
            z += .15
            if code == "D3":
                x -= (lot["w"] - .85) / 5
        return lot["x"] + c*x - s*y, lot["y"] + s*x + c*y, z

    return world(*eye), world(*aim)


def align_cameras(scene, before, after):
    """只更新已绑定到时间轴的镜头。返回实际调整的镜头编号列表。"""
    from mathutils import Vector

    old, new = (p if isinstance(p, list) else p["lots"] for p in (before, after))
    pending = []
    for marker in scene.timeline_markers:
        cam = marker.camera
        if not cam:
            continue
        code = cam.name.partition(" • ")[0]
        if code not in SHOTS:
            continue
        i = SHOTS[code][0]
        a, b = old[i], new[i]
        if (a["type"], a.get("seed")) != (b["type"], b.get("seed")) or (
                code == "Q7" and b["type"] != "row"):
            raise ValueError(f"{code} 的地块 {i} 身份不匹配，请检查原始下标")
        prior, target = pose(code, a), pose(code, b)
        if prior == target:
            continue
        if cam.parent or cam.constraints or cam.animation_data or cam.rotation_mode != "XYZ":
            raise ValueError(f"{cam.name} 已有独立控制，无法直接对齐")

        # 允许输入已经由 quayside 重建的机位，拒绝覆盖额外的手工调整。
        forward = cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))

        def matches(points):
            eye, aim = map(Vector, points)
            return ((cam.location - eye).length < .001 and
                    (forward - (aim - eye).normalized()).length < .0001)

        aligned = matches(target)
        rebuilt = code == "Q7" and any(matches(pose(code, lot, authored=True)) for lot in (a, b))
        if not aligned and not rebuilt and not matches(prior):
            raise ValueError(f"{cam.name} 与新旧取景均不符，请核对输入工程")
        if aligned and abs(cam.rotation_euler.y) < .0001:
            continue
        eye, aim = map(Vector, target)
        dx, dy, dz = aim - eye
        # album.py 直接导出 Euler.z。显式选择 Y=0，避免等价欧拉角使网页反向。
        rotation = (math.atan2(math.hypot(dx, dy), -dz), 0, math.atan2(-dx, dy))
        pending.append((code, cam, eye, rotation))

    for code, cam, eye, rotation in pending:
        cam.location = eye
        cam.rotation_euler = rotation
    return [item[0] for item in pending]


def main():
    import bpy

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True, type=Path)
    parser.add_argument("--after", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    out = args.output.resolve() if args.output else None
    if out and (out.suffix.lower() != ".blend" or out.exists()):
        parser.error("--output 需要一个尚不存在的 .blend 文件")
    before, after = (json.loads(p.read_text(encoding="utf-8-sig"))
                     for p in (args.before, args.after))
    scene = next(s for s in bpy.data.scenes if s.name.startswith("01 • Silverville"))
    changed = align_cameras(scene, before, after)
    bpy.context.view_layer.update()
    print(scene.name, "调整机位", changed, "保留切镜", len(scene.timeline_markers))
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=True, compress=True)


if __name__ == "__main__":
    main()
