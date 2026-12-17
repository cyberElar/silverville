"""导出银溪增量构件。仓库根目录运行 python -B live/detail/export_ue.py。

完整版本取 level <= 2。以 --max-level 1 或 0 在另一个空目录重建简版。
Tiles 为局部网格，按 placements.json 平移一次。Silverville_Detail.glb
已定位，可单独浏览，不能再与 Tiles 叠加。UV0 为重复表面坐标，不是光照图。
"""
from __future__ import annotations

import argparse
import hashlib
from collections import defaultdict
import json
import math
from pathlib import Path
import re
import shutil
import struct

import numpy as np


DEFAULT_OUT = Path("output/UE5/Detail")
COMBINED = "Silverville_Detail.glb"
STRENGTH = "KHR_materials_emissive_strength"


def slug(value):
    return re.sub("[^A-Za-z0-9]+", "_", value).strip("_")[:48] or "Detail"


def material(i, source):
    color = source["hex"]
    if not re.fullmatch("#[0-9a-fA-F]{6}", color):
        raise ValueError(f"Invalid sRGB: {color}")
    srgb = np.array(list(bytes.fromhex(color[1:]))) / 255
    rgb = np.where(srgb <= .04045, srgb / 12.92, ((srgb + .055) / 1.055) ** 2.4)
    rough, metal, glow = (float(source[k]) for k in ("roughness", "metalness", "emission"))
    if not (0 <= rough <= 1 and 0 <= metal <= 1 and 0 <= glow < math.inf):
        raise ValueError(f"Invalid PBR parameters: {source}")
    result = {
        "name": f"M_SVD_{i:04d}_{slug(source['name'])}",
        "pbrMetallicRoughness": {"baseColorFactor": [*rgb.tolist(), 1.0],
                                 "metallicFactor": metal, "roughnessFactor": rough},
        "emissiveFactor": (rgb * min(glow, 1)).tolist(),
    }
    if glow > 1:
        result["extensions"] = {STRENGTH: {"emissiveStrength": glow}}
    return result


def yup(xyz):
    return xyz[..., [0, 2, 1]] * [1, 1, -1]


def tiles(sites):
    """分区与精度无关，切换精度时保留相同的名称和枢轴。"""
    groups = defaultdict(list)
    singles = []
    seen = set()
    for site in sorted(sites, key=lambda s: s["id"]):
        key = site["id"]
        origin = np.asarray(site["origin"], dtype=float)
        if origin.shape != (3,) or not np.isfinite(origin).all() or key in seen:
            raise ValueError(f"Invalid or duplicate site: {key}")
        seen.add(key)
        module = site["module"].lower()
        if module.startswith("background_"):
            layer, size = "District", 512
        elif re.fullmatch(r"[DR]\d+", key, re.I) or module in ("detached", "rowhouse"):
            layer, size = "Homes", 160
        elif re.fullmatch(r"(office|offices|hotel|spire)\d*", module):
            layer, size = "Blocks", 224
        elif module in ("stops", "crosswalks", "wetbanks", "footway", "foothill",
                        "quayplant", "quayedge"):
            layer, size = "Scene", 320
        else:
            singles.append(site)
            continue
        x, y = (math.floor(v / size) for v in origin[:2])
        groups[layer, size, x, y].append(site)

    def axis(v):
        return ("m" if v < 0 else "p") + f"{abs(v):02d}"

    for (layer, size, x, y), members in sorted(groups.items()):
        name = f"SM_SVD_{layer}_E{axis(x)}_N{axis(y)}"
        yield name, np.array([size * (x + .5), size * (y + .5), 0.]), members
    names = set()
    for site in singles:
        base = f"SM_SVD_Site_{slug(site['id'])}_{slug(site['module'])}"
        name = base
        n = 1
        while name.lower() in names:
            n += 1
            name = f"{base}_{n}"
        names.add(name.lower())
        yield name, np.array(site["origin"], dtype=float), [site]


