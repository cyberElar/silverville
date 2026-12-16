# 历史手工包 · 小板与双 A2

> **当前下料使用 [首期 1∶1200 的构建与核对说明](../phase1/README.md)。** [当前整包](../../../output/Silverville-Workshop.zip) 覆盖两张实测底板，共 267 件主体，四种发电设施都在板内。以下内容仅用于旧档案的历史检索，请勿混用。要复现旧版，请在对应历史版本的独立检出目录中运行旧命令。

## 怎么选版本

| 文件夹 | 单张实物板能容纳的图幅 | 路网 | 整张出纸 | A4 替代 |
| --- | --- | --- | --- | --- |
| S_小板 | 252 × 356.4 mm | 1∶3000 | 2 张 A3 | 4 张横向 |
| A2_大板 | 420 × 594 mm | 1∶1800 | 2 张 A2 | 12 张横向 |

- 两张板竖放并排。8 开和 A2 都是目测，每块实物板的短边、长边均要量。选能完整放下的较大档。老师发的板保留原样，余白放在外缘，图幅中心对齐中缝。
- 同一档的定位图、裁切纸样和 STL 已按相同比例生成。只选一份 01a 或 01b，打印选实际大小、100%、单面。两档新版标尺都要实测 50 mm。小板无需再乘 60%。
- 02 给出 272 件的加工人、落板、中心位置、外形及模板。03 把 348 个原始编号映射到每一件。全城 600 户，公寓每栋 50 套，联排 24 段保留原户号。L18 单独保留 R073，以便查回现有底图。
- 04 第 1 页可铺在整张模型板上作下料样。第 2 页规定叠法，第 3 页是方条切尺，第 4 至 6 页是草皮和水面贴片及其位置，第 7 页是可剪屋顶和标牌。手工高度就板厚取整，底面不变。
- 立体岸先读指南第 10 页，再用 05。先在底座铺衬纸和透明片，再加垫高的干岸和岛，最后架桥。05 第 1 页竖向，后面横向。若赶工，可只用 04 第 5 页的水片。两种做法共用草皮样。
- 四种能源分别为风能、太阳能、核能、天然气。E1、E3、E4 是区域来源的示意，E2 是放大样片，S3 再标出屋顶光伏。G1 表示接入点。老师是否分别认可区外供电仍需核对。互动沙盘的手工预览使用这组标识，原版 Blender 和旧图纸保留原方案。
- 采购表 C5 选尺寸，F5 选出纸方式，C8 选河岸。选项会调整需补量。未填单价的物料单独计数，零表示免费。K 列是登记已购的下拉框。F 列是开工前库存。可用通用 CSV 和指南第 2 页代替表格软件。

## 从仓库根目录重建

脚本从已发布的 `Silverville-A2.html` 读取布局，无需运行 Blender 或读取教师原始课件。使用 Windows 上的 Python 3.12、微软雅黑和 Arial。可在有 uv 的 PowerShell 中执行以下命令。

```powershell
uv venv --python 3.12 tmp/scratch/kit-venv
$kitPython = 'tmp/scratch/kit-venv/Scripts/python.exe'
uv pip install --python $kitPython -r live/board/schoolkit/requirements.txt
& $kitPython -B live/board/schoolkit/build.py
& $kitPython -B live/board/schoolkit/verify.py
node --test live/board/board.test.mjs
```

重建前请保留个人填写过的采购表副本。默认使用仓库原有的空白采购表，重新生成指南、纸样、CSV、模型和两个压缩包。材料规格变化后，用 `supply.py` 输出中间数据。可选的 `purchase.mjs` 使用装有 `@oai/artifact-tool` 的 Node 环境重建采购表，在项目根目录运行，输出到 `tmp/scratch/school-kit/Silverville-Supplies.xlsx`。检查表格后再用以下命令替换发布表并同步打包。

```powershell
& $kitPython -B live/board/schoolkit/supply.py
node live/board/schoolkit/purchase.mjs
& $kitPython -B live/board/schoolkit/build.py --xlsx tmp/scratch/school-kit/Silverville-Supplies.xlsx
& $kitPython -B live/board/schoolkit/verify.py
```

## 网页预览

`view_data.py` 从手工包的下料记录、桥面和剪贴轮廓生成 `live/board/workshop.json`，供离线页绘制实物预览。板面取 A2 档，手工屋面按纸贴样式做浅折面，门窗和木纹为示意。两种网页视图的高度与清单按手工板厚统一，原始 Blender 网格保持不变。

更换布局时，先完成定位图、纹理和网格的原版生成流程，再按下列顺序生成同一份布局的手工包和预览。默认读取发布页，环境变量只在首次带入更新后的布局时使用。

```powershell
$env:SILVERVILLE_KIT_LAYOUT = 'tmp/live/board/layout.json'
try {
    & $kitPython -B live/board/schoolkit/view_data.py
    & $kitPython -B live/board/schoolkit/build.py
} finally {
    Remove-Item Env:SILVERVILLE_KIT_LAYOUT
}
npm run build:a2
node --test live/board/board.test.mjs
```

## 复核范围

- `parts.py` 对照原始图幅检查户数、底面、道路、河道、拼缝和分工。`terrain.py` 对贴片做避让并验证排版。`river.py` 依据真实河道计算四条桥面，检查端部支撑和中缝。
- `miniatures.py` 用布尔并集和坡顶生成独立实体。样式与长度、层高分开，联排只有双坡和单坡两类屋面。`printsets.py` 用 trimesh 重读 STL，用 lib3mf 严格模式读取 3MF 并核对件号和位置。
- `verify.py` 从最终压缩包读取成品，核对两套 CSV、户数、打印件、PDF 尺寸与标尺，并将 A4 图块栅格化后拼合，与整张图比较。文件检查不能替代在实际打印机上试印和在实物板上试摆。
- `paper.py` 复用绘图逻辑。修改共享绘制代码后，另外在临时目录重建原版 A2 定位图和图例，确认原版内容未被意外修改。

商品参考见指南第 2 页。所有建筑几何、纸样和图解均由本项目数据和代码生成，未打包课件、商品照片或任何机型的打印指令。
