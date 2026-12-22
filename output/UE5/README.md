# Silverville · UE5 城区素材包

**先试一栋。** 用 UE5 的 **File → Import Into Level** 在空白测试关卡打开 [Try_M02_Ultra.glb](Try_M02_Ultra.glb)。这是北岸书店原建筑、贴图和新增构件的自包含样件。把视角对准书店并聚焦选择，检查书架、书托、黄铜扣件和雨棚。试完请另开空白关卡导入全城，避免叠放第二间书店。

**Start with one building.** Import [Try_M02_Ultra.glb](Try_M02_Ultra.glb) into an empty test level. It includes the original bookshop and the detailed shopfront. Keep scene transforms. Confirm the clock tower and bookshop positions before adding the other layers in a fresh level.

此包采用滨水住区与外围办公布局，北侧为上游农地，E3 在下游。T2、T5 两座车桥上下各四车道，四条引道都在图框内接地。漫游城区保留 348 个编号，与 Silverville-3D 及 Silverville-Ultra 对齐。实际课堂下料使用独立的 1∶1200 方案。导出的网格用于静态关卡搭建。未在 Unreal Editor 运行，包内没有引擎工程、可执行游戏、交通动画、UE 碰撞、已绑定的 LOD、Nanite 或已配置的灯光系统。

## 全城导入顺序

| 步骤 | 入口 | 用途 |
| --- | --- | --- |
| 1 | [Base/Load_01_City.gltf](Base/Load_01_City.gltf) | 道路、河流、住宅、公共建筑。依赖同目录的二进制及 Textures，须整包解压 |
| 2 | [Base/Load_02_Street.gltf](Base/Load_02_Street.gltf) | 站台、街具、陈列和滨水细节 |
| 3 | [Detail/Silverville_Detail.glb](Detail/Silverville_Detail.glb) | 新增的 3,064,264 面。以场景方式导入，85 个分块已带世界位置 |
| 4 | [Base/Load_03_Plain.gltf](Base/Load_03_Plain.gltf) | 外围平原、农田与回水湾 |
| 5 | [Base 说明](Base/README.md) 与 [实例表](Base/instances.csv) | 植被最后添加。大规模树丛优先用 ISM、HISM 或植被系统 |

**分块导入**可以替代第 3 步。按 [精修层说明](UE5.md) 用 [导入工具](unreal_import.py) 分批放置 Detail/Tiles。合包、原点分块二选一。Base 各组的总入口和其单独模块也不要重复导入。全城对齐后再放置 [24 个可选相机](CAMERAS.md)。

使用 Blender 米制原点，X 东、Y 北、Z 上。glTF 已换为 Y 向上。UE 按 1 米对应 100 厘米校准。市政枢轴在 Blender 的 (171.2738, 72.3744, 0.145) 米，书店在原点西北。保留节点变换，勿把分块逐个居中。按导入器实际水平轴向选择参数。

## 可以独立使用的资料

- [两档简化模型](LOD/README.md)保留同名 85 个分块和相同枢轴。中档 1,856,902 面，远档 671,150 面。按[材质名](LOD/slots.csv)核对槽位。选择一档试用，或在引擎中绑定切换，不要叠放三层。
- [住宅检查盒](Proxies/cores.glb)只标出 306 栋住宅各自内缩的首层核心。用 [cores.json](Proxies/cores.json) 检查位置和朝向。盒高 2.4 米，无法阻挡玩家，室内、门洞、其他地块和路桥仍需单独处理。
- [基础灯光](Base/lights.json)、[原机位](Base/cameras.json)、[精修机位](detail-views.json)提供重建参数。水面、玻璃、发光、阴影和人车动态需在 UE 内调整。
- [来源与许可](ASSETS.md)和 [Base 原始记录](Base/SOURCES.md)随包保留。文件来源与使用条件分项列明。

## 离线复核

在解压后的 Silverville-UE5 文件夹中，用 PowerShell 执行以下命令。只需 Python 3.9+ 标准库。默认只读，不会打开编辑器或改动关卡。

```powershell
python -B .\unreal_import.py --dry-run --limit 3
python -B .\unreal_cameras.py --dry-run --limit 3
```

[核验结果](validation.json)包含逐面检查、Blender 回读误差和适用边界。[SHA256SUMS.txt](SHA256SUMS.txt)列出其余文件的 SHA-256。若换了导出批次，先核对来源和布局。
