"""复算精细版 10 对既有站与 A/B/C 三种试算，仅更新指定目录的 docs/planning/bus.html。

从仓库根目录依次执行以下命令。两个脚本都可另传 --plan 指定候选 plan.json。
python -B live/study.py --root <工作目录>
python -B live/riverfront/commute.py --root <工作目录>
合并页由 live/studio/bundle.mjs 读取此页的 const d，行序必须与 Live 住宅完全一致。
"""
import argparse
import json
import math
from pathlib import Path
import re
from statistics import fmean, quantiles
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import study
from shapely.geometry import LineString


PAGE = Path("docs/planning/bus.html")


def board(x, y):
    return [round(420 + x / 1.8, 2), round(323 - y / 1.8, 2)]


def alternatives(plan):
    """按 simulations.md 的米制交点定位，显示坐标只用于校验，不反推站牌。"""
    roads = {r["name"]: r for r in plan["roads"]}

    def pair(name, value):
        road = roads[name]
        line = LineString(road["points"])
        cut = ([(value, -510), (value, 615)] if name == "arch"
               else [(-750, value), (750, value)])
        center = line.intersection(LineString(cut))
        if center.is_empty or center.geom_type != "Point":
            raise ValueError(f"{name} 站对 {value} 未找到唯一交点")
        # 用站点前后各 1 m 的弦估计切向，站牌距道路中心半幅路宽加 1.65 m。
        s = line.project(center)
        a, b = line.interpolate(s - 1), line.interpolate(s + 1)
        scale = (road["w"] / 2 + 1.65) / a.distance(b)
        dx, dy = (b.y - a.y) * scale, (a.x - b.x) * scale
        return board(center.x, center.y), [(center.x + dx, center.y + dy),
                                           (center.x - dx, center.y - dy)]

    university = [pair("university street", y) for y in (-400, -217, -89)]
    orchard = [pair("orchard", y) for y in (-400, -217, -89)]
    hybrid = [university[0], pair("university street", -131), pair("arch", 540)]
    return [university, orchard, hybrid]


def statistics(homes, metres):
    values = [m for h, m in zip(homes, metres, strict=True) for _ in range(h["units"])]
    counts = {f"access{t}": sum(d <= t for d in values) for t in (300, 380, 400, 500)}
    return dict(counts, mean=round(fmean(values), 1),
                p90=round(quantiles(values, n=10, method="inclusive")[-1], 1),
                max=round(max(values), 1), farthest=homes[metres.index(max(values))]["id"],
                A06=round(metres[next(i for i, h in enumerate(homes) if h["id"] == "A06")], 2))


def fit_map(html, data):
    """仅调整独立页画布。合并页需要原 1:1800 坐标，不能平移或截断数据。"""
    # 重跑时移除上次生成的两处增量，保留手写的标注、偏移及绘制逻辑。
    html = re.sub(r"/\*metro-fit\*/[^\r\n]*?/\*end-fit\*/", "", html)

    def insert(anchor, code):
        if html.count(anchor) != 1:
            raise ValueError(f"公交页绘图模板已改变，请核查 {anchor}")
        return html.replace(anchor, anchor + "/*metro-fit*/" + code + "/*end-fit*/")

    # 旧纸样上下边缘比精细模型窄。按图标半径留白，等比缩放整幅图及其引线。
    top = min(0, min(y - (12 if n > 1 else 6) for x, y, n, *_ in data["homes"]))
    bottom = max(594, max(y + (12 if n > 1 else 6) for x, y, n, *_ in data["homes"]))
    scale = 594 / (bottom - top)
    if scale < 1:
        html = insert("g.clearRect(0,0,840,594);",
                      f"g.translate({420*(1-scale):.6f},{-top*scale:.6f});g.scale({scale:.8f},{scale:.8f});")

    # 原引线终点若挡住另一个门牌，优先挪到附近空白处。无冲突时沿用原图。
    points = data["citypts"] | data["places"]
    labels = re.findall(r"\['(\w+)',(-?\d+),(-?\d+)\]", html)
    boxes, changed = [], {}
    for code, dx, dy in labels:
        if code not in points:
            continue
        x, y = points[code]
        old = (int(dx), int(dy))

        def score(offset):
            u, v = x + offset[0], y + offset[1]
            blocked = (not (34 <= u <= 806 and top + 17 <= v <= bottom - 17)
                       or any(abs(u-a) < 67 and abs(v-b) < 33 for a, b in boxes)
                       or any(abs(u-a) < 43 and abs(v-b) < 26 for a, b in points.values()))
            covered = sum(abs(u-a) < 40 and abs(v-b) < 23 for a, b, *_ in data["homes"])
            return blocked, covered, abs(offset[1]), math.dist(old, offset)

        blocked, covered, *_ = score(old)
        if blocked or (scale < 1 and covered):
            options = [(a, b) for a in (-80, -56, 0, 56, 80) for b in (-40, 0, 40)]
            best = min([old, *options], key=score)
            if best != old:
                changed[code] = best
        a, b = changed.get(code, old)
        boxes.append((x+a, y+b))
    if changed:
        offsets = json.dumps(changed, separators=(",", ":"))
        html = insert("function label(x,y,s,dx,dy){", f"[dx,dy]={offsets}[s]||[dx,dy];")
    return html


