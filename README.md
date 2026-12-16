# Silverville 银溪平原

**同学和老师看一台笔记本时，打开 [互动沙盘](Silverville-A2.html)，按 L 切英文，按 T 开始八站讲解。** N 下一站，P 上一站，Esc 返回。短会可从下拉框选第 1、4、7 站。下载后离线打开，推荐 Chrome 或 Edge。

**Laptop check-in.** Open the model, press L for English and T for the tour. Use N and P to move between stops. Open the evidence for a stop, then press Esc to return. The three planning roles are perspectives on one shared project.

[整套课堂文件](output/Silverville-Teacher.zip) · [双语操作与反馈页](output/pdf/Silverville-Demo.pdf) · [可编辑 Word 草稿](output/Silverville-Scratch.docx) · [三视角研究笔记](docs/planning/scratch/README.md)

| 想做什么 | 从这里开始 |
| --- | --- |
| 先试学校 3D 打印机 | [学校小件包](output/Silverville-School.zip) · [部件对位图](output/pdf/Silverville-Park.pdf) · [无车岛近景](output/images/Silverville-Island.png) |
| 做实体模型 | [双人手工包](output/Silverville-Workshop.zip) · [制作指南](output/pdf/Silverville-Workshop.pdf) · [采购表](output/Silverville-Supplies.xlsx) |
| 查首期规划 | [展示总图](output/Silverville-Overview.png) · [带实物参照的渲染](output/images/Silverville-Desk.jpg) · [首期 Blender](output/models/Silverville-1200.blend) |
| 核对承载力 | [互动试算](Silverville-Capacity.html) · [案例与邻城协商表](output/pdf/Silverville-Capacity.pdf) · [计算口径](live/board/phase1/README.md) |
| 完整城市历史演示 | [精细版](Silverville-Live.html) · [视频](Silverville-Live.mp4) · [原 Blender 工程](Silverville-Live.blend) |

在 GitHub 文件页点 **Download raw file** 下载单个网页或压缩包。请先将课堂包解压到本地目录。首次核对优先读 Word 第 1 页和双语指南第 3 页。所有教学数字需区分图纸量算、课堂假设和现场实测。

## 实体搭建

两人合用一份 [双人手工包](output/Silverville-Workshop.zip)。先读 [制作指南](output/pdf/Silverville-Workshop.pdf) 第 2–4 页，选纸张与河岸。手工只需切条、叠板、画分户线和剪贴配件。采购表的 F5 选整张或拼贴，C8 选立体岸或平贴，价格待询。

实测底板每张约 40 × 60 cm，短边与长边各预留 ±1 cm 误差，两板竖放长边相接。实际图幅 76 × 57 cm，代表 912 × 684 m。每半幅 38 × 57 cm，从中缝向外对齐。按 **100% 实际大小，单面** 打印，先量 50 mm 校准线。A2 是出纸尺寸，A4 方案可拼出同样大小。

[互动沙盘](Silverville-A2.html) 可在手工与可选打印件之间切换并保留镜头、选区。搜索 `Apartments` 同时高亮六栋公寓，搜索 `R073` 找到 L18 段。选择任一住宅再点「承载力」可从该户比较上学与上班路线，另可导出逐时电力和邻城协商提案。600 户、343 个地址或设施号，对应 267 件主体，另做 5 件桥面。两段木桥各 17 × 4.8 mm，只通行人。8 段护脚和 2 组座椅可用底图表示，或用学校小件盘替换。

## 图纸与模型

| 用途 | 文件 |
| --- | --- |
| 贴到底板上的定位图，二选一 | [2 页 A2](output/pdf/Silverville-A2.pdf) · [12 页 A4](output/pdf/Silverville-Tiles.pdf) |
| 查编号和尺寸 | [全幅定位图](output/pdf/Silverville-Master.pdf) · [逐件下料](output/Silverville-Parts.csv) · [逐户对照](output/Silverville-Addresses.csv) · [模板汇总](output/Silverville-Cutlist.csv) |
| 切白模、风光设施和草皮 | [原大纸样](output/pdf/Silverville-Patterns.pdf) · [图例与标牌](output/pdf/Silverville-Key.pdf) |
| 做河岸与跨河桥 | [水面与五段桥](output/pdf/Silverville-Water.pdf) · [高差剖面](output/Silverville-River.png) · [桥面位置](output/Silverville-Bridges.csv) |
| 选用 3D 打印 | [模板与排盘](output/Silverville-Print.zip) · [首期 Blender 双视图](output/models/Silverville-1200.blend) |
| 与漫游组对齐 | [首期总图数据](output/Silverville-Plan.json) · [坐标及构建说明](live/board/phase1/README.md) |


## 历史工程与本地开发

根目录的 [早期 Blender 沙盘](Silverville-A2.blend)、早期 Field Kit、Live 漫游和视频保留原场景、坐标与能源标注，供历史参考。当前实体请使用 [新版 1∶1200 Blender](output/models/Silverville-1200.blend)。区域外围精细街景仍需其他会话迁移。

使用 Node 22 或更新版本。在项目根目录运行 `npm ci`、`npm start`，打开 [localhost:5177](http://localhost:5177)。调试英文导览可直接使用 [英文讲解](http://localhost:5177/#en-tour)。单独重打包用 `npm run build:a2`。全库检查用 `npm test`。图纸、打印与课堂资料重建见 [首期说明](live/board/phase1/README.md)，历史漫游见 [Live 说明](live/README.md)。
