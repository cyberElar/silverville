"""Build the classroom handbook from the five R3 Markdown chapters."""

import argparse
import re
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

import pypdfium2 as pdf
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "docs/planning/r3"
DEFAULT = ROOT / "tmp/scratch/defense-r3/Silverville-Defense-R3.docx"
GIT = "https://github.com/cyberElar/silverville/blob/master/"
CHAPTERS = ["README", "energy", "roles", "rubric", "sources"]
LINK = "05605C"
INK = "1A3038"
MARKS = {}
WIDTH = 16.8
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin, sec.bottom_margin = Cm(2.1), Cm(2.05)
sec.left_margin = sec.right_margin = Cm(2.1)
sec.header_distance = sec.footer_distance = Cm(1.03)
for grid in sec._sectPr.findall(qn("w:docGrid")):
    sec._sectPr.remove(grid)
prop = doc.core_properties
prop.author = prop.last_modified_by = "Silverville"
prop.title = "Silverville 银溪平原的规划与答辩"
prop.subject = "AP Environmental Science, Powerville, 1∶1600 R3"
prop.comments = ""
prop.created = prop.modified = datetime.now(timezone.utc)
prop.keywords = "Silverville, Powerville, APES, R3"


def tag(tagname, **attrs):
    e = OxmlElement("w:" + tagname)
    for key, v in attrs.items():
        e.set(qn("w:" + key), str(v))
    return e


def style(name, pts, spacing, after, *, bold=False, color=INK, before=0):
    if name not in doc.styles:
        doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    s = doc.styles[name]
    s.font.name = "Times New Roman"
    s.font.size = Pt(pts)
    s.font.bold = bold
    s.font.italic = False
    s.font.color.rgb = RGBColor.from_string(color)
    rp = s.element.get_or_add_rPr()
    fonts = rp.rFonts
    for k in list(fonts.attrib):
        if "theme" in k.lower():
            del fonts.attrib[k]
    fonts.set(qn("w:eastAsia"), "微软雅黑")
    rp.append(tag("lang", val="en-US", eastAsia="zh-CN"))
    for b in s.element.xpath("./w:pPr/w:pBdr"):
        b.getparent().remove(b)
    f = s.paragraph_format
    f.line_spacing = Pt(spacing)
    f.space_before = Pt(before)
    f.space_after = Pt(after)
    f.widow_control = True
    f.keep_with_next = name.startswith("Heading") or name == "Title"


style("Normal", 11.5, 18, 6)
style("Title", 19, 28, 10, bold=True, color="101D23")
style("Heading 1", 18, 27, 8, bold=True, color="101D23")
style("Heading 2", 14, 21, 6, bold=True, color="101D23", before=7)
style("Heading 3", 12, 19, 5, bold=True, color="195451", before=5)
style("Speaking", 12, 15.4, 6, color="155F5C", before=2)
style("Column", 10, 14, 0, bold=True, color="FFFFFF")
style("Entry", 10, 14.5, 0)
style("Note", 9.5, 14, 6, color="4D6269")
style("Reference", 10.5, 13.5, 5)
style("Running", 9.5, 14, 0, bold=True, color="47646A")
style("Step", 11, 16.4, 4)
style("Guide", 11, 16, 2)
header = sec.header.paragraphs[0]
header.style = "Running"
header.paragraph_format.tab_stops.add_tab_stop(Cm(WIDTH), 2)
header.add_run("SILVERVILLE    银溪平原\tPOWERVILLE     1∶1600     R3")
footer = sec.footer.paragraphs[0]
footer.style = "Running"
footer.paragraph_format.tab_stops.add_tab_stop(Cm(WIDTH), 2)
footer.add_run("AP Environmental Science     城市规划与替代能源\t")
footer._p.append(tag("fldSimple", instr="PAGE"))


def book(p, name):
    assert name not in MARKS, name
    i = len(MARKS) + 1
    MARKS[name] = i
    p._p.insert(1, tag("bookmarkStart", id=i, name=name))
    p._p.append(tag("bookmarkEnd", id=i))


def link(p, txt, url, small=False):
    f = urlsplit(url)
    dest = Path(f.path).stem
    hl = tag("hyperlink")
    if not f.scheme and f.path.endswith(".md") and dest in CHAPTERS and "/" not in f.path:
        hl.set(qn("w:anchor"), dest + ("_" + f.fragment if f.fragment else ""))
    else:
        if not f.scheme:
            file = (SRC / f.path).resolve()
            assert file.exists(), file
            url = GIT + file.relative_to(ROOT).as_posix() + ("#" + f.fragment if f.fragment else "")
        hl.set(qn("r:id"), p.part.relate_to(url, RT.HYPERLINK, is_external=True))
    r = p.add_run(txt)
    r.font.color.rgb = RGBColor.from_string(LINK)
    if small:
        r.font.size = Pt(9)
    hl.append(r._r)
    p._p.append(hl)


