"""Transfer the Live plan to two portrait A2 panels. All board coordinates are mm
from the upper left. The stored heading is counterclockwise from the right.
"""
import json
import math
import random
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / "tmp/live"
OUT = TMP / "board"
sys.path.insert(0, str(ROOT / "tmp/live-py"))

import shapely as sh
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import polylabel


def read(name):
    return json.loads((TMP / f"{name}.json").read_text(encoding="utf-8"))


plan = read("plan")
riverfront = plan["riverfront"]
study = read("study")
sites = {s["id"]: s for s in study["sites"]}
lots = plan["lots"]
scale = 1 / 1.8
frame = box(14, 12, 826, 582)


def project(x, y, *_):
    return 420 + x * scale, 323 - y * scale


def polygon(block):
    c, s = math.cos(block["a"]), math.sin(block["a"])
    return Polygon([(block["x"] + c * u - s * v, block["y"] - s * u - c * v)
                    for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                    for u, v in [(i * block["w"] / 2, j * block["d"] / 2)]])


# A legend row is also the search vocabulary, material and cut instruction.
def legend():
    categories = []

    def group(section, key, cn, en, color, hint, aliases=""):
        categories.append(dict(section=section, key=key, cn=cn, en=en, color="#" + color,
                               hint=hint, aliases=aliases))

    group("住宅", "A", "公寓", "Apartments", "ffcc13", "每栋 10 层，每层 5 套。用黄色泡沫条，在侧面画出楼层。", "公寓楼 住宅楼 flats apartment buildings")
    group("住宅", "D", "独栋", "Single-family", "f58a4b", "用 4 × 5 mm 的泡沫条，每隔 5 mm 切一块。每栋住一户，按 2–8 人设计。", "独立屋 别墅 住宅 detached houses homes single family")
    group("住宅", "R", "联排", "Townhomes", "16b4a2", "同排连成一条，每隔 3 mm 划一道分户线。每户按 1–4 人设计。", "排屋 联排别墅 住宅 row houses townhouses")
    group("公共服务", "S", "学校", "Schools", "2878f5", "小学和初中共用西岸校区，高中在东岸球场旁。三栋都用蓝色。", "教育 小学 初中 高中 elementary middle high school campus education")
    group("公共服务", "C3", "监狱", "Jail", "f13d3e", "红色方块放在市政厅南面，与法院分开。", "prison detention")
    group("公共服务", "C4", "医院", "Hospital", "f279ac", "在屋顶画一个白色十字，沿东岸主路留出入口。", "医疗 综合医院 clinic")
    group("公共服务", "C1", "市政厅", "City hall", "9968db", "市政广场中间最高的楼，钟楼可以画在正面。", "政府 市政府 government town hall")
    group("公共服务", "C2", "法院", "Courthouse", "b64994", "放在市政厅北面，正面朝广场。", "法庭 court house")
    group("商业与产业", "B2", "办公楼", "Offices", "646ad5", "按高度分批切块，按底图上的 B2 和 O 编号定位办公楼。", "办公园区 写字楼 商务 天际线 高楼 towers office park skyscrapers")
    group("商业与产业", "B1", "商业区", "Shopping", "d98a09", "社区商场用一块大积木，街边店铺用小块，沿道路放置。", "商店 市集 商场 shops market shopping district retail")
    group("商业与产业", "H", "酒店", "Hotels", "b88362", "沿主路和车站附近放置，窄面与底图对应。", "旅馆 宾馆")
    group("商业与产业", "B3", "工业区", "Industry", "657182", "东北厂房和 E4 天然气热电联产设施分别标记。", "工厂 厂房 industrial factory")
    group("商业与产业", "farm", "农田", "Farmland", "b49a38", "银溪自北向南流。上游的 F1、F2 农田用底图表示，无需下料。", "农地 农业 农场 耕地 北部 上游 farms agriculture cropland upstream")
    group("能源与电网", "E1", "风电", "Wind", "21bbda", "在底座上插一根 25 mm 的纸棒，顶端贴一片三叶风轮剪影。", "风力 风能 风车 turbine power")
    group("能源与电网", "E2", "光伏", "Solar PV", "234790", "深蓝色薄片画白色细格，表示太阳能电池阵列。", "太阳能 光电 solar panels")
    group("能源与电网", "E3", "微型核电", "Micro nuclear", "889e29", "南端下游的 E3 用独立方块表示。仅为课堂概念选址，公共供水和下游水质监测仍需与邻城协调。", "微堆 核电站 核能 南部 下游 microreactor nuclear power downstream")
    group("能源与电网", "E4", "天然气", "Gas CHP", "a76140", "放在东北工业区，侧面标明热电联产。", "燃气 热电联产 natural gas combined heat power")
    group("能源与电网", "G1", "变电站", "Substation", "c15c16", "四种能源在此接入配电干线，沿街过桥。", "电力 transformer")
    group("交通", "T1", "银溪站", "Rail station", "265e75", "车站长边沿东西向铁轨放置。铁路线可直接使用底图。", "火车站 地铁站 城铁 railway train transit")
    group("绿地与河流", "park", "公园与绿带", "Green spaces", "78b75d", "两侧河岸各铺一条绿带，河心岛和两座公园各用一整片。", "park parks green space 河心岛 绿化 自然 滨河 堤岸 植被 生态 woodland island riverside banks")
    group("绿地与河流", "field", "社区球场", "Ball fields", "328d64", "整片绿色卡纸上画足球场和篮球半场，球门用白笔画。", "足球 篮球 运动场 sports pitch basketball")
    group("绿地与河流", "river", "银溪", "Silver Creek", "54b9df", "蓝色水系沿河谷向图下方流，保留中央河心岛。", "河流 河道 水源 natural water river flow")
    group("交通线路", "bridge", "跨河桥梁", "Bridges", "ae8254", "北桥 T2、南桥 T5 上下各 4 车道，每层每方向 2 条，每桥共 8 条。沿底图剪四条上层引道，垫高圆点处，坡尾贴到东西两岸的道路上。公交走北桥。T3 只供步行和骑行，城铁另行过河。", "北桥 公交桥 南桥 双层桥 四车道 步行桥 人行桥 上层引道 T2W T2E T5W T5E double decker double-decker 4 lanes ramps approaches crossing footbridge")
    group("交通线路", "trail", "滨河步道", "River walks", "43845c", "沿两岸画出步行与骑行路线，接入河心岛。", "绿道 散步 自行车 path trail cycling")
    group("交通线路", "bus", "公交", "Bus routes", "00786e", "两条主线各设 5 对站点。实心环标记站牌位置。", "巴士 公共交通 车站 stops transit")
    group("交通线路", "rail", "城铁", "Railway", "41586d", "T6 经银溪站跨河。蓝色短墙沿住宅侧轨道和站台设置，站台出口留空。", "铁路 火车 隔音屏 声屏障 train noise barrier rail screens")
    group("能源与电网", "grid", "配电线", "Power grid", "e47619", "橙色虚线示意电源、变电站和用电区的连接。供电容量需另行核算。", "电网 供电 电线 electricity distribution")
    return categories


