"""Draw the same north-up artwork on a board texture and full-size transfer sheets.
Usage from project root: python live/board/paper.py (ReportLab, Poppler).
"""
import json
import math
import subprocess
from collections import Counter
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

root = Path(__file__).resolve().parents[2]
tmp = root / "tmp/live/board"
dest = root / "output/pdf"
dest.mkdir(parents=True, exist_ok=True)


def use_layout(layout):
    """Select the source for drawing, including standalone hand-building kits."""
    global data, categories, zones
    data = layout
    categories = {c["key"]: c for c in data["categories"]}
    zones = {z["id"]: z for z in data["zones"]}


ink = "#173b3c"
jade = "#006957"
sub = "#4b6563"
white = "#ffffff"
for name, font in [("cn", "msyh.ttc"), ("bold", "msyhbd.ttc"), ("en", "arial.ttf"), ("num", "arialbd.ttf")]:
    pdfmetrics.registerFont(TTFont(name, "C:/Windows/Fonts/" + font, subfontIndex=0))


class Sheet:
    def __init__(self, file, width, height, title):
        self.width, self.height = width, height
        self.c = canvas.Canvas(str(file), pagesize=(width * mm, height * mm), pageCompression=1, invariant=True)
        self.c.setTitle("Silverville / " + title)
        self.c.setAuthor("Silverville / AP Environmental Science")

    def begin(self):
        self.c.translate(0, self.height * mm)
        self.c.scale(mm, -mm)
        self.c.setLineJoin(1)
        self.c.setLineCap(1)

    def paint(self, path, fill, stroke, weight):
        if fill:
            self.c.setFillColor(HexColor(fill))
        if stroke:
            self.c.setStrokeColor(HexColor(stroke))
            self.c.setLineWidth(weight)
        self.c.drawPath(path, fill=int(bool(fill)), stroke=int(bool(stroke)))

    def path(self, pts):
        p = self.c.beginPath()
        p.moveTo(*pts[0])
        for pt in pts[1:]:
            p.lineTo(*pt)
        return p

    def line(self, pts, color, weight, dash=None):
        if dash:
            self.c.setDash(dash)
        self.paint(self.path(pts), None, color, weight)
        if dash:
            self.c.setDash([])

    def polygon(self, pts, fill, stroke=None, weight=.2):
        p = self.path(pts)
        p.close()
        self.paint(p, fill, stroke, weight)

    def rect(self, x, y, w, h, fill, stroke=None, weight=.2, r=0):
        p = self.c.beginPath()
        p.roundRect(x, y, w, h, r)
        self.paint(p, fill, stroke, weight)

    def dot(self, x, y, r, fill, stroke=None, weight=.2):
        p = self.c.beginPath()
        p.circle(x, y, r)
        self.paint(p, fill, stroke, weight)

    def text(self, x, y, value, size=3, font="cn", color=ink, align="left"):
        self.c.saveState()
        self.c.translate(x, y)
        self.c.scale(1, -1)
        self.c.setFont(font, size)
        self.c.setFillColor(HexColor(color))
        method = {"left": self.c.drawString, "right": self.c.drawRightString, "center": self.c.drawCentredString}
        method[align](0, 0, str(value))
        self.c.restoreState()

    def scale_bar(self, x, y):
        self.line([(x, y), (x + 50, y)], ink, .25)
        for i in range(5):
            self.rect(x + i * 10, y, 10, 1.5, ink if i % 2 == 0 else white, ink, .2)
        for label, offset in [("0", 0), ("50 mm", 50)]:
            self.text(x + offset, y - 1.5, label, 2.7, "num", ink, "right" if offset else "left")


def ball_fields(p):
    for i, (x, y, w, d, a) in enumerate(data["pitches"]):
        p.c.saveState()
        p.c.translate(x, y)
        p.c.rotate(-math.degrees(a))
        p.rect(-w / 2, -d / 2, w, d, "#c8734a" if i else "#39885a", white, .44)
        if not i:
            p.line([(0, -d / 2), (0, d / 2)], white, .32)
            p.dot(0, 0, 2.1, None, white, .26)
            for s in (-1, 1):
                p.rect(s * w / 2 - (3 if s == 1 else 0), -3.3, 3, 6.6, None, white, .3)
        else:
            p.dot(1.6, 0, 1.6, None, white, .3)
            p.rect(1.6, -1.6, 2.3, 3.2, None, white, .3)
        p.c.restoreState()


def stop_line(p, z, color, width, dash=None):
    for line in z["lines"]:
        p.line(line, color, width, dash)


