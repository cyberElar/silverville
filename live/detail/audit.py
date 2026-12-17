"""银溪精细构件只读审计。仓库根目录运行 python -B live/detail/audit.py。

仅依赖 NumPy。默认读取 tmp/live/detail/manifest.json 及相邻上级目录的
plan.json、study.json。报告仅新建，复查时用 --report 指定新的文件名。
退出码 0 表示无硬错误（仍需看 warnings），1 表示有错误，2 表示无法写报告。
"""

import argparse
import base64
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import numpy as np


SAMPLE = 8
BBOX_TOL = 0.001
COPY_GRID = 0.0001
SMALL_DEPTH = 0.002
NEAR_COPY = 0.95
DTYPES = dict(v="float32", f="uint32", mat="uint16", level="uint8", part="uint32")


def read(path):
    def finite(value):
        if not math.isfinite(float(value)):
            raise ValueError(f"non-finite JSON number {value}")
        return float(value)

    return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=finite, parse_float=finite)


def record(target, kind, count=1, **details):
    if count:
        target[kind] = dict(count=int(count), **details)


def indices(target, kind, mask, ids=None):
    hits = np.flatnonzero(mask)
    record(target, kind, hits.size, sample=(hits if ids is None else ids[hits])[:SAMPLE].tolist())


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def vector(value, shape):
    a = np.asarray(value)
    if a.shape != shape or a.dtype.kind not in "iuf" or not np.isfinite(a).all():
        raise ValueError(f"expected finite numeric array {shape}")
    return a.astype(np.float64)


def references(folder, report, expected_hash=None):
    refs = {}
    source = {}
    if expected_hash:
        # 与 compile.config 使用相同的原城区快照，避免误用另一次构建的地块。
        try:
            html = (folder.parent.parent / "output/live/Silverville-Live.html").read_bytes()
            match = re.search(rb'<script id="routes"[^>]*>([^<]+)', html)
            if not match:
                raise ValueError("routes missing")
            raw = gzip.decompress(base64.b64decode(match[1]))
            digest = hashlib.sha256(raw).hexdigest()
            report["baseRoutesSHA256"] = digest
            if digest != expected_hash:
                record(report["errors"], "base_routes_mismatch", expected=expected_hash)
            else:
                model = json.loads(raw)
                source = dict(plan=model, study=model["study"])
        except (OSError, ValueError, KeyError, EOFError, TypeError) as exc:
            record(report["warnings"], "base_routes_unverified", reason=str(exc))
    for name in ("plan", "study"):
        try:
            path = folder / (name + ".json")
            data = source[name] if source else read(path)
            if name == "plan":
                refs["lots"] = data["lots"]
            else:
                refs["homes"] = {r["id"]: r["index"] for r in data["homes"]}
                refs["markers"] = {r["id"]: r for r in data["sites"]}
            if source and path.exists():
                local = read(path)
                keys = ("lots",) if name == "plan" else ("homes", "sites")
                if any(local.get(key) != data[key] for key in keys):
                    record(report["warnings"], name + "_differs_from_base")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            record(report["warnings"], name + "_unavailable", reason=str(exc))
    report["references"] = {k: len(v) for k, v in refs.items()}
    report["references"]["source"] = "Silverville-Live.html" if source else "plan.json / study.json"
    return refs


