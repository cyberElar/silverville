"""Transfer the Live plan to two portrait A2 panels. All board coordinates are mm
from the upper left. The stored heading is counterclockwise from the right.
"""
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / "tmp/live"
OUT = TMP / "board"
sys.path.insert(0, str(ROOT / "tmp/live-py"))

import shapely as sh
from shapely.geometry import LineString, Polygon, Point, box


def read(name):
    return json.loads((TMP / f"{name}.json").read_text(encoding="utf-8"))


plan = read("plan")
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
    group("商业与产业", "B2", "办公楼", "Offices", "646ad5", "按高度分批切块，较高的商务楼集中在银溪站周边。", "办公园区 写字楼 商务 天际线 高楼 towers office park skyscrapers")
    group("商业与产业", "B1", "商业区", "Shopping", "d98a09", "社区商场用一块大积木，街边店铺用小块，沿道路放置。", "商店 市集 商场 shops market shopping district retail")
    group("商业与产业", "H", "酒店", "Hotels", "b88362", "沿主路和车站附近放置，窄面与底图对应。", "旅馆 宾馆")
    group("商业与产业", "B3", "工业区", "Industry", "657182", "厂房放在东北角，和沼气、热电联产设施分别标记。", "工厂 厂房 industrial factory")
    group("能源与电网", "E1", "风电", "Wind", "21bbda", "在底座上插一根 25 mm 的纸棒，顶端贴一片三叶风轮剪影。", "风力 风能 风车 turbine power")
    group("能源与电网", "E2", "光伏", "Solar PV", "234790", "深蓝色薄片画白色细格，表示太阳能电池阵列。", "太阳能 光电 solar panels")
    group("能源与电网", "E3", "沼气", "Biogas", "889e29", "用一个矮圆柱代替发酵罐，直径与底图短边相同。", "生物质 生物能 发酵 biomass digester")
    group("能源与电网", "E4", "天然气", "Gas CHP", "a76140", "与沼气罐分开，侧面标明热电联产。", "燃气 热电联产 natural gas combined heat power")
    group("能源与电网", "G1", "变电站", "Substation", "c15c16", "四种能源在此接入配电干线，沿街过桥。", "电力 transformer")
    group("交通", "T1", "银溪站", "Rail station", "265e75", "车站长边沿东西向铁轨放置。铁路线可直接使用底图。", "火车站 地铁站 城铁 railway train transit")
    group("绿地与河流", "park", "公园与绿带", "Green spaces", "78b75d", "两侧河岸各铺一条绿带，河心岛和两座公园各用一整片。", "park parks green space 河心岛 绿化 自然 滨河 堤岸 植被 生态 woodland island riverside banks")
    group("绿地与河流", "field", "社区球场", "Ball fields", "328d64", "整片绿色卡纸上画足球场和篮球半场，球门用白笔画。", "足球 篮球 运动场 sports pitch basketball")
    group("绿地与河流", "river", "银溪", "Silver Creek", "54b9df", "蓝色水系沿河谷向图下方流，保留中央河心岛。", "河流 河道 水源 natural water river flow")
    group("交通线路", "bridge", "跨河桥梁", "Bridges", "ae8254", "北桥通公交，中央步行桥接河心岛，南桥连通住宅区。用底图或薄卡纸。", "步行桥 人行桥 公交桥 南桥 crossing footbridge")
    group("交通线路", "trail", "滨河步道", "River walks", "43845c", "沿两岸画出步行与骑行路线，接入河心岛。", "绿道 散步 自行车 path trail cycling")
    group("交通线路", "bus", "公交", "Bus routes", "00786e", "两条主线各设 5 对站点。实心环标记站牌位置。", "巴士 公共交通 车站 stops transit")
    group("交通线路", "rail", "城铁", "Railway", "41586d", "保留一条跨河轨道线，经过银溪站。", "铁路 火车 train")
    group("能源与电网", "grid", "配电线", "Power grid", "e47619", "橙色虚线示意电源、变电站和用电区的连接。供电容量需另行核算。", "电网 供电 电线 electricity distribution")
    return categories


