# Silverville Base 素材来源

滨河版静态基础城区取自 Silverville 项目的 `output/models/Silverville-Closeup.blend` 第 121 帧。源文件 SHA-256 为 `69116089ccc37e0492498556d191ad624aea7d6937d44fe19b225cdcc93121fc`。建筑、道路、河岸、交通设施、植被及部分街具沿用项目脚本和已有资产。住宅与办公地块位置见[精细城区规划](../../../live/plan.py)。

北部上游的 F1、F2 与南端下游独立的 E3 取自本版规划。农田、微型核电站外观及双层桥均由项目生成。E3 的 3 m 接路坡面由[地面规划](../../../live/ground.py)和[场景生成脚本](../../../live/city.py)生成。T3 两侧岸草由[岸线规则](../../../live/riparian.py)与[植被脚本](../../../blender/banks.py)控制。原工业地块已移除旧沼气附属设施。两座机动车桥保留上下层标线，四条上层引道由[引道生成器](../../../live/riverfront/approaches/model.py)随主桥生成，四端均在板内落地并连接现有地面道路。河心岛步行桥与区域铁路单独保留。

外部素材包括 [Poly Haven 的 CC0 模型和材质](https://polyhaven.com/license) 以及 [Mint 的日常人物](https://mint.gg/free-3d-models/collection/everyday-people)、[现代人物](https://mint.gg/free-3d-models/collection/modern-everyday-people) 和 [城市街景](https://mint.gg/free-3d-models/collection/urban-street-and-city-assets) 中已选的 CC0 角色与物件。来源同 [Closeup 原始清单](../../../assets/closeup/SOURCES.md)、[模型原文件与校验值](../../../assets/closeup/models.json) 和 [PBR 贴图及原创图集](../../../assets/pbr/SOURCES.md)。这些清单同时包含原工程使用、因动态或非静态内容而未导入 Base 的资产。

导出沿用项目中已有的归一化尺寸、组装变换和材质调整。部分图片从源文件内嵌数据直接复制，另有按母材质重新计算的底色及金属粗糙度通道。源工程内嵌 166 张图像。静态导出按实际用材筛选、转换和去重，110 个模块共用 143 张贴图。各贴图的 SHA-256 和文件大小见 [manifest.json](manifest.json)。

[北岸书店样例](Try_NorthQuay.glb)复用书店模块的几何和贴图。[局部样图](Blender-Readback.jpg)由 Blender 回读本包的书店、部分街区与街具后渲染，使用 Q1 相机、简化天空和局部灯光。未引入额外外部素材。

上述 CC0 说明仅适用于来源清单中明确标注的素材。项目原创图集、城市组合、脚本和回读图的使用权限请另向权利人确认。

双拱支承及铁路屏障由项目的 [桥梁](../../../live/crossings.py) 和 [屏障](../../../live/riverfront/noise.py) 脚本生成。