def networks(p):
    for color, width in [(white, 2.1), ("#00786e", 1.4)]:
        for code in ("U1", "U2"):
            stop_line(p, zones[code], color, width)
    for x, y in data["stops"]:
        p.dot(x, y, 1.45, white, "#00786e", .7)
    stop_line(p, zones["G"], "#fff5df", 1.48)
    stop_line(p, zones["G"], "#d6540d", .96, [2, 1.3])
    for x, y in data["nodes"]:
        p.dot(x, y, 1.64, "#d6540d", white, .38)


def ground(p, finish=False, printed=False):
    p.c.saveState()
    clip = p.c.beginPath()
    clip.rect(14, 12, 812, 570)
    p.c.clipPath(clip, stroke=0)
    p.rect(14, 12, 812, 570, "#dae1c5" if finish else "#f3f1e8")
    tints = (["#b4cd95", "#c5bdaa", "#bfd5a4", "#d8d3c7"] if finish else
             ["#efdeca", "#dddccf", "#d9e5f1", "#dfdfda"])
    for name, color in zip(["home", "works", "education", "centre"], tints):
        for outline in data["precincts"][name]:
            p.polygon(outline, color)
    for code in ("P4", "P5", "P6", "P7", "P3", "P1", "P2"):
        zone = zones[code]
        border, fill = ("#6ba064", "#a1cf81") if not finish else ("#588353", "#83af65")
        if code == "P3":
            border, fill = ("#3b9abd", "#73c8e4") if not finish else ("#287e94", "#51aec4")
        if code == "P2":
            fill = "#7bb76d"
        p.polygon(zone["lines"][0], fill, border, .48)
        if code in ("P6", "P7", "P1", "P3"):
            # Cut-paper contours are printed on the same continuous piece.
            p.c.saveState()
            p.c.clipPath(p.path(zone["lines"][0]), stroke=0)
            if code == "P3":
                for i, tint in enumerate((["#52adcd", "#91d5ea"] if not finish else ["#388da6", "#6fc5cb"])):
                    p.line(zone["lines"][0], tint, [10, 4][i])
                for x, y in [(416, 39), (469, 148), (443, 291), (377, 441), (407, 542)]:
                    p.line([(x, y), (x, y + 9)], white, 1.1)
                    p.line([(x - 3, y + 6), (x, y + 10), (x + 3, y + 6)], white, 1.1)
            else:
                for w, tint in [(23, "#acd889"), (13, "#bce298"), (4, "#a1cb7e")]:
                    p.line(zone["lines"][0], tint if not finish else {23: "#8cb869", 13: "#a0c779", 4: "#709c54"}[w], w)
            p.c.restoreState()
    for code in ("T4", "T4E"):
        stop_line(p, zones[code], "#629254", 2.5)
        stop_line(p, zones[code], "#fffae1", 1.75)
    for walk in data["footpaths"]:
        p.line(walk, "#fffbe2", 2)
    ball_fields(p)
    roads = data["streets"]
    for street in roads:
        p.line(street["points"], "#f8f8f2" if finish else white, street["w"] + 2.2)
    for street in roads:
        major = street["index"] < 10
        tint = ("#606c70" if major else "#849190") if finish else ("#9ca9ab" if major else "#c3cbca")
        p.line(street["points"], tint, street["w"])
    for street in roads:
        if street["index"] < 10:
            p.line(street["points"], "#fffcef", .45, [2.6, 2.1])
    for code in ("T2", "T5", "T3"):
        z = zones[code]
        foot = code == "T3"
        stop_line(p, z, "#957653" if foot else "#6e7982", z["width"] + 1.2)
        stop_line(p, z, "#eec187" if foot else "#fffae8", z["width"])
        if not foot:
            stop_line(p, z, "#829092", z["width"] - 2)
            stop_line(p, z, "#fff5d8", .45, [2.6, 2.1])
    stop_line(p, zones["T6"], "#f8f6eb", 5)
    stop_line(p, zones["T6"], "#4c6068", 3.25)
    stop_line(p, zones["T6"], "#f4f1e8", 1.5, [2.1, 1.75])
    if printed:
        networks(p)
    p.c.restoreState()
    p.rect(14, 12, 812, 570, None, "#bdc8bf", .23)
    for x in range(20, 825, 10):
        y = 9.6 if x % 50 == 0 else 10.8
        p.line([(x, 12), (x, y)], sub, .2)
        p.line([(x, 582), (x, 594-y)], sub, .2)
    for x in (14, 826):
        for y in range(20, 582, 10):
            dx = (3 if y % 50 == 0 else 1.4) * (-1 if x == 14 else 1)
            p.line([(x, y), (x + dx, y)], sub, .2)
    if not printed:
        p.text(19, 8.4, "Silverville", 5, "num")
        p.text(820, 8.4, "840 × 594 mm", 3.8, "num", sub, "right")


