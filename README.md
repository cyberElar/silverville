# Silverville 银溪平原

**漫游与沙盘合并演示**　打开 [Silverville-3D.html](Silverville-3D.html)，按 `K` 看建筑特写，`U` 对比精修前后，`C` 切换轮廓。另有 [24 组高清对照](output/Silverville-Details.html)及 [UE5 试导包](output/Silverville-UE5.zip)。

**1∶1200 首期实体方案**　打开 [互动沙盘](Silverville-A2.html)，按 L 切英文，按 T 开始八站讲解。 N 下一站，P 上一站，Esc 返回。短会可从下拉框选第 1、4、7 站。下载后离线打开，推荐 Chrome 或 Edge。

**Physical model check-in.** Open Silverville-A2.html, press L for English and T for the tour. Use N and P to move between stops. Open the evidence for a stop, then press Esc to return. The three planning roles are perspectives on one shared project.

[整套课堂文件](output/Silverville-Teacher.zip) · [双语操作与反馈页](output/pdf/Silverville-Demo.pdf) · [可编辑 Word 草稿](output/Silverville-Scratch.docx) · [三视角研究笔记](docs/planning/scratch/README.md)

| 想做什么 | 从这里开始 |
| --- | --- |
| 先试学校 3D 打印机 | [学校小件包](output/Silverville-School.zip) · [部件对位图](output/pdf/Silverville-Park.pdf) · [无车岛近景](output/images/Silverville-Island.png) |
| 做实体模型 | [双人手工包](output/Silverville-Workshop.zip) · [制作指南](output/pdf/Silverville-Workshop.pdf) · [采购表](output/Silverville-Supplies.xlsx) |
| 查首期规划 | [展示总图](output/Silverville-Overview.png) · [带实物参照的渲染](output/images/Silverville-Desk.jpg) · [首期 Blender](output/models/Silverville-1200.blend) |
| 核对承载力 | [互动试算](Silverville-Capacity.html) · [案例与邻城协商表](output/pdf/Silverville-Capacity.pdf) · [计算口径](live/board/phase1/README.md) |
| 演示街景与沙盘 | [合并网页](Silverville-3D.html) · [双语规划与模拟](docs/planning/README.md) · [1080p 短片](output/live/Silverville-Live.mp4) |
| 编辑模型 | [Blender 和 GLB 文件](output/models/) · [机位与重建步骤](live/README.md) |
| 找图片或旧版 | [渲染图](output/images/) · [Live 漫游、图例和旧图纸](output/live/) · [早期网页](output/legacy/) |

在 GitHub 上先点 **Download raw file** 下载网页。若本地缺少 3D 网页，按下方[本地开发](#本地开发)步骤生成。

## 3D 演示

**需要同时演示街景和沙盘时，直接打开 [Silverville-3D.html](Silverville-3D.html)。** 按 `C` 开关建筑用途彩色轮廓，按 `K` 进入 24 处实时特写，`Shift + K` 返回上一处，`U` 在同一机位对比原景和精修。按 `1` 回到全景，按 `H` 隐藏界面。右上角齿轮可切换 English。

**City Walk & City Atlas** share one offline file. Press `C` for colour outlines, `K` and `Shift + K` for detail views, `U` to compare the original and detailed models, and `1` for the panorama.

[Blender 精修工程](output/models/Silverville-Ultra.blend)的场景选择器里有「Ultra • 24 特写 | Detail tour」。[UE5 试导包](output/Silverville-UE5.zip)包含基础城区、精修层和简化分块。先读[导入指引](output/UE5/README.md)。[详细操作与重建](live/detail/README.md)列出了文件版本、适用范围和检查方法。

精细漫游、合并网页和视频保留原有场景与机位。它们采用较早的城区坐标和能源布局。课堂下料与逐栋核对请使用上方的首期文件。

城市漫游、三维沙盘、公交和供电情景、热岛与遮阴、雨后摄影集及双 A2 工具均已内嵌。

在「三维沙盘」搜索 `A06`，点「到这里」进入街景。漫游时按 Esc 释放鼠标，点击「摄影集」里的「全部机位」浏览 24 张 2560 × 1440 的雨后照片。点击照片查看原尺寸，拖动平移，左右方向键换图，右上角可下载当前原图。选择「进入这个机位」可回到相近的三维视角。右上角 A2 提供手工版、CSV 和打印图纸。

**Blender 特写版**使用本地生成的 `output/models/Silverville-Closeup.blend`。第 121 帧看长椅和分类桶，第 601 帧看咖啡桌，第 1081 帧看开阔的河流平原。见[全部机位和重建步骤](live/closeup/README.md)及[素材来源](assets/closeup/SOURCES.md)。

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
| 展示平原城区与街具特写 | [全部照片预览](assets/closeup/contact.jpg) · [平原上的城市](assets/closeup/plates/D6.jpg) · [沿街长椅](assets/closeup/plates/D1.jpg) · [露台早餐](assets/closeup/plates/D3.jpg) |
| 重建特写版的基础工程 | [原雨后摄影版](output/models/Silverville-After-Rain.blend)，保留旧版地形 |
| 在 Blender 中实时看城区 | [日间实时版](output/models/Silverville-Realtime.blend)，按 Z 选择「渲染」，空格播放 |
| 展示完整城区 | [精细 Blender 母版](output/models/Silverville-Live.blend) · [1080p 短片](output/live/Silverville-Live.mp4) · [离线漫游](output/live/Silverville-Live.html) |

历史双 A2 版为 840 × 594 mm，早期 Field Kit 和 Housing 为 600 × 450 mm。首期图纸、CSV、模型已改用 760 × 570 mm 图幅。

## 本地开发

- 一体化演示在 `live/studio/`，沙盘在 `live/board/`，精细城区与视频见 [Live 构建说明](live/README.md)。
- `src/` 和 `blender/` 保存早期源码。`npm run build` 生成 [早期网页](output/legacy/Silverville.html)。
- `assets/` 存放素材，`output/` 存放成品及部分重建所需的源模型，请保留。教师课件放在本地 `private/`，临时数据放在 `tmp/`，两者均不提交。

运行 `npm ci` 安装依赖，`npm run build:studio` 重建合并网页，`npm start` 打开本地服务，`npm test` 核对地址、几何和交互。网页入口为 [localhost:5177](http://localhost:5177)。

只改沙盘网页时执行 `npm run build:a2`。修改总图、纸样、承载力模型或 Blender 文件时，按 [首期重建说明](live/board/phase1/README.md) 操作。旧版 `live/board/layout.py`、`paper.py`、`model.py` 和 `schoolkit/` 保留用于历史版本。