def buildings(row_ids=None):
    blocks = []
    homes = {h["index"]: h for h in study["homes"]}

    def place(code, key, point, angle, size, **values):
        x, y = project(*point)
        w, d, h = size
        blocks.append(dict(id=code, key=key, x=x, y=y, w=w, d=d, h=h, a=angle, **values))

    # Keep the original addresses. A row can be cut once and scored every 3 mm.
    rows = defaultdict(list)
    for index, home in homes.items():
        lot = lots[index]
        if lot["type"] == "row":
            group = row_ids[index] if row_ids is not None else (lot["a"], lot["w"], lot["d"])
            rows[group].append(index)
            continue
        code = home["id"]
        size = (13, 10, 25) if code.startswith("A") else (4, 5, 5)
        place(code, code[0], (lot["x"], lot["y"]), lot["a"], size, source=index, units=home["units"])

    for i, (group, members) in enumerate(rows.items(), 1):
        row = group if row_ids is not None else f"L{i:02d}"
        angle = lots[min(members)]["a"]
        if any(abs(lots[j]["a"] - angle) > 1e-6 for j in members):
            raise ValueError(f"{row} 内存在不同朝向")
        centre = [sum(lots[j][k] for j in members) / len(members) for k in ("x", "y")]
        for n, j in enumerate(sorted(members)):
            offset = (n - (len(members) - 1) / 2) * 3 / scale
            point = centre[0] + offset * math.cos(angle), centre[1] + offset * math.sin(angle)
            place(homes[j]["id"], "R", point, angle, (3, 5, 6), source=j, units=1, row=row)

    # Only the inhabited and labelled part of Live is transferred. Repeated
    # silhouettes are made from a short list of common foam-strip sections.
    extra = {
        "B2": [14, 15, 16, 17, 18, 324, 328, 331, 332, 338, 343, 349, 353, 359, 372, 394],
        "B1": [327, 335, 346, 358],
        "H": [19, 20, 21, 326, 344, 360],
    }
    for key, indices in extra.items():
        for n, i in enumerate(indices, 1):
            lot = lots[i]
            if key == "B2":
                h = min([25, 35, 45, 55], key=lambda size: abs(size - lot["h"] * .4))
                size = 12, 10, h
            elif key == "B1":
                size = 7, 7, 8
            else:
                size = 10, 9, 25 if lot["h"] >= 55 else 15
            prefix = {"B2": "O", "B1": "M", "H": "H"}[key]
            place(f"{prefix}{n:02d}", key, (lot["x"], lot["y"]), lot["a"], size, source=i)

    specs = [
        ("C1", 2, 9, 10, 18), ("C2", 2, 8, 8, 10), ("C3", 2, 8, 8, 8),
        ("C4", 3, 35, 26, 18), ("B1", 1, 26, 20, 10), ("B2", 0, 30, 24, 40),
        ("S1", 4, 16, 9, 8), ("S2", 4, 16, 11, 12), ("S3", 5, 20, 7, 10),
        ("E1", 6, 12, 8, 25), ("E2", 6, 25, 15, 2), ("G1", 6, 9, 10, 6),
        ("E4", 7, 19, 12, 15), ("B3", 7, 22, 12, 10),
        ("T1", None, 60, 14, 10),
    ]
    for code, index, w, d, h in specs:
        site = sites[code]
        a = lots[index]["a"] if index is not None else 0
        place(code, "S" if code[0] == "S" else code, (site["x"], site["y"]), a, (w, d, h),
              cn=site["cn"], en=site["en"])
    # E3 是独立的概念地块，中心和朝向均与东北工业区无关。
    site = riverfront["nuclear"]
    assert site["id"] == "E3" and site["y"] < 0
    size = tuple(round(site[k] * scale, 1) for k in ("w", "d", "h"))
    place("E3", "E3", (site["x"], site["y"]), site["a"], size,
          cn="微型核电", en="Micro nuclear")
    return sorted(blocks, key=lambda b: b["id"])


