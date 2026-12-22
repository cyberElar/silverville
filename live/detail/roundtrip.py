"""用 Blender 后台回读旧版 Silverville 全量精修合包，报告写入 tmp/scratch/detail-roundtrip。

从仓库根目录运行 blender --background --factory-startup --disable-autoexec
--python-exit-code 1 --python live/detail/roundtrip.py -- [合包路径] [--manifest 清单路径] [--strict]
超过 0.1° 的着色偏差记为告警，--strict 将告警视为失败。方向偏差超过 1° 或
在副本上重新写入 GLB 法线无法逐分量复现导入值时始终失败。
仅作用于新的空场景。不加载工程，不调用导出器，不渲染或保存工程。
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / "output/UE5/Detail/Silverville_Detail.glb"
REPORT = ROOT / "tmp/scratch/detail-roundtrip/report.json"
# 位置用米，方向用度。面法线含分块重定原点时的 float32 量化，着色法线含 Blender 编码误差。
WARN_DEG = 0.1
LIMITS = dict(pivot_m=0.0001, bounds_m=0.0001, position_m=0.0001, local_glb_m=0.000001,
              face_deg=1.0, polygon_deg=1.0, custom_deg=1.0, pbr=0.000001)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def indexed(rows, key):
    result = {row[key]: row for row in rows}
    require(len(result) == len(rows), f"Duplicate {key}")
    return result


def max_abs(delta):
    require(np.isfinite(delta).all(), "Non-finite difference")
    return float(np.abs(delta).max())


def bounds(v):
    return np.stack([v.min(axis=0), v.max(axis=0)])


def union(boxes):
    a = np.array(boxes)
    return np.stack([a[:, 0].min(axis=0), a[:, 1].max(axis=0)])


def unit(v):
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    require(np.isfinite(length).all() and length.min() > 0, "Invalid normal or collapsed face")
    return v / length


def face_normals(tri):
    return unit(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))


def angles(a, b):
    # 两个单位向量的弦长，避免小角度时 float32 点积舍入至 1。
    return np.degrees(2 * np.arcsin(np.minimum(np.linalg.norm(a - b, axis=-1) / 2, 1)))


def read_glb(raw):
    magic, version, length, size, kind = struct.unpack_from("<4sIII4s", raw)
    require((magic, version, length, kind) == (b"glTF", 2, len(raw), b"JSON"), "Invalid GLB")
    doc = json.loads(raw[20:20 + size])
    start = 28 + size
    require(struct.unpack_from("<I4s", raw, start - 8) == (len(raw) - start, b"BIN\0"),
            "Invalid GLB payload")
    require(len(doc["buffers"]) == 1 and "uri" not in doc["buffers"][0] and not doc.get("images"),
            "Expected a self-contained geometry and constant material GLB")

    def accessor(index):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        dtype = np.dtype({5123: "<u2", 5125: "<u4", 5126: "<f4"}[acc["componentType"]])
        width = {"SCALAR": 1, "VEC3": 3}[acc["type"]]
        offset = start + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        return np.ndarray((acc["count"], width), dtype, raw, offset,
                          (view.get("byteStride", width * dtype.itemsize), dtype.itemsize))

    return indexed(doc["meshes"], "name"), accessor


def glb_corners(mesh, accessor):
    """直接读合包索引和属性，按角点展开，避免依赖 Blender 内部顶点编号。"""
    parts = []
    for p in mesh["primitives"]:
        require(p.get("mode", 4) == 4, "Expected triangles")
        idx = accessor(p["indices"]).ravel()
        xyz = accessor(p["attributes"]["POSITION"])[idx]
        normals = accessor(p["attributes"]["NORMAL"])[idx]
        parts.append(np.column_stack((xyz, normals)))
    # glTF 东、上、南 → Blender 东、北、上。
    v = np.concatenate(parts)[:, [0, 2, 1, 3, 5, 4]].astype(float)
    v[:, [1, 4]] *= -1
    return v[:, :3], v[:, 3:]


def reference(folder, members):
    # 合包按材质分段，同一材质保留 placements 内的地点顺序和 NPZ 原始面序。
    triangles, materials = [], []
    for s in members:
        path = (folder / s["file"]).resolve()
        require(path.is_relative_to(folder) and path.suffix == ".npz", str(path))
        with np.load(path, allow_pickle=False) as data:
            v = data["v"].astype(float) + s["origin"]
            f, mat = data["f"], data["mat"]
        require(v.shape == (s["vertices"], 3) and f.shape == (s["triangles"], 3)
                and mat.shape == (len(f),) and f.min() >= 0 and f.max() < len(v)
                and max_abs(bounds(v) - s["bounds"]) <= LIMITS["bounds_m"], s["id"])
        triangles.append(v[f])
        materials.append(mat)
    ids = np.concatenate(materials)
    order = np.argsort(ids, kind="stable")
    return np.concatenate(triangles)[order], ids[order], order


def corner_diagnostics(members, order, tri, raw_normals, custom, errors, blender_faces, face_error):
    """定位超差的角点。面号、角号从 0 起算，NPZ 面号在各地点文件内单独计数。"""
    ends = np.cumsum([s["triangles"] for s in members])
    details = []
    bad = np.flatnonzero(errors > WARN_DEG)
    for k in bad[np.argsort(-errors[bad])[:32]]:
        face, corner = divmod(int(k), 3)
        i = int(np.searchsorted(ends, order[face], side="right"))
        source_face = int(order[face] - (ends[i - 1] if i else 0))
        t = tri[face]
        edges = np.linalg.norm(t - np.roll(t, 1, axis=0), axis=1)
        geometric = face_normals(t[None])[0]
        details.append(dict(site=members[i]["id"], sourceFace=source_face, meshFace=face,
                            corner=corner, position=t[corner].tolist(), minEdge_m=float(edges.min()),
                            custom_deg=float(errors[k]), face_deg=float(face_error[face]),
                            glbToGeometry_deg=float(angles(unit(raw_normals[k]), geometric)),
                            blenderToPolygon_deg=float(angles(unit(custom[k]), blender_faces[face]))))
    return details


def check_material(mat, palette):
    match = re.fullmatch(r"M_SVD_(\d{4})_(.+)", mat.name)
    require(match is not None, mat.name)
    mid = int(match[1])
    src = palette[mid]
    require(match[2] == re.sub("[^A-Za-z0-9]+", "_", src["name"]).strip("_")[:48], mat.name)
    output = mat.node_tree.get_output_node("ALL")
    shader = output.inputs["Surface"].links[0].from_node
    require(shader.type == "BSDF_PRINCIPLED", mat.name)

    def value(key):
        socket = shader.inputs[key]
        require(not socket.is_linked, f"{mat.name} has nonconstant {key}")
        return np.asarray(socket.default_value, dtype=float)

    rgb = np.array(list(bytes.fromhex(src["hex"][1:]))) / 255
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    emission = value("Emission Color")[:3] * value("Emission Strength")
    actual = np.r_[value("Base Color")[:3], value("Alpha"), value("Roughness"),
                   value("Metallic"), emission]
    expected = np.r_[linear, 1, src["roughness"], src["metalness"], linear * src["emission"]]
    return mid, max_abs(actual - expected)


def read_array(collection, prop, width=1, dtype=np.int32):
    a = np.empty(len(collection) * width, dtype=dtype)
    collection.foreach_get(prop, a)
    return a if width == 1 else a.reshape(-1, width).astype(float)


def replay_normals(mesh, raw, imported):
    """在临时副本移除 Blender 压缩法线，再直接写入 GLB 方向，隔离导入过程与存储误差。"""
    copy = mesh.copy()
    try:
        copy.attributes.remove(copy.attributes["custom_normal"])
        require(not copy.has_custom_normals, "Could not reset custom normals")
        copy.normals_split_custom_set(raw.astype(np.float32))
        decoded = read_array(copy.corner_normals, "vector", 3, np.float32)
        return int(np.count_nonzero(np.any(decoded != imported, axis=1)))
    finally:
        bpy.data.meshes.remove(copy)


def check_tile(obj, asset, members, folder, palette, glb, accessor):
    m = obj.data
    n = len(m.polygons)
    require(len(m.vertices) == asset["vertices"] and n == asset["triangles"]
            and len(m.loops) == n * 3 == len(m.corner_normals) and m.has_custom_normals
            and np.all(read_array(m.polygons, "loop_total") == 3), "Counts or custom normals")
    matrix = np.array(obj.matrix_world)
    require(max_abs(matrix[:3, :3] - np.eye(3)) < 1e-7, "Unexpected rotation or scale")
    xyz = read_array(m.vertices, "co", 3, np.float32)
    idx = read_array(m.loops, "vertex_index")
    require(np.bincount(idx, minlength=len(xyz)).min() > 0, "Unused imported vertices")
    local = xyz[idx]
    world = xyz @ matrix[:3, :3].T + matrix[:3, 3]
    tri = world[idx].reshape(n, 3, 3)
    ref, mat_ids, order = reference(folder, members)
    require(ref.shape == tri.shape, "Manifest triangle count mismatch")
    source_box = union([s["bounds"] for s in members])
    box = bounds(world)
    slots = [check_material(mat, palette) for mat in m.materials]
    assigned = np.array([mid for mid, _ in slots])[read_array(m.polygons, "material_index")]
    wrong = int(np.count_nonzero(assigned != mat_ids))

    raw_pos, raw_normals = glb_corners(glb, accessor)
    custom = read_array(m.corner_normals, "vector", 3, np.float32)
    for normals in (custom, raw_normals):
        require(max_abs(np.linalg.norm(normals, axis=1) - 1) < 1e-5, "Non-unit shading normals")
    shading_error = angles(unit(custom), unit(raw_normals))
    source_normals = face_normals(ref)
    face_error = angles(face_normals(tri), source_normals)
    blender_faces = unit(read_array(m.polygons, "normal", 3, np.float32))
    polygon_error = angles(blender_faces, source_normals)
    details = corner_diagnostics(members, order, tri, raw_normals, custom, shading_error,
                                 blender_faces, face_error)
    dots = np.einsum("ijk,ik->ij", custom.reshape(n, 3, 3), source_normals)
    errors = dict(pivot_m=max_abs(matrix[:3, 3] - asset["origin"]),
                  bounds_m=max_abs(box - source_box),
                  position_m=float(np.linalg.norm(tri - ref, axis=2).max()),
                  local_glb_m=max_abs(local - raw_pos), face_deg=float(face_error.max()),
                  polygon_deg=float(polygon_error.max()), custom_deg=float(shading_error.max()),
                  pbr=max(err for _, err in slots))
    return dict(name=obj.name, sites=asset["sites"], vertices=len(xyz), triangles=n,
                bounds=box.tolist(), manifestBounds=source_box.tolist(), maxError=errors,
                materialSlots=len(slots), wrongMaterialFaces=wrong, cornerDetails=details,
                replayMismatches=replay_normals(m, raw_normals, custom),
                flippedFaces=int((face_error >= 90).sum()), backFacingCorners=int((dots <= 0).sum()),
                faceOverLimit=int((face_error > LIMITS["face_deg"]).sum()),
                customWarnings=int((shading_error > WARN_DEG).sum()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", nargs="?", type=Path, default=DEFAULT)
    parser.add_argument("--manifest", type=Path, default=ROOT / "tmp/live/detail/manifest.json")
    parser.add_argument("--strict", action="store_true", help="着色法线偏差超过 0.1° 即失败")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    path = args.glb.resolve()
    manifest = args.manifest.resolve()
    placements = path.with_name("placements.json")
    src = json.loads(manifest.read_bytes())
    plan = json.loads(placements.read_bytes())
    sites = indexed(src["sites"], "id")
    assets = indexed(plan["assets"], "name")
    require(plan["combined"] == path.name and plan["units"] == "m" and plan["maxLevel"] == 2
            and plan["originAxes"] == ["East", "North", "Up"]
            and plan["gltfAxes"] == ["East", "Up", "South"] and not plan["emptySites"]
            and not any(plan["degenerateByLevel"]), "Expected full ENU metre export")
    require(sorted(i for a in assets.values() for i in a["sites"]) == sorted(sites)
            and len(sites) == src["stats"]["sites"], "Missing, duplicate or unknown site")
    require(sum(a["triangles"] for a in assets.values()) == plan["triangles"]
            == src["stats"]["triangles"], "Total triangles disagree")
    board = gzip.decompress((ROOT / "assets/closeup/studio-board.gz").read_bytes())
    blocks = json.loads(re.search(rb'<script id="data"[^>]*>([^<]+)', board)[1])["blocks"]
    require(len(indexed(blocks, "id")) == 348 and all(b["id"] in sites for b in blocks),
            "Legacy board coverage")
    raw = path.read_bytes()
    meshes, accessor = read_glb(raw)
    require(meshes.keys() == assets.keys(), "GLB mesh names differ from placements")
    require(bpy.app.background and not bpy.data.filepath, "Run in a fresh background process")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    result = bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False, import_shading="NORMALS")
    require(result == {"FINISHED"}, "glTF import failed")
    bpy.context.view_layer.update()
    objects = {o.name: o for o in scene.objects if o.type == "MESH"}
    require(objects.keys() == assets.keys() and len(objects) == len(scene.objects),
            f"Unexpected scene objects: {set(objects) ^ set(assets)}")
    rows = []
    for name, asset in assets.items():
        try:
            members = [sites[i] for i in asset["sites"]]
            rows.append(check_tile(objects[name], asset, members, manifest.parent, src["materials"],
                                   meshes[name], accessor))
        except Exception as e:
            raise ValueError(f"{name}: {e}") from e

    maxima = {key: max(row["maxError"][key] for row in rows) for key in LIMITS}
    sums = {key: sum(row[key] for row in rows) for key in (
        "triangles", "vertices", "materialSlots", "wrongMaterialFaces", "flippedFaces",
        "backFacingCorners", "faceOverLimit", "customWarnings", "replayMismatches")}
    verified = (all(maxima[k] <= limit for k, limit in LIMITS.items())
                and not sums["wrongMaterialFaces"] and not sums["backFacingCorners"]
                and not sums["replayMismatches"])
    strict_pass = verified and not sums["customWarnings"]
    passed = strict_pass if args.strict else verified
    summary = dict(passed=passed, strictPassed=strict_pass, strict=args.strict,
                   warning_deg=WARN_DEG, blender=bpy.app.version_string, glb=str(path),
                   sha256=hashlib.sha256(raw).hexdigest(), manifest=str(manifest),
                   axes=plan["originAxes"], units="m", tiles=len(rows), sites=len(sites),
                   boardIDs=len(blocks), materials=len({m.name for o in objects.values()
                                                       for m in o.data.materials}),
                   palette=len(src["materials"]), **sums, corners=3 * sums["triangles"],
                   bounds=union([r["bounds"] for r in rows]).tolist(),
                   manifestBounds=union([s["bounds"] for s in sites.values()]).tolist(),
                   maxError=maxima, limits=LIMITS)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(dict(summary=summary, tiles=rows), indent=2, allow_nan=False),
                      encoding="utf-8")
    print(json.dumps(summary, indent=2))
    require(passed, f"Failed roundtrip checks: {REPORT}")


if __name__ == "__main__":
    main()
