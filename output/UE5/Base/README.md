# Silverville · UE5 基础城区

此包是旧版 348 编号精细城区的静态场景。原点、米制世界与 Closeup 同源。保留原布局，另一个 Detail 包单独提供新细节。

**先用 [Try_NorthQuay.glb](Try_NorthQuay.glb) 试导。** 这是带招牌、书架和窗内图集的北岸书店单体，几何和图片均已内嵌，约 47.4 MB。它与主城区中的书店重复。在独立测试关卡中使用，避免叠放。

[查看从交付文件回读的局部样图](Blender-Readback.jpg)。这张图在 Blender 里使用书店单体、周边街区、地面、街具及局部灯光重新组合，光照为测试设置。没有做 UE5 实机导入测试。

## 分层载入

请把整个 Base 目录一起复制，保留原文件名和 `Textures` 子目录。按 [Epic 官方 glTF 场景导入说明](https://dev.epicgames.com/documentation/en-us/unreal-engine/importing-gltf-files-into-unreal-engine)，使用 **File → Import Into Level**，先在空白关卡尝试第一层，核对位置后再按需继续。不同 UE 版本的 Interchange 选项可能有差异。

| 顺序 | 入口 | 内容 | 场景节点 | 建议 |
| --- | --- | --- | ---: | --- |
| 1 | [Load_01_City.gltf](Load_01_City.gltf) | 地面、水体、路桥、铁路、堤岸、公园、住宅、商铺与公共建筑 | 81 | 先用此层对齐 Detail |
| 2 | [Load_02_Street.gltf](Load_02_Street.gltf) | 街具、站台、固定顾客、陈列与岸边植被 | 489 | 先看近景，再测性能 |
| 3 | [Load_03_Plain.gltf](Load_03_Plain.gltf) | 远郊平原、农田与水湾 | 36 | 远景按需使用 |
| 4 | [SVB_Hedges.gltf](SVB_Hedges.gltf) | 绿篱 | 5,370 | 共享 4 种网格 |
| 5 | [SVB_Trees.gltf](SVB_Trees.gltf) | 林地与行道树 | 6,202 | 共享 11 种网格，最后处理 |

前三层是引用同目录多个 `.bin` 文件的场景索引。若目标导入器对多缓冲区支持不佳，按 [layers.json](layers.json) 中的 `modules` 列表逐个导入同层 `SVB_*.gltf`。同一层选择一种方式。不要将 Base 目录中的全部 glTF 一次性叠放。

### 坐标与实例

- 源世界为 Blender 米制，X 东、Y 北、Z 上。glTF 用标准 Y 向上，向量转换为 `(X, Z, −Y)`。不要额外旋转、居中或给每个网格重设原点。导入后校准 1 m 对应 100 cm，避免重复乘 100。市政地标的源枢轴在东 171.2738 m、北 72.3744 m、高 0.145 m。北岸书店世界包围盒 X 约为 −85.19 至 −59.06 m，Y 为 43.39 至 69.25 m。
- 所有模块保留场景节点变换。`manifest.json` 记录源对象、模块哈希和保守边界。`validation.json` 记录按顶点计算的实际边界。旧城中的区域网格可能合并多栋建筑，一个节点不代表一个地址。
- 全部实例展开约 1.60 亿三角面。其中仅林木就有约 1.24 亿。建议用 ISM/HISM 或植被系统管理高重复物件，并按目标显卡实测。还没有创建引擎内的实例组件、碰撞、LOD 或可运行关卡。
- 如果准备自行做实例组件，可改为将 `Library_*.gltf` 作为原型资产导入，再用 [instances.csv](instances.csv) 放置。表中 61 种原型、12,059 次放置，分 149 个 256 m 格子。原型文件与同名后缀的 `SVB_` 模块共用二进制。每种原型只在原点出现一次，不能直接拿它当场景。按 `library`、`mesh`、`cellEast`、`cellNorth` 分组。列 `b00…b23` 是 Blender 米制世界变换的前三行，按行排列，右乘列向量 `[x,y,z,1]`。转换进 UE 时必须与实际使用的网格导入轴向保持一致。
- [lights.json](lights.json) 和 [cameras.json](cameras.json) 存放 847 个光源和 30 台相机的源参数，包括 24 个时间轴机位。它们是重建参考，不会自动点亮关卡。强度保留 Blender 原值。未输出交通、步态、尾迹或叶轮动画，三台叶轮按第 121 帧保留静态姿态。

### 验收与限制

111 个模块以标准 glTF 2.0 输出，主体几何与贴图约 652 MB，含单体示例与元数据的交付目录约 706 MB。143 张共享贴图，466 个不同材质名。剔除 4,778 个退化或微小碎面，保留 7,308,011 个存储三角面。雨膜、玻璃、河水、树皮和超出常规范围的自发光存在近似，Cycles 的世界着色与后期合成需要在 UE 内重建。

- [几何、UV 与贴图检查](validation.json)
- [源场景坐标复核](source_check.json)
- [空白场景回读报告](readback.json)
- [模型与贴图授权](SOURCES.md)
- 仓库中的 [重建及校验步骤](../../../live/ue5/README.md) 和 [材质映射](../../../live/ue5/materials.md)
