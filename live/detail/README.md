# Silverville 街景精修与演示

## 给演示同学

**直接双击 [Silverville-3D.html](../../Silverville-3D.html)**，用新版 Chrome 或 Edge 离线打开。右上角齿轮可切到 English。笔记本先选「均衡」，若移动时有卡顿选「轻量」。按 `Esc` 释放鼠标。

| 演示内容 | 操作 | English |
| --- | --- | --- |
| 对照滨水住区与外围办公 | 按 `V` 对照布局，切换精细城区或实体版。顶部有 10 个实景机位 | Press `V` to compare layouts and choose from ten live views. |
| 讲解桥梁和隔音 | 在 `V` 中选下表任一交通机位，按 `J` 或点「图解」。按 `P` 暂停或继续 | Select a transport view, press `J` or click Explain, then use `P` to pause or resume. |
| 从全城认建筑 | 「三维沙盘」搜索 `Apartments`，再查 `A06`，点「到这里」 | In City Atlas, search for Apartments, then A06. Choose Walk here. |
| 解释用途 | 按 `C` 切换 18 类建筑的外轮廓。原有墙面、玻璃和屋顶材质保持不变 | Press C for colour outlines by use. |
| 看真实构件 | 回到「城市漫游」，点左上「精修巡览」或按 `K`。下拉框直达机位，`Shift + K` 后退 | In City Walk press K for the next close-up, Shift + K for the previous one. |
| 同一机位对比 | 按 `P` 暂停人车，再按 `U` 隐藏或显示新增构件。远景只保留部分细节 | Pause with P and use U to compare the geometry. |
| 对比光线和视野 | `T` 切换日间、日落、夜间。进入新的特写时恢复日间。按 `H` 隐藏界面，按 `1` 回到全景 | Use T for lighting, H for a clean view and 1 for the panorama. |
| 单独看高清图 | 打开 [24 组高清对照](../../output/Silverville-Details.html)，拖动分界，滚轮放大，放大后拖动画面平移 | Drag the divider. Scroll to zoom and drag to pan. Use the arrows for other views. |

**高清对照快捷键**　`←` / `→` 或 `Shift + K` / `K` 换机位，`L` 换语言，`U` 切原景或精修，`C` 恢复左右对照，`F` 展开大图，`0` 复位缩放。小地图的圆点和扇形表示摄像机与朝向。网页中同一个编号对应同一处空间位置。原来的 24 张 Q、D 摄影图仍在合并版「摄影集」。

### 五个交通图解机位

在合并页按 `V`，点选以下机位会自动跳到适合讲解的时刻。按 `J` 打开图解时会重新定位到该时刻，再按一次收起。图解跟随齿轮中的中英文设置。移动或转动镜头后图解消失，可按 `V` 重选机位。

**Five transport views.** In the combined demo, press `V` and select a view below. Selecting the view or opening its diagram jumps to the cue time. Press `J` again to hide the diagram. Choose English or Chinese in settings. Moving or turning the camera clears the guide. Reselect the view with `V` to return.

| `V` 实景机位 / Live view | 时刻 / Cue | `J` 图解 / Explain |
| --- | ---: | --- |
| 北双层桥 / North bridge | 31.5 s | 看两道拱肋的四个拱脚如何经支座、横梁接到桥墩。 / Trace the four arch feet through the bearings and crossbeams to the piers. |
| 南双层桥 / South bridge | 49 s | 上层跨过滨河路，下层接岸边街道。每层 4 车道，下层净高 6 m。 / The upper deck crosses the riverfront streets and the lower deck meets them. Each carries four lanes, with 6 m of clearance below. |
| 北桥立交 / North ramps | 45.5 s | 沿约 262 m 的回转匝道下桥，左转进东岸路，南行约 109 m 后右转上桥下层。 / Follow the 262 m ramp, turn left onto East Bank Road, head south about 109 m and turn right onto the lower deck. |
| 南桥立交 / South ramps | 62 s | 从市场街经上层到大学街，南行约 44 m，右转接下层回程。 / Cross from Market Street to University Street, head south about 44 m and turn right to return on the lower deck. |
| 铁路隔音 / Rail barriers | 7.2 s | 看住宅侧的吸声下板和透光上板。实际降噪量需现场测量。 / Find the absorptive lower panels and clear upper panels facing the homes. Noise reduction needs field measurements. |

### 可以直接讲的四个例子