def cut_strips(blocks):
    groups = defaultdict(list)
    for part in blocks:
        if "row" in part:
            groups[part["row"]].append(part)
    strips = []
    for code, group in sorted(groups.items()):
        group.sort(key=lambda item: item["source"])
        first, last = group[0], group[-1]
        strips.append(dict(id=code, key="R", members=[home["id"] for home in group],
                           x=(first["x"] + last["x"]) / 2, y=(first["y"] + last["y"]) / 2,
                           a=first["a"], w=sum(home["w"] for home in group),
                           d=first["d"], h=first["h"], units=len(group)))
    return strips


def callouts(data):
    """Leave a second ID visible after the physical block covers the footprint."""
    shapes = [polygon(b) for b in data["blocks"]]
    prohibited = sh.union_all(shapes).buffer(.5)
    routes = [LineString(r["points"]).buffer(r["w"]/2) for r in data["streets"]]
    for zone in data["zones"]:
        for screen in zone.get("railScreens", []):
            prohibited = prohibited.union(LineString(screen["points"]).buffer(.7))
        if zone["width"]:
            routes += [LineString(coords).buffer(zone["width"]/2) for coords in zone["lines"]]
        elif zone["key"] == "farm":
            prohibited = prohibited.union(box(zone["x"]-12, zone["y"]-4, zone["x"]+12, zone["y"]+4))
    roads = sh.union_all(routes)
    sh.prepare(roads)
    sh.prepare(prohibited)
    seam = box(417, 0, 423, 594)
    placed = [box(a["label"][0]-8, a["label"][1]-3.5, a["label"][0]+8, a["label"][1]+3.5)
              for z in data["zones"] for a in z.get("arms", [])]
    for z in data["zones"]:
        for arm in z.get("arms", []):
            placed.append(arm_outline(arm))
    output = []
    labels = [b for b in data["blocks"] if b["key"] == "A" or "cn" in b]
    for b in labels + data["strips"]:
        outline = polygon(b)
        x, y = b["x"], b["y"]
        strip = b["key"] == "R"
        w, h = (7, 3.7) if strip else (10, 5.4)
        candidates = []
        for i in range(16):
            nx, ny = math.cos(i * math.pi / 8), math.sin(i * math.pi / 8)
            extent = outline.intersection(LineString([(x, y), (x + 60*nx, y + 60*ny)])).length
            start = (x + nx * extent, y + ny * extent)
            for gap in (3, 6, 9, 12, 15, 20):
                u, v = start[0] + nx * (gap + w/2), start[1] + ny * (gap + h/2)
                rect = box(u-w/2, v-h/2, u+w/2, v+h/2)
                leader = LineString([start, (u, v)])
                if not frame.contains(rect) or seam.intersects(leader) or seam.intersects(rect):
                    continue
                if prohibited.intersects(rect):
                    continue
                if leader.intersection(prohibited).length > 1.1:
                    continue
                if any(rect.intersects(q) or leader.intersects(q) for q in placed):
                    continue
                score = gap + 12 * int(roads.intersects(rect)) + 2 * int(i % 4 != 0)
                candidates.append((score, u, v, start, rect, leader))
                if score == gap:
                    break
        assert candidates, b["id"]
        _, u, v, start, rect, leader = min(candidates, key=lambda c: c[0])
        placed += [rect.buffer(.45), leader.buffer(.2)]
        output.append(dict(id=b["id"], key=b["key"], start=start, x=u, y=v, w=w, h=h))
    return output


