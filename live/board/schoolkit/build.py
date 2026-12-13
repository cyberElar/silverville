"""Produce a portable, self-contained hand kit and a separate printer-only subset."""
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from argparse import ArgumentParser

import pypdfium2 as pdfium
from reportlab.lib.units import mm

from parts import OUT, TEMP, SIZES, GROUPS, checks, position_csv
from printsets import archive, generate
import supply
import guide
import maps
import templates
import river


START = """Silverville 银溪实体沙盘
=========================

先读《制作指南》第 2 页选材料，第 3 页核对板面，第 6 页可单独彩印作展示图例。
两个人用一套就够。基础工具、两块实物板已有。完全可以不打印 3D 零件。

1. 量一块板的短边和长边，选一个文件夹。不能混用 S 和 A2。
   S_小板       每块能容纳 252 × 356.4 mm。两块 8 开属于待实测的候选。
   A2_大板      每块 420 × 594 mm。两块并排为 840 × 594 mm。
   其余规格选能完全放下的较大档。内边靠缝，外边留白。先别裁底板。
2. 采购表中选择尺寸、底图出纸方式和河岸做法，输入已有量、单价、是否纳入和是否已购。
   没有表格软件可看采购清单 CSV 和指南第 2 页。未填报价就先核对需补数量。
3. 01a 和 01b 是同一定位图的两种出纸方式，只选一种。单面 100% 实际大小。
   01a 是整张纸，每档两页。01b 是 A4 横向拼贴。量准 50 mm 校准尺再粘贴。
4. 04 是 A4 下料纸样。第 1 页裁建筑板片，第 2 页看叠法，第 3 页对住宅长度。
   第 4、5 页是草皮和水面的剪裁轮廓，第 6 页对照位置，第 7 页是可剪屋顶与标牌。
   河岸先看指南第 10 页，再贴定位图。立体岸用 05 号衬条与桥面，平贴版用 04 第 5 页。
   05 第 1 页是 A4 竖向，后续水面衬条为 A4 横向，单面实际大小打印。
   透明贴片里的小箭头指向正北，蓝色河道中白色大箭头表示水流向南。
5. 编号有疑问就查 02 和 03。CSV 是 UTF-8。坐标原点是整张图幅左上角，
   X 向右、Y 向下，宽边原本向右，逆时针角度为正。实物外侧的留白另加。
   甲做左板和 L01–L12，乙做右板和 L13–L24。甲需交给乙 L03–L12。
   一共 200 栋独栋、24 段联排、6 栋公寓及 42 件其他设施，合计 272 件。
   100 张模型板小片只用于部分建筑。总户数、件数、原始编号数不同。
6. 完成后按指南第 7 页交叉检查。风、光、核能和天然气需各自可辨认。
   用本包的能源标牌和底图。老版双 A2 演示的 E3 与本版有区别。

课件的两种尺寸限制不一致，按老师认可的实物板制作。区域电源分别展示，
共用变电站的计分方式有待确认。保留可移动的说明牌。两位成员都要亲手搭建和核实。
"""

