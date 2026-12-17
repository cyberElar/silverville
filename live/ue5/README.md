# Silverville 静态基础城区导出

本目录从 [Silverville-Closeup.blend](../../output/models/Silverville-Closeup.blend) 的 `01 • Silverville | Floodplain` 场景生成 [output/UE5/Base](../../output/UE5/Base/README.md)。滨河版沿用精细城区的 348 编号体系和米制原点。为兼容 Detail 打包，清单保留 `layout: legacy-closeup-348`，以 `revision: riverfront` 和源文件 SHA-256 标识本次布局。只与同版 Detail 叠加。

[精细城区规划](../plan.py)按地块中心至最近河岸的直线距离布置住宅和办公区。306 处住宅地块（600 户）全部在 200 m 内，29 处办公及高层地块（`office`、`tower`、`spire`）中有 28 处在 400 m 以外，B2 办公地标留在河边。导出直接使用场景几何，地址数、地块数和分区节点数分开统计。1∶1200 沙盘有独立的坐标系。

## 本版变化

源工程 SHA-256 为 69116089ccc37e0492498556d191ad624aea7d6937d44fe19b225cdcc93121fc。沿用 926 个地块的编号和 600 户住宅。与上一版滨河方案相比，四条上层引道改在近岸落地，双拱桥增加四处支承，铁路与站台增加 210 跨隔音屏。

- 北部上游 F1、F2 在 `SVB_Farms.gltf` 中各保留一个节点，不再并入远景平原分格。两块规划用地分别为 6,120 和 2,847 m²。
- 南端下游 E3（80, −406 m）独立导出为 `SVB_Landmark_E3_Microstation.gltf`。东岸道路经 3 m 顺坡衔接前坪。接路坡面在 SVB_Riverbanks.gltf，沥青路面和前坪在 SVB_Streets.gltf。原地块索引 7 的 `industry` 保留，已移除旧沼气附属设施。微型核电仅为课堂概念选址，公共供水与下游用水仍需协调。
- `SVB_Crossings.gltf` 中，北桥 T2 与南桥 T5 各有两层，每层双向各两条机动车道，每桥合计八条。两座桥的上层共四条引道，四端均在板内落地，连接现有地面道路。T2 西、东端分别接 market street、east bank，T5 西、东端分别接 market street、university street。桥梁及引道分为两个源网格，另有铁路和隔音屏各一个。立体坡脚在首个 0.070 m 高程断面结束，至横街中心的 12.05–12.33 m 属于地面街道。河心岛步行桥和区域铁路均独立于机动车道计数。

## 重建

在仓库根目录使用 PowerShell 和 Blender 5.3.1。普通 Python 需要 NumPy 和 Pillow。验证脚本也会在 `tmp/live-py` 查找这两个依赖。Blender 使用内置 Python 和 NumPy。底色贴图在 FFmpeg 可用时采用 JPEG。为复现本次体量，请将 FFmpeg 放在 PATH。

```powershell
# 使用已有交付物重新校验，并在空场景中回读
& .\live\ue5\build.ps1 -VerifyOnly

# 在独立构建目录的根目录执行，使用该目录自己的脚本、源工程和空 Base 目录
& .\live\ue5\build.ps1 -Root $PWD.Path -Python python -Blender 'D:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe' -Preview
```

下载到另一台电脑后，可仅对 Base 运行以下检查。只需安装 Python、NumPy 和 Pillow。无需启动 Blender 或 Unreal。

```powershell
python -B live/ue5/validate.py output/UE5/Base --report output/UE5/Base/validation.json
python -B live/ue5/check_release.py
```

PowerShell 与 Python 共同读取 [固定的源工程 SHA-256](closeup.sha256)。源文件不存在或哈希变化时构建停止。重新保存的 Blender 文件即使外观一样也可能产生不同摘要。`-Root`、脚本所在仓库和当前目录必须一致。`-Python` 可指定装有依赖的 Python 3.11+ 解释器。

构建会覆盖同名文件。先保留手工改动，在空目录生成，再核对并随包保留 `Base/README.md` 和 `Base/SOURCES.md`。滨河版住宅由 10 格变成 7 格，移除 5 格并新增 2 格，另有一张共享贴图改名。请按整目录同步，避免旧几何和贴图残留。检查程序会报告多余文件，不自动删除。

## 导出约定