def read_site(root, site, palette_size):
    path = (root / site["file"]).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() != ".npz":
        raise ValueError(f"Invalid input path: {path}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != site["sha256"]:
        raise ValueError(f"Stale detail input: {path}")
    n, m = site["vertices"], site["triangles"]
    with np.load(path, allow_pickle=False) as data:
        v, f, mat, level, part = (data[k] for k in ("v", "f", "mat", "level", "part"))
    if (min(n, m) <= 0 or v.shape != (n, 3) or f.shape != (m, 3)
            or any(a.shape != (m,) for a in (level, mat, part))
            or [a.dtype for a in (v, f, mat, level, part)] !=
               [np.float32, np.uint32, np.uint16, np.uint8, np.uint32]
            or not np.isfinite(v).all() or f.max() >= n or mat.max() >= palette_size
            or level.max() > 2 or np.bincount(level, minlength=3).tolist() != site["tierTriangles"]):
        raise ValueError(f"Mesh does not match manifest: {path}")
    return v, f, mat, level


def smooth_corners(f, tri, normals):
    """只跨反向共边且夹角小于 40° 的面平滑。角度加权，避免四边形对角线显影。

    契约保证构件间顶点编号互斥，单构件单材质。UV 分缝在平滑后处理。
    """
    a, b = f.ravel(), np.roll(f, -1, axis=1).ravel()
    edge = (np.minimum(a, b).astype(np.uint64) << 32) | np.maximum(a, b)
    order = np.argsort(edge, kind="stable")
    adjacent = np.flatnonzero(np.diff(edge[order]) == 0)
    left, right = order[adjacent], order[adjacent + 1]
    dots = np.einsum("ij,ij->i", normals[left // 3], normals[right // 3])
    ok = (a[left] == b[right]) & (dots >= math.cos(math.radians(40)))
    left, right = left[ok], right[ok]

    # 每对边各有两个同位置角点。并查集合并平滑扇区，不焊接不同构件。
    def following(c):
        return c + 1 - 3 * (c % 3 == 2)

    p = np.concatenate((left, following(left)))
    q = np.concatenate((following(right), right))
    root = np.arange(f.size)
    while p.size:
        np.minimum.at(root, np.maximum(p, q), np.minimum(p, q))
        root = root[root]
        p, q = root[p], root[q]
        unmatched = p != q
        p, q = p[unmatched], q[unmatched]
    while (root != root[root]).any():
        root = root[root]
    edge1 = np.roll(tri, -1, axis=1) - tri
    edge2 = np.roll(tri, 1, axis=1) - tri
    angles = np.arctan2(np.linalg.norm(np.cross(edge1, edge2), axis=2),
                        np.einsum("ijk,ijk->ij", edge1, edge2))
    sums = np.zeros((f.size, 3))
    np.add.at(sums, root, (angles[..., None] * normals[:, None, :]).reshape(-1, 3))
    length = np.linalg.norm(sums, axis=1)
    sums /= np.where(length > 0, length, 1)[:, None]
    return root, sums


def geometry(root, site, pivot, palette_size, max_level, batches, dropped):
    v, f, mat, level = read_site(root, site, palette_size)
    keep = level <= max_level
    f, mat, level = f[keep], mat[keep], level[keep]
    # 先转到最终 float32 位置，再检查量化后仍有效的面。右手系旋转保持绕序。
    pos = yup(v.astype(float) + (np.asarray(site["origin"]) - pivot)).astype("<f4")
    tri = pos[f].astype(float)
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area2 = np.linalg.norm(normal, axis=1)
    valid = area2 > 0
    dropped[:] += np.bincount(level[~valid], minlength=3)
    if not valid.any():
        return False
    f, mat, tri = f[valid], mat[valid], tri[valid]
    normal = normal[valid] / area2[valid, None]
    corner, smooth = smooth_corners(f, tri, normal)

    # 六向盒投影。墙面 V 向下，1 m 平铺；按面选择轴，斜面 UV 不退化。
    axis = np.argmax(np.abs(normal), axis=1)
    side = axis * 2 + (normal[np.arange(len(f)), axis] < 0)
    u = np.array([[0, 0, -1], [0, 0, 1], [1, 0, 0], [1, 0, 0], [1, 0, 0], [-1, 0, 0]])
    w = np.array([[0, -1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [0, -1, 0], [0, -1, 0]])
    keys = (corner.reshape(-1, 3) * 6 + side[:, None])
    order = np.argsort(mat, kind="stable")
    for rows in np.split(order, np.flatnonzero(np.diff(mat[order])) + 1):
        unique, indices = np.unique(keys[rows].ravel(), return_inverse=True)
        idx, plane = np.divmod(unique, 6)
        xyz = pos[f.ravel()[idx]]
        uv = [(xyz * basis[plane]).sum(axis=1) for basis in (u, w)]
        attrs = np.column_stack((xyz, smooth[idx], *uv)).astype("<f4")
        batches[int(mat[rows[0]])].append((attrs, indices))
    return True


def pack(batches):
    """每块每种材质一个 draw section，交错顶点每个 32 字节。"""
    for mid in sorted(batches):
        pieces = batches.pop(mid)
        vertices = np.concatenate([a for a, _ in pieces])
        start = 0
        for attrs, indices in pieces:
            indices += start
            start += len(attrs)
        indices = np.concatenate([i for _, i in pieces]).astype("<u2" if start <= 65535 else "<u4")
        if not np.isfinite(vertices).all() or not np.allclose(
                np.linalg.norm(vertices[:, 3:6], axis=1), 1, atol=1e-5):
            raise ValueError(f"Invalid attributes for material {mid}")
        yield mid, vertices, indices


class Scene:
    """同一组字节用于局部资产和整城场景，合并时只在内存保留索引和节点。"""

    def __init__(self, palette):
        self.palette = palette
        self.slots = {}
        self.doc = {"asset": {"version": "2.0", "generator": "Silverville Detail"},
                    "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [],
                    "materials": [], "accessors": [], "bufferViews": [], "buffers": [{"byteLength": 0}]}

    @property
    def length(self):
        return self.doc["buffers"][0]["byteLength"]

    def append(self, table, entry):
        self.doc[table].append(entry)
        return len(self.doc[table]) - 1

    def view(self, size, target, **extra):
        index = self.append("bufferViews", {"buffer": 0, "byteOffset": self.length,
                                            "byteLength": size, "target": target, **extra})
        self.doc["buffers"][0]["byteLength"] += (size + 3) & ~3
        return index

    def mesh(self, name, data, pivot=None):
        primitives = []
        for mid, vertices, indices in data:
            if mid not in self.slots:
                mat = self.palette[mid]
                self.slots[mid] = self.append("materials", mat)
                if "extensions" in mat:
                    self.doc["extensionsUsed"] = [STRENGTH]
            view = self.view(vertices.nbytes, 34962, byteStride=32)
            attrs = {}
            for key, offset, shape in (("POSITION", 0, "VEC3"), ("NORMAL", 12, "VEC3"),
                                       ("TEXCOORD_0", 24, "VEC2")):
                acc = {"bufferView": view, "byteOffset": offset, "componentType": 5126,
                       "type": shape, "count": len(vertices)}
                if key == "POSITION":
                    acc.update(min=vertices[:, :3].min(axis=0).tolist(),
                               max=vertices[:, :3].max(axis=0).tolist())
                attrs[key] = self.append("accessors", acc)
            index = self.append("accessors", {"bufferView": self.view(indices.nbytes, 34963),
                                "componentType": 5123 if indices.itemsize == 2 else 5125,
                                "count": len(indices), "type": "SCALAR"})
            primitives.append({"attributes": attrs, "indices": index, "material": self.slots[mid]})
        mesh = self.append("meshes", {"name": name, "primitives": primitives})
        node = {"name": name, "mesh": mesh}
        if pivot is not None:
            node["translation"] = yup(pivot).tolist()
        self.doc["scenes"][0]["nodes"].append(self.append("nodes", node))

    def write(self, path, payload, limit=0xffffffff):
        header = json.dumps(self.doc, separators=(",", ":"), allow_nan=False).encode()
        header += b" " * (-len(header) % 4)
        size = 28 + len(header) + self.length
        if size > min(limit, 0xffffffff):
            return False
        with path.open("xb") as stream:
            stream.write(struct.pack("<4s4I", b"glTF", 2, size, len(header), 0x4E4F534A))
            stream.write(header)
            stream.write(struct.pack("<I4s", self.length, b"BIN\0"))
            payload(stream)
            if stream.tell() != size:
                raise ValueError(f"GLB length mismatch: {path}")
        return True


def write_buffers(stream, data):
    for _, vertices, indices in data:
        stream.write(vertices)
        stream.write(indices)
        stream.write(b"\0" * (-indices.nbytes % 4))


def join_buffers(stream, sources):
    for path, size in sources:
        with path.open("rb") as tile:
            tile.seek(-size, 2)
            shutil.copyfileobj(tile, stream, length=1024 * 1024)


def export(manifest, out, max_level=2, combined_mib=4095):
    out = out.resolve()
    if out != DEFAULT_OUT.resolve() and not out.is_relative_to(Path("tmp/scratch").resolve()):
        raise ValueError("--out must be output/UE5/Detail or under tmp/scratch")
    manifest = manifest.resolve()
    source = json.loads(manifest.read_text(encoding="utf-8-sig"))
    if source["schema"] != 1 or not source["sites"]:
        raise ValueError("Expected a nonempty detail manifest, schema 1")
    palette = [material(i, mat) for i, mat in enumerate(source["materials"])]
    target = out / "Tiles"
    if (out / "placements.json").exists() or (out / COMBINED).exists() or (
            target.resolve() != target or (target.exists() and any(target.iterdir()))):
        raise FileExistsError(f"Use a fresh destination, existing files are protected: {out}")
    target.mkdir(parents=True, exist_ok=True)
    world = Scene(palette)
    assets, sources, skipped = [], [], []
    dropped = np.zeros(3, dtype=np.int64)
    for name, pivot, members in tiles(source["sites"]):
        batches = defaultdict(list)
        ids = []
        for site in members:
            present = geometry(manifest.parent, site, pivot, len(palette), max_level, batches, dropped)
            (ids if present else skipped).append(site["id"])
        data = list(pack(batches))
        if not data:
            continue
        path = target / (name + ".glb")
        tile = Scene(palette)
        tile.mesh(name, data)
        if not tile.write(path, lambda stream: write_buffers(stream, data)):
            raise OverflowError(f"Tile exceeds GLB size limit: {name}")
        if combined_mib:
            world.mesh(name, data, pivot)
            sources.append((path, tile.length))
        assets.append({"name": name, "file": path.relative_to(out).as_posix(),
                       "origin": pivot.tolist(), "sites": ids,
                       "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                       "vertices": sum(len(v) for _, v, _ in data),
                       "triangles": sum(len(f) // 3 for _, _, f in data)})
        del data
    total = sum(a["triangles"] for a in assets)
    expected = sum(sum(s["tierTriangles"][:max_level + 1]) for s in source["sites"])
    if not total or total + int(dropped.sum()) != expected:
        raise ValueError(f"Empty scene or triangle count mismatch: {total} vs {expected}")
    combined = None
    if combined_mib:
        if world.write(out / COMBINED, lambda stream: join_buffers(stream, sources), combined_mib << 20):
            combined = COMBINED
        else:
            print("Combined GLB exceeds size limit. Keeping local tiles only.")
    report = {"schema": 1, "manifestSha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
              "routesSha256": source["baseRoutesSHA256"], "units": "m", "originAxes": ["East", "North", "Up"],
              "gltfAxes": ["East", "Up", "South"], "maxLevel": max_level, "combined": combined,
              "triangles": total, "degenerateByLevel": dropped.tolist(), "emptySites": skipped,
              "assets": assets}
    with (out / "placements.json").open("x", encoding="utf-8", newline="\n") as dest:
        json.dump(report, dest, ensure_ascii=False, indent=2, allow_nan=False)
        dest.write("\n")
    print(f"{out}: {len(assets)} tiles, {total:,} triangles, {dropped.sum()} degenerate, combined={combined}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("tmp/live/detail/manifest.json"))
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="正式目录或 tmp/scratch 下的新目录")
    parser.add_argument("--max-level", type=int, choices=(0, 1, 2), default=2, help="含此档在内的最高细节")
    parser.add_argument("--combined-mib", type=int, default=4095, help="合并 GLB 体积上限 MiB，0 仅分块")
    args = parser.parse_args()
    if args.combined_mib < 0:
        parser.error("--combined-mib must be non-negative")
    export(args.manifest, args.out, args.max_level, args.combined_mib)