| 机位 | 现场讲解 | English |
| --- | --- | --- |
| U01 市政厅 | 在钟面上看每分钟的刻度和外圈的紧固件，用 `U` 看它们是怎样叠到原来的建筑上的。 | Toggle U to see the minute marks, fasteners and dial on the existing clock tower. |
| U05 银溪站 | 在站台上能直接看到站名和电梯方向。对面有另一侧站台，雨棚与候车座椅服务等车的人。 | From the platform we can read the station name, find the lift and wait under cover. |
| U08 步行桥 | 先看人和自行车如何通过，再看栏杆内侧的照明。步道的净宽留给了通行。 | Walkers and cyclists share this crossing. The lamps sit inside the railing, clear of the deck. |
| U23 岛岸 | 护岸的大块石头叫块石护岸或抛石护岸。低处留出浅水植物的位置，沿岸能看到草丛。抗冲刷效果还要看水流和岸坡条件。 | The riprap helps protect the bank. We leave room for plants at the waterline. The stone size and slope still need a river engineering check. |

## 文件边界

- 漫游、精修工程和 UE5 素材使用同一份 **348 编号**的滨水城区。住宅、写字楼和部分背景建筑已调整，E3 迁到东岸下游，F1、F2 在北端上游，原有 926 个地块的顺序、建筑尺寸和轨道保留。南北车桥各有上、下两个四车道桥面，四条上层引道均落在图幅内。两张实测底板的 [1∶1200 首期沙盘](../../Silverville-A2.html) 单独维护。课堂制作、数量和能源论证以对应的首期文件为准。请勿用本版街景反推下料尺寸。
- [Silverville-Ultra.blend](../../output/models/Silverville-Ultra.blend) 保留 Closeup 的 166 张内嵌图像、原 2,880 帧及 24 处切镜。在 Blender 5.3 的场景选择器切至 **Ultra • 24 特写 | Detail tour**，切到相机视图即可看 U01。每 120 帧换一处，U02 在 121 帧，U24 在 2761 帧。新旧场景共享模型与材质，独立保留切镜。隐藏 `Ultra • 银溪精修` 内的三个网格集合即可回看原景，保留检查相机集合。
- [UE5 离线包](../../output/Silverville-UE5.zip)整包解压。先在空白测试关卡尝试 [北岸书店](../../output/UE5/Try_M02_Ultra.glb)。全城导入顺序见 [UE5 包说明](../../output/UE5/README.md)、[分块导入](UE5.md)、[相机](CAMERAS.md)、[走行检查盒](PROXIES.md)与[素材许可](ASSETS.md)。
- Unreal Editor 未实机运行。包内为静态 glTF、GLB 和可选脚本。UE 内的实例管理、碰撞、材质、光照、水面、交通动画和性能调校仍需在目标工程完成。

## 桥梁与出行

- 精细版 T2 西接市场街、东接东岸路，T5 西接市场街、东接大学街。四条弯匝道的最后 12.05 m 均与地面街道平接。公交跨河走下层。网页与 Ultra 的 4 辆示意车从横街转上桥，过河后经对岸横街转回下层。它们与原有的 1,005 个动态主体、57 条时间路径分开统计。动画只示意路线，信号配时未经实测，承载力未经工程验算。
- T2 links Market Street to East Bank Road and T5 links Market Street to University Street. All four ramps are level for the final 12.05 m. Buses use the lower deck. Four demonstration cars take the upper deck and return below via cross streets. The animation illustrates routes. Signal timings and structural capacity remain unverified.
- 实体版为易搭建直坡。上层接直行车和 U1、U3，下层在桥头转入滨河路。两版通行能力和公交路线按各自路网解释，切勿混用。详见[纸桥制作](../board/phase1/README.md)和[接地方案](../riverfront/approaches/README.md)。

## 几何与精度

69 个建模模块覆盖 926 个地块与独立的场景构件。946 条记录包括共用一个地块的多个设施和无地块的桥梁、站牌、湿地等。独栋、联排和背景楼按地块宽深、朝向和原建筑种子分别生成。建筑编号、地块、下料件和住宅户数分别计数。基础场景的 600 户含 200 栋独栋、100 户联排和 6 栋各 50 户的公寓。

| 精修层 / Detail tier | 本层三角面 / Added | 累计三角面 / Total | UE5 版本 / Export | 分块 / Tiles |
| --- | ---: | ---: | --- | ---: |
| 0 主轮廓 / Silhouette | 671,150 | 671,150 | LOD2 | 85 |
| 1 中等细节 / Mid-range | 1,185,752 | 1,856,902 | LOD1 | 85 |
| 2 近景细节 / Close-up | 1,207,362 | 3,064,264 | Detail（LOD0） | 85 |

本版精修共 **119,016 个构件、304 种表面参数**。网页按 128 m 格网分为 599 批，坐标量化步长 0.1 mm，按相机距离显示不同层级。Blender 按地点和层级组织为 2,838 个网格。表中每档都含前面各层，三档可择一使用。基础城区另计。 / This edition contains **119,016 primitives and 304 material definitions**. The web viewer groups them into 599 batches. Each export includes the preceding tiers. Use one version at a time and count the base city separately.

