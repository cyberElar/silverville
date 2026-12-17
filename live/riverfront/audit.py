"""只读比较精细区与首期各自的滨河布局。需要 Python 3.10+ 和 Shapely 2。

从仓库根目录运行 python -B live/riverfront/audit.py，默认分别报告两套基线。
--after plan.json 自动选同版基线，--before old.json 可替换对照组。
--ref 858b7b4 从 Git 读取三份基准文件，显式传入的路径仍从工作区读取。
标准输出为 JSON，可读摘要写到标准错误。所有统计和差值使用未舍入的米数。
"""

import argparse
import base64
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import gzip
import json
import math
from pathlib import Path
import re
from statistics import median
import subprocess
import sys

from shapely import LineString, MultiLineString, Point, Polygon, STRtree, box
from shapely.affinity import rotate


ROOT = Path(__file__).resolve().parents[2]
LIVE = "output/live/Silverville-Live.html"
BOARD = "assets/closeup/studio-board.gz"
PHASE = "output/Silverville-Plan.json"
HOMES = {"D": "detached", "R": "row", "A": "apartment"}
SKYLINE = {"office", "spire", "tower"}
LIMITS = (50, 100, 150, 200, 300)
BANDS = ("0-50", "50-100", "100-150", "150-200", "200-300", "300+")


def payload(html, name):
    match = re.search(rb'<script id="' + name + rb'"[^>]*>([^<]+)</script>', html)
    if not match:
        raise ValueError(f"缺少 {name.decode()} 数据")
    return match[1]


def routes(html):
    return json.loads(gzip.decompress(base64.b64decode(payload(html, b"routes"))))


@lru_cache
def baseline(kind, ref):
    def read(path):
        if ref:
            return subprocess.check_output(
                ["git", "show", "--end-of-options", f"{ref}:{path}"], cwd=ROOT
            )
        return (ROOT / path).read_bytes()

    if kind == "phase1":
        return json.loads(read(PHASE)), {}
    plan = routes(read(LIVE))
    blocks = json.loads(payload(gzip.decompress(read(BOARD)), b"data"))["blocks"]
    # 纸样有简化过的朝向和尺寸。只借用编号和 source，B2 见 board/layout.py。
    labels = {0: "B2"}
    for b in blocks:
        if b["key"] in HOMES or (b["key"] == "B2" and b["id"] != "B2"):
            labels[b["source"]] = b["id"]
    if len(blocks) != 348 or len(labels) != 323 or set(labels.values()) != (
        {h["id"] for h in plan["study"]["homes"]} | {"B2"} | {f"O{i:02}" for i in range(1, 17)}
    ):
        raise ValueError("精细区基准编号与 348 号纸样不匹配")
    if any(labels.get(h["index"]) != h["id"] for h in plan["study"]["homes"]):
        raise ValueError("精细区住宅索引不匹配")
    return plan, labels


def load(path, ref):
    if path in ("live", "phase1"):
        return path, baseline(path, ref)[0]
    raw = Path(path).read_bytes()
    plan = routes(raw) if path.lower().endswith(".html") else json.loads(raw)
    if "lots" in plan:
        return "live", plan
    if "blocks" in plan:
        return "phase1", plan
    raise ValueError(f"{path} 缺少 lots 或 blocks")


def banks(plan, live, scale):
    if live:
        rows = plan["river"]
        left = [(x, y) for x, y, _ in rows]
        right = [(x, y) for _, y, x in rows]
    else:
        # P3 按西岸向南、东岸向北采样。拆开两岸，去掉图幅上下界的封口。
        river = next((z for z in plan["zones"] if z["id"] == "P3"), None)
        if not river:
            raise ValueError("首期缺少主河 P3")
        ring = river["lines"][0]
        if ring[0] == ring[-1]:
            ring = ring[:-1]
        cut = len(ring) // 2
        left, right = ring[:cut], ring[cut:][::-1]
    if len(left) != len(right) or any(
        y != v or x >= u for (x, y), (u, v) in zip(left, right)
    ):
        raise ValueError("主河两岸采样不对应")
    lines = [[(x * scale, y * scale) for x, y in side] for side in (left, right)]
    return MultiLineString(lines), Polygon(lines[0] + lines[1][::-1])


def road_edges(plan, live, scale):
    roads = []
    for r in plan["roads" if live else "streets"]:
        if not live and r["kind"] not in ("road", "lane"):
            continue
        line = LineString([(x * scale, y * scale) for x, y in r["points"]])
        roads.append(line.buffer(r["w" if live else "width"] * scale / 2,
                                 quad_segs=3 if live else 5))
    if not roads:
        raise ValueError("缺少车行道路")
    return STRtree(roads)


