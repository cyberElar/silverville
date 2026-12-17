# Silverville 街景精修与演示

## 给演示同学

**直接双击 [Silverville-3D.html](../../Silverville-3D.html)**，用新版 Chrome 或 Edge 离线打开。右上角齿轮可切到 English。笔记本先选「均衡」，若移动时有卡顿选「轻量」。按 `Esc` 释放鼠标。

| 演示内容 | 操作 | English |
| --- | --- | --- |
| 从全城认建筑 | 「三维沙盘」搜索 `Apartments`，再查 `A06`，点「到这里」 | In City Atlas, search for Apartments, then A06. Choose Walk here. |
| 解释用途 | 按 `C` 切换 18 类建筑的外轮廓。原有墙面、玻璃和屋顶材质保持不变 | Press C for colour outlines by use. |
| 看真实构件 | 回到「城市漫游」，点左上「精修巡览」或按 `K`。下拉框直达机位，`Shift + K` 后退 | In City Walk press K for the next close-up, Shift + K for the previous one. |
| 同一机位对比 | 按 `P` 暂停人车，再按 `U` 隐藏或显示新增构件。远景只保留部分细节 | Pause with P and use U to compare the geometry. |
| 对比光线和视野 | `T` 切换日间、日落、夜间。进入新的特写时恢复日间。按 `H` 隐藏界面，按 `1` 回到全景 | Use T for lighting, H for a clean view and 1 for the panorama. |
| 单独看高清图 | 打开 [24 组高清对照](../../output/Silverville-Details.html)，拖动分界，滚轮放大，放大后拖动画面平移 | Drag the divider. Scroll to zoom and drag to pan. Use the arrows for other views. |

**高清对照快捷键**　`←` / `→` 或 `Shift + K` / `K` 换机位，`L` 换语言，`U` 切原景或精修，`C` 恢复左右对照，`F` 展开大图，`0` 复位缩放。小地图的圆点和扇形表示摄像机与朝向。网页中同一个编号对应同一处空间位置。原来的 24 张 Q、D 摄影图仍在合并版「摄影集」。

### 可以直接讲的四个例子

| 机位 | 现场讲解 | English |
| --- | --- | --- |
| U01 市政厅 | 在钟面上看每分钟的刻度和外圈的紧固件，用 `U` 看它们是怎样叠到原来的建筑上的。 | Toggle U to see the minute marks, fasteners and dial on the existing clock tower. |
| U05 银溪站 | 在站台上能直接看到站名和电梯方向。对面有另一侧站台，雨棚与候车座椅服务等车的人。 | From the platform we can read the station name, find the lift and wait under cover. |
| U08 步行桥 | 先看人和自行车如何通过，再看栏杆内侧的照明。步道的净宽留给了通行。 | Walkers and cyclists share this crossing. The lamps sit inside the railing, clear of the deck. |
| U23 岛岸 | 护岸的大块石头叫块石护岸或抛石护岸。低处留出浅水植物的位置，沿岸能看到草丛。抗冲刷效果还要看水流和岸坡条件。 | The riprap helps protect the bank. We leave room for plants at the waterline. The stone size and slope still need a river engineering check. |

## 文件边界

- 漫游、精修工程和 UE5 素材均使用早期 **348 编号**的米制城区。保留原能源布局、轨道和地块。两张实测底板的 [1∶1200 首期沙盘](../../Silverville-A2.html) 单独维护。课堂制作、数量和能源论证以对应的首期文件为准。请勿用本版街景反推下料尺寸。
- [Silverville-Ultra.blend](../../output/models/Silverville-Ultra.blend) 保留 Closeup 的 166 张内嵌图像、原 2,880 帧及 24 处切镜。在 Blender 5.3 的场景选择器切至 **Ultra • 24 特写 | Detail tour**，切到相机视图即可看 U01。每 120 帧换一处，U02 在 121 帧，U24 在 2761 帧。新旧场景共享模型与材质，独立保留切镜。隐藏 `Ultra • 银溪精修` 内的三个网格集合即可回看原景，保留检查相机集合。
- [UE5 离线包](../../output/Silverville-UE5.zip)整包解压。先在空白测试关卡尝试 [北岸书店](../../output/UE5/Try_M02_Ultra.glb)。全城导入顺序见 [UE5 包说明](../../output/UE5/README.md)、[分块导入](UE5.md)、[相机](CAMERAS.md)、[走行检查盒](PROXIES.md)与[素材许可](ASSETS.md)。
- Unreal Editor 未实机运行。包内为静态 glTF、GLB 和可选脚本。UE 内的实例管理、碰撞、材质、光照、水面、交通动画和性能调校仍需在目标工程完成。

## 几何与精度

69 个建模模块覆盖 926 个地块与独立的场景构件。946 条记录包括共用一个地块的多个设施和无地块的桥梁、站牌、湿地等。独栋、联排和背景楼按地块宽深、朝向和原建筑种子分别生成。建筑编号、地块、下料件和住宅户数分别计数。基础场景的 600 户含 200 栋独栋、100 户联排和 6 栋各 50 户的公寓。

| 新增层 | 本层三角面 | 逐层累加 | UE5 可选版本 |
| --- | ---: | ---: | --- |
| 0 主轮廓 | 676,310 | 676,310 | LOD2 |
| 1 中等细节 | 1,189,632 | 1,865,942 | LOD1 |
| 2 近景细节 | 1,211,682 | 3,077,624 | LOD0 |

精修新增 119,409 个构件、310 种表面参数。网页按 128 米格网划为 602 个批次，坐标量化步长 0.1 毫米，按相机到批次包围盒的距离决定显示范围。Blender 保留每地每档一个网格，共 2,838 个。UE 交付按材质拆分顶点，三档各 85 块。另有基础城区的 7,308,011 个存储三角面，含多次放置的共享树木等原型。不要把实例展开量和新增几何量相加作为渲染帧数。

[精修合包回读](../../output/UE5/validation.json)逐个比对了 9,232,872 个角点。最大世界位置误差约 0.021 毫米，未发现翻面或材质错配。Blender 的自定义着色法线有 20 个角点超过 0.1° 提醒值，最大约 0.297°，重写原始法线可复现相同存储值。常规 1° 验收通过，严格模式会报告失败。构件审计与重点地点抽查不代表全城无穿插或建筑工程验算通过。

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

`compile.py` 固定旧版地址与坐标，在 `tmp/live/detail/` 写入每处的 NPZ 和清单。清单绑定路线与逐文件 SHA-256。审计报告使用新文件名。新增模块在 [sites](sites/) 定义 `build(k)`，由 [compile.py](compile.py) 注册地点和局部坐标。主城公共建筑、沿岸店面、普通建筑的基准点各不相同，使用同一个 Kit 变换生成相机和网格。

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