PRINT_README = """Silverville 选配打印件
====================

每种尺寸对应 32 个可复用 STL 和 6 个可编辑的 3MF 排盘。取一种格式即可。
S 用于 504 × 356.4 mm 的图幅，A2 用于 840 × 594 mm 的图幅。两套均已定尺。
按毫米导入，保持 100%。核对公寓 A01 的高，S 为 15 mm，A2 为 25 mm。

只要某栋建筑时，在“款式与份数.csv”中查件号，再从 STL 里取一款。
联排按整段交付。原始 R 编号到 L 段号的对应关系在 03 索引中，R073 单独为 L18。
同款可以复用，100 户联排只需做 24 段。每栋公寓代表 50 套，六栋即可。
D 奇数为双坡，偶数为四坡。R 文件名数字为户数，gable 为双坡，shed 为单坡。
O、H 文件末尾的数字是大板的高度编号，S 文件已经乘过 0.6。

00_Test_Only 用于试印，含 D001、D002、L08、L18、A01、E1 和 E3。
01–05 共 272 件正式件。试件已在内，使用试件时记得从正式盘去掉对应件。
01 和 02 为左右板的独栋，03 是 24 段联排和 6 栋公寓，04 为办公楼、酒店和街铺，
05 为学校、公共建筑、车站、供电与商业设施。“排盘位置.csv”是导入前的托盘坐标。
3MF 单独保留每个件号。若切片软件询问是否合并，请保持分件，按实际机器调排布。

这些是几何模型，不能当作机器指令直接运行。先选择机器与耗材配置，在预览里检查
逐层成型、首层附着和间距。小板最窄的 L18 只有 1.8 mm。视设备能力先试印，
细线可用笔补。需要额外裙边时拉开间距。可在手工和打印之间按件替换。
E1 风机与 E3 核能是展示符号，E2 为光伏放大样片，学校 S3 屋顶有小光伏板。
实际设备、公差与材料尚未经现场试印。无需 3D 打印也能完成本项目。
"""


def save_text(path,txt):
    path.write_text(txt,encoding="utf-8-sig")


def render_section(path,output):
    # Render the drawing and dimension table straight from the printable instructions.
    doc=pdfium.PdfDocument(path)
    page=doc[9]
    bitmap=page.render(scale=6/mm,crop=(9*mm,159*mm,9*mm,39.5*mm))
    bitmap.to_pil().save(output)
    bitmap.close()
    page.close()
    doc.close()


def bundle(workbook,destination=OUT):
    TEMP.mkdir(exist_ok=True,parents=True)
    destination.mkdir(exist_ok=True,parents=True)
    (destination/"pdf").mkdir(exist_ok=True)
    checks()
    river.check_river()
    assert len(GROUPS)==32
    if not workbook.is_file():
        raise FileNotFoundError("Supply the checked .xlsx with --xlsx or use the published copy.")
    with TemporaryDirectory(dir=TEMP,prefix="package-") as tmp:
        folder=Path(tmp)
        save_text(folder/"00_先读我.txt",START)
        supply.prepare(folder)
        guide.export(folder/"制作指南.pdf")
        render_section(folder/"制作指南.pdf",folder/"河岸剖面.png")
        copyfile(workbook,folder/"采购与核价.xlsx")
        for label,s in SIZES.items():
            base=folder/("S_小板" if label=="S" else "A2_大板")
            base.mkdir()
            position_csv(base,s)
            save_text(base/"3D"/"打印说明.txt",PRINT_README)
            vol=generate(base/"3D",s)
            print(label,"STL volume, cm3",round(vol,2))
            maps.export(base,label)
            templates.export(base/"04_裁切纸样_A4.pdf",label)
            river.export(base/"05_立体河岸与桥面_A4.pdf",label)
        kit={p.relative_to(folder).as_posix():p.read_bytes() for p in folder.rglob("*") if p.is_file()}
        subset={key:data for key,data in kit.items() if "/3D/" in key or "/03_" in key or "/02_" in key}
        subset["00_打印说明.txt"]=kit["S_小板/3D/打印说明.txt"]
        for name,files in (("Workshop",kit),("Print",subset)):
            target=destination/("Silverville-"+name+".zip")
            archive(target,files)
            with ZipFile(target) as z:
                assert z.testzip() is None
            print(target,len(files),target.stat().st_size)
        copyfile(folder/"制作指南.pdf",destination/"pdf"/"Silverville-Workshop.pdf")
        copyfile(folder/"河岸剖面.png",destination/"Silverville-River.png")
        if workbook.resolve()!=(destination/"Silverville-Supplies.xlsx").resolve():
            copyfile(workbook,destination/"Silverville-Supplies.xlsx")


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--xlsx",type=Path,default=OUT/"Silverville-Supplies.xlsx")
    args=parser.parse_args()
    bundle(args.xlsx)
