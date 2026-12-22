# 三维城区建筑用途面段

从仓库根目录执行。需要 Python 3.10+、NumPy、Node.js 和仓库锁定的 Three.js。程序优先使用当前 Python 环境，也可使用 [Live 构建说明](../../README.md) 中安装到 `tmp/live-py` 的 NumPy。无需 Blender、已合并的 3D 页面或旧面段表。

```powershell
# 完整重算并校验，不写文件
python -B live/closeup/uses/rebuild.py --check

# 校验通过后原子替换 tmp/live/closeup/face-runs.json
python -B live/closeup/uses/rebuild.py

# 将通过核验的轮廓表同步到 assets/closeup/use-faces.json.gz
python -B live/closeup/uses/rebuild.py --publish

# 回归测试，不改输入或输出文件
python -B live/closeup/uses/test_audit.py -v

# 轮廓发布、同版 348 编号纸样就绪后，核对实际门牌、搜索、高亮和材质
node live/closeup/uses/check_addresses.mjs
node --test --test-name-pattern "Studio outlines" live/studio/detail.test.mjs
```

**警告：部分用途依靠生成脚本的调用行号识别。** 只运行 `rebuild.py` 作为入口。它先比对 [baseline.py](baseline.py) 中的源码行数和 SHA-256，统一换行符后连同注释一起检查。同一行改内容也会中止。不能自动接受新哈希。校验失败时进程返回非零，原表仍可能存在，请勿把旧表当作新结果。

## 更换城区资产时

1. 备齐同一布局的 `assets/closeup/district.gz`、`assets/closeup/surfaces.gz` 和 `output/live/Silverville-Live.html`。运行 `--check`。程序读取 Live 的 `routes` 和动态网格，按 [合并版打包顺序](../../studio/bundle.mjs) 计算完整网格哈希。可在打包合并版前运行。
2. 如果源码变化，先检查差异。对 [civic.mjs](civic.mjs) 的 `plots` 检查 `src/civic.js`、`src/energy.js` 中各地块回调的调用行范围和设备底座排除行。对 [replay.py](replay.py) 的 `Fixtures.add` 检查 `live/railway.py`、`live/promenade.py` 里的站房、舞台和售卖亭调用行。两处都按 **从 1 开始、含两端** 的源文件行号匹配。核对用途后再手动更新规则和 `SOURCES` 中对应的行数、哈希。其他生成器变化也需复核顶点、材质和导出顺序。
3. 再跑 `--check`。若报告资产变化，核实来源后手动更新 `ASSETS` 中对应条目。哈希以解压后的字节为准，单纯改变 gzip 压缩参数无需改表。切勿直接使用压缩文件本身的哈希。
4. 再次运行 `--check`。检查各用途面数、覆盖、顶点冲突和网格哈希。新输出与 `OUTPUT` 不同时会打印候选摘要并拒绝写出。确认差异符合建模变更后才更新 `OUTPUT`，再运行校验、回归测试和默认写出命令。若遇几何或用途冲突，须先修正规则。下游需同步绑定新网格和新表。

## 分类与格式

- `sha256` 对应解压后的静态城区，`sha256Mesh` 对应完整的动态加静态网格。消费前核对版本，仅应用于 `kind === 0 && street && !glass && !surface` 的同名批次，并检查 `geo.index.count === triangles * 3`。
- `batches[name].runs` 中每项为 `[首个三角面序号, 三角面数, 用途标识]`。序号从 0 开始，索引数组区间为 `[3*start, 3*(start+count))`。所有原模型表面保留原色。仅用这些面构建独立的可见轮廓。数字是 `model.lots` 下标，字符串是公共设施编号、`T1`、`bandstand`、`kiosk85` 或 `kiosk63`。六处精细商铺仍用数字，见 `replay.SHOPS`，其中 330 的原始类型为 `loft`。
- [replay.py](replay.py) 只在内存里重放几何生成函数。住宅与普通楼按毫米整数顶点查地块，检查每个三角形三个顶点归属一致并核对逐地块面数。公共建筑按局部坐标逐面逐顶点复核，容差 2 mm。精细商铺选石墙、后墙和高处屋顶，避开玻璃、室内陈设和街面。车站和河心岛只选指定结构。
- [rebuild.py](rebuild.py) 将 Live 内嵌地块的种子、坐标、朝向和道路与 [421 条搬迁记录](../../riverfront/frontages.json) 逐项比对，检查下标唯一，并按[门牌表](../../riverfront/addresses.json)核对 306 个住宅编号、类型和户数。两份 JSON 同样纳入 `SOURCES` 校验。
- [geometry.py](geometry.py) 检查面索引、材质一致性、禁染材质、发光顶点及跨标签共享顶点。板内接地版基准含 926 个地块、102 个有轮廓的批次、39,878 段、285,238 个选中三角面。用途来自模型标签，背景楼的具体经营用途无法由几何推断。

## 板内接地版复核

