"""从精细城区重建旧 1:1800 双 A2 工具。--root 指定独立工作区。"""
import argparse
import base64
import gzip
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


SOURCE = Path(__file__).resolve().parents[3]
ARCHIVE = Path("assets/closeup/studio-board.gz")
MODEL = Path("output/models/Silverville-A2.blend")
BOARD = Path("tmp/live/board")
HOMES = {"A": "apartment", "D": "detached", "R": "row"}
TYPES = {key: (value,) for key, value in HOMES.items()}
TYPES.update(B2=("office", "tower", "spire"), B1=("shop",), H=("hotel",))


def prepare(root, work, old, layout_only):
    # 三个旧脚本按 __file__ 推导读写位置。独立副本还可避免写穿 stage 的硬链接。
    files = ["live/board/layout.py", "tmp/live/plan.json", "tmp/live/study.json"]
    if not layout_only:
        files += ["live/board/paper.py", "live/board/model.py", "live/facades.py",
                  "live/legend.py", "live/neighborhood.py", "live/pack_live.py", "live/riverfront/nuclear.py",
                  "blender/urban_utils.py", "output/models/Silverville.blend"]
    for name in files:
        src = root / name
        if name.endswith(".py") and not src.exists():
            src = SOURCE / name
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, work / name)
    # layout 只读取站点。仅移动地块时，沿用存档的站点，无需重算交通。
    motion = Path("tmp/live/movement.json")
    if (root / motion).exists():
        shutil.copyfile(root / motion, work / motion)
    else:
        stops = [[(x - 420) * 1.8, (323 - y) * 1.8] for x, y in old["stops"]]
        (work / motion).write_text(json.dumps({"stops": stops}), encoding="utf8")
    (work / BOARD).mkdir()
    sys.path.insert(0, str(work / "live/board"))


def addresses(layout, old):
    # study.py 可按新地理位置重新编号。保留 index 对应的原始门牌，不回写 study。
    original = {b["id"]: b for b in old["blocks"]}
    names = {b["source"]: b["id"] for b in original.values() if b["key"] in HOMES}
    homes = layout.study["homes"]
    if len(original) != 348 or len(names) != 306 or len(homes) != 306 or (
            set(names) != {h["index"] for h in homes}):
        raise ValueError("输入与旧 348 编号存档的住宅索引不一致")
    for home in homes:
        home["id"] = names[home["index"]]

    # 南桥新线位将旧 L21 分为两处。只拆这条下料段，原排末两户保留 L21。
    # 兼容已拆分的存档，其他排仍逐一校验朝向及 source 顺序。
    expected = {s["id"]: s["members"] for s in old["strips"]}
    if len(expected) != len(old["strips"]):
        raise ValueError("存档联排编号重复")
    first, last = [names[i] for i in (116, 117, 118)], [names[i] for i in (119, 120)]
    if "L25" not in expected and expected.get("L21") == first + last:
        expected.update(L21=last, L25=first)
    if expected.get("L21") != last or expected.get("L25") != first:
        raise ValueError("L21、L25 与南桥两处联排的地块或分户顺序不符")
    rows = {original[key]["source"]: code for code, members in expected.items() for key in members}
    if set(rows) != {i for i, code in names.items() if code.startswith("R")}:
        raise ValueError("存档联排与住宅索引不一致")
    blocks = layout.buildings(rows)
    by_id = {b["id"]: b for b in blocks}
    if by_id.keys() != original.keys() or len(blocks) != 348:
        raise ValueError("建筑编号集合改变")
    for b in blocks:
        prior = original[b["id"]]
        if (b["key"], b.get("source")) != (prior["key"], prior.get("source")):
            raise ValueError(f'{b["id"]} 的类别或地块索引改变')
        if "source" in b:
            kind = layout.lots[b["source"]]["type"]
            if kind not in TYPES[b["key"]]:
                raise ValueError(f'{b["id"]} 的地块类型变为 {kind}')

    strips = layout.cut_strips(blocks)
    if {s["id"]: s["members"] for s in strips} != expected:
        raise ValueError("联排编号或分户顺序改变")
    return blocks, strips


def draw(out, old, layout_only):
    import layout

    blocks, strips = addresses(layout, old)
    # 存档保留门牌和联排分组，分类、搜索词和制作说明由当前规划生成。
    data = layout.rounded(dict(categories=layout.legend(), blocks=blocks, strips=strips,
                               **layout.infrastructure(blocks)))
    layout.verify(data)
    if not layout_only:
        # 允许先用候选地块试排。出图时必须已将独立电源接入同一版配电图。
        site = layout.riverfront["nuclear"]
        point = site["x"], site["y"]
        lines = layout.study["grid"]["lines"]
        if not any(line["kind"] == "source" and math.dist(point, line["pts"][0]) < .01 for line in lines):
            raise ValueError("E3 与配电线起点不符，请先用同版 plan 重建 grid 和 study")

    def save(name, value):
        (out / name).write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")),
                                encoding="utf8")

    save("callouts.json", layout.rounded(layout.callouts(data)))
    save("layout.json", data)
    if layout_only:
        return
    import paper

    save("relief.json", layout.landscape(data))
    paper.dest.mkdir()
    paper.use_layout(data)
    paper.panels()
    paper.key_sheet()
    paper.texture("build")
    paper.texture("finish", True)
    paper.raster(paper.dest / "Silverville-Key.pdf", out / "key", 1440)