def footprints(p, left, pins=None, blocks=None):
    if pins is None:
        pins = json.loads((tmp / "callouts.json").read_text())
    for pin in pins:
        u, v = pin["x"], pin["y"]
        if (u < 420) != left:
            continue
        width, height = pin["w"], pin["h"]
        p.line([pin["start"], (u, v)], white, .9)
        p.line([pin["start"], (u, v)], ink, .32)
        p.rect(u - width / 2, v - height / 2, width, height, white, ink, .2, .85)
        size = 2.36 if pin["key"] == "R" else 3.05
        p.text(u, v + size * .35, pin["id"], size, "num", ink, "center")
    for b in data["blocks"] if blocks is None else blocks:
        if (b["x"] < 420) != left:
            continue
        p.c.saveState()
        p.c.translate(b["x"], b["y"])
        angle = (-math.degrees(b["a"]) + 90) % 180 - 90
        p.c.rotate(angle)
        w, d = b["w"], b["d"]
        fill = categories[b["key"]]["color"]
        edge = "#245d62" if b["key"] == "R" else "#263d3e"
        p.rect(-w/2, -d/2, w, d, fill, edge, .14)
        if w < d:
            p.c.rotate(-90 if angle > 0 else 90)
        color = ink if b["key"] in {"A", "D", "R", "E1", "C4"} else white
        mini = b["key"] in ("D", "R")
        size = 1.75 if mini else min(min(w, d) * .45, 4.4)
        p.text(0, size * .35, b["id"], size, "num", color, "center")
        p.c.restoreState()


def panels():
    p = Sheet(dest / "Silverville-A2.pdf", 420, 594, "A2 transfer sheets / 100%")
    for left in (True, False):
        p.begin()
        xcut = 414 if left else 6
        # Leave six unprinted millimetres on the INNER edge of each sheet.
        # Trimming these margins and centring restores the full 840 mm width.
        p.c.saveState()
        clip = p.c.beginPath()
        clip.rect(0 if left else 6, 0, 414, 594)
        p.c.clipPath(clip, stroke=0)
        p.c.translate(-6 if left else -414, 0)
        ground(p, printed=True)
        footprints(p, left)
        p.c.restoreState()
        p.line([(xcut, 8), (xcut, 586)], "#788c89", .16, [2, 2])
        offset = 10 if left else 15
        p.text(offset, 9.1, "Silverville", 4.1, "num")
        p.text(offset + 29, 9, "左板    /    West" if left else "右板    /    East", 3.4, "bold")
        p.text(offset + 70, 9, "A2   420 × 594 mm      100%   实际大小", 3.2, "cn", sub)
        p.text(400, 9, "右边裁去 6 mm，沿虚线拼接" if left else "左边裁去 6 mm，沿虚线拼接",
               3.2, "bold", jade, "right")
        p.rect(offset - 1, 582.5, 74, 7, white)
        p.scale_bar(offset + 1, 586.5)
        for i, (label, color) in enumerate([("公交", "#00786e"), ("配电", "#d6540d"), ("城铁", "#4c6068")]):
            x = offset + 85 + i * 32
            p.line([(x, 587), (x+9, 587)], color, 1.2, [2, 1.5] if i == 1 else None)
            p.text(x+12, 587.9, label, 3.2, "cn", ink)
        p.text(240, 587.7, "↑  风向 / Wind       ↓  水流 / Flow", 3.3, "bold", jade)
        p.text(402, 587.7, "北在上     1 : 1800", 3.2, "cn", sub, "right")
        p.c.showPage()
    p.c.save()