**区分 `C` 和 `J`｜Outlines and diagrams**　`C` 按本表显示建筑用途轮廓。在合并页按 `V`，选「北双层桥」「南双层桥」「北桥立交」「南桥立交」或「铁路隔音」，再按 `J` 或点「图解」。选机位和打开图解都会跳到演示时刻，按 `P` 暂停或继续。[交通图解](../../studio/transport.js)随界面语言切换，标注和路径不写入 `batches` 或 `runs`。 / `C` shows building outlines. Press `V`, choose North bridge, South bridge, North ramps, South ramps or Rail barriers, then press `J` or click Explain. Selecting a view or opening its diagram jumps to the cue. Press `P` to pause or resume. The bilingual labels and paths are separate from the building-use table.

- [规划脚本](../../plan.py) 将[引道线位](../../riverfront/approaches/layout.json) 原精度写入 `riverfront.approaches`，其余场址字段仍取自 [sites.json](../../riverfront/sites.json)。两份输入均须复核指纹。`roads[23]` 的 49 个点应与 `sideStreet` 保留四位小数后的结果一致。
- 精细城区的四端接路按 [引道线位](../../riverfront/approaches/layout.json) 复核。T2W 接 market street（198.06 m）、T2E 接 east bank（262.13 m）、T5W 接 market street（198.94 m）、T5E 接 university street（198.33 m）。主桥、引道与步行桥共 209,840 面，分为 2 个批次。
- [地址检查](check_addresses.mjs) 将纸样中四条引道的 862 个原始断面及按支点里程插入的补充断面与 Live 逐一比对。世界坐标 (x, y, z) 以米计，板面坐标为 (420 + x/1.8, 323 − y/1.8, z/1.8) mm。缺少任何一端、接入道路不符或高程变化都会报错。
- 近岸立交调整 25 个地块，新增 6 条搬迁记录并改写 19 条。住宅门牌与户数不变。已按三角面坐标、材质和顶点颜色核对其他所有用途标签。
- 轨旁隔音屏共 8 段、210 跨。核对 [隔音屏](../../riverfront/noise.py) 的测算结果、规划中的 `railScreens` 和导出网格。同名 `Trackside | Noise screens` 的不透明构件与玻璃分开校验。桥梁及隔音屏都不加入建筑轮廓。
- [地面](../../ground.py)和[城区](../../city.py)生成 E3 入口长 3 m、宽 4 m 的顺坡，高程由 0.070 m 升到 0.145 m。两个铺装三角面均不高亮。[河岸](../../riparian.py)和[植被](../../../blender/banks.py)按草丛半径避开 T3，保留桥下碎石。复核这些改动后再更新对应源码指纹。
- [交通生成器](../../mobility.py)调用[滨岸时序脚本](../../riverfront/quay_timing.py)调整 156 名行人、48 名骑行者的时序。即使动态网格不变，也要复核 Live 的 `routes` 哈希。原 1,005 个演员按类型核对，另行加载的[上层四车](../../studio/upperflow.js)不计入该数或建筑轮廓。

## 独立 E3 与原工业地块

- 复核 [sites.json](../../riverfront/sites.json) 与 [nuclear.py](../../riverfront/nuclear.py) 后再更新两者的源码指纹。E3 在东岸下游 (80, −406) m，朝向 4.91 rad，外形 30 × 43 × 15 m。检查四种电源及 E3 的配电点和地图标记，保留原地块下标。E3 为课堂概念选址，公共供水和下游监测仍需协调。
- `src/energy.js` 第 127、128、129、133、134、136 行对应旧沼气场地、罐体和连接件。核对 [civic.mjs](civic.mjs) 的 `retired` 及测试中的原批次重放结果。合计移除 1,596 面，保留第 137 行的热电联产场地。原 `lots[7]` 的 `industry` 批次由 4,448 面减到 2,852 面，只高亮 B3 的 208 面和 E4 的 1,220 面。
- `E3 Microstation` 单独重放 1,412 面，逐面复核局部坐标、材质和顺序。排除 12 面台基、24 面玻璃，选中 1,376 面。旧 E3 轮廓为 1,168 面，替换后净增 208 面。
- [地址检查](check_addresses.mjs) 从 Live 读取真实住宅门牌，与 `studio-board.gz` 中的编号、地块下标和户数逐项比对，并走网页的搜索和轮廓函数。T2、T5 在纸样中属于交通分区，F1、F2 随 `wetlands.gz` 输出，街具由 `items.gz` 加载。这些几何均不进入建筑轮廓。

## 滨河版屋面复核

[住宅生成器](../../neighborhood.py) 按坐标计算街区分组，影响联排层数和平坡屋顶选择，也会影响独栋的材质抽样及后续烟囱生成。搬迁后即使保留种子，面数也可能变化。按地块核对重放结果与导出网格后，再复核 [test_audit.py](test_audit.py) 中的屋面分布。光伏板不计入屋面。

| 住宅 | 每栋屋面三角面数 × 栋数 | 合计 |
| --- | --- | ---: |
| 独栋 | 12 × 74 ＋ 24 × 87 ＋ 26 × 39 | 3,990 |
| 联排 | 24 × 67 ＋ 26 × 33 | 2,466 |
| 公寓 | 38 × 6 | 228 |

共 6,684 面。公寓每栋包括退台板、顶板、电梯机房顶盖和锌板屋面。