def bundle(out, template):
    # UI 直接从 data 导出分户和整段 CSV。保留旧版 420 mm 分板逻辑。
    # 重复构建时只更新同一段导览，不让旧存档叠加说明。
    guide = ('<p id="riverfront-guide">北部上游农田 F1、F2 直接印在底板上。南端下游的 E3 '
             '是微型核电概念选址，公共供水与下游监测仍需协调。北桥 T2 和南桥 T5 均为双层，'
             '上下各 4 条机动车道，每层双向各 2 条，每桥共 8 条。先拼板，再沿底图剪四条卡纸引道，'
             '从上层接向西岸 W 和东岸 E，圆点处垫高，金色端线贴平接路。北桥双拱在四个方点处立柱落地。'
             'T3 只供步行和骑行。T6 城铁沿线的蓝线是隔音屏，站台出口留空。</p>')
    anchor = rb'(<h2 id="instructionsTitle">[^<]+</h2>.*?<div class="paperBody">)(?:<p id="riverfront-guide">[^<]*</p>)?'
    template, count = re.subn(anchor, lambda m: m[1] + guide.encode(), template, flags=re.S)
    if count != 1:
        raise ValueError("未找到旧双 A2 的查看与搭建说明")
    # 旧查看器按 @类别 前缀合并附加网格，单独加载 T6，以便独立高亮。
    template, count = re.subn(rb'for\(let F of\["park","bridge"(?:,"rail")?\]\)',
                              b'for(let F of["park","bridge","rail"])', template)
    if count != 1:
        raise ValueError("请核对旧双 A2 的城铁网格加载入口")
    # 存档原有的线路高亮会涂满车桥，遮住所有分道线。只为车桥改用轮廓，
    # 沿用该版存档的矩形投影、命中测试和描边函数。定位失败时禁止误改其它代码。
    hook = rb'function p\(b,x,A,w\)\{(?:/\*atlas-decks\*/.*?/\*end-decks\*/)?(?=let I=A===b.key,D=b.key==="grid")'
    outline = b"""function p(b,x,A,w){/*atlas-decks*/
    if (b.railScreens) {
      for (const line of b.lines) {
        const path = fi(line.map(([u,v]) => x.project(u,v,w.finish ? b.railBase : 0)),false);
        a.push({b,path,width:Math.max(7,x.k*b.width+5)});
        if (A === b.key) h(path,"#d3ff4c",3);
      }
      for (const screen of b.railScreens) {
        const path = fi(screen.points.map(([u,v],i) =>
          x.project(u,v,w.finish ? screen.tops[Math.min(i,screen.tops.length-1)] : 0)),false);
        a.push({b,path,width:Math.max(6,x.k)});
        if (A === b.key) {
          h(path,"#d3ff4c",4);
          h(path,"#116ba5",2);
        }
      }
      return;
    }
    if (b.deck) {
      const deck = b.deck;
      const highlight = path => {
        a.push({b,path});
        if (A === b.key) {
          h(path,"#173f37bb",4);
          h(path,"#d3ff4c",2);
        }
      };
      const heights = w.finish ? [deck.ground, deck.ground + deck.rise] : [0];
      for (const z of heights) highlight(fi(Is(deck).map(([u,v]) => x.project(u,v,z))));
      for (const arm of b.arms) {
        const side = sign => arm.sections.map(([u,v,z,nx,ny,half]) =>
          x.project(u+sign*nx*half,v+sign*ny*half,w.finish ? z : 0));
        highlight(fi(side(1).concat(side(-1).reverse())));
      }
      return;
    }
    /*end-decks*/"""
    template, count = re.subn(hook, lambda _: outline, template, flags=re.S)
    if count != 1:
        raise ValueError("旧双 A2 的地图高亮函数已改变，请复核车桥轮廓")
    files = {"data": "layout.json", "models": "models.gz", "drawing": "build.png",
             "landscape": "finish.png", "sheetA2": "legacy-pdf/Silverville-A2.pdf",
             "sheetA4": "legacy-pdf/Silverville-Key.pdf"}
    for key, file in files.items():
        raw = (out / file).read_bytes()
        value = raw.replace(b"<", b"\\u003c") if key == "data" else base64.b64encode(raw)
        if file.endswith(".png"):
            slot = rb'(<img id="%s"[^>]*base64,)[^"]+'
        else:
            slot = rb'(<script id="%s"[^>]*>)[^<]+'
        template, count = re.subn(slot % key.encode(), lambda m: m[1] + value, template)
        if count != 1:
            raise ValueError(f"存档中 {key} 槽位数量为 {count}")
    return gzip.compress(template, mtime=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="独立 stage 根目录")
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
    parser.add_argument("--layout-only", action="store_true", help="仅检查并输出布局与标注")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if not __debug__:
        parser.error("布局检查依赖 assert，请勿使用 Python -O")
    if sys.version_info[:2] == (3, 14):
        sys.path.extend(str(base / "tmp/live-py") for base in (root, SOURCE))
    template = gzip.decompress((root / ARCHIVE).read_bytes())
    old = json.loads(re.search(rb'<script id="data"[^>]*>([^<]+)</script>', template)[1])
    with tempfile.TemporaryDirectory(dir=root / "tmp/live", prefix="atlas-") as folder:
        work = Path(folder)
        prepare(root, work, old, args.layout_only)
        out = work / BOARD
        draw(out, old, args.layout_only)
        if not args.layout_only:
            subprocess.run([args.blender, "-b", "--factory-startup", "--disable-autoexec",
                            "--python-exit-code", "1", "-P", str(work / "live/board/model.py")],
                           check=True)
            archive = work / "studio-board.gz"
            archive.write_bytes(bundle(out, template))
            (work / MODEL).replace(root / MODEL)
            archive.replace(root / ARCHIVE)
        for file in out.rglob("*"):
            if file.is_file():
                dest = root / file.relative_to(work)
                dest.parent.mkdir(parents=True, exist_ok=True)
                file.replace(dest)
        print("Atlas:", root / BOARD)


if __name__ == "__main__":
    main()
