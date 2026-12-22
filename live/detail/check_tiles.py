"""只读核对全精度 UE 分块和合包。仓库根目录运行

python -B live/detail/check_tiles.py --root output/UE5/Detail

只接受 Detail 导出的静态 GLB 格式。按地点 ID、材质和原始面序核对每个
有向三角形，允许 UV 和硬边拆点。无需调用导出器、Blender 或 Unreal。
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import re
import struct
import sys
from zipfile import BadZipFile

import numpy as np


REPO = Path(__file__).resolve().parents[2]
SOURCE = REPO / "tmp/live/detail"
COMBINED = "Silverville_Detail.glb"
DATA_ERRORS = (ValueError, KeyError, IndexError, TypeError, OSError, struct.error,
               BadZipFile, EOFError, OverflowError)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def once(actual, expected, label):
    counts = Counter(actual)
    expected = set(expected)
    duplicates = [k for k, n in counts.items() if n > 1]
    missing, extra = expected - counts.keys(), counts.keys() - expected
    if duplicates or missing or extra:
        raise ValueError(f"{label}: duplicate={duplicates[:5]}, missing={sorted(missing)[:5]}, "
                         f"extra={sorted(extra)[:5]}")


def vector(values):
    v = np.asarray(values)
    require(v.shape == (3,) and v.dtype.kind in "fiu" and np.isfinite(v).all(),
            f"invalid coordinates {values!r}")
    return v.astype(float)


def enu(xyz):
    """glTF 东、上、南 → 源模型东、北、上，单位米。"""
    return np.stack((xyz[..., 0], -xyz[..., 2], xyz[..., 1]), axis=-1)


def item(table, i):
    require(type(i) is int and 0 <= i < len(table), f"invalid GLB reference {i!r}")
    return table[i]


class Scene:
    """直接从 BIN 读取交错顶点和索引，不采用 JSON 中的统计值代替实测。"""

    def __init__(self, path, names):
        data = memoryview(path.read_bytes())
        magic, version, size, n, kind = struct.unpack_from("<4sIII4s", data)
        require((magic, version, size, kind) == (b"glTF", 2, len(data), b"JSON")
                and 0 < n <= size - 28 and n % 4 == 0, "invalid GLB header")
        doc = self.doc = json.loads(bytes(data[20:20+n]))
        length, kind = struct.unpack_from("<I4s", data, 20+n)
        self.bin = data[28+n:]
        require(kind == b"BIN\0" and length == len(self.bin) and length % 4 == 0
                and doc["buffers"] == [{"byteLength": length}]
                and doc["asset"]["version"] == "2.0", "invalid or external GLB buffer")
        scene, = doc["scenes"]
        nodes = doc["nodes"]
        require(doc.get("scene", 0) == 0 and not doc.get("animations") and not doc.get("skins")
                and all(type(i) is int for i in scene["nodes"]),
                "expected one static scene")
        once(scene["nodes"], range(len(nodes)), "scene roots")
        once((node["name"] for node in nodes), names, "node names")
        once((node["mesh"] for node in nodes), range(len(doc["meshes"])), "mesh use")
        self.nodes = {node["name"]: node for node in nodes}

    def array(self, index, kind):
        acc = item(self.doc["accessors"], index)
        view = item(self.doc["bufferViews"], acc["bufferView"])
        scalar = kind == "SCALAR"
        code = acc["componentType"]
        require(acc["type"] == kind and code in ((5123, 5125) if scalar else (5126,))
                and not acc.get("normalized") and "sparse" not in acc,
                f"unsupported {kind} accessor {index}")
        dtype = np.dtype({5123: "<u2", 5125: "<u4", 5126: "<f4"}[code])
        cols = {"VEC2": 2, "VEC3": 3, "SCALAR": 1}[kind]
        width = cols * dtype.itemsize
        start, length = view.get("byteOffset", 0), view["byteLength"]
        offset, count = acc.get("byteOffset", 0), acc["count"]
        stride = view.get("byteStride", width)
        require(view["buffer"] == 0 and 0 <= start < start + length <= len(self.bin)
                and start % 4 == 0 and offset >= 0 and offset % dtype.itemsize == 0
                and (stride == width if scalar else width <= stride <= 252 and stride % 4 == 0)
                and count > 0 and offset + (count-1)*stride + width <= length,
                f"accessor {index} out of bounds or misaligned")
        return np.ndarray((count, cols), dtype, self.bin, start+offset, (stride, dtype.itemsize))

    def mesh(self, name, origin):
        node = self.nodes[name]
        translation = enu(vector(node.get("translation", [0, 0, 0])))
        require(node.keys() <= {"name", "mesh", "translation"} and np.array_equal(translation, origin),
                f"unexpected transform, ENU translation {translation}, expected {origin}")
        mesh = item(self.doc["meshes"], node["mesh"])
        require(mesh["name"] == name and "weights" not in mesh, "wrong mesh binding")
        sections = {}
        for p in mesh["primitives"]:
            require(p.get("mode", 4) == 4 and "targets" not in p and not p.get("extensions"),
                    "expected static indexed triangles")
            mat = item(self.doc["materials"], p["material"])["name"]
            match = re.fullmatch(r"M_SVD_(\d+)_.+", mat)
            require(match and int(match[1]) not in sections, f"invalid or duplicate material {mat}")
            attrs = p["attributes"]
            pos = self.array(attrs["POSITION"], "VEC3")
            normal = self.array(attrs["NORMAL"], "VEC3")
            uv = self.array(attrs["TEXCOORD_0"], "VEC2")
            idx = self.array(p["indices"], "SCALAR").ravel()
            require(len(pos) == len(normal) == len(uv)
                    and all(np.isfinite(a).all() for a in (pos, normal, uv)),
                    f"{mat}: invalid vertex attributes")
            bounds = self.doc["accessors"][attrs["POSITION"]]
            require(np.array_equal(pos.min(0), bounds["min"]) and np.array_equal(pos.max(0), bounds["max"]),
                    f"{mat}: incorrect POSITION bounds")
            require(idx.size % 3 == 0 and idx.max() < len(pos)
                    and np.bincount(idx, minlength=len(pos)).all(),
                    f"{mat}: invalid indices or unused vertices")
            sections[int(match[1])] = (pos, normal, uv, idx.reshape(-1, 3))
        return translation, sections


def source_mesh(sites, pivot, palette_size):
    """保留原始世界坐标，同时计算局部 float32 存储应产生的唯一舍入结果。"""
    world, local, faces, materials = [], [], [], []
    start = 0
    for site in sites:
        path = (SOURCE / site["file"]).resolve()
        require(path.is_relative_to(SOURCE.resolve()) and path.suffix == ".npz", f"bad path {path}")
        with np.load(path, allow_pickle=False) as data:
            v, f, mat, tier = (data[k] for k in ("v", "f", "mat", "level"))
        require(v.shape == (site["vertices"], 3) and f.shape == (site["triangles"], 3)
                and mat.shape == tier.shape == (len(f),) and len(f) > 0
                and (v.dtype, f.dtype, mat.dtype, tier.dtype) ==
                (np.float32, np.uint32, np.uint16, np.uint8)
                and np.isfinite(v).all() and f.max() < len(v) and mat.max() < palette_size
                and np.bincount(f.ravel(), minlength=len(v)).all()
                and np.bincount(tier, minlength=3).tolist() == site["tierTriangles"],
                f"NPZ does not match manifest: {path}")
        origin = vector(site["origin"])
        w = v + origin
        # manifest 包围盒在写 float32 之前保留六位小数。
        require(np.allclose([w.min(0), w.max(0)], site["bounds"], rtol=0,
                            atol=5.1e-7 + np.spacing(np.abs(v).max(0))/2),
                f"world bounds mismatch: {path}")
        world.append(w)
        local.append((v + (origin - pivot)).astype(np.float32))
        faces.append(f + start)
        materials.append(mat)
        start += len(v)
    return tuple(np.concatenate(a) for a in (world, local, faces, materials))


def face_geometry(tri):
    cross = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    length = np.linalg.norm(cross, axis=1)
    require(np.isfinite(length).all() and length.min() > 0, "degenerate triangle")
    return cross / length[:, None], length / 2


def corner_normals(faces, tri, normals):
    """在 NPZ 拓扑上独立恢复 40 度平滑扇区，按内角加权，跨越 UV 缝。"""
    a = faces.ravel()
    b = np.roll(faces, -1, axis=1).ravel()
    edge = np.minimum(a, b).astype(np.int64) * (int(a.max()) + 1) + np.maximum(a, b)
    order = edge.argsort(kind="stable")
    pairs = np.flatnonzero(np.diff(edge[order]) == 0)
    i, j = order[pairs], order[pairs+1]
    dot = np.einsum("ij,ij->i", normals[i//3], normals[j//3])
    smooth = (a[i] == b[j]) & (dot >= np.cos(np.deg2rad(40)))
    i, j = i[smooth], j[smooth]
    following = np.roll(np.arange(a.size).reshape(-1, 3), -1, axis=1).ravel()
    left, right = np.r_[i, j], following[np.r_[j, i]]
    group = np.arange(a.size)
    while len(left):
        label = np.minimum(group[left], group[right])
        np.minimum.at(group, left, label)
        np.minimum.at(group, right, label)
        if np.array_equal(group[left], group[right]):
            break
        # 已连通的角点后续仍需传递更小的标签。
        group = group[group]
    u, v = np.roll(tri, 1, axis=1)-tri, np.roll(tri, -1, axis=1)-tri
    angle = np.arctan2(np.linalg.norm(np.cross(u, v), axis=2), (u*v).sum(2))
    sums = np.zeros((a.size, 3))
    np.add.at(sums, group, (angle[..., None]*normals[:, None]).reshape(-1, 3))
    result = sums[group].reshape(tri.shape)
    return result / np.linalg.norm(result, axis=2, keepdims=True)


@dataclass
class Stats:
    vertices: int = 0
    triangles: int = 0
    source_area: float = 0
    area: float = 0
    min_area: float = float("inf")
    max_area_delta: float = 0
    worst_area_tile: str = ""
    max_error: float = 0
    min_dot: float = 1
    max_normal_error: float = 0


def check_tile(root, asset, combined, sites, palette_size, stats):
    name, pivot = asset["name"], vector(asset["origin"])
    tile = Scene(root / asset["file"], [name])
    local_translation, local_mesh = tile.mesh(name, np.zeros(3))
    translation, joined = combined.mesh(name, pivot)
    world, local, faces, mat = source_mesh(sites, pivot, palette_size)
    require(len(faces) == asset["triangles"],
            f"placements has {asset['triangles']} triangles, NPZ has {len(faces)}")
    require(set(local_mesh) == set(joined) == set(np.unique(mat)), "material coverage mismatch")
    vertices = sum(len(section[0]) for section in local_mesh.values())
    require(vertices == asset["vertices"], f"vertex count mismatch: {vertices}")
    tri = local[faces].astype(float)
    normals, areas = face_geometry(tri)
    smooth = corner_normals(faces, tri, normals)
    source_normals, source_areas = face_geometry(world[faces])
    require((normals*source_normals).sum(1).min() > 0, "reversed face after quantization")
    for mid, (pos, normal, uv, idx) in local_mesh.items():
        # 同一材质依地点 ID 和原始面序稳定拼接，拆点不改变角点顺序。
        rows = np.flatnonzero(mat == mid)
        require(len(idx) == len(rows), f"material {mid}: triangle count mismatch")
        for attr, a, b in zip(("POSITION", "NORMAL", "UV", "indices"),
                              (pos, normal, uv, idx), joined[mid]):
            require(np.array_equal(a, b), f"combined material {mid}: {attr} differs from tile")
        actual = enu(pos).astype(float)[idx]
        mismatch = np.flatnonzero((actual != tri[rows]).any(axis=(1, 2)))
        if mismatch.size:
            i = mismatch[0]
            delta = np.linalg.norm(actual[i] + pivot - world[faces[rows[i]]], axis=1).max()
            raise ValueError(f"material {mid}: position or winding mismatch at face {rows[i]}, "
                             f"max corner error on this face {delta:.9g} m")
        # 分块另加 placements 原点，合包仅用节点变换。局部值须精确相等，
        # 同时限制两个文件实际还原的世界坐标误差均不得超过 0.1 mm。
        reference = world[faces[rows]]
        joined_pos, _, _, joined_idx = joined[mid]
        for points, offset in ((actual, pivot + local_translation),
                               (enu(joined_pos)[joined_idx], translation)):
            error = np.linalg.norm(points + offset - reference, axis=2).max()
            require(error <= 1e-4, f"material {mid}: world error {error} m")
            stats.max_error = max(stats.max_error, error)
        n = enu(normal).astype(float)
        require(np.max(np.abs(np.linalg.norm(n, axis=1)-1)) <= 1e-6, f"material {mid}: non-unit normal")
        corners = n[idx]
        dot = np.einsum("ijk,ik->ij", corners, normals[rows]).min()
        delta = np.linalg.norm(corners-smooth[rows], axis=2).max()
        require(dot > 0 and delta <= 1e-6, f"material {mid}: normal dot={dot}, error={delta}")
        stats.min_dot = min(stats.min_dot, dot)
        stats.max_normal_error = max(stats.max_normal_error, delta)
    stats.vertices += vertices
    stats.triangles += len(faces)
    stats.source_area += source_areas.sum()
    stats.area += areas.sum()
    stats.min_area = min(stats.min_area, areas.min())
    delta = np.abs(areas/source_areas-1).max()
    if delta > stats.max_area_delta:
        stats.max_area_delta, stats.worst_area_tile = delta, name


def check(root):
    manifest = json.loads((SOURCE / "manifest.json").read_bytes())
    placements = json.loads((root / "placements.json").read_bytes())
    require(manifest["schema"] == placements["schema"] == 1 and placements["units"] == "m"
            and placements["originAxes"] == ["East", "North", "Up"]
            and placements["gltfAxes"] == ["East", "Up", "South"]
            and placements["maxLevel"] == 2 and placements["combined"] == COMBINED
            and placements["degenerateByLevel"] == [0, 0, 0] and placements["emptySites"] == [],
            "expected complete level 2 delivery with combined GLB and no dropped faces")
    sites = {s["id"]: s for s in manifest["sites"]}
    assets = placements["assets"]
    require(assets and len(sites) == len(manifest["sites"]) == manifest["stats"]["sites"],
            "empty delivery or inconsistent manifest site IDs")
    require(sum(s["vertices"] for s in sites.values()) == manifest["stats"]["vertices"]
            and np.array_equal(np.sum([s["tierTriangles"] for s in sites.values()], axis=0),
                               manifest["stats"]["tierTriangles"]), "inconsistent manifest totals")
    require(len({s["file"].casefold() for s in sites.values()}) == len(sites), "duplicate NPZ path")
    once((k for a in assets for k in a["sites"]), sites, "site coverage")
    names = [a["name"] for a in assets]
    require(len(set(n.casefold() for n in names)) == len(names), "duplicate tile names")
    for a in assets:
        require(a["sites"] and re.fullmatch(r"SM_SVD_[A-Za-z0-9_]+", a["name"])
                and a["file"] == f"Tiles/{a['name']}.glb", f"invalid tile: {a['name']}")
    once((p.relative_to(root).as_posix() for p in (root / "Tiles").glob("*.glb")),
         (a["file"] for a in assets), "tile files")
    combined = Scene(root / COMBINED, names)
    stats = Stats()
    errors = []
    for a in assets:
        try:
            members = [sites[k] for k in sorted(a["sites"])]
            check_tile(root, a, combined, members, len(manifest["materials"]), stats)
        except DATA_ERRORS as exc:
            errors.append(f"{a['name']}: {exc}")
    if errors:
        raise ValueError(f"{len(errors)}/{len(assets)} tiles failed\n" + "\n".join(errors))
    require(stats.triangles == manifest["stats"]["triangles"] == placements["triangles"],
            f"triangle totals disagree: {stats.triangles}")
    print(f"PASS {root}: {len(sites)} sites, {len(assets)} tiles + {COMBINED}")
    print(f"Each representation: {stats.vertices:,} vertices, {stats.triangles:,} triangles, "
          f"max world error {stats.max_error:.9g} m")
    print(f"Area NPZ/GLB {stats.source_area:.6f}/{stats.area:.6f} m^2, "
          f"min {stats.min_area:.9g} m^2, max per-face relative change {stats.max_area_delta:.6%} "
          f"{stats.worst_area_tile}")
    print(f"Normals: min face dot {stats.min_dot:.9g}, max corner error {stats.max_normal_error:.9g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO / "output/UE5/Detail")
    args = parser.parse_args()
    try:
        check(args.root)
    except DATA_ERRORS as exc:
        sys.exit(f"FAIL {args.root}: {exc}")