def update(data, plan, motion, survey, baseline):
    stops = motion["stops"]
    # 交通文件按线路分组，每组先放去程五站，再放对应返程五站。
    existing = [board((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                for start in (0, 10)
                for a, b in zip(stops[start:start+5], stops[start+5:start+10])]
    options = alternatives(plan)
    centers = [[]] + [[point for point, _ in option] for option in options]
    if len(stops) != 20 or existing != data["existing"] or centers != data["stops"]:
        raise ValueError("站位与公交页不符，请核查线路与站点")

    homes = survey["homes"]
    lots = [plan["lots"][h["index"]] for h in homes]
    positions = {h["id"]: board(lot["x"], lot["y"]) for h, lot in zip(homes, lots)}
    columns = [baseline]
    for option in options:
        added = [stop for _, pair in option for stop in pair]
        access = study.streets(plan, stops + added)
        columns.append([access(lot["x"], lot["y"]) for lot in lots])

    # 模拟面板和独立页都用整米。必须在 study 舍入至厘米之前向上取整。
    rows = []
    for h, distances in zip(homes, zip(*columns, strict=True), strict=True):
        x, y = positions[h["id"]]
        rows.append([math.floor(x + .5), math.floor(y + .5), h["units"],
                     *map(math.ceil, distances)])
    report = {name: statistics(homes, values) for name, values in zip(("Base", "A", "B", "C"), columns)}
    for key in ("access400", "access500"):
        if report["Base"][key] != survey["stats"][key]:
            raise ValueError(f"Live 与公交页 {key} 户数不一致")
    data["homes"] = rows
    data["citypts"] = {code: positions[code] for code in ("A06","D172","R083","D125")}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--plan", type=Path)
    args = parser.parse_args()
    plan, motion, grid = study.inputs(args.root, args.plan)
    survey, baseline = study.calculate(plan, motion, grid)
    saved = args.root / "tmp/live/study.json"
    if saved.exists() and json.loads(saved.read_bytes())["homes"] != survey["homes"]:
        parser.error("住宅数据不同步，请先用相同参数执行 live/study.py")

    target = args.root / PAGE
    template = target if target.exists() else study.ROOT / PAGE
    html = template.read_bytes().decode("utf-8")
    matches = list(re.finditer(r"const d=(\{[^\r\n]+\});", html))
    if len(matches) != 1:
        parser.error("公交页应含唯一的单行 const d 数据")
    match = matches[0]
    data = json.loads(match[1])
    report = update(data, plan, motion, survey, baseline)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    page = html[:match.start(1)] + payload + html[match.end(1):]
    page = page.replace("let active=3;", "let active=1;")
    page = page.replace("['D030',-22,-44],['D048',36,36]", "['D172',66,-35],['R083',54,-30]")
    result = fit_map(page, data)
    with study.output(target) as f:
        f.write(result)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