def placement(site, refs, xyz, origin, result):
    """地块宽深已经包含 scale。仅为比较反投影到地块轴，几何本身不旋转。"""
    errors, warnings = result["errors"], result["warnings"]
    ident = site["id"]
    low, high = xyz.min(0), xyz.max(0)
    center = (low + high) / 2
    span = high - low
    result.update(origin=origin.tolist(), worldBounds=[low.tolist(), high.tolist()],
                  sizeM=span.tolist(), originToCenterM=float(np.linalg.norm(center - origin)))
    try:
        bounds = vector(site["bounds"], (2, 3))
        delta = np.abs(bounds - [low, high]).max()
        result["boundsErrorM"] = float(delta)
        if delta > BBOX_TOL or np.any(bounds[1] < bounds[0]):
            record(errors, "bounds_mismatch", declared=bounds.tolist(),
                   localErrorM=float(np.abs(bounds - ([low, high] - origin)).max()))
    except (ValueError, KeyError):
        record(errors, "invalid_bounds")
    if max(abs(low[:2]).max(), abs(high[:2]).max()) > 5000 or low[2] < -200 or high[2] > 800:
        record(errors, "world_outlier")
    if max(span) < 0.01 or max(span[:2]) > 2000 or span[2] > 400:
        record(warnings, "extreme_site_size")
    if np.max(abs(xyz - origin)) > 3000:
        record(warnings, "extreme_local_offset")

    lot = site.get("lot")
    expected = refs.get("homes", {}).get(ident)
    if expected is not None and lot != expected:
        record(errors, "wrong_home_lot", expected=expected, actual=lot)
    if "lot" not in site or (lot is not None and (type(lot) != int or lot < 0)):
        record(errors, "invalid_lot")
        lot = None
    marker = refs.get("markers", {}).get(ident)
    if marker:
        point = np.array([marker["x"], marker["y"]])
        gap = np.linalg.norm(np.maximum(abs(center[:2] - point) - span[:2] / 2, 0))
        result["study"] = dict(xy=point.tolist(), centerDistanceM=math.dist(point, center[:2]),
                               boundsGapM=float(gap), originDistanceM=math.dist(point, origin[:2]))
        if gap > 50 and marker.get("kind") in ("services", "energy"):
            record(warnings, "distant_study_marker")
        if marker.get("kind") in ("services", "energy"):
            hits = []
            for i, ref in enumerate(refs.get("lots", [])):
                dx, dy = point - [ref["x"], ref["y"]]
                c, s = math.cos(ref["a"]), math.sin(ref["a"])
                if abs(c*dx+s*dy) <= ref["w"]/2 and abs(c*dy-s*dx) <= ref["d"]/2:
                    hits.append(i)
            if len(hits) == 1:
                result["study"]["markerLot"] = hits[0]
                if lot != hits[0]:
                    record(warnings, "marker_lot_mismatch", expected=hits[0], actual=lot)
                if expected is None:
                    expected = hits[0]
    index = expected if expected is not None else lot
    if index is None or "lots" not in refs:
        return
    if lot is not None and lot >= len(refs["lots"]) and lot != index:
        record(errors, "unknown_lot", index=lot)
    if not 0 <= index < len(refs["lots"]):
        record(errors, "unknown_lot", index=index)
        return
    ref = refs["lots"][index]
    xy = np.array([ref["x"], ref["y"]])
    c, s = math.cos(ref["a"]), math.sin(ref["a"])
    uv = (xyz[:, :2] - xy) @ np.array([[c, -s], [s, c]])
    half = np.array([ref["w"], ref["d"]]) / 2
    lo, hi = uv.min(0), uv.max(0)
    gap = np.linalg.norm(np.maximum(np.maximum(lo, -hi) - half, 0))
    outside = np.linalg.norm(np.maximum(abs(uv) - half, 0), axis=1)
    result["lotCheck"] = dict(index=index, type=ref.get("type"), xy=xy.tolist(),
                              sizeM=(half * 2).tolist(), angleRad=ref["a"],
                              centerDistanceM=math.dist(center[:2], xy),
                              originDistanceM=math.dist(origin[:2], xy),
                              localBounds=[lo.tolist(), hi.tolist()], boundsGapM=float(gap),
                              maxOverhangM=float(outside.max()),
                              outsideVertices=int((outside > BBOX_TOL).sum()))
    if gap > 2:
        record(errors, "off_lot", gapM=float(gap))
    elif outside.min() > 0.5 or max((hi - lo) / (2 * half)) > 2:
        record(warnings, "check_lot_extent")
    elif outside.max() > BBOX_TOL:
        record(result["info"], "overhang", int((outside > BBOX_TOL).sum()))


