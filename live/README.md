# Silverville Live

精细城区 1∶1800 有 348 个门牌或设施号、25 段联排、273 件主体。[实体首期 1∶1200](board/phase1/README.md) 有 343 个编号、24 段联排、267 件主体。两版均为 600 户，住宅靠河，办公以外围为主。北端上游为 F1、F2 农田，南端下游为 E3 微型核电概念场址。 / Both models house 600 households. The 1:1800 atlas has 348 IDs, 25 row-house strips and 273 main pieces. The 1:1200 board has 343 IDs, 24 strips and 267 pieces. Farms F1 and F2 lie upstream and the proposed E3 microreactor downstream.

## 一体化演示与雨后街景

[精修与 UE5 交付说明](detail/README.md)列出建筑、场景与机位的重建顺序。按 `C` 开关 18 类轮廓，原有材质保持不变。漫游时按 `K` / `Shift + K` 巡览特写，按 `U` 开关真实构件。齿轮中的“建筑与场景精修”与此键联动。高处或远处只显示符合画质和距离的部分，靠近时可看到第三层细节。

打开 `Silverville-3D.html`，按 `V` 对照布局或从 10 个实景机位中选景。要讲交通，按 **`V` → 北双层桥 / 南双层桥 / 北桥立交 / 南桥立交 / 铁路隔音 → `J`**。点选这五个机位中的任一个，画面会跳到相应的演示时刻。按 `J` 或点「图解」可回到该时刻，标注随界面语言切换。按 `P` 暂停或继续，再按 `J` 收起。移动或转动镜头后，按 `V` 重选机位即可再次讲解。详见[机位与演示时刻](detail/README.md#五个交通图解机位)。

Press **`V` → North bridge / South bridge / North ramps / South ramps / Rail barriers → `J`**. Choosing one of these five live views jumps to its cue. Press `J` or click Explain to return to the cue with labels in the selected language. Press `P` to pause or resume and `J` to hide the diagram. If you move or turn the camera, select the view again with `V`.

两桥上下各 4 车道，每层每向 2 条。精细版用弯匝道接横街，实体首期用四条直纸坡。 / Both bridges carry four lanes per deck, two each way. Live uses curved ramps to cross streets. The physical board uses four straight paper ramps.

漫游默认使用「清晰」，飞行时保留远处的淡雾。齿轮中可切「薄雾」或「无雾」，三维沙盘始终无雾。沙盘可拖动地图、滚轮缩放、查询类别和编号。选地点后点「到这里」进入街景，直接点「城市漫游」恢复原镜头。按 Esc 退出鼠标锁定。语言选项适用于主界面和内嵌搭建工具，原始 PDF、CSV 和场景招牌沿用原文。 / City Walk defaults to Clear with distant haze. Choose Misty or Off in settings. City Atlas stays fog-free. Select a place and choose Walk here, or return to City Walk to restore the previous view.

公交面板读取 `docs/planning/bus.html` 中向上取整的户级距离。400 m 比较按户数加权，备选站位只改变覆盖试算。供电采用一小时假设负荷，区域风、核、气通过 G1 接入，本地光伏按傍晚零出力计算。电源类别在图中标出，购电假设单独列示。热环境页按北纬 23°、春分、当地真太阳时投影简化建筑体块。站棚独立算例和香港空气观测的出处见[模拟研究](../docs/planning/simulations.md)。

The bus panel rounds walks up to whole meters and counts households. Proposed stops change walking estimates only. The one-hour power scenario assumes zero local PV and imports wind, nuclear and gas power through G1. The shade layer projects simplified buildings at the equinox.

网页使用[河流平原与街景特写版](closeup/README.md)的静态城区、Live 的路网和动态交通。住宅只加载一次，独栋与联排保留坡屋顶、前院和入户门。六处商铺使用立体陈列，其他亮窗主要使用 16 幅室内渲染。步行遵守原地块边界。摄影集使用 Cycles 输出，实时视角使用 WebGL，材质、反射、视角与人车时刻会有差异。

摄影集可点击原图放大查看、拖动平移并下载 JPEG。选择「进入这个机位」返回三维街景。在设置中选择「均衡」或「精细」，开启「水面与湿路倒影」即可在街道高度看积水反光。轻量模式减少法线细节并默认关闭倒影。高空镜头自动省略路面反射。网页版使用降采样的表面贴图，灯光结合街区光源分布与六家商铺的遮挡计算。

只改网页时，在根目录运行 `npm run build:studio`。打包程序从已发布的 Live 和存档 `assets/closeup/studio-board.gz` 中读取交通及 348 编号的匹配纸样数据，并嵌入 `assets/closeup/` 下的城区网格、近景街具、湿地、摄影集和材质，以及 `assets/pbr/` 里的室内与印刷图集。打开「摄影集 → 全部机位」可选 12 张 Q 组城市视角和 12 张 D 组细节视角。

[滨水调整与复核](riverfront/README.md)列出地块变换、路网、独立 E3 及内嵌总图的生成次序。

## 原雨后摄影版与构建顺序

更新布局后先重建相应独立网页，再运行以下第一条命令创建基础工程，随后按[街景特写版说明](closeup/README.md)构建平原与新街景。第二条命令只在更新旧版 12 张摄影集时使用。构建前请另存手工修改过的同名文件。

```powershell
& $blender -b --factory-startup --disable-autoexec output/models/Silverville-Live.blend --python-exit-code 1 -P live/quayside.py
& $blender -b --disable-autoexec output/models/Silverville-After-Rain.blend --python-exit-code 1 -P live/quay_export.py
```

`$blender` 指向本机 Blender 5.3 可执行文件。导出浏览器贴图需要 PATH 中有 FFmpeg。只更新网页材质和几何时，给 `quay_export.py` 命令追加 `-- --surfaces`。只重渲摄影集可追加 `-- --photos`。两个模式都会更新机位清单，改机位后应同步更新照片。重做室内和印刷图集时，在构建摄影版前先运行 `& $blender -b --disable-autoexec --python-exit-code 1 -P live/interiors.py` 和 `& .\live\press.ps1`。

摄影版内嵌贴图，数字小键盘 0 进入相机，F12 渲染。时间轴每 240 帧切换机位。摄影集导出统一取动画第 84 帧，方便比较同一时刻的光照与街道。时间轴播放时人车位置会变化。

| 原机位 | 帧 | 新机位 | 帧 |
| --- | ---: | --- | ---: |
| [Q3 北桥拱廊](../assets/quay/Q3.jpg) | 1 | [Q7 联排小街](../assets/quay/Q7.jpg) | 241 |
| [Q1 北岸书店](../assets/quay/Q1.jpg) | 481 | [Q8 北桥入口](../assets/quay/Q8.jpg) | 721 |
| [Q2 蓝调时刻](../assets/quay/Q2.jpg) | 961 | [Q9 河心公园](../assets/quay/Q9.jpg) | 1201 |
| [Q4 雨棚下](../assets/quay/Q4.jpg) | 1441 | [Q10 晚班城铁](../assets/quay/Q10.jpg) | 1681 |
| [Q5 街对面](../assets/quay/Q5.jpg) | 1921 | [Q11 银溪暮色](../assets/quay/Q11.jpg) | 2161 |
| [Q6 河岸散步](../assets/quay/Q6.jpg) | 2401 | [Q12 版画橱窗](../assets/quay/Q12.jpg) | 2641 |

街景取景与雨后材质参考 [Edinburgh Through the Lens](https://github.com/w1379/Edinburgh-Through-the-Lens) 的制作思路。几何和店铺由本项目脚本生成，素材来源见 [PBR 贴图与图集](../assets/pbr/SOURCES.md) 和 [天空](../assets/sky/SOURCES.md)。日间实时版、Live 母版和双 A2 手工版仍分别保留原有材质和视图。

在项目文件夹打开 `output/live/Silverville-Live.html`，可用新版 Chrome 或 Edge 离线浏览。点右上角「项目图例」或按 G，对照手册查看住宅、学校、市政、电力、交通和绿地，点英文图号会转到空间中的位置。

| 输入 | 动作 |
| --- | --- |
| 1 / 2 | 城市全景 / 河心岛 |
| 3 / 4 / 5 | 跟随公交、城铁、小艇 |
| 6 / G | 看总图 / 打开课堂图例 |
| W A S D、空格和 Shift | 水平移动、升高和降低 |
| 拖动、滚轮 | 转向或环视、变焦 |
| P / T / H | 暂停、切换光照、隐藏或恢复界面 |
| Esc | 退出图例或回到全景 |

机位切换会将公交、列车和船只调到较容易看清的时间点。移动相机可退出跟随。动态交通使用编排的轨迹，船只与列车有自己的往返周期。自由漫游相机可以穿过建筑物，未模拟完整的碰撞或真实客流。环境音默认关闭。

## 在 Blender 中查看完整城区

- 日常查看用 `output/models/Silverville-Realtime.blend`。打开后鼠标移到 3D 视口，按 Z 选择「渲染」，然后按空格播放。首次切换时 EEVEE 会编译着色器。按 Z 选择「实体」可快速调整机位。
- 实时版使用日间光照，视口采样 1 次，F12 出图采样 32 次。树木根据场景活动相机的位置和焦距选择三档细节。自由环视时，树木仍以活动相机为准。要让树木细节跟随新视角，可在实时版中用 Ctrl + Alt + 数字小键盘 0 把相机对齐当前视图。
- 精细视频使用 `output/models/Silverville-Live.blend`。文件选择 Cycles 的 GPU 计算，预览像素尺寸为 2，正式输出 1920 × 1080。Cycles 计算后端由各台电脑的 Blender 偏好设置决定。使用兼容的 NVIDIA RTX 显卡时，在「编辑 → 偏好设置 → 系统 → Cycles 渲染设备」里选择 OptiX 并勾选显卡。
- 两版共享行人的步态模型，每个人沿各自的轨迹移动。要编辑一人的路线，选择对应的集合实例。修改步态模型会影响同一组行人。

## 场景与实体

`output/models/Silverville-Live.blend` 用 Blender 5.3.1 保存。右上角场景菜单可切换到以下两个场景。

- `01 • Silverville Live` 是两分钟的城市动画。以米为单位。建议用实体模式按空格播放。室外植物使用视窗替身，正式渲染时才显示精细网格。载入后可在数字小键盘按 0 切换相机视图。
- `02 • Classroom` 是手工沙盘。以毫米为单位，横向 600 × 450。包含独立图例和 22 个地点标牌。完整动画中的城市外围用于营造环境，课堂模型只把 D、R、A 计作住房。
- `output/live/Silverville-Field-Kit.pdf` 第 1–6 页为索引、住房数量、概念电网、可剪标牌、制作方法和展示核对。第 7–15 页使用 A4 横向单面，打印时选择实际大小，先确认校准尺为 50 mm。两份讲义的尺寸不一致，采用哪种尺寸以老师确认为准。
- `output/live/Silverville-Housing.csv` 中的坐标从 600 × 450 mm 底图左上角量起，X 向右、Y 向下。角度为平面图上从水平向右逆时针旋转的角度。公寓 A01–A06 各 50 套，联排和独栋各地址算一户。地块尺寸可用于定位，建筑本身需要在地块内留出余量。

## 步行距离的口径

把住宅地块中心和站牌投影到最近路段，计入两端接入距离。道路中心线、河岸步道、过岛桥和岛上小径组成无向网络。跨段用 Dijkstra 算最短路，同段另比较两投影点之间的直达距离。公寓每栋计 50 户。精细版现状户均 200.4 m，最远 395.6 m。400 m、500 m 是比较尺度。估算不含过街绕行、红灯、楼内路程或候车时间。 / The model includes access at both ends and checks direct travel along a shared segment. Counting 50 homes per apartment block, the mean walk is 200.4 m and the longest is 395.6 m. The thresholds are for comparison. Crossing detours, signals, indoor travel and waiting time are excluded.

## 从源码构建

项目使用 Three.js、esbuild、Blender、Python 和 FFmpeg。所有命令在上一级项目根目录下从 PowerShell 运行。以下是重新构建的顺序，运行会写入同名生成文件，修改过模型时请先另存。日常查看无需执行这些命令。

```powershell
npm ci
uv pip install --target .\tmp\live-py shapely numpy pillow networkx
python -B live/plan.py
python -B live/mobility.py
python -B live/ground.py
python -B live/grid.py
python -B live/study.py
python -B live/check_motion.py 60
python -B live/kit.py
$blender = 'D:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P live/city.py
& $blender -b --factory-startup output/models/Silverville-Live.blend --python-exit-code 1 -P live/realtime.py
node live/bundle.mjs
node --test live/test.mjs
& $blender -b --factory-startup output/models/Silverville-Live.blend --python-exit-code 1 -P live/render.py -- school
& $blender -b --factory-startup output/models/Silverville-Live.blend --python-exit-code 1 -P live/render.py -- poster 1 3 6
Copy-Item -LiteralPath live/edit.json -Destination tmp/live/edit.json
python -B live/ambience.py
& $blender -b --factory-startup output/models/Silverville-Live.blend --python-exit-code 1 -P live/render.py -- movie
.\live\encode.ps1
```

`kit.py` 需要 ReportLab、pypdf 以及 Windows 微软雅黑和 Arial 字体。使用兼容版本的 Python。三维标志性建筑来自项目已有的 `output/models/Silverville.blend`，场景脚本还会读取 `blender/` 和 `assets/`。渲染器在 `tmp/live/frames` 中续接完成的帧，修改场景或剪辑后请在新的输出目录渲染。

## 来源和使用说明

项目依据老师提供的 Unit 6 Powerville Project 2026–27 和 Unit 6 Powerville & Slides 2026–27 设计。地块取课件 12–13 页右上角，河流朝图下方，风朝上方。具体街道、河道、站点、楼群、运动轨迹与数值均为设计假设。环境贴图来自 Poly Haven，见 `assets/sky/SOURCES.md` 和 `assets/pbr/SOURCES.md`。音频由程序合成。

老师要求实体作品、按顺序的 15–20 分钟汇报、个人 AI 反思、本人分工与角色问题。使用这些 AI 辅助文件时请记录团队做过的决定、取舍和独立核验。短片只是设计预览。请自己组织展示，所有数据和科学论断都需要核实并按 APA 说明来源。
