"""从仓库根目录准备独立的 LOD1、LOD2 分块，需 NumPy，无需 UE。

python -B live/detail/lods.py --out tmp/scratch/my-new-lods
同一命令加 --check-only 可只读复核。材质槽以各块 GLB 的 primitive 顺序为准。
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np

if __package__:
    from . import check_tiles as check, export_ue
else:
    import check_tiles as check
    import export_ue


REPO = Path(__file__).resolve().parents[2]
SCRATCH = REPO / "tmp/scratch"
LEVELS = {"LOD0": 2, "LOD1": 1, "LOD2": 0}


def placements(path, level, groups):
    doc = json.loads(path.read_bytes())
    check.require(doc["schema"] == 1 and doc["units"] == "m"
                  and doc["originAxes"] == ["East", "North", "Up"]
                  and doc["gltfAxes"] == ["East", "Up", "South"]
                  and doc["maxLevel"] == level and not doc["emptySites"]
                  and doc["degenerateByLevel"] == [0, 0, 0]
                  and (level == 2 or doc["combined"] is None), f"invalid placements: {path}")
    assets = doc["assets"]
    check.once((a["name"] for a in assets), groups, f"{path} tiles")
    check.once((p.name for p in (path.parent / "Tiles").glob("*.glb")),
               (name + ".glb" for name in groups), f"{path} files")
    for a in assets:
        name = a["name"]
        pivot, sites = groups[name]
        expected = sum(sum(s["tierTriangles"][:level + 1]) for s in sites)
        check.require(a["file"] == f"Tiles/{name}.glb" and a["origin"] == pivot.tolist()
                      and a["sites"] == [s["id"] for s in sites]
                      and a["triangles"] == expected > 0, f"{path}: {name} placement or count")
    check.require(sum(a["triangles"] for a in assets) == doc["triangles"], f"{path} total")
    return {a["name"]: a for a in assets}


def source_faces(root, sites, pivot, palette_size):
    """按材质保留地点和原始面序，用以逐角核对三档文件。"""
    parts = []
    for site in sites:
        v, f, mat, level = export_ue.read_site(root, site, palette_size)
        check.require(site["tierTriangles"][0] > 0, f"{site['id']} missing at level 0")
        origin = check.vector(site["origin"])
        local = (v + (origin - pivot)).astype(np.float32)
        world_bounds = np.array([local.min(0), local.max(0)]) + pivot
        check.require(np.allclose(world_bounds, site["bounds"], rtol=0, atol=1e-4),
                      f"{site['id']} world bounds mismatch")
        parts.append((local[f], mat, level))
    tri, mat, tier = (np.concatenate(arrays) for arrays in zip(*parts))
    order = np.argsort(mat, kind="stable")
    return {int(mat[rows[0]]): (tri[rows], tier[rows])
            for rows in np.split(order, np.flatnonzero(np.diff(mat[order])) + 1)}


def inspect_tile(root, asset, level, source, palette):
    name = asset["name"]
    scene = check.Scene(root / asset["file"], [name])
    _, sections = scene.mesh(name, np.zeros(3))
    expected = {mid for mid, (_, tiers) in source.items() if np.any(tiers <= level)}
    check.require(sections.keys() == expected, "incorrect material coverage")
    # Scene.mesh 按 primitive 顺序构造 sections，另查材质表与引用一一对应。
    check.require(scene.doc["materials"] == [palette[mid] for mid in sections],
                  "material name, PBR parameters or material table order changed")
    check.require(sum(len(s[0]) for s in sections.values()) == asset["vertices"]
                  and sum(len(s[3]) for s in sections.values()) == asset["triangles"],
                  "GLB vertex or triangle count mismatch")
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for mid, (pos, _, _, indices) in sections.items():
        xyz = check.enu(pos)
        tri, tier = source[mid]
        check.require(np.array_equal(xyz[indices], tri[tier <= level]),
                      f"material {mid}: level, position or winding mismatch")
        lo = np.minimum(lo, xyz.min(0))
        hi = np.maximum(hi, xyz.max(0))
    return [palette[mid]["name"] for mid in sections], lo, hi


def audit(paths, groups, manifest, palette):
    assets = {lod: placements(path, LEVELS[lod], groups) for lod, path in paths.items()}
    rows, bounds = [], []
    for name, (pivot, sites) in groups.items():
        source = source_faces(manifest.parent, sites, pivot, len(palette))
        slots = {}
        for lod, path in paths.items():
            a = assets[lod][name]
            try:
                names, lo, hi = inspect_tile(path.parent, a, LEVELS[lod], source, palette)
            except check.DATA_ERRORS as exc:
                raise ValueError(f"{lod} {name}: {exc}") from exc
            if lod != "LOD0":
                check.require((lo >= prev_lo).all() and (hi <= prev_hi).all(),
                              f"{lod} {name}: bounds exceed higher detail")
            prev_lo, prev_hi = lo, hi
            bounds.append([name, lod, len(sites), a["triangles"], len(names), *pivot,
                           *(lo + pivot), *(hi + pivot)])
            slots[lod] = {material: i for i, material in enumerate(names)}
        for material, base in slots["LOD0"].items():
            rows.append([name, material, base, slots["LOD1"].get(material),
                         slots["LOD2"].get(material)])

    lines = ["# Silverville 独立分块替换", "",
             "每次只选一档。每档保留 Tiles 和 placements.json，按原点平移一次。"
             "LOD0 是外部全精度参照。两档备选可按同名分块独立替换，需使用各自材质。"
             "本次仅核验文件，未在 UE 中导入、绑定或设置切换距离。", "",
             "| 档位 | 最高层 | 分块 | 地点 | 三角形 | 槽表变化的块 | 保留材质移位的块 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for i, (lod, tiles) in enumerate(assets.items(), 2):
        changed = {r[0] for r in rows if r[i] != r[2]}
        shifted = {r[0] for r in rows if r[i] is not None and r[i] != r[2]}
        count = sum(len(a["sites"]) for a in tiles.values())
        total = sum(a["triangles"] for a in tiles.values())
        lines.append(f"| {lod} | {LEVELS[lod]} | {len(tiles)} | {count} | {total:,} | "
                     f"{len(changed)} | {len(shifted)} |")
    lines.extend(["", "slots.csv 按分块和完整材质名列出三档 GLB 的槽号，从 0 开始。"
                  "空白表示该档省略此材质。删槽可能导致后续槽号前移，"
                  "直接沿用旧下标会错贴材质。请按名称匹配并在 UE 导入后复核槽顺序。",
                  "", "tiles.csv 列出逐块统计、枢轴及世界包围盒，按东、北、上排列，单位米。"
                  "已核对三档地点归属、累计面数、实测边界及逐材质有向三角形。", ""])
    return "\n".join(lines), rows, bounds


def run(manifest, reference, out, check_only=False):
    manifest, reference, out = manifest.resolve(), reference.resolve(), out.resolve()
    check.require((check_only and out == REPO / "output/UE5/LOD") or
                  (SCRATCH.resolve() == SCRATCH and SCRATCH in out.parents),
                  "--out must be a subdirectory of tmp/scratch")
    if not check_only and out.exists():
        raise FileExistsError(f"Use a new directory: {out}")
    doc = json.loads(manifest.read_bytes())
    sites, stats = doc["sites"], doc["stats"]
    check.require(doc["schema"] == 1 and len(sites) == stats["sites"] > 0
                  and np.array_equal(np.sum([s["tierTriangles"] for s in sites], axis=0),
                                     stats["tierTriangles"])
                  and sum(stats["tierTriangles"]) == stats["triangles"], "invalid manifest totals")
    groups = {n: (p, members) for n, p, members in export_ue.tiles(sites)}
    palette = [export_ue.material(i, m) for i, m in enumerate(doc["materials"])]
    paths = {"LOD0": reference, "LOD1": out / "LOD1/placements.json",
             "LOD2": out / "LOD2/placements.json"}
    if not check_only:
        placements(reference, 2, groups)
        out.mkdir(parents=True, exist_ok=False)
        for lod in ("LOD1", "LOD2"):
            export_ue.export(manifest, paths[lod].parent, max_level=LEVELS[lod], combined_mib=0)
    summary, rows, bounds = audit(paths, groups, manifest, palette)
    if not check_only:
        for file, header, data in (
            ("slots.csv", ["tile", "material", *LEVELS], rows),
            ("tiles.csv", ["tile", "lod", "sites", "triangles", "slots",
                           "pivotE", "pivotN", "pivotU", "minE", "minN", "minU",
                           "maxE", "maxN", "maxU"], bounds),
        ):
            with (out / file).open("x", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(header)
                writer.writerows(data)
        with (out / "README.md").open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(summary)
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=REPO / "tmp/live/detail/manifest.json")
    parser.add_argument("--reference", type=Path, default=REPO / "output/UE5/Detail/placements.json",
                        help="全精度 placements.json，旁边需有 Tiles")
    parser.add_argument("--out", type=Path, required=True, help="tmp/scratch 下的新目录")
    parser.add_argument("--check-only", action="store_true", help="只读复核已生成的两档分块")
    args = parser.parse_args()
    try:
        run(args.manifest, args.reference, args.out, args.check_only)
    except check.DATA_ERRORS as exc:
        sys.exit(f"FAIL: {exc}")