def points(line, tolerance=.13):
    return list(line.simplify(tolerance).coords)


def path(coords):
    return LineString([project(*p) for p in coords])


def clipped(line):
    return [points(part) for part in sh.get_parts(line.intersection(frame))
            if part.geom_type == "LineString" and part.length > .2]


def strip(data):
    left = [project(x, y) for x, y, _ in data]
    right = [project(x, y) for _, y, x in data]
    return Polygon(left + right[::-1]).intersection(frame), left, right


def precincts(blocks, streets, river):
    """Printed tints join adjacent sites, making the tiny homes legible at arm's length."""
    sites_by_type = defaultdict(list)
    for b in blocks:
        key = b["key"]
        tint = ("home" if key in ("D", "R", "A") else "works" if key.startswith(("E", "G"))
                or key == "B3" else "education" if key == "S" else "centre")
        sites_by_type[tint].append(polygon(b))
    paths = [LineString(r["points"]).buffer(r["w"] / 2 + .75) for r in streets]
    space = frame.difference(sh.union_all([river, *paths]))
    groups = {}
    for name, footprints in sites_by_type.items():
        pad = 4 if name == "home" else 6
        mass = sh.union_all([p.buffer(pad + 2, quad_segs=3) for p in footprints])
        region = mass.buffer(-2).intersection(space).buffer(-1).buffer(1)
        groups[name] = [points(p.exterior, .4) for p in sh.get_parts(region) if p.area > 30]
    return groups


def arm_outline(arm):
    sides = [[(x + sign * nx * half, y + sign * ny * half)
              for x, y, z, nx, ny, half in arm["sections"]] for sign in (-1, 1)]
    return Polygon(sides[0] + sides[1][::-1])


def approach(code, source, deck, roads):
    """按原里程保留坡度。断面为板面中心 XYZ、右法向和半宽，长度单位 mm。"""
    line = source["line"]
    assert line[0][0] == 0 and all(a[0] < b[0] for a, b in zip(line, line[1:])), code
    sign = -1 if code.endswith("W") else 1
    sections = []
    for i, (s, x, y, z) in enumerate(line):
        if i == 0:
            # 主桥用直卡纸，两端的截面与这块卡纸完全重合。
            nx, ny = sign * math.sin(deck["a"]), sign * math.cos(deck["a"])
        else:
            a, b = line[i-1], line[min(i+1, len(line)-1)]
            dx, dy = b[1]-a[1], a[2]-b[2]
            length = math.hypot(dx, dy)
            nx, ny = -dy / length, dx / length
        half = 7.5 * scale + (deck["d"]/2 - 7.5 * scale) * max(0, 1-s/30)
        sections.append([*project(x, y), z*scale, nx, ny, half])
    assert abs(sections[0][2] - deck["ground"] - deck["rise"]) < .001, code
    assert abs(sections[-1][2] - deck["ground"]) < .001, code
    assert all(a[2] >= b[2] >= deck["ground"] - .001 for a, b in zip(sections, sections[1:])), code
    road = roads[source["road"]]
    assert path(road["points"]).distance(Point(sections[-1][:2])) < .001, code

    # 从原柱位中选取间距约 35 mm 的几组，保留坡上的最后一组。
    supports = []
    stations = [p[0] for p in line]
    last = source["supports"][-1]
    for support in source["supports"]:
        s = support["s"]
        if support is not last and supports and (s - supports[-1]["s"] < 60 or last["s"] - s < 36):
            continue
        pads = [project(*p) for p in support["pads"]]
        # 先拼板再贴引道。T5E 的第一对柱脚分居中缝两侧，含描边半径 1.01 mm。
        if any(abs(x-420) <= 1.01 for x, y in pads):
            continue
        assert 0 < s < stations[-1] and (not supports or s > supports[-1]["s"]), (code, s)
        i = bisect_left(stations, s)
        if stations[i] != s:
            # 支点未必在整米桩号上。按里程插入断面，保留原柱脚位置（含斜交横梁）。
            t = (s-stations[i-1]) / (stations[i]-stations[i-1])
            row = [a + t*(b-a) for a, b in zip(sections[i-1], sections[i])]
            length = math.hypot(*row[3:5])
            row[3:5] = [row[3]/length, row[4]/length]
            stations.insert(i, s)
            sections.insert(i, row)
        supports.append(dict(s=s, index=i, pads=pads))
    return dict(id=code, road=source["road"], sections=sections, supports=supports)


