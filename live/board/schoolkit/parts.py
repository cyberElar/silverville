"""School kit. All dimensions are in mm. Source coordinates are the published A2 map."""
import csv
import json
import math
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import shapely as sh

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output"
TEMP = ROOT / "tmp/scratch/school-kit"
MAP = ROOT / "Silverville-A2.html"
SIZES = {"S": .60, "A2": 1.0}
SIZE_NAME = {"S": "S  小板", "A2": "A2  大板"}


def master_bytes():
    # A full layout rebuild can supply its new layout before publishing the HTML.
    if "SILVERVILLE_KIT_LAYOUT" in os.environ:
        return Path(os.environ["SILVERVILLE_KIT_LAYOUT"]).read_bytes().strip()
    match = re.search(rb'<script id="data"[^>]*>([^<]*)</script>', MAP.read_bytes())
    if not match:
        raise ValueError("Missing offline layout in Silverville-A2.html")
    return match.group(1).replace(b'\\u003c',b'<').strip()


def released():
    # The hand kit can be rebuilt in a fresh clone without Blender or its scratch data.
    data = json.loads(master_bytes())
    if data.get("revision") == "phase1-1200":
        raise ValueError("旧版纸样只适用旧坐标。首期请运行 python -B live/board/phase1/build.py")
    # E1/3/4 are diagram symbols. E2 is a magnified roof sample, not a generation site.
    labels = {"E1": ("风能", "Wind"), "E2": ("屋顶光伏", "Solar PV"),
              "E3": ("核能", "Nuclear"), "E4": ("天然气", "Natural gas")}
    for entry in data["categories"] + data["blocks"]:
        if entry["key"] in labels:
            entry["cn"], entry["en"] = labels[entry["key"]]
            entry.pop("hint", None)
            entry.pop("aliases", None)
    grid = next(z for z in data["zones"] if z["id"] == "G")
    pv = next(b for b in data["blocks"] if b["id"] == "E2")
    # The original diagram has a separate PV-to-G1 line. In this version PV
    # serves the host roof. Identify the source by geometry, not list index.
    lines = [ln for ln in grid["lines"] if math.dist(ln[0], (pv["x"], pv["y"])) > .1]
    assert len(lines) == len(grid["lines"]) - 1
    grid["lines"] = lines
    return data


DATA = released()
CAT = {c["key"]: c for c in DATA["categories"]}
ZONES = {z["id"]: z for z in DATA["zones"]}
BLOCK = {b["id"]: b for b in DATA["blocks"]}
ROWS = {b["id"]: b for b in DATA["strips"]}
PARTS = {i: b for i, b in BLOCK.items() if b["key"] != "R"} | ROWS
LEFT_ROWS = {i for i in ROWS if int(i[1:]) <= 12}


def side(b):
    return "左" if b["x"] < 420 else "右"


def maker(b):
    if b["key"] == "R":
        return "甲" if b["id"] in LEFT_ROWS else "乙"
    return "甲" if side(b) == "左" else "乙"


def fmt(x):
    return f"{x:.4f}".rstrip("0").rstrip(".")


def dims(values, s=1):
    return " × ".join(fmt(x*s) for x in values)


def title(b):
    i = b["id"]
    if i.startswith("O"):
        return "办公楼"
    if i.startswith("M"):
        return "街铺"
    if b["key"] == "R":
        return f"联排 {b['units']} 户"
    return b.get("cn", CAT[b["key"]]["cn"])


def shape(b):
    """A style is independent of how many addresses share its roof."""
    code, key = b["id"], b["key"]
    if key == "D":
        return "D_gable" if int(code[1:]) % 2 else "D_hip"
    if key == "R":
        kind = "gable" if int(code[1:]) % 2 else "shed"
        return f"R{b['units']}_{kind}"
    if key == "A":
        return "A_apartment"
    if code[0] in "OH":
        return ("O_office_" if key == "B2" else "H_hotel_") + str(b["h"])
    if code[0] == "M":
        return "M_shop"
    return code + "_" + {
        "B1": "market", "B2": "business", "B3": "factory", "T1": "station",
        "E1": "wind", "E2": "solar", "E3": "nuclear", "E4": "gas", "G1": "grid",
        "S1": "elementary", "S2": "middle", "S3": "high_pv", "C1": "hall",
        "C2": "court", "C3": "jail", "C4": "hospital"
    }[code]


GROUPS = defaultdict(list)
for code, part in sorted(PARTS.items()):
    GROUPS[shape(part)].append(code)


def polygon(b):
    a = b["a"]
    c, sn = math.cos(a), math.sin(a)
    return sh.Polygon([(b["x"] + c*u - sn*v, b["y"] - sn*u - c*v)
                       for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                       for u, v in [(i*b["w"]/2, j*b["d"]/2)]])


def footprint(code):
    return polygon(PARTS[code])


@dataclass(frozen=True)
class Stack:
    count: int
    width: float
    depth: float
    axis: str
    height: float
    note: str