def key_sheet():
    p = Sheet(dest / "Silverville-Key.pdf", 210, 297, "A4 / Colour key and cut list")
    p.begin()
    p.text(11, 20, "Silverville", 10, "num")
    p.text(199, 19, "双 A2 搭建图例", 5.5, "bold", jade, "right")
    p.text(11, 29, "住宅共 600 户，公寓 6 栋 × 50 套，独栋 200 户，联排 100 户。", 3.6)
    p.line([(11, 34), (199, 34)], jade, .6)
    for x, label in [(11, "颜色与编号"), (43, "类别"), (105, "左板"), (119, "右板"), (133, "宽 × 深 × 高 (mm)   /   数量")]:
        p.text(x, 41, label, 3.3, "bold", sub)
    y = 48
    for cat in data["categories"]:
        key = cat["key"]
        parts = [b for b in data["blocks"] if b["key"] == key]
        if not parts:
            continue
        names = {"S": "S1–S3", "D": "D", "R": "R", "B2": "B2 / O", "B1": "B1 / M", "H": "H", "A": "A01–06"}
        sizes = Counter((b["w"], b["d"], b["h"]) for b in parts)
        labels = ["%d × %d × %d" % dims + ("   /   %d" % count if count > 1 else "")
                  for dims, count in sorted(sizes.items())]
        p.rect(11, y - 3.4, 5, 4.2, cat["color"], r=.55)
        p.text(19, y, names.get(key, key), 3.35, "num")
        p.text(43, y, cat["cn"], 3.5, "bold")
        p.text(62, y, cat["en"], 3.5, "en", sub)
        for x, left in [(109, True), (123, False)]:
            count = sum((b["x"] < 420) == left for b in parts)
            p.text(x, y, str(count) if count else "–", 3.5, "num", ink, "center")
        for i, label in enumerate(labels):
            p.text(133 + (i % 2) * 34, y + (i // 2) * 5.2, label, 3.16, "en")
        y += 5.2 * ((len(labels) - 1) // 2)
        p.line([(11, y+2.5), (199, y+2.5)], "#d9e2db", .24)
        y += 7.65
    y += 4
    p.text(11, y, "分批下料", 4.2, "bold", jade)
    lengths = Counter(Counter(b["row"] for b in data["blocks"] if "row" in b).values())
    pieces = "，".join(f"{n*3} mm × {count} 段" for n, count in sorted(lengths.items(), reverse=True))
    notes = [
        "独栋可用 4 × 5 mm 泡沫条，每隔 5 mm 切一块。公寓每栋画 10 层，每层 5 套。",
        "联排用 5 × 6 mm 泡沫条，每隔 3 mm 划分户线。先按以下长度切成 24 段。",
        pieces + "。按网页清单中的排号摆放。",
        "学校按 S1 小学、S2 初中、S3 高中排列，尺寸按编号顺序读取。监狱 C3 在市政厅南侧。",
        "风电可用 12 × 8 mm 底座和 25 mm 高的纸风机。沼气罐用直径 11 mm 的圆柱。高度为建议值。",
    ]
    for line in notes:
        y += 6.2
        p.text(11, y, line, 3.42)
    y += 10.5
    p.text(11, y, "底板与绿地", 4.2, "bold", jade)
    for line in [
        "两张 A2 竖放并排。单面按实际大小打印，量准底图上的 50 mm 标尺。只裁纸张拼接侧的 6 mm。",
        "沿中缝拼合，左右外侧各留 6 mm。底板保留 840 × 594 mm。网页坐标从整板左上角量起。",
        "两岸、河心岛、西北公园、东北缓冲带各铺一片绿色材料。球场、道路、站点和配电线直接用底图。",
        "银溪向南流，风向北。中央步行桥连接河心公园，东岸高中旁有足球场和篮球半场。",
    ]:
        y += 6.2
        p.text(11, y, line, 3.42)
    assert y < 281, y
    p.line([(11, 283), (199, 283)], jade, .4)
    p.text(11, 289, "Powerville    /    AP Environmental Science", 3, "en", sub)
    p.text(199, 289, "底图比例 1 : 1800     建筑按手工尺寸简化", 3, "cn", sub, "right")
    p.c.showPage()
    flags_and_strips(p)
    p.c.save()


def flags_and_strips(p):
    p.begin()
    p.text(11, 17, "Silverville", 7.5, "num")
    p.text(199, 16, "可剪标牌与联排切割尺", 4.8, "bold", jade, "right")
    p.text(11, 25, "沿灰框剪开，贴在楼旁或用牙签做标牌。公寓编号 A01–A06 对应底图和网页。", 3.4)
    labels = [(f"A{i:02d}", "A", "Apartments", "公寓楼  /  50 套") for i in range(1, 7)]
    labels += [
        ("D", "D", "Single-family", "独栋住宅  /  共 200 户"),
        ("R", "R", "Townhomes", "联排住宅  /  共 100 户"),
        ("S1", "S", "Elementary school", "小学"), ("S2", "S", "Middle school", "初中"),
        ("S3", "S", "High school", "高中"), ("C4", "C4", "Hospital", "综合医院"),
        ("C1", "C1", "City hall", "市政厅"), ("C2", "C2", "Courthouse", "法院"),
        ("C3", "C3", "Jail", "监狱"), ("H", "H", "Hotels", "酒店"),
        ("B1", "B1", "Shopping district", "社区商场与市集"), ("B2", "B2", "Office park", "办公园区"),
        ("B3", "B3", "Industry", "工业区"), ("G1", "G1", "Substation", "变电站"),
        ("E1", "E1", "Wind power", "风力发电"), ("E2", "E2", "Solar PV", "太阳能光伏"),
        ("E3", "E3", "Biogas", "生物质沼气"), ("E4", "E4", "Natural gas CHP", "天然气热电联产"),
        ("P1", "park", "Island park", "河心自然公园"), ("P2", "field", "Ball fields", "社区球场"),
        ("P3", "river", "Silver Creek", "银溪  /  水流向南"), ("P6", "park", "Woodland park", "西北林地公园"),
        ("P4", "park", "West greenway", "西岸绿带"), ("P5", "park", "East greenway", "东岸绿带"),
        ("P7", "park", "Green buffer", "工业缓冲绿地"), ("U", "bus", "Bus routes", "公交  /  10 对站点"),
        ("T1", "T1", "Rail station", "银溪站"), ("T2", "bridge", "Bus bridge", "北侧公交桥"),
        ("T3", "bridge", "Footbridge", "步行与骑行桥"), ("T4", "trail", "Riverside walks", "两岸步道"),
    ]
    for i, (code, key, en, cn) in enumerate(labels):
        x, y = 11 + (i % 4) * 47.3, 30 + (i // 4) * 13.6
        p.rect(x, y, 46, 12.4, white, "#a5bcb6", .16)
        p.rect(x + 1.3, y + 1.3, 9.5, 3.2, categories[key]["color"])
        p.text(x + 6, y + 9.7, code, 3.6, "num", ink, "center")
        p.text(x + 12, y + 5.3, en, 3.35, "num")
        p.text(x + 12, y + 9.8, cn, 2.8, "cn", sub)
        assert pdfmetrics.stringWidth(en, "num", 3.35) < 33.6
    p.text(11, 163, "联排  /  24 段，100 户", 4.4, "bold", jade)
    p.text(11, 170, "绿色框为实际底面。材料高 6 mm，深 5 mm，按框长整段切下。白线每隔 3 mm 标出一户。", 3.35)
    p.text(11, 176, "小格数字是 R 编号的末三位。照底图编号对齐两端，网页可搜 L01 等排号。", 3.35)
    for i, strip in enumerate(data["strips"]):
        x, y = 11 + 63 * (i // 8), 183 + 11.3 * (i % 8)
        p.text(x, y + 3.7, strip["id"], 3.5, "num")
        p.text(x + 10, y + 3.7, "左" if strip["x"] < 420 else "右", 3, "cn", sub)
        p.text(x + 16, y + 3.7, str(strip["w"]) + " mm", 3.2, "num")
        p.rect(x + 30, y, strip["w"], strip["d"], categories["R"]["color"])
        for j, code in enumerate(strip["members"]):
            u = x + 30 + 3 * j
            if j:
                p.line([(u, y), (u, y+5)], white, .17)
            p.c.saveState()
            p.c.translate(u + 1.5, y + 2.5)
            p.c.rotate(-90)
            p.text(0, .66, code[1:], 1.96, "num", "#0a322b", "center")
            p.c.restoreState()
        p.text(x + 48, y + 3.7, str(strip["units"]) + " 户", 3.1, "cn", sub)
        p.line([(x, y + 7.9), (x + 58, y + 7.9)], "#d8e4df", .18)
    p.scale_bar(11, 284)
    p.text(199, 286, "A4 单面打印，选择 100% 实际大小，量准 50 mm 标尺后下料。", 3.3, "bold", jade, "right")
    p.c.showPage()


def texture(name, finish=False):
    file = tmp / (name + ".pdf")
    p = Sheet(file, 840, 594, name)
    p.begin()
    ground(p, finish)
    p.c.showPage()
    p.c.save()
    raster(file, tmp / name, 4032)


def raster(file, prefix, width):
    subprocess.run(["pdftoppm", "-singlefile", "-scale-to-x", str(width), "-scale-to-y", "-1",
                    "-png", str(file), str(prefix)], check=True)


if __name__ == "__main__":
    use_layout(json.loads((tmp / "layout.json").read_text(encoding="utf-8")))
    panels()
    key_sheet()
    texture("build")
    texture("finish", True)
    raster(dest / "Silverville-Key.pdf", tmp / "key", 1440)