def landing_labels(zones, streets, blocks):
    arms = [a for z in zones for a in z.get("arms", [])]
    obstacles = sh.union_all([polygon(b) for b in blocks] + [arm_outline(a) for a in arms])
    pavement = sh.union_all([LineString(s["points"]).buffer(s["w"]/2) for s in streets])
    for arm in arms:
        x, y = arm["sections"][-1][:2]
        candidates = []
        for dx in (-12, 0, 12):
            for dy in (-10, 0, 10):
                u, v = x+dx, y+dy
                rect = box(u-8, v-3.5, u+8, v+3.5)
                if frame.buffer(-1).covers(rect) and not obstacles.intersects(rect):
                    candidates.append((pavement.intersection(rect).area + math.hypot(dx,dy), u, v))
        assert candidates, arm["id"]
        arm["label"] = min(candidates)[1:]


def rail_details(zone, blocks, streets, river):
    """各跨顶标高与底标高都从板面量起。保留站台缺口及每一跨的实际端点。"""
    screens = []
    for source in plan["railScreens"]:
        pts = [project(*p) for p in source["points"]]
        base = source["base"] * scale
        tops = [z * scale for z in source["tops"]]
        assert len(pts) == len(tops) + 1 and min(tops) > base
        assert source["mount"] in ("platform", "deck", "parapet") and source["side"] in (-1, 1)
        assert frame.covers(LineString(pts))
        screens.append(dict(points=pts, base=base, tops=tops, mount=source["mount"], side=source["side"]))

    # 旧板原本只印轨道。给成品版补简化高架，避开站房、河道、道路和拼缝落柱。
    track, = zone["lines"]
    line = LineString(track)
    avoid = sh.union_all([river, box(419, 0, 421, 594), *map(polygon, blocks),
                          *[LineString(r["points"]).buffer(r["w"]/2) for r in streets]])
    piers = []
    for s in range(4, int(line.length)-2, 26):
        for shift in (0, -3, 3, -6, 6, -9, 9):
            point = line.interpolate(s+shift)
            if 1 < s+shift < line.length-1 and point.distance(avoid) > 1:
                piers.append(point.coords[0])
                break
    zone.update(railScreens=screens, railBase=min(s["base"] for s in screens), piers=piers)


