# 精细城区内嵌双 A2 工具｜Live 1:1800 atlas

只在独立的 `$stage` 中构建。准备同版源码、`assets/closeup/studio-board.gz`、
`output/models/Silverville.blend` 和配套的 `tmp/live/plan.json`、`study.json`。
有 `tmp/live/movement.json` 时读取其中的站点，否则沿用存档站点。更新站位时请同步提供该文件。

布局检查使用 Python 和 Shapely 2，Python 3.14 可直接读取项目 `tmp/live-py`。
完整构建还需 ReportLab、Poppler 的 `pdftoppm`、微软雅黑和 Arial，可使用装有相应依赖的 Python 3.12。
Blender 5.x 可从 PATH、环境变量
`BLENDER` 或 `--blender` 指定。以下命令从仓库根运行。

```powershell
python -B live/riverfront/atlas/build.py --root $stage --layout-only
python -B live/riverfront/atlas/build.py --root $stage --blender $blender
```

第一条只检查布局并写入 `tmp/live/board/{layout,callouts}.json`。第二条还会重建网格、
底图和 `tmp/live/board/legacy-pdf/` 的纸样，并替换 **stage 内**的
`assets/closeup/studio-board.gz` 和 `output/models/Silverville-A2.blend`。
「清单」按门牌或设施号导出 348 行。将 100 户联排按 25 段下料，主体共 **348 − 100 + 25 = 273 件**。首期 1∶1200 另有 343 个编号、24 段联排、267 件主体。脚本不写首期网页与公共 PDF 目录。 / The 1:1800 atlas lists 348 IDs. Grouping 100 row houses into 25 strips gives 273 main pieces. The separate 1:1200 board has 343 IDs, 24 strips and 267 pieces.

## 调整地块

以存档的 `source` 匹配住宅、O、M、H 编号。南桥附近原 L21 分成两段，L21 依次为 R100、R084，L25 依次为 R097、R098、R099。五户门牌都保留。 / Near the south bridge, the old L21 splits into L21 (R100, R084) and L25 (R097, R098, R099) in cutting order. All five addresses stay the same.
整排一起移动或旋转，每户按纸样宽 3 mm、深 5 mm 连续排布，整排中心对齐原地块中心的均值。
公共建筑位置来自新版 `study.sites`，请先同步更新该表。完整构建也会核对 E3 配电线起点。

- E3 的中心、弧度朝向和尺寸取自 `plan.riverfront.nuclear`，按板面比例换算并将下料尺寸取至 0.1 mm。
  搭建版用独立方块，成品版复用 `live/riverfront/nuclear.py` 的教学模型外观。选址为课堂概念，公共供水和下游监测仍需协调。
- F1、F2 使用 `plan.riverfront.farms` 的原始地界，两片上游农田印在底图上，不增加建筑编号或下料件。
- T2 沿 `arch`，T5 沿 `south bridge`。上下各 4 车道，每层每向 2 条。纸样标出北桥双拱支点和上层弯匝道。沿底图裁出引道，按垫高标记把坡脚贴平接路。T3 只供步行和骑行。 / Each deck has two lanes each way. Follow the curved ramp outlines and support marks, then glue the ends flush with the streets. T3 is for walking and cycling only.
- T6 底图标出精细版 8 段声屏障。检查屏障与门牌引线是否重叠，站台出口要留空。1∶1200 的 5 条直纸屏只用于首期。 / Check all eight T6 barrier sections against label leaders and station exits. The five paper strips belong to the separate 1:1200 kit.

精细城区坐标以米计，整板毫米坐标为 `(420 + x/1.8, 323 - y/1.8)`。
旋转后底面须在 `[-730.8,730.8] × [-466.2,559.8]` 内，距中缝 `x=0` 至少 1.8 m，
标注框与引线避开 `|x| ≤ 5.4`。不同下料件间距须大于 0.81 m。避开路面、河流、
河岸绿带和球场，并为西北公园 `(-450,447)`、东北公园 `(622,478)` 留出连续空地。
