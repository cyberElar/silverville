# 在 UE 5.4+ 叠加银溪精修层

**尚未在 Unreal Editor 中运行。** 已完成 85 个分块和合包的逐三角形比对、Blender 合包回读和普通 Python 预检。编辑器调用仅在模拟环境验过。请先在项目副本的普通空白关卡试导，确认目标版本的 Interchange 设置、材质和坐标。

## 1. 只读检查

保留 `output/UE5/Detail/placements.json` 与其相对路径下的 `Tiles/*.glb`。每块一个局部静态网格，可包含多个地点和材质。可选的 `Silverville_Detail.glb` 已包含世界平移，若单独用它预览，请另开关卡，避免与分块重复。

在仓库根目录用 PowerShell 运行，只需 Python 3.9+ 标准库。解压包内可直接执行 `python -B .\unreal_import.py --dry-run`。

```powershell
python -B live/detail/unreal_import.py --dry-run
python -B live/detail/unreal_import.py --root 'D:\Silverville\Detail' --limit 3
```

省略操作参数也只预检。脚本逐文件计算 SHA-256，检查清单、路径、原点、GLB 两个数据块、单节点零变换、位置与索引访问范围、声明的局部边界及三角数。`--limit N` 仅限制显示或编辑器处理的前 N 块，仍先检查完整清单。预检不逐顶点检查二进制内容，也无法预测导入后的着色效果。

## 2. 在编辑器试导

启用 **Python Editor Script Plugin**、**Editor Scripting Utilities**、**Interchange Editor** 和 **Interchange Framework**，按提示重启。等资源扫描完成，退出 PIE。使用标准 glTF 资产管线，保留枢轴、法线及材质槽，额外平移和旋转为零，额外缩放为 1。自定义管线请先检查是否会重命名、重定向或覆盖资源。

打开 **Output Log**，把输入模式切到 **Python**。在同一会话逐行运行，按本机位置修改 `run_path` 中的脚本路径。脚本优先查找同目录的 `Detail`，也可从源仓库定位交付目录。外置包可把 `common` 改为 `["--root", r"D:\Silverville\Detail", "--dest", "/Game/Silverville/Detail"]`。

```python
import runpy
svd = runpy.run_path(r"D:\projects\silverville\live\detail\unreal_import.py")["main"]
common = ["--dest", "/Game/Silverville/Detail"]
svd(common + ["--import-assets", "--limit", "3"])
```

`--import-assets` 逐块同步导入到独立子目录，只创建资源。Interchange 决定资源名。脚本从导入任务取回 StaticMesh，检查局部包围盒，输出全部相容的 `Candidate --axes` 和 Base 市政枢轴坐标。若只试 3 块仍有多个候选，可扩大到 10 块。对称网格无法单独确定方向。

## 3. 用 Base 确认方向和比例

按 [Base 说明](../../output/UE5/Base/README.md) 用 **File → Import Into Level** 导入 `Load_01_City.gltf`，保留场景节点变换。Base 和 Detail 使用同一个滨水版米制城区。请勿给 Base 再加分块原点。依据见 [Base 坐标转换](../ue5/gltf.py) 和 [分层组装](../ue5/assemble.py)。

Blender 向东、向北、向上的米值记作 `(x,y,z)`，GLB 顶点已变为 `(x,z,-y)`。UE 使用左手系、Z 向上，默认 1 米对应 100 厘米。Epic 的公开导入说明未给出跨版本固定的水平轴符号。下表列出保持竖直、水平轴不斜转的四种候选。**参数只转换清单平移，不改 UE 已导入的顶点。**

| `--axes`（东、北指向） | glTF 的 (a,b,c) 转 UE，乘 100 前 | Blender 原点转 UE，乘 100 前 | 市政枢轴世界位置，cm |
|---|---|---|---|
| `X-NegY` | (a,c,b) | (x,−y,z) | (17127.38, −7237.44, 14.50) |
| `NegX-Y` | (−a,−c,b) | (−x,y,z) | (−17127.38, 7237.44, 14.50) |
| `Y-X` | (−c,a,b) | (y,x,z) | (7237.44, 17127.38, 14.50) |
| `NegY-NegX` | (c,−a,b) | (−y,−x,z) | (−7237.44, −17127.38, 14.50) |