def rich(p, line):
    parts = re.split(r"(\*\*.+?\*\*|\*[^*]+\*|\[[^]]+\]\([^)]+\)|<https?://[^>]+>)", line)
    for t in parts:
        if t.startswith("**"):
            p.add_run(t[2:-2]).bold = True
        elif t.startswith("*"):
            p.add_run(t[1:-1]).italic = True
        elif re.fullmatch(r"\[.+?\]\(.+\)", t):
            link(p, *t[1:-1].split("](", 1))
        elif t.startswith("<http"):
            p.add_run().add_break()
            link(p, t[1:-1], t[1:-1], True)
        elif t:
            p.add_run(re.sub(r"(?<=\d) (?=(?:kW|m²|m³|m\b|MWh|cm\b|mm\b|Btu))", "\u00a0", t))


def picture(file, alt, width):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1
    p.paragraph_format.keep_with_next = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pic = p.add_run().add_picture(str(file) if isinstance(file, Path) else file, width=Cm(width))
    pic._inline.docPr.set("descr", alt)
    pp = doc.add_paragraph(alt + ("。图为 R3 模型渲染。" if isinstance(file, Path) else ""), "Note")
    pp.alignment = WD_ALIGN_PARAGRAPH.CENTER


def figure(number, bounds, caption, width=WIDTH, legend=False):
    """Place a complete exhibit from the project's original PDF, in mm from top left."""
    src = "Teams/Display-A4.pdf" if legend else "Planning/R3-Field-Notes.pdf"
    with pdf.PdfDocument(ROOT / "output/Silverville-Print-1600" / src) as f:
        page = f[number - 1]
        x, y, right, bottom = [v * 72 / 25.4 for v in bounds]
        crop = (x, page.get_height() - bottom, page.get_width() - right, y)
        data = BytesIO()
        page.render(scale=3.1, crop=crop).to_pil().save(data, format="PNG")
        data.seek(0)
        picture(data, caption, width)


def guide():
    doc.add_paragraph("课堂速查", "Heading 2")
    # Page references work in Word. Cache the verified A4 pagination for read-only previews.
    for dest, label, page in [
        ("README_city", "住房、上学、就医和防洪", 2),
        ("energy", "Q1–10    四种能源的比较", 6),
        ("energy_q11", "Q11    晚高峰和医院备用电", 13),
        ("roles", "Q12    个人反思和三个职业问题", 15),
        ("rubric", "两张评分表和排练安排", 17),
        ("sources", "数据与 APA 来源", 20),
    ]:
        p = doc.add_paragraph(style="Guide")
        p.paragraph_format.tab_stops.add_tab_stop(Cm(WIDTH - 0.25), 2, 1)
        fn, sep, anchor = dest.partition("_")
        link(p, label, fn + ".md" + ("#" + anchor if sep else ""))
        p.add_run("\t")
        field = tag("fldSimple", instr=f"PAGEREF {dest} \\h")
        field.append(p.add_run(str(page))._r)
        p._p.append(field)


# Fit each native table to its subject. Narrow numeric columns use the Markdown alignment.
def table(lines):
    rows = [[s.strip() for s in line[1:-1].split("|")] for line in lines]
    align = rows.pop(1)
    n = len(align)
    key = rows[0][0]
    weights = {
        "看什么": [17, 39, 44],
        "服务": [16, 41, 43],
        "同样要 35 kWh 电": [24, 42, 34],
        "图内车行条件": [19, 26, 55],
        "上学目的地": [18, 12, 23, 47],
        "检验项目": [22, 15, 15, 48],
        "电源": [14, 41, 45],
        "美国参考机组": [24, 16, 21, 19, 20],
        "现实中的典型场址": [29, 31, 40],
        "参考技术": [21, 17, 14, 48],
        "研究进展": [33, 28, 39],
        "原始负荷时段": [19, 15, 12, 15, 12, 12, 15],
        "首日情景": [35, 14, 15, 36],
        "一分钟安排": [19, 40, 41],
        "评分项": [21, 48, 31],
        "用时区间": [19, 29, 52],
        "原表标记": [25, 75],
        "哪项结论": [21, 79],
    }.get(key, [1] * n)
    if key == "评分项" and rows[1][0].startswith("M"):
        weights = [19, 43, 38]
    if key == "电源" and "能量如何" in rows[0][1]:
        weights = [10, 39, 51]
    if key == "电源" and "先驱" in rows[0][1]:
        weights = [13, 53, 34]
    assert len(weights) == n and all(len(row) == n for row in rows)
    tbl = doc.add_table(rows=0, cols=n)
    tbl.autofit = False
    for col, w in zip(tbl.columns, weights):
        col.width = Cm(WIDTH * w / sum(weights))
    borders = tag("tblBorders")
    for side in ("top", "left", "right", "bottom", "insideH", "insideV"):
        borders.append(tag(side, val="single", sz="4", color="D5DFDF"))
    tbl._tbl.tblPr.append(borders)
    margin = tag("tblCellMar")
    for side in ("top", "left", "right", "bottom"):
        margin.append(tag(side, w=55 if side in ("top", "bottom") else 95, type="dxa"))
    tbl._tbl.tblPr.append(margin)
    for i, vals in enumerate(rows):
        rr = tbl.add_row()
        tr = rr._tr.get_or_add_trPr()
        tr.append(tag("cantSplit"))
        if i == 0:
            tr.append(tag("tblHeader"))
        for j, (c, txt) in enumerate(zip(rr.cells, vals)):
            c.width = tbl.columns[j].width
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            shade = "204F5D" if i == 0 else ("EFF5F5" if i % 2 == 0 else "FFFFFF")
            c._tc.get_or_add_tcPr().append(tag("shd", fill=shade))
            p = c.paragraphs[0]
            p.style = "Entry" if i else "Column"
            if not i:
                p.paragraph_format.keep_with_next = True
            if align[j].endswith(":"):
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if not j and i and key == "评分项":
                p.add_run(txt).bold = True
            else:
                rich(p, txt)