def cut(b):
    """Cut flat faces in batches, then laminate along the cheapest useful axis."""
    w, d, h = (b[k] for k in "wdh")
    code = b["id"]
    if b["key"] in ("D", "R"):
        return Stack(0, w, 5, "方条", 5, "每段按户数等分" if code[0] == "L" else "切一块")
    if code == "E1":
        return Stack(1, w, d, "底座", 25, "底座上粘折脚纸风机")
    if code == "E2":
        return Stack(0, w, d, "卡纸", 2, "光伏样片，另画在 S3 屋顶")
    if code == "B2":
        return Stack(6, d, h, "沿宽", h, "沿宽度并排粘合")
    if d == 10 or code.startswith("H"):
        # Only H has width 10 instead of depth 10.
        if code.startswith("H"):
            return Stack(2, d, h, "沿宽", h, "两片竖粘")
        return Stack(2, w, h, "沿深", h, "两片竖粘")
    n = max(1, math.floor(h/5 + .5))
    return Stack(n, w, d, "叠高", 5*n, "按底面叠粘")


def stack_groups():
    batches = defaultdict(list)
    for i,b in sorted(PARTS.items()):
        st = cut(b)
        if st.count:
            batches[st].append(i)
    return batches


def face_area():
    return sum(st.count * st.width * st.depth * len(items)
               for st, items in stack_groups().items())


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for row in rows:
            assert len(row) == len(header), row
            w.writerow(row)


def position_csv(folder, s):
    lines, links = [], []
    for i, b in sorted(PARTS.items()):
        st, style = cut(b), shape(b)
        ids = b.get("members", [i])
        angle = round((math.degrees(b["a"])+180) % 360 - 180, 3)
        lines.append([i, title(b), side(b), maker(b), b.get("units",0), " ".join(ids),
                      round(b["x"]*s,3), round(b["y"]*s,3), angle,
                      *[fmt(b[n]*s) for n in "wd"], fmt(st.height*s),
                      st.axis, st.count, dims((st.width, st.depth),s), st.note,
                      fmt(b["h"]*s), style+".stl", CAT[b["key"]]["color"]])
        for j in ids:
            q = BLOCK[j]
            links.append([j, i, side(b), title(q) if j[0]!="R" else "联排单户",
                          q.get("units", 0), round(q["x"]*s,3), round(q["y"]*s,3), style+".stl"])
    write_csv(folder/"02_下料与摆位_272.csv",
              ["件号","建筑","贴在哪块板","加工人","户数","原始编号","图幅中心X坐标mm","图幅中心Y坐标mm",
               "逆时针角度","宽mm","深mm","手工总高约mm","加工方式","模型板片数","单片或底面mm",
               "手工处理","打印总高mm","可选STL文件","配色HEX"], lines)
    write_csv(folder/"03_原始编号索引_348.csv",
              ["原编号","对应件号","板","功能","户数","中心Xmm","中心Ymm","对应整件STL"], sorted(links))
    write_csv(folder/"3D"/"款式与份数.csv", ["文件","类别","外形mm","左板","右板","总份数","对应件号"],
              [[style+".stl", title(PARTS[ids[0]]), dims([PARTS[ids[0]][x] for x in "wdh"],s),
                *[sum(side(PARTS[i])==k for i in ids) for k in ("左","右")],len(ids)," ".join(ids)]
               for style,ids in sorted(GROUPS.items())])


def checks():
    assert len(PARTS)==272 and len(BLOCK)==348 and len(ROWS)==24
    assert sum(b.get("units",0) for b in PARTS.values())==600
    assert Counter(b["key"] for b in PARTS.values()) >= Counter(D=200,R=24,A=6)
    assert sum(b["units"] for b in ROWS.values())==100
    assert sorted(j for row in ROWS.values() for j in row["members"]) == sorted(i for i in BLOCK if i.startswith("R"))
    assert Counter(side(b) for b in PARTS.values()) == {"左":123,"右":149}
    assert Counter(maker(b) for b in PARTS.values()) == {"甲":133,"乙":139}
    assert all(len({tuple(PARTS[j][k] for k in "wdh") for j in codes})==1 for codes in GROUPS.values())
    blockers = sh.union_all([sh.Polygon(z["lines"][0]) for z in ZONES.values()
                             if z["key"] in ("river","park","field")] +
                            [sh.LineString(t["points"]).buffer(t["w"]/2) for t in DATA["streets"]])
    frame = sh.box(14,12,826,582).difference(sh.box(419,0,421,594))
    sh.prepare(blockers)
    shapes = [polygon(b) for b in PARTS.values()]
    tree = sh.STRtree(shapes)
    for n,(code,p) in enumerate(zip(PARTS,shapes)):
        assert frame.contains(p) and not blockers.intersects(p), code
        assert all(j==n for j in tree.query(p.buffer(.45),predicate="intersects")), code
        if code in ROWS:
            assert p.symmetric_difference(sh.union_all([polygon(BLOCK[j]) for j in ROWS[code]["members"]])).area < .01
    for b in PARTS.values():
        st = cut(b)
        if st.count:
            assert st.width*st.depth*st.count*5 == b["w"]*b["d"]*(5 if b["id"]=="E1" else st.height), b


if __name__ == "__main__":
    checks()
    print("parts",len(PARTS),"meshes",len(GROUPS),"board area",face_area())
    for st, names in stack_groups().items():
        print(st.count,st.width,st.depth,st.axis,len(names),",".join(names))