1. 在 Base 找到 `SVB_Landmark_city_n00000_city`，读取节点枢轴的**世界位置**。源文件矩阵平移为 `(171.273804, 0.145, -72.374397)` 米。若导入时把变换烘入顶点，须先恢复保留节点的场景导入，避免拿网格中心比对。检查表中匹配行也在脚本候选中。
2. 再核对北岸书店的方向与尺寸。它在原点西北，东西宽约 26.13 m，南北深约 25.86 m，UE 中约为 2613 和 2586 cm。若比例差 100 倍，检查导入缩放和项目单位。若整体旋转或偏移，检查父级变换、重设枢轴和管线设置。先修正新测试关卡中的导入，再继续。
3. 脚本比较每块 GLB 的局部位置极值与 StaticMesh 包围盒，容差取 0.2 cm 与相对误差 0.001% 中较大者。未找到共同方向或指定方向不符时停止放置。若坐标仍有歧义，先用不对称地标核准，勿以负缩放修补。

## 4. 放置与复核

以下以已确认的 `X-NegY` 为例。按实测替换。先核对前三块是否贴合入口、檐口和道路，再继续全量。导入有耗时，可逐次提高 `--limit`。

```python
axes = ["--axes", "X-NegY"]
svd(common + ["--place", "--limit", "3"] + axes)
svd(common + ["--import-assets"])
svd(common + ["--place"] + axes)
```

- `--place` 先检查本批全部资源，再在当前关卡按每块原点生成一个 StaticMeshActor，旋转为零，缩放为 1。脚本不主动保存资源或关卡。请复查 Output Log、材质、接缝和阴影，手动保存这批资源、依赖与关卡。
- 子目录由相对路径和内容摘要确定。已有目录仅在找到一个静态网格且 `SilvervilleDetailSHA256` 元数据匹配时复用。标记表示来源，无法识别导入后的全部手工调整。遇到冲突可换全新 `--dest`，导入与放置需使用同一目录。
- Actor 用相对文件路径生成稳定的 `SVD_` 标签。重跑会保留已有 Actor，包括手动移动过的对象和旧版本。更换资源目录不会自动升级这些 Actor。改名、丢失标签、未加载的子关卡或 World Partition 单元可能导致重复。请加载完整目标区域，升级时在新关卡核对。
- 批量放置使用一次编辑器事务。中途失败可能留下部分资源或 Actor，先检查并撤销本次放置，或关闭测试副本放弃未保存内容。脚本不删除、不替换已有对象。

## 5. 按目标平台优化

- **Nanite** 可先对高面数、不透明或 Masked 的静态块试开。检查细杆、薄片、远景轮廓和材质开销。把半透明表面分开处理。查看自发光强度，核对目标版本对 glTF 扩展的支持。
- **碰撞** 先检查导入器生成的碰撞体。小装饰可用 NoCollision，通行面、墙体和台阶优先采用独立简化碰撞。避免整块凸包封住街巷。用玩家胶囊实测门洞、楼梯与路缘。
- **LOD** 非 Nanite 或低端平台可分别从 `--max-level 2 / 1 / 0` 的独立导出构建 LOD0 / 1 / 2。三档累加，分别含 0+1+2、0+1、0。检查同名分块的枢轴、材质槽及缺失块，再在静态网格编辑器设置屏幕尺寸。离线包中的 `LOD/` 已提供两档替换模型和材质槽映射。脚本不创建引擎内的 LOD、碰撞或 Nanite 设置。

## 核对依据

- Epic UE 5.4 [glTF 场景与资产导入](https://dev.epicgames.com/documentation/en-us/unreal-engine/importing-gltf-files-into-unreal-engine?application_version=5.4)、[Interchange](https://dev.epicgames.com/documentation/en-us/unreal-engine/importing-assets-using-interchange-in-unreal-engine?application_version=5.4)、[坐标系](https://dev.epicgames.com/documentation/en-us/unreal-engine/coordinate-system-and-spaces-in-unreal-engine?application_version=5.4)、[单位](https://dev.epicgames.com/documentation/en-us/unreal-engine/units-of-measurement-in-unreal-engine?application_version=5.4)。
- [编辑器 Python](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python?application_version=5.4)、[AssetImportTask](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AssetImportTask?application_version=5.4)、[EditorAssetSubsystem](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/EditorAssetSubsystem?application_version=5.4)、[StaticMesh](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/StaticMesh?application_version=5.4)、[EditorActorSubsystem](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/EditorActorSubsystem?application_version=5.4)。
- [Nanite](https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-virtualized-geometry-in-unreal-engine?application_version=5.4)、[静态网格碰撞](https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-collisions-with-static-meshes-in-unreal-engine?application_version=5.4)、[LOD](https://dev.epicgames.com/documentation/en-us/unreal-engine/creating-and-using-lods-in-unreal-engine?application_version=5.4)。