def buildings():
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
            rows[lot["a"], lot["w"], lot["d"]].append(index)
            continue
        code = home["id"]
        size = (13, 10, 25) if code.startswith("A") else (4, 5, 5)
        place(code, code[0], (lot["x"], lot["y"]), lot["a"], size, source=index, units=home["units"])

    for i, ((angle, _, _), members) in enumerate(rows.items(), 1):
        centre = [sum(lots[j][k] for j in members) / len(members) for k in ("x", "y")]
        for n, j in enumerate(sorted(members)):
            offset = (n - (len(members) - 1) / 2) * 3 / scale
            point = centre[0] + offset * math.cos(angle), centre[1] + offset * math.sin(angle)
            place(homes[j]["id"], "R", point, angle, (3, 5, 6), source=j, units=1, row=f"L{i:02d}")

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
        ("E3", 7, 11, 11, 8), ("E4", 7, 19, 12, 15), ("B3", 7, 22, 12, 10),
        ("T1", None, 60, 14, 10),
    ]
    for code, index, w, d, h in specs:
        site = sites[code]
        a = lots[index]["a"] if index is not None else 0
        place(code, "S" if code[0] == "S" else code, (site["x"], site["y"]), a, (w, d, h),
              cn=site["cn"], en=site["en"])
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
        if zone["width"]:
            routes += [LineString(coords).buffer(zone["width"]/2) for coords in zone["lines"]]
    roads = sh.union_all(routes)
    sh.prepare(roads)
    sh.prepare(prohibited)
    seam = box(417, 0, 423, 594)
    placed = []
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

    # Fit large, single-piece parks inside the old street boundaries.
    barriers = [LineString(r["points"]).buffer(r["w"] / 2 + 1.5) for r in streets]
    barriers += [polygon(b).buffer(2) for b in blocks]
    barriers += [path(plan["rail"]).buffer(4), river]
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
    for code, label, en, index in [("T2", "北侧公交桥", "Bus bridge", 2), ("T5", "南桥", "South bridge", 3)]:
        road = plan["roads"][index]
        zone(code, "bridge", label, en, path(road["points"]).intersection(river.buffer(2)), True, 8)
    zone("T3", "bridge", "步行与骑行桥", "Footbridge", path(plan["walkEnds"]), True, 4)
    for i in range(2):
        zone(["T4", "T4E"][i], "trail", ["西岸步道", "东岸步道"][i],
             ["West bank walk", "East bank walk"][i], path(plan["riverside"][i]).intersection(frame), True, 1.6)
    for i, idx in enumerate([2, 4]):
        line = path(plan["roads"][idx]["points"]).intersection(frame)
        zone("U" + str(i + 1), "bus", ["东西公交线", "南北公交线"][i],
             ["East-west bus", "North-south bus"][i], line, True, 1.4)
    zone("T6", "rail", "河谷城铁", "Valley rail", path(plan["rail"]).intersection(frame), True, 3.2)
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
    assert set(sites).issubset(by_id)
    assert {k["key"] for k in data["categories"]} == {b["key"] for b in by_id.values()}
    assert sum(b.get("units", 0) for b in blocks) == 600
    assert all(by_id[h["id"]]["source"] == h["index"] for h in study["homes"])
    assert len(data["strips"]) == 24
    assert sum(s["units"] for s in data["strips"]) == 100
    for strip in data["strips"]:
        units = sh.union_all([polygon(by_id[k]) for k in strip["members"]])
        assert polygon(strip).symmetric_difference(units).area < .01
    shapes = [polygon(b) for b in blocks]
    index = sh.STRtree(shapes)
    river = Polygon(by_id["P3"]["lines"][0])
    attached = [Polygon(z["lines"][0]) for z in zones if z["key"] in ("park", "field")]
    streets = [LineString(s["points"]).buffer(s["w"] / 2) for s in data["streets"]]
    occupied = sh.union_all([river, *attached, *streets])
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