def footprint(b, scale, live):
    x, y, w, d, a = (b[k] for k in ("x", "y", "w", "d", "a"))
    if not all(map(math.isfinite, (x, y, w, d, a))) or min(w, d) <= 0:
        raise ValueError(f"建筑坐标或尺寸无效 {b}")
    center = Point(x * scale, y * scale)
    rect = box((x-w/2)*scale, (y-d/2)*scale, (x+w/2)*scale, (y+d/2)*scale)
    # Live 的 Y 向北，首期图纸的 Y 向南。两版 a 均为逆时针弧度。
    return center, rotate(rect, a if live else -a, use_radians=True)


@dataclass(frozen=True)
class Sample:
    group: str
    weight: int
    center: float
    clearance: float
    road_gap: float
    type: str
    index: int | None


def measure(kind, candidate, ref):
    base, labels = baseline(kind, ref)
    plan = base | candidate  # 仅含 lots 的候选沿用原路网与两岸
    live = kind == "live"
    scale = 1 if live else plan["scale"] / 1000
    if not live and plan["scale"] != 1200:
        raise ValueError("首期比例须为 1:1200")
    if live and len(plan["lots"]) != len(base["lots"]):
        raise ValueError("精细区须保持原 lots 长度与索引")
    shore, channel = banks(plan, live, scale)
    roads = road_edges(plan, live, scale)
    samples, shapes = {}, {}
    conflicts = {"main_channel": [], "carriageway": [], "overlaps": []}
    for i, b in enumerate(plan["lots" if live else "blocks"]):
        if live:
            name = labels.get(i, f"lot:{i}")
            typ = b["type"]
            group = name[0] if name[0] in HOMES else "B2" if i in labels else None
            if (group in HOMES and typ != HOMES[group]) or (group == "B2" and typ not in SKYLINE):
                raise ValueError(f"lots[{i}] 与 {name} 用途不符")
            if typ in SKYLINE and not group:
                group = "extra"
            if typ in HOMES.values() and not group:
                raise ValueError(f"lots[{i}] 住宅缺少对应的原编号")
        else:
            name, group = b["id"], b["key"]
            typ = HOMES.get(group, group)
        if name in shapes:
            raise ValueError(f"重复编号 {name}")
        center, poly = footprint(b, scale, live)
        shapes[name] = poly
        if group not in (*HOMES, "B2", "extra"):
            continue
        weight = 50 if group == "A" else 1
        if group in HOMES and b.get("units", weight) != weight:
            raise ValueError(f"{name} 户数异常")
        gap = poly.distance(roads.geometries[roads.nearest(poly)])
        samples[name] = Sample(group, weight, center.distance(shore), poly.distance(shore),
                               gap, typ, i if live else None)
        if poly.intersects(channel):
            conflicts["main_channel"].append(name)
        if gap == 0:
            conflicts["carriageway"].append(name)

    if Counter(s.group for s in samples.values() if s.group in HOMES) != {"D": 200, "R": 100, "A": 6}:
        raise ValueError("须保留 200 户独栋、100 户联排和 6 栋公寓")
    # 只列涉及被评估住宅或办公楼的冲突。联排相接及坐标舍入误差不算侵占。
    names = list(shapes)
    tree = STRtree(list(shapes.values()))
    for name in sorted(samples):
        poly = shapes[name]
        for j in sorted(tree.query(poly, predicate="intersects")):
            other = names[j]
            if other in samples and other <= name:
                continue
            if poly.intersection(shapes[other]).area > 0.01:
                conflicts["overlaps"].append([name, other])
    return samples, conflicts


def groups(samples, kind):
    homes = {n: s for n, s in samples.items() if s.group in HOMES}
    yield "homes", homes
    for key in (*HOMES, "B2"):
        yield key, {n: s for n, s in samples.items() if s.group == key}
    if kind == "live":
        yield "skyline", {n: s for n, s in samples.items() if s.type in SKYLINE}


def stats(rows):
    # 每户一项，偶数个样本取两个中间值的平均。办公每栋一项。
    expanded = [s for s in rows.values() for _ in range(s.weight)]
    if not expanded:
        raise ValueError("缺少住宅或办公分组")
    centers = sorted(s.center for s in expanded)
    bands = Counter(BANDS[bisect_right(LIMITS, x)] for x in centers)
    return {
        "addresses": len(rows), "count": len(centers),
        "median_m": median(centers), "p90_m": centers[math.ceil(.9 * len(centers)) - 1],
        "min_m": centers[0], "max_m": centers[-1],
        "bands_m": {k: bands[k] for k in BANDS},
        "ge_200m": sum(x >= 200 for x in centers),
        "median_clearance_m": median(s.clearance for s in expanded),
        "min_clearance_m": min(s.clearance for s in expanded),
        "median_road_gap_m": median(s.road_gap for s in expanded),
        "max_road_gap_m": max(s.road_gap for s in expanded),
    }