- `export_base.py` 运行在独立后台 Blender 中。只在内存中切换可见性、启用正式渲染的倒角、转换立体招牌并三角化多边形，结束后丢弃临时场景。真实树木、河岸植被及平原都取正式渲染对象。跳过预览树和课堂场景。Base 保留静态乘客与访客，排除 Closeup 的 1,005 个动态对象及尾迹。下层桥头人车错峰属于动态演示。四辆上层演示车由 Ultra 和网页单独加载，均不随 Base 导入。叶轮保留第 121 帧的静态姿态及原始枢轴。
- `gltf.py` 输出 glTF 2.0 索引三角面。保留法线和材质边界，为有贴图的表面保留 UV，并为法线贴图生成切线。优先使用 `Silverville surface`，否则使用当前 UV。剔除零面积与极小碎面。所有节点在同一个世界，模型使用米。Blender 的 X 东、Y 北、Z 上转换为 glTF 的 `(X, Z, −Y)`，同时转换顶点与节点矩阵。矩阵采用 glTF 列优先存储。镜像五金件在合并到父物件时修正绕序及切线手性。
- 住宅按 384 m、一般楼群按 512 m、道路附属物按 768 m、外围平原按 4096 m 区分，文件名的 `m01` / `p00` 代表带符号的空间格编号，先东后北。按面中心归属，跨格的面保持完整，所以局部边界可以重叠。各格的局部坐标原点为格中心，场景节点自带平移。单独导入网格时需保留节点变换。六家商铺和九个公共地标独立。连续道路、河道、堤岸和桥轨等保留为语义模块，减少不必要的接缝。
- `materials.py` 将共享材质编译为 glTF 金属度与粗糙度格式。详见[材质映射说明](materials.md)。贴图以内容哈希去重。材质图中的程序效果存在近似，特别是粗糙度、玻璃和发光。
- `assemble.py` 将分区重新编入三个分层入口，复用原始二进制及贴图文件。另将书店单体完整打包为 GLB，便于试导。林木与绿篱单独加载。
- `instances.py` 额外输出七个原型入口和一张按 256 m 格子分组的放置表，便于后续使用 Unreal 的实例组件。不要把原型入口叠加到同一批已放置物件上。

## 验收

1. `validate.py` 独立读取每个模块的 JSON、二进制和图片，检查本地引用、越界、退化三角面、法线与切线、实例矩阵、UV 依赖和世界包围盒。按模块统计，不重复计算分层入口与示例。
2. `check_release.py` 检查清单版本、模块和贴图哈希、各层归属、原型及实例计数、分格、样例 GLB 内嵌的几何和图片字节。滨河版有 110 个模块、143 张贴图、7,474,208 个存储三角面和 11,786 行实例。
3. `check_source.py` 对照源工程检查节点变换、实例表、5,968 棵树、5,334 个绿篱网格、841 盏灯、30 台相机和 24 条时间轴机位记录。七类几何使用固定随机种子各取 256 点，容差 2 mm。另从第一层入口读取桥梁、引道、铁路和站台隔音屏、沥青路面、人行道、路缘石、前坪、驳岸与接路坡面、两块农地、E3 和原工业地块的索引，按材质逐面比对 381,554 个三角面，结果见 `source_check.json` 的 `riverfrontTriangles`。从桥面法线朝上的三角面中提取四条 15 m 宽的自由边，并与同版 live/riverfront/approaches/layout.json 对照。每条车道沿中心及左右各 1.4 m 三线检查，测点间距至多 0.1 m。检查坡脚、横街中心和沿途高差并排除抬高铺装，结果见 `upperLandings`。这些几何检查不能证明实际通行能力。地址及岸距另按规划数据核对。
4. `readback.py` 在空白 Blender 场景里依次导入样例和五组主场景。逐组检查物件数、共享网格数、三角面数、材质和世界包围盒。在 Blender 回读场景中，沿 E3 接路的左、中、右三线共检查 15 个高程点，并核对 73,341 个岸草和花穗三角面，均未侵入 T3 步行桥范围。可选的 `preview.py` 只用导出资料重建 Q1 取景处的部分环境，使用简化天空和局部灯光。

5. 运行下列独立核验，需先完成前四项并备好同版精细城区规划。使用系统 Python 的 NumPy 和 Shapely。检查桥拱与支承、四条引道、隔音板及其透明材质，另从五层实际索引检查 16 条平接车道与 16 条转向轨迹的铺装覆盖和实体遮挡。遮挡检查范围为路面上方 2 mm 至 2.5 m，标线和坡面自身分开判定。结果只反映模型。

~~~powershell
python -B live/ue5/check_interchange.py --plan tmp/live/plan.json
~~~

这次验证止于 Blender 回读。后续还应在目标 UE 版本中检查多缓冲区导入、单位与轴向、透明排序、阴影、物件实例化、LOD、碰撞和实际帧率。