def roots(size, a, b):
    """批量合并无向图。每轮只向较小的根连接，避免逐三角形 Python 循环。"""
    parent = np.arange(size)
    while a.size:
        x, y = parent[a], parent[b]
        keep = x != y
        a, b = x[keep], y[keep]
        np.minimum.at(parent, np.maximum(a, b), np.minimum(a, b))
        while np.any(parent[parent] != parent):
            parent = parent[parent]
    return parent


def groups(*keys):
    order = np.lexsort(keys)
    different = np.zeros(order.size - 1, dtype=bool)
    for key in keys:
        different |= key[order[1:]] != key[order[:-1]]
    start = np.r_[0, np.flatnonzero(different) + 1]
    ids = np.empty_like(order)
    ids[order] = np.r_[0, different.cumsum()]
    return ids, order[start], np.diff(np.r_[start, order.size]), order


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def topology(tri, part, face, normals, cross, result):
    # 同一构件内按实际坐标焊接硬边拆点，构件之间永不焊接。
    points = tri.reshape(-1, 3)
    corner_part = np.repeat(part, 3)
    vertex, unique, _, _ = groups(*points.T, corner_part)
    nxt = np.arange(vertex.size).reshape(-1, 3)[:, [1, 2, 0]].ravel()
    end = vertex[nxt]
    forward = vertex < end
    _, first, count, order = groups(np.minimum(vertex, end), np.maximum(vertex, end))
    pair = np.flatnonzero(count == 2)
    a = first[pair]
    b = order[count.cumsum()[pair] - 1]
    flipped = forward[a] == forward[b]
    border = first[count == 1]
    branch = first[count > 2]
    err, info = result["errors"], result["info"]
    for name, corners in (("nonmanifold_edges", branch), ("winding_conflicts", a[flipped])):
        record(err, name, corners.size, parts=np.unique(corner_part[corners])[:SAMPLE].tolist(),
               faces=face[corners[:SAMPLE] // 3].tolist())

    # 顶点邻域在两条边相接处应为单扇，捕捉仅共点的两个壳。
    link = roots(vertex.size, np.r_[a, nxt[a]],
                 np.r_[np.where(flipped, b, nxt[b]), np.where(flipped, nxt[b], b)])
    fans = np.bincount(vertex[link == np.arange(link.size)], minlength=unique.size)
    fans[vertex[np.r_[branch, nxt[branch]]]] = 0  # 已计入多重边
    indices(err, "nonmanifold_vertices", fans > 1, corner_part[unique])

    # 按边连通分壳，防止同一 part 中一正一反的体积相互抵消。
    same = np.ones(vertex.size - 1, dtype=bool)
    same[count.cumsum()[:-1] - 1] = False
    shell = roots(len(part), order[:-1][same] // 3, order[1:][same] // 3)
    rep, comp = np.unique(shell, return_inverse=True)
    ids = part[rep]
    broken = np.zeros(len(rep), bool)
    broken[comp[np.r_[branch, a[flipped]] // 3]] = True
    broken[comp[np.flatnonzero(fans[vertex] > 1) // 3]] = True
    opened = np.zeros(len(rep), bool)
    opened[comp[border // 3]] = True
    closed = ~opened & ~broken
    plane = np.ones(len(rep), bool)
    plane[comp[dot(normals, normals[shell]) < 1 - 1e-7]] = False
    vol = np.bincount(comp, dot(tri[:, 0] - tri[shell, 0], cross)) / 6
    result["shells"] = dict(total=len(rep), closed=int(closed.sum()), broken=int(broken.sum()),
                            boundaryEdges=len(border), signedClosedM3=float(vol[closed].sum()))
    indices(info, "open_planes", opened & plane & ~broken, ids)
    indices(info, "open_surfaces", opened & ~plane & ~broken, ids)
    indices(err, "inward_shells", closed & (vol < -1e-15), ids)
    indices(err, "zero_volume_shells", closed & (abs(vol) <= 1e-15), ids)
    return unique, closed[comp], vol[comp], shell


def duplicate_faces(tri, part, face, area, normals, result):
    # 坐标完全相同的三角面，忽略起点、绕序、材质和细节档。
    v, _, _, _ = groups(*tri.reshape(-1, 3).T)
    group, first, _, order = groups(*np.sort(v.reshape(-1, 3), axis=1).T)
    extra = order[1:][group[order[1:]] == group[order[:-1]]]
    ref = first[group[extra]]
    opposed = dot(normals[extra], normals[ref]) < 0
    # 每个位置最多一对背靠背接触面。第三张面一定重复。
    touching = (part[extra] != part[ref]) & opposed
    if touching.any():
        _, representative = np.unique(group[extra[touching]], return_index=True)
        keep = np.flatnonzero(touching)[representative]
        touching[:] = False
        touching[keep] = True
    for key, mask in (("opposed_contacts", touching), ("duplicate_faces", ~touching)):
        hits = extra[mask]
        total = float(area[hits].sum())
        target = result["info"]
        if key == "duplicate_faces":
            if np.any(part[hits] == part[ref[mask]]) or total >= 0.01 or total >= area.sum() * 0.01:
                target = result["errors"]
            else:
                target = result["warnings"]
        record(target, key, hits.size, areaM2=total,
               facePairs=np.column_stack((face[ref[mask]], face[hits]))[:SAMPLE].tolist(),
               partPairs=np.column_stack((part[ref[mask]], part[hits]))[:SAMPLE].tolist())


def part_data(tri, part, area, normals, origin, topology_data, result):
    """提取世界坐标顶点集指纹和经过检查的长方体，用于跨地点复核。"""
    unique, closed, volume, shell = topology_data
    ids, start, inv, counts = np.unique(part, return_index=True, return_inverse=True, return_counts=True)
    points = tri.reshape(-1, 3)[unique]
    owners = inv[unique // 3]
    low = np.full((len(ids), 3), np.inf)
    high = -low
    np.minimum.at(low, owners, points)
    np.maximum.at(high, owners, points)
    span = (high - low).max(1)
    indices(result["warnings"], "oversized_parts", span > 500, ids)
    indices(result["info"], "sub_mm_parts", span < 0.001, ids)
    # 无序点集的两个独立矩，另核对点数、包围盒及表面积。换对角线仍能命中。
    q = np.rint((points + origin) / COPY_GRID).astype(np.int64).view(np.uint64)
    h = q[:, 0] * 0x9E3779B185EBCA87 ^ q[:, 1] * 0xC2B2AE3D27D4EB4F ^ q[:, 2] * 0x165667B19E3779F9
    h = (h ^ (h >> 30)) * 0xBF58476D1CE4E5B9
    h ^= h >> 27
    fingerprint = np.zeros((len(ids), 2), np.uint64)
    np.add.at(fingerprint[:, 0], owners, h)
    np.add.at(fingerprint[:, 1], owners, h * h)
    npoints = np.bincount(owners)
    candidate = (npoints == 8) & (counts == 12) & closed[start]
    candidate[inv[shell != shell[start][inv]]] = False
    boxes = cuboids(tri, normals, start, inv, candidate, volume)
    result["cuboids"] = int(len(boxes[0]))
    return dict(ids=ids, center=(low + high) / 2 + origin, size=high - low, hash=fingerprint,
                area=np.bincount(inv, area), points=npoints, boxes=boxes)


def cuboids(tri, normals, start, inv, candidate, volume):
    """要求八个角点、一个闭壳、直角面、正确体积，排除斜切体等。"""
    idx = np.flatnonzero(candidate)
    rows = np.flatnonzero(candidate[inv])
    rows = rows[np.argsort(inv[rows], kind="stable")].reshape(-1, 12)
    n = normals[rows]
    x = normals[start[idx]]
    y = n[np.arange(len(idx)), abs(dot(n, x[:, None])).argmin(1)]
    z = np.cross(x, y)
    axes = np.stack([x, np.cross(z, x), z], axis=1)
    local = tri[rows].reshape(len(idx), 36, 3) @ axes.transpose(0, 2, 1)
    half = np.ptp(local, axis=1) / 2
    dev = abs(abs(local - (local.max(1) - half)[:, None]) - half[:, None])
    valid = (abs(dot(x, y)) < 1e-4) & (dev.max((1, 2)) < 0.00005)
    valid &= np.isclose(8 * half.prod(1), abs(volume[start[idx]]), rtol=0.001, atol=1e-14)
    return idx[valid], axes[valid], half[valid]


def box_pairs(center, size):
    """自底向上建立包围盒树，分批细分相交节点，避免全城两两比较。"""
    low, high = center - size / 2, center + size / 2
    # 以 4 m 网格排列构件，使连续叶子尽量相邻。
    order = np.lexsort((center[:, 2], center[:, 1] // 4, center[:, 0] // 4))
    levels = [(low[order], high[order])]
    while len(levels[-1][0]) > 1:
        lo, hi = levels[-1]
        starts = np.arange(0, len(lo), 2)
        levels.append((np.minimum.reduceat(lo, starts), np.maximum.reduceat(hi, starts)))
    stack = [(len(levels) - 1, np.array([0]), np.array([0]))]
    while stack:
        level, a, b = stack.pop()
        if not level:
            keep = a != b
            if keep.any():
                yield order[a[keep]], order[b[keep]]
            continue
        lo, hi = levels[level - 1]
        i = np.repeat(2 * a, 4) + np.tile([0, 0, 1, 1], len(a))
        j = np.repeat(2 * b, 4) + np.tile([0, 1, 0, 1], len(b))
        keep = (i <= j) & (j < len(lo))
        i, j = i[keep], j[keep]
        keep = ((hi[i] > lo[j]) & (hi[j] > lo[i])).all(1)
        i, j = i[keep], j[keep]
        for k in range(0, len(i), 8192):
            stack.append((level - 1, i[k:k+8192], j[k:k+8192]))


def penetration(delta, x, y, hx, hy):
    """长方体分离轴定理。返回最小平移深度和各轴重叠长度占较宽投影的最小值。"""
    axes = np.cross(x[:, :, None], y[:, None, :]).reshape(-1, 9, 3)
    axes = np.concatenate((x, y, axes), axis=1)
    lengths = np.linalg.norm(axes, axis=2)
    valid = lengths > 1e-6
    axes /= np.where(valid, lengths, 1)[:, :, None]
    rx = dot(abs(axes @ x.transpose(0, 2, 1)), hx[:, None])
    ry = dot(abs(axes @ y.transpose(0, 2, 1)), hy[:, None])
    depth = rx + ry - abs(dot(axes, delta[:, None]))
    depth[~valid] = np.inf
    ratio = np.minimum(depth, 2 * np.minimum(rx, ry)) / np.where(valid, 2 * np.maximum(rx, ry), 1)
    ratio[~valid] = np.inf
    return depth.min(1), ratio.min(1)


def overlaps(parts, report):
    """同站与跨站统一检查。保留每站计数与有限样本，不展开所有相交对。"""
    if not parts:
        return
    def collect(key):
        return np.concatenate([p[key] for p in parts])

    rows = report["sites"]
    owners = np.concatenate([np.full(len(p["ids"]), p["row"]) for p in parts])
    ids, center, size = collect("ids"), collect("center"), collect("size")
    area, fingerprint = collect("area"), collect("hash")

    def pairs(severity, kind, i, j, **metrics):
        if not len(i):
            return
        for site in np.unique(owners[i]):
            select = np.flatnonzero(owners[i] == site)
            item = rows[site][severity].setdefault(kind, dict(count=0, sample=[]))
            item["count"] += int(len(select))
            for k in select[:SAMPLE - len(item["sample"])]:
                item["sample"].append(dict(part=int(ids[i[k]]), otherPart=int(ids[j[k]]),
                                           otherSite=rows[owners[j[k]]]["id"],
                                           **{key: float(val[k]) for key, val in metrics.items()}))

    group, first, _, _ = groups(*fingerprint.T, collect("points"))
    ref = first[group]
    copies = (np.arange(len(ref)) != ref) & np.isclose(area, area[ref], rtol=0.001, atol=1e-10)
    copies &= (abs(center - center[ref]).max(1) <= COPY_GRID)
    copies &= (abs(size - size[ref]).max(1) <= 2 * COPY_GRID)
    i = np.flatnonzero(copies)
    pairs("errors", "duplicate_parts", i, ref[i], areaM2=area[i])

    offsets = np.cumsum([0] + [len(p["ids"]) for p in parts])
    box = np.concatenate([p["boxes"][0] + offset for p, offset in zip(parts, offsets)])
    axes = np.concatenate([p["boxes"][1] for p in parts])
    half = np.concatenate([p["boxes"][2] for p in parts])
    for a, b in box_pairs(center[box], size[box]):
        i, j = box[a], box[b]
        depth, ratio = penetration(center[i] - center[j], axes[a], axes[b], half[a], half[b])
        overlap = (depth > 1e-5) & (group[i] != group[j])
        small = overlap & (depth <= SMALL_DEPTH)
        near = overlap & ~small & (ratio >= NEAR_COPY)
        for severity, kind, mask in (("info", "minor_box_intersections", small),
                                     ("info", "other_box_intersections", overlap & ~small & ~near),
                                     ("warnings", "near_duplicate_boxes", near)):
            pairs(severity, kind, i[mask], j[mask], depthM=depth[mask], minProjectionRatio=ratio[mask])


def geometry(data, nmat, site, refs, result):
    err, warn = result["errors"], result["warnings"]
    v, f, mat, level, part = (data[k] for k in DTYPES)
    for name, dtype in DTYPES.items():
        array = data[name]
        shape = (len(v), 3) if name == "v" else (len(f), 3) if name == "f" else (len(f),)
        if array.shape != shape or array.dtype != dtype or not array.size:
            record(err, "invalid_" + name, shape=list(array.shape), dtype=str(array.dtype))
    if any("invalid_" + k in err for k in DTYPES):
        return None
    pids, inv = np.unique(part, return_inverse=True)
    tiers = np.bincount(level, minlength=3)
    result.update(vertices=len(v), triangles=len(f), primitives=len(pids), tierTriangles=tiers[:3].tolist())
    for name in ("vertices", "triangles", "primitives"):
        if type(site.get(name)) != int or site[name] != result[name]:
            record(err, name + "_mismatch", declared=site.get(name))
    if site.get("tierTriangles") != result["tierTriangles"] or not all(
            type(t) == int for t in site["tierTriangles"]):
        record(err, "tier_counts_mismatch", declared=site.get("tierTriangles"))
    indices(err, "bad_material_faces", mat >= nmat)
    indices(err, "bad_level_faces", level > 2)
    if pids[-1] != len(pids) - 1:
        record(err, "part_id_gaps", maximum=int(pids[-1]))
    low, high = np.full(len(pids), 65535, np.uint16), np.zeros(len(pids), np.uint16)
    np.minimum.at(low, inv, mat)
    np.maximum.at(high, inv, mat)
    indices(err, "mixed_material_parts", low != high, pids)
    valid = (f < len(v)).all(1)
    indices(err, "invalid_index_faces", ~valid)
    finite = np.isfinite(v).all(1)
    indices(err, "nonfinite_vertices", ~finite)
    indices(err, "nonfinite_faces", ~finite[f[valid]].all(1), np.flatnonzero(valid))
    valid[valid] = finite[f[valid]].all(1)
    owner = np.full(len(v), -1, dtype=np.int64)
    owner[f[valid]] = part[valid, None]
    shared = owner[f[valid]] != part[valid, None]
    shared_ids = np.unique(f[valid][shared])
    record(err, "shared_vertices", shared_ids.size, sample=shared_ids[:SAMPLE].tolist())
    indices(warn, "unused_vertices", owner == -1)
    if not valid.any():
        record(err, "no_valid_faces")
        return None
    origin = vector(site["origin"], (3,))
    v = v.astype(np.float64)
    placement(site, refs, v[finite] + origin, origin, result)
    if max(abs(v[finite]).max(), abs(origin).max()) > 1e9:
        record(err, "unsafe_coordinate_range")
        return None
    face = np.flatnonzero(valid)
    tri = v[f[face]]
    a, b = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    cross = np.cross(a, b)
    length = np.linalg.norm(cross, axis=1)
    longest2 = np.maximum.reduce([dot(a, a), dot(b, b), dot(a-b, a-b)])
    good = (length >= 1e-12) & (length > longest2 * 1e-12)
    indices(err, "degenerate_faces", ~good, face)
    indices(warn, "sliver_faces", good & (length < longest2 * 1e-6), face)
    indices(result["info"], "tiny_faces", good & (length < 2e-8), face)
    if not good.any():
        return None
    tri, face, cross, length = tri[good], face[good], cross[good], length[good]
    normals = cross / length[:, None]
    area = length * 0.5
    result.update(checkedFaces=len(face), areaM2=float(area.sum()),
                  minAreaM2=float(area.min()), longestEdgeM=float(np.sqrt(longest2.max())))
    indices(err, "invalid_normals", ~np.isfinite(normals).all(1) |
            (abs(dot(normals, normals) - 1) > 1e-10), face)
    part = part[face]
    duplicate_faces(tri, part, face, area, normals, result)
    topo = topology(tri, part, face, normals, cross, result)
    return part_data(tri, part, area, normals, origin, topo, result)


def validate_material(m):
    return (isinstance(m, dict) and isinstance(m.get("name"), str) and bool(m["name"].strip())
            and isinstance(m.get("hex"), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", m["hex"])
            and all(number(m.get(k)) and 0 <= m[k] <= 1 for k in ("roughness", "metalness"))
            and number(m.get("emission")) and m["emission"] >= 0)


def audit(manifest):
    report = dict(schema=1, manifest=str(manifest), errors={}, warnings={}, sites=[], notes=[
        "单位为米，X 东 Y 北 Z 上。world = v + origin。编号、面和顶点索引均从 0 起。",
        "info 为观察项。样例最多 8 个。连通壳按构件内同坐标焊接，开放面不判内外。",
        "法线由有效三角形叉积重算。非流形、绕序冲突、反向闭壳分别统计。",
        "重复面按站内相同坐标核对，跨构件反向贴面单列。跨站构件按 0.1 mm 格点顶点集指纹和面积筛查。",
        "穿插只检测识别出的长方体，使用 15 个分离轴。深度不超过 2 mm 单列，各轴投影重叠至少 95% 提示复核。",
        "构件对只记在一方。未做任意网格布尔交集。地块采用 plan 实际宽深，study 标记仅作参考。",
    ])
    errors = report["errors"]
    try:
        src = read(manifest)
        if not isinstance(src, dict):
            raise ValueError("manifest must be an object")
    except (ValueError, OSError) as exc:
        record(errors, "manifest_unreadable", reason=str(exc))
        return report
    if type(src.get("schema")) != int or src["schema"] != 1:
        record(errors, "unsupported_schema")
    materials = src.get("materials")
    if not isinstance(materials, list) or not materials:
        record(errors, "missing_materials")
        materials = []
    bad = [i for i, m in enumerate(materials) if not validate_material(m)]
    record(errors, "invalid_materials", len(bad), sample=bad[:SAMPLE])
    sites = src.get("sites")
    if not isinstance(sites, list) or not sites:
        record(errors, "missing_sites")
        return report
    root = manifest.parent.resolve()
    refs = references(root.parent, report, src.get("baseRoutesSHA256"))
    parts, seen, files = [], set(), set()
    for row, site in enumerate(sites):
        result = dict(row=row, id=None, errors={}, warnings={}, info={})
        report["sites"].append(result)
        err = result["errors"]
        try:
            if not isinstance(site, dict):
                raise ValueError("expected object")
            for name in ("id", "module", "file"):
                value = site.get(name)
                if not isinstance(value, str) or not value.strip():
                    if name == "file":
                        raise ValueError("invalid file")
                    record(err, "invalid_" + name)
                    value = f"#{row}"
                    site = {**site, name: value}
                result[name] = value
            if site["id"] in seen:
                record(err, "duplicate_id")
            seen.add(site["id"])
            path = Path(site["file"])
            if path.anchor or path.suffix.lower() != ".npz":
                raise ValueError("expected relative .npz path")
            path = (root / path).resolve()
            if not path.is_relative_to(root):
                raise ValueError("file outside manifest directory")
            if path in files:
                record(err, "duplicate_file")
            files.add(path)
            with np.load(path, allow_pickle=False) as archive:
                arrays = {k: archive[k] for k in DTYPES}
            info = geometry(arrays, len(materials), site, refs, result)
            if info is not None:
                parts.append(dict(row=row, **info))
        except Exception as exc:
            # 单站缺档、损坏或无法处理时保留错误，继续审查其余地点。
            record(err, "incomplete_site", reason=f"{type(exc).__name__}: {exc}")
    overlaps(parts, report)
    stats = src.get("stats")
    if isinstance(stats, dict):
        actual = {key: sum(s.get(key, 0) for s in report["sites"])
                  for key in ("vertices", "triangles", "primitives")}
        actual.update(sites=len(sites), modules=len({s.get("module") for s in report["sites"]}),
                      tierTriangles=[sum(s.get("tierTriangles", [0]*3)[i] for s in report["sites"])
                                     for i in range(3)])
        for key, value in actual.items():
            if key in stats and stats[key] != value:
                record(errors, "stats_" + key + "_mismatch", declared=stats[key], measured=value)
    else:
        record(report["warnings"], "missing_stats")
    return report


def summarize(report):
    sites = report["sites"]
    counts = {k: sum(s.get(k, 0) for s in sites)
              for k in ("vertices", "triangles", "primitives", "checkedFaces", "cuboids", "areaM2")}
    counts.update(sites=len(sites), lotChecks=sum("lotCheck" in s for s in sites),
                  markerChecks=sum("study" in s for s in sites),
                  tierTriangles=[sum(s.get("tierTriangles", [0]*3)[i] for s in sites) for i in range(3)])
    for level in ("errors", "warnings", "info"):
        items = Counter()
        for row in [report, *sites]:
            items.update({k: item["count"] for k, item in row.get(level, {}).items()})
        counts[level] = dict(items.most_common())
        if level != "info":
            counts[level + "At"] = [s["id"] or f"#{s['row']}" for s in sites if s[level]]
    return dict(ok=not counts["errors"], totals=counts, **report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("tmp/live/detail/manifest.json"))
    parser.add_argument("--report", type=Path, default=Path("tmp/scratch/urban-audit/summary.json"))
    args = parser.parse_args()
    if args.report.exists():
        parser.error(f"保留已有文件，请另指定 --report 路径 {args.report}")
    result = summarize(audit(args.manifest))
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    try:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        with args.report.open("x", encoding="utf-8") as stream:
            stream.write(payload + "\n")
    except OSError as exc:
        parser.error(str(exc))
    totals = result["totals"]
    print(f"{args.report}  sites={totals['sites']}  faces={totals['checkedFaces']}/{totals['triangles']}"
          f"  errors={totals['errors']}  warnings={totals['warnings']}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