def describe(kind, path, samples, conflicts):
    result = {"source": path, "conflicts": conflicts}
    for key, rows in groups(samples, kind):
        result[key] = stats(rows)
        if key in ("B2", "skyline"):
            result[key]["beyond_home_p90"] = sum(
                s.center > result["homes"]["p90_m"] for s in rows.values()
            )
    result["offices"] = {
        name: {"type": s.type, "index": s.index, "numbered": s.group == "B2",
               "center_m": s.center, "clearance_m": s.clearance, "ge_200m": s.center >= 200}
        for name, s in sorted(samples.items()) if s.group not in HOMES
    }
    return result


def compare(kind, old, new):
    change = {}
    previous = dict(groups(old, kind))
    for key, after in groups(new, kind):
        before = previous[key]
        if key != "skyline" and before.keys() != after.keys():
            raise ValueError(f"{key} 前后编号不同，无法逐项比较")
        common = sorted(before.keys() & after.keys())
        delta = {n: after[n].center - before[n].center for n in common}
        a, b = stats(before), stats(after)
        change[key] = {
            "median_delta_m": b["median_m"] - a["median_m"],
            "median_clearance_delta_m": b["median_clearance_m"] - a["median_clearance_m"],
            "ge_200m_delta": b["ge_200m"] - a["ge_200m"],
            "farther": sum(after[n].weight for n in common if delta[n] > 1e-6),
            "closer": sum(after[n].weight for n in common if delta[n] < -1e-6),
            "unchanged": sum(after[n].weight for n in common if abs(delta[n]) <= 1e-6),
        }
        if key in ("B2", "skyline"):
            change[key].update(
                by_id_delta_m=delta,
                crossed_out=[n for n in common if before[n].center < 200 <= after[n].center],
                crossed_in=[n for n in common if after[n].center < 200 <= before[n].center],
                added=sorted(after.keys() - before.keys()), removed=sorted(before.keys() - after.keys()),
            )
    return change


def summary(kind, label, data):
    homes = data["homes"]
    print(f'{kind} {label} | {homes["count"]} 户离岸中位 {homes["median_m"]:.2f} m，'
          f'净距中位 {homes["median_clearance_m"]:.2f} m，'
          f'200 m 内（不含）{homes["count"]-homes["ge_200m"]} 户，'
          f'P90 {homes["p90_m"]:.2f} m', file=sys.stderr)
    print("  " + "，".join(f'{k} {data[k]["median_m"]:.2f} m' for k in HOMES), file=sys.stderr)
    for key, title in (("B2", "编号办公"), ("skyline", "全部 office/spire/tower")):
        if key in data:
            o = data[key]
            print(f'  {title}中位 {o["median_m"]:.2f} m，离岸 ≥200 m '
                  f'{o["ge_200m"]}/{o["count"]} 栋，超过住宅 P90 '
                  f'{o["beyond_home_p90"]}/{o["count"]} 栋', file=sys.stderr)
    if any(data["conflicts"].values()):
        print("  检出空间冲突，详见 conflicts", file=sys.stderr)


def rounded(value):
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    return round(value, 4) if isinstance(value, float) else value


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--before", help="live、phase1、Live HTML 或 plan JSON")
    parser.add_argument("--after", help="与对照同版的候选路径，省略时仅报告基线")
    parser.add_argument("--ref", help="基准文件的 Git 版本，默认读取工作区")
    args = parser.parse_args()
    report = {
        "reference": args.ref or "workspace",
        "method": {
            "center_m": "Shortest distance to either mainland bank polyline, excluding end caps and island",
            "clearance_m": "Rotated lot rectangle to the same banks; see main_channel for encroachment",
            "count": "D/R/A and homes by household (1/1/50); B2 and skyline by building, not additive",
            "bands_m": "Center distances, lower bound inclusive, upper exclusive; P90 by nearest rank",
            "delta": "After minus before; farther is positive; unchanged within 0.000001 m",
            "road_gap_m": "Footprint to nearest carriageway, excluding sidewalks, paths and tracks",
            "conflicts": "Homes and offices vs main channel, carriageways and other lots (overlap >0.01 m2)",
        },
    }
    try:
        target = load(args.after, args.ref) if args.after else None
        paths = [args.before] if args.before else [target[0]] if target else ["live", "phase1"]
        for path in paths:
            kind, plan = load(path, args.ref)
            if target and kind != target[0]:
                raise ValueError("精细区与首期范围、编号不同，请分别比较")
            old, conflicts = measure(kind, plan, args.ref)
            result = {"before": describe(kind, path, old, conflicts)}
            if target:
                new, conflicts = measure(kind, target[1], args.ref)
                result["after"] = describe(kind, args.after, new, conflicts)
                result["change"] = compare(kind, old, new)
            report[kind] = result
            summary(kind, "基线", result["before"])
            if target:
                summary(kind, "候选", result["after"])
                for key in ("homes", "B2", "skyline"):
                    if key in result["change"]:
                        d = result["change"][key]
                        print(f'  {key} 中位变化 {d["median_delta_m"]:+.2f} m，'
                              f'外移 {d["farther"]}，靠近 {d["closer"]}，'
                              f'不变 {d["unchanged"]}', file=sys.stderr)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(json.dumps(rounded(report), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