START_PAGE = {
    "README": {"hospital"},
    "energy": {"q2", "q4", "q5", "q6", "q7", "q9", "q11", "backup"},
    "roles": {"q12b"},
    "rubric": {"presentation", "rehearsal"},
    "sources": {"history", "data", "research"},
}


def heading(file, level, txt, anchor):
    if file == "README" and anchor == "city":
        guide()
    p = doc.add_paragraph(txt, "Title" if file == "README" and level == 1 else f"Heading {level}")
    if level == 1:
        book(p, file)
    if anchor:
        book(p, file + "_" + anchor)
    if level == (2 if file == "README" else 1) or anchor in START_PAGE[file]:
        p.paragraph_format.page_break_before = True
        p.paragraph_format.space_before = Pt(0)
    if anchor == "hospital":
        figure(
            3,
            (12, 52, 198, 154),
            "西岸 A02 到东岸 C4 的车行路线，虚线表示北桥关闭后的绕行。见现场图解第 3 页。",
        )
    if anchor == "school":
        figure(
            4,
            (12, 52, 198, 154),
            "东岸 A03 到小学 S1 的步行路线，虚线表示关闭岛桥后的绕行。见现场图解第 4 页。",
        )
    if anchor == "housing":
        figure(8, (12, 50, 198, 129), "三种住宅的空间安排草图。图源为 R3 现场核对图解第 8 页。", 14.1)
    if anchor == "q1":
        figure(
            1,
            (9, 30, 203, 176),
            "从左上方的 E1、E2、E4 找到右侧的 E3。图源为 R3 双语图例第 1 页。",
            11.7,
            True,
        )
    if anchor == "q11":
        figure(
            6,
            (12, 52, 198, 81),
            "原始负荷在 19 时的功率分配。红色部分为缺口。图源为 R3 现场核对图解第 6 页。",
        )


def chapter(file):
    lines = (SRC / (file + ".md")).read_text("utf8").splitlines()
    i = 0
    anchor = ""
    while i < len(lines):
        s = lines[i].strip()
        i += 1
        # Web chapter links are replaced by Word's bookmarks and clickable contents.
        if not s or re.fullmatch(r"\[[^]]+\]\([^)]+\)(?: · \[[^]]+\]\([^)]+\))*", s):
            continue
        if s.startswith("<a id="):
            anchor = s.split('"')[1]
        elif s.startswith("#"):
            heading(file, len(s.split(" ", 1)[0]), s.split(" ", 1)[1], anchor)
            anchor = ""
        elif s.startswith("!["):
            alt, url = s[2:-1].split("](")
            picture(SRC / url, alt, 15.3 if file == "README" else 10.7)
        elif s.startswith("|"):
            first = i - 1
            while i < len(lines) and lines[i].startswith("|"):
                i += 1
            table(lines[first:i])
        elif s.startswith("> "):
            p = doc.add_paragraph(style="Speaking")
            p.paragraph_format.left_indent = Cm(0.38)
            rich(p, s[2:])
        elif s.endswith(">") and "<https:" in s:
            p = doc.add_paragraph(style="Reference")
            p.paragraph_format.left_indent = Cm(0.65)
            p.paragraph_format.first_line_indent = Cm(-0.65)
            p.paragraph_format.keep_together = True
            rich(p, s)
        else:
            note = s.startswith("[") or s.startswith("**版本检查")
            p = doc.add_paragraph(style="Note" if note else "Step" if re.match(r"\d\. ", s) else "Normal")
            if p._p.getprevious() is not None and p._p.getprevious().tag == qn("w:tbl"):
                p.paragraph_format.space_before = Pt(6)
            rich(p, s)
    assert not anchor


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=DEFAULT)
    target_path = parser.parse_args().output
    if target_path.suffix.lower() != ".docx":
        parser.error("Use a .docx destination")
    for file in CHAPTERS:
        chapter(file)
    for node in doc.element.body.iter(qn("w:hyperlink")):
        target = node.get(qn("w:anchor"))
        if target:
            assert target in MARKS, target
    target_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(target_path)
    print(target_path, len(doc.tables), "tables,", len(doc.inline_shapes), "figures")