def infrastructure(blocks):
    streets = []
    for i, road in enumerate(plan["roads"]):
        if i >= 45 or i in (20, 23, 25, 27, 34, 42, 43):
            continue
        for coords in clipped(path(road["points"])):
            streets.append(dict(index=i, points=coords, w=road["w"] * scale))
    zones = []

    def zone(code, key, cn, en, shape, channels=False, width=0):
        centre = shape.interpolate(.5, normalized=True) if channels else shape.representative_point()
        linework = clipped(shape) if channels else [points(shape.exterior, .28)]
        zones.append(dict(id=code, key=key, cn=cn, en=en, lines=linework, width=width,
                          x=centre.x, y=centre.y))

    river, left, right = strip(plan["river"])
    island, _, _ = strip(plan["island"])
    zone("P3", "river", "银溪天然河道", "Silver Creek", river)
    zone("P1", "park", "河心自然公园", "Island park", island)
    for i, bank in enumerate([left, right]):
        side = -1 if i == 0 else 1
        boundary = [project(x, y) for x, y in plan["roads"][i]["points"]]
        ribbon = Polygon(bank + [(x - side * 3.5, y) for x, y in reversed(boundary)])
        shape = ribbon.buffer(0).intersection(frame).difference(river)
        zone(f"P{i + 4}", "park", ["西岸绿带", "东岸绿带"][i],
             ["West riverbank", "East riverbank"][i], shape)

    # 农田沿用原始地界，编号只用于查找底图分区，不进入建筑或下料表。
    farms = []
    for farm in riverfront["farms"]:
        shape = Polygon([project(*p) for p in farm["points"]])
        assert shape.is_valid and shape.area > 0, farm["id"]
        farms.append(shape)
        centre = shape.centroid
        if not shape.covers(box(centre.x - 10, centre.y - 3.1, centre.x + 10, centre.y + 3.1)):
            centre = polylabel(shape, tolerance=.2)
        code = farm["id"]
        zones.append(dict(id=code, key="farm", cn=f"上游农田 {code}", en=f"Upstream farm {code}",
                          x=centre.x, y=centre.y, width=0, lines=[list(shape.exterior.coords)],
                          areaM2=farm["areaM2"]))

    # Fit large, single-piece parks inside the old street boundaries.
    barriers = [LineString(r["points"]).buffer(r["w"] / 2 + 1.5) for r in streets]
    barriers += [polygon(b).buffer(2) for b in blocks]
    barriers += [path(plan["rail"]).buffer(4), river]
    barriers += [farm.buffer(1) for farm in farms]
    open_space = frame.buffer(-3).difference(sh.union_all(barriers))
    paths = [points(path(plan["walkway"]))]
    for code, seed, cn, en in [("P6", (-450, 447), "西北林地公园", "Woodland park"),
                               ("P7", (622, 478), "工业缓冲绿地", "Industrial green buffer")]:
        area = next(part for part in sh.get_parts(open_space) if part.covers(Point(project(*seed))))
        soft = area.buffer(-6).buffer(5).simplify(.7)
        shape = max(sh.get_parts(soft), key=lambda p: p.area)
        zone(code, "park", cn, en, shape)
        # A single painted loop with a short spur to the nearest street.
        loop = shape.buffer(-13 if code == "P6" else -10).buffer(2).exterior
        start = max(loop.coords, key=lambda p: p[1])
        street = min(streets, key=lambda s: Point(start).distance(LineString(s["points"])))
        road = LineString(street["points"])
        entrance = road.interpolate(road.project(Point(start)))
        paths.extend([points(loop), [start, entrance.coords[0]]])

    x, y, w, d, angle = study["park"]["site"]
    px, py = project(x, y)
    zone("P2", "field", "社区球场", "Ball fields",
         polygon(dict(x=px, y=py, w=w * scale, d=d * scale, a=angle)))
    roads = {r["name"]: r for r in plan["roads"]}
    arms = riverfront["approaches"]["arms"]
    assert set(arms) == {"T2W", "T2E", "T5W", "T5E"}
    for code, label, en, name in [("T2", "北桥", "North", "arch"), ("T5", "南桥", "South", "south bridge")]:
        road = roads[name]
        spec = riverfront["bridges"][code]
        assert spec.get("road", name) == name, code
        levels, lanes = spec["decks"], spec["lanesPerDeck"]
        assert (levels, lanes) == (2, 4), (code, spec)
        assert 0 < spec["deckThickness"] < spec["deckRise"], (code, spec)
        # 主桥两头延伸到上层引道首断面，避免沿旧河岸裁切时留下两段空隙。
        ends = [code + side for side in "WE"]
        span = path([arms[k]["line"][0][1:3] for k in ends])
        zone(code, "bridge", label + " · 双层各 4 车道", en + " double-decker · 4 lanes per deck",
             span, True, (road["w"] + 2 * road["sw"]) * scale)
        bridge = zones[-1]
        (x, y), *_, (u, v) = bridge["lines"][0]
        deck = dict(x=(x+u)/2, y=(y+v)/2, w=math.hypot(u-x, v-y), d=bridge["width"],
                    a=math.atan2(y-v, u-x), thickness=spec["deckThickness"] * scale,
                    rise=spec["deckRise"] * scale, ground=.07 * scale, lane=spec["laneWidth"] * scale)
        bridge["arms"] = [approach(k, arms[k], deck, roads) for k in ends]
        if code == "T2":
            # 双拱的四只支座与拱肋端点同轴，桥面外侧落到板面。
            off = deck["d"]/2 - .21
            bridge["archFeet"] = [[cx + sign*off*math.sin(deck["a"]), cy + sign*off*math.cos(deck["a"])]
                                  for cx, cy in ((x, y), (u, v)) for sign in (-1, 1)]
        bridge.update(road=name, deck=deck, decks=levels, lanesPerDeck=lanes,
                      lanesPerDirection=lanes // 2, totalLanes=levels * lanes)
    landing_labels(zones, streets, blocks)
    zone("T3", "bridge", "步行与骑行桥", "Footbridge", path(plan["walkEnds"]), True, 4)
    for i in range(2):
        zone(["T4", "T4E"][i], "trail", ["西岸步道", "东岸步道"][i],
             ["West bank walk", "East bank walk"][i], path(plan["riverside"][i]).intersection(frame), True, 1.6)
    for i, idx in enumerate([2, 4]):
        line = path(plan["roads"][idx]["points"]).intersection(frame)
        zone("U" + str(i + 1), "bus", ["东西公交线", "南北公交线"][i],
             ["East-west bus", "North-south bus"][i], line, True, 1.4)
    zone("T6", "rail", "河谷城铁", "Valley rail", path(plan["rail"]).intersection(frame), True, 3.2)
    rail_details(zones[-1], blocks, streets, river)
    zones.append(dict(id="G", key="grid", cn="配电干线", en="Power grid", x=560, y=246, width=1.4,
                      lines=[points(path(line["pts"])) for line in study["grid"]["lines"]]))
    stops = [project(*row) for row in read("movement")["stops"]]
    def field(key):
        x, y, w, d, a = study["park"][key]
        return [*project(x, y), w * scale, d * scale, a]

    return dict(zones=zones, streets=streets, stops=stops, footpaths=paths,
                nodes=[project(n["x"], n["y"]) for n in study["grid"]["nodes"]],
                pitches=[field("pitch"), field("court")], precincts=precincts(blocks, streets, river))


def landscape(data):
    """One continuous, low relief for each patch of landscaping, no tree objects."""
    rng = random.Random(58)
    ways = [LineString(s).buffer(1.55) for s in data["footpaths"]]
    ways += [LineString(r["points"]).buffer(r["w"] / 2 + 1) for r in data["streets"]]
    for z in data["zones"]:
        if z["key"] in ("bridge", "rail", "trail"):
            ways += [LineString(line).buffer(z["width"] / 2 + .65) for line in z["lines"]]
            ways += [arm_outline(a).buffer(.65) for a in z.get("arms", [])]
            ways += [Point(p).buffer(1.1) for a in z.get("arms", [])
                     for group in a["supports"] for p in group["pads"]]
    preserve = sh.union_all(ways)
    results = {}
    for z in data["zones"]:
        if z["key"] != "park":
            continue
        woods = Polygon(z["lines"][0]).buffer(-.6).difference(preserve)
        large = z["id"] in ("P6", "P7")
        if large:
            # Leave an open meadow in the middle of each park.
            woods = woods.difference(Polygon(z["lines"][0]).buffer(-20))
        woods = woods.buffer(-.86).buffer(.8)
        sh.prepare(woods)
        rng_step = 2.5 if large else 2
        coords = []
        for patch in sh.get_parts(woods):
            if patch.area < 12:
                continue
            coords.extend(sh.segmentize(patch.exterior, rng_step).coords)
            x0, y0, x1, y1 = patch.bounds
            for v in range(math.ceil((y1 - y0) / rng_step)):
                for u in range(math.ceil((x1 - x0) / rng_step)):
                    site = (x0 + (u + rng.random()) * rng_step, y0 + (v + rng.random()) * rng_step)
                    if sh.contains_xy(woods, *site):
                        coords.append(site)
        triangles = sh.get_parts(sh.delaunay_triangles(sh.MultiPoint(coords)))
        triangles = triangles[sh.covers(woods, triangles)]
        nodes, faces, lookup = [], [], {}
        for tri in triangles:
            face = []
            for x, y in tri.exterior.coords[:3]:
                if (x, y) not in lookup:
                    gap = woods.boundary.distance(Point(x, y))
                    t = min(1, gap / 2.5)
                    height = .18 + t * (2.9 + math.sin(x * .49 + y * .15) +
                                        .6 * math.sin(y * .84) + rng.uniform(-.56, .56))
                    lookup[x, y] = len(nodes)
                    nodes.append([round(x, 3), round(y, 3), round(height, 3)])
                face.append(lookup[x, y])
            faces.append(face[::-1] if tri.exterior.is_ccw else face)
        results[z["id"]] = dict(vertices=nodes, faces=faces)
    return results


def verify(data):
    blocks = data["blocks"]
    zones = data["zones"]
    by_id = {item["id"]: item for item in blocks + zones}
    assert len(by_id) == len(blocks) + len(zones)
    assert len(blocks) == 348
    assert set(sites).issubset(by_id)
    assert {k["key"] for k in data["categories"]} == {b["key"] for b in by_id.values()}
    assert sum(b.get("units", 0) for b in blocks) == 600
    assert all(by_id[h["id"]]["source"] == h["index"] for h in study["homes"])
    assert [s["id"] for s in data["strips"]] == [f"L{i:02d}" for i in range(1, 26)]
    assert Counter(k for s in data["strips"] for k in s["members"]) == Counter(
        b["id"] for b in blocks if b["key"] == "R")
    assert sum(s["units"] for s in data["strips"]) == 100
    for strip in data["strips"]:
        assert all(by_id[k]["row"] == strip["id"] and
                   abs(lots[by_id[k]["source"]]["a"] - strip["a"]) < 2e-6 for k in strip["members"])
        units = sh.union_all([polygon(by_id[k]) for k in strip["members"]])
        assert polygon(strip).symmetric_difference(units).area < .01
    shapes = [polygon(b) for b in blocks]
    index = sh.STRtree(shapes)
    river = Polygon(by_id["P3"]["lines"][0])
    attached = [Polygon(z["lines"][0]) for z in zones if z["key"] in ("park", "field")]
    streets = [LineString(s["points"]).buffer(s["w"] / 2) for s in data["streets"]]
    hard = sh.union_all([river, *streets, Polygon(by_id["P2"]["lines"][0])])
    assert len(by_id["T2"]["archFeet"]) == 4
    for xy in by_id["T2"]["archFeet"]:
        assert frame.covers(Point(xy)) and abs(xy[0]-420) > 1 and Point(xy).distance(hard) > .75, xy
    occupied = sh.union_all([hard, *attached])
    for code in ("T2", "T5"):
        bridge = by_id[code]
        for end, arm in zip(bridge["lines"][0], bridge["arms"], strict=True):
            assert end == arm["sections"][0][:2], arm["id"]
            outline = arm_outline(arm)
            feet = [Point(p).buffer(.55) for group in arm["supports"] for p in group["pads"]]
            assert outline.is_valid and frame.covers(outline), (arm["id"], outline.bounds)
            assert feet and all(frame.covers(p) and not p.intersects(hard) for p in feet), arm["id"]
            occupied = sh.union_all([occupied, outline, *feet])
    assert {z["id"] for z in zones if z["key"] == "farm"} == {"F1", "F2"}
    for code in ("F1", "F2"):
        farm = Polygon(by_id[code]["lines"][0])
        assert frame.covers(farm) and farm.bounds[3] < project(0, 0)[1], (code, farm.bounds)
        assert farm.intersection(occupied).area < .01, (code, "farm overlaps occupied land")
        occupied = occupied.union(farm)
    sh.prepare(occupied)
    conflicts = []
    for i, shape in enumerate(shapes):
        part = blocks[i]
        key = part["id"]
        if not frame.contains(shape) or shape.bounds[0] - 1 < 420 < shape.bounds[2] + 1:
            conflicts.append((key, "board edge or seam", shape.bounds))
        if occupied.intersects(shape):
            conflicts.append((key, "street, green space or river"))
        for j in index.query(shape.buffer(.45), predicate="intersects"):
            if j <= i:
                continue
            same_row = part.get("row") and part["row"] == blocks[j].get("row")
            if not same_row or shape.intersection(shapes[j]).area > .005:
                conflicts.append((key, blocks[j]["id"], round(shape.distance(shapes[j]), 2)))
    print(len(blocks), "addresses", Counter(block["key"] for block in blocks))
    print("Green areas (cm2)", [(z["id"], round(Polygon(z["lines"][0]).area / 100))
                              for z in zones if z["key"] in ("park", "field")])
    assert not conflicts, conflicts


def rounded(v):
    if isinstance(v, float):
        return round(v, 6)
    if isinstance(v, dict):
        return {k: rounded(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [rounded(x) for x in v]
    return v


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    blocks = buildings()
    data = rounded(dict(categories=legend(), blocks=blocks, strips=cut_strips(blocks), **infrastructure(blocks)))
    verify(data)
    (OUT / "relief.json").write_text(json.dumps(landscape(data), separators=(",", ":")))
    (OUT / "callouts.json").write_text(json.dumps(rounded(callouts(data)), separators=(",", ":")))
    (OUT / "layout.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