复核时用 `tmp/live/detail/manifest.json` 的 `stats.tierTriangles` 对照 `Detail`、`LOD/LOD1` 和 `LOD/LOD2` 各自的 `placements.json` 及分块 GLB。完整合包与 Detail 分块是同一套几何。导出三角面数与每帧实际绘制量分开统计。位置、法线和材质误差以同版 [Blender 回读报告](../../output/UE5/validation.json) 为准。 / Compare the build manifest with each placement list and its GLB tiles. The combined GLB and the Detail tiles contain the same geometry. Use the matching Blender round-trip report for position, normal and material checks.

## 从源码重建

在仓库根目录执行。需要 Python 3.11+、NumPy、Node.js、项目锁定的依赖。住宅检查盒另需 Shapely 2.x。Blender 使用 5.3。基础文件为 `output/live/Silverville-Live.html`、`output/models/Silverville-Closeup.blend` 与 `assets/closeup/`，构建方法见 [Live](../README.md) 和 [摄影版](../closeup/README.md)。先检查同名文件，保留已有调整。标有“新目录”的步骤会保护同名成果。

```powershell
# 仅重打网页时，已有三份精修资产即可
npm run build:studio
npm test

# 修改识别规则时，先跑面段检查，再同步外轮廓数据
python -B live/closeup/uses/rebuild.py --check
python -B live/closeup/uses/test_audit.py -v
python -B live/closeup/uses/rebuild.py --publish

# 重建各平台共用的构件和机位
python -B live/detail/compile.py
python -B live/detail/audit.py --report tmp/scratch/urban-audit/review.json
python -B live/detail/web.py
python -B live/detail/views.py
npm run build:studio
node --test live/studio/detail.test.mjs
```

`compile.py` 读取同版 Live 路线与 348 编号纸样，在 `tmp/live/detail/` 写入每处的 NPZ 和清单。清单绑定路线与逐文件 SHA-256。审计报告使用新文件名。新增模块在 [sites](sites/) 定义 `build(k)`，由 [compile.py](compile.py) 注册地点和局部坐标。主城公共建筑、沿岸店面、普通建筑的基准点各不相同，使用同一个 Kit 变换生成相机和网格。

### Blender 和成对照片

先让 PowerShell 变量 `$blender` 指向本机 Blender 5.3 可执行文件。以下示例在临时新目录生成工程，打开后核对切镜，再将通过验收的文件复制到交付目录。已有 `output/images/ultra` 时给 `render.py --out` 指定新的空目录。

```powershell
& $blender --background --factory-startup --disable-autoexec output/models/Silverville-Closeup.blend --python-exit-code 1 --python live/detail/blender.py -- --input-dir tmp/live/detail --output-dir tmp/scratch/ultra-build
$ultra = 'tmp/scratch/ultra-build/Silverville-Ultra.blend'
& $blender --background --factory-startup --disable-autoexec $ultra --python-exit-code 1 --python live/detail/render.py -- --proof --out tmp/scratch/ultra-proofs U01 U05 U22
& $blender --background --factory-startup --disable-autoexec $ultra --python-exit-code 1 --python live/detail/render.py --
& $blender --background --factory-startup --disable-autoexec $ultra --python-exit-code 1 --python live/detail/render.py -- --base
python -B live/detail/album.py
```

正式照片为 Cycles 2560 × 1440，最高 64 采样。两次渲染使用同一机位、第 84 帧和同一组逐镜头曝光修正。第二次隐藏精修层。脚本不保存场景变化。对照页直接嵌入原始 JPEG。构图、反射、人物和光照以该时刻为准，实时漫游默认日间特写，随模拟时间变化。

### UE5 静态数据

按 [Base 构建说明](../ue5/README.md) 生成 `output/UE5/Base`。示例命令假设其余输出位置为空。若有旧成果，先在新的 `tmp/scratch/` 子目录使用 `export_ue.py --out` 生成候选版本。

```powershell
python -B live/ue5/check_release.py
python -B live/detail/export_ue.py
python -B live/detail/check_tiles.py --root output/UE5/Detail
python -B live/detail/unreal_import.py --dry-run --limit 3
python -B live/detail/unreal_cameras.py --dry-run --limit 3
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python live/detail/roundtrip.py
python -B live/detail/lods.py --out tmp/scratch/ultra-lods
Copy-Item -LiteralPath tmp/scratch/ultra-lods -Destination output/UE5/LOD -Recurse
python -B live/detail/lods.py --out output/UE5/LOD --check-only
python -B live/detail/ue_proxies.py --export
Copy-Item -LiteralPath tmp/scratch/ue-proxy-4 -Destination output/UE5/Proxies -Recurse
python -B live/detail/sample.py
python -B live/detail/package.py --zip output/Silverville-UE5.zip
```

打包脚本比对源文件、贴图、清单和 Blender 回读结果，随后检查压缩包 CRC 和逐文件 SHA-256。重建时对照 [分层素材表](ASSETS.md)与原作者条款，保留素材来源。
