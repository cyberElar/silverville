# 街景特写素材

[Poly Haven](https://polyhaven.com/license) 的模型与配套贴图使用 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 许可。[Mint 日常人物](https://mint.gg/free-3d-models/collection/everyday-people)、[现代人物](https://mint.gg/free-3d-models/collection/modern-everyday-people)与[城市街景](https://mint.gg/free-3d-models/collection/urban-street-and-city-assets)库中的所选 GLB 同样以 CC0 发布。Mint 角色是生成式三维资产。网页和 Blender 中的城市居民均为虚构角色。

[下载清单](models.json) 按资源记录来源页面、作者、109 个原文件的下载地址和 SHA-256。模型按米调整位置、尺寸和朝向。六种人物添加了适配路线的步行循环。座椅使用重新组合的模块，街具和人物重复使用同一份网格。分类桶、自行车、候车亭、杯碟和招牌由项目脚本生成，表面与印刷贴图见 [PBR 来源](../pbr/SOURCES.md)。静态人物与街具的浏览器版本使用简化网格和顶点颜色。

| 模型 | 作者或发布方 | 素材库 | 输入 |
| --- | --- | --- | --- |
| [outdoor table chair set 01](https://polyhaven.com/a/outdoor_table_chair_set_01) | James Ray Cock | Poly Haven | glTF · 2K |
| [modular street seating](https://polyhaven.com/a/modular_street_seating) | Stuart Attenborrow | Poly Haven | glTF · 2K |
| [street lamp 01](https://polyhaven.com/a/street_lamp_01) | Josh Dean | Poly Haven | glTF · 2K |
| [street lamp 02](https://polyhaven.com/a/street_lamp_02) | Josh Dean | Poly Haven | glTF · 2K |
| [potted plant 02](https://polyhaven.com/a/potted_plant_02) | Rico Cilliers | Poly Haven | glTF · 2K |
| [metal trash can](https://polyhaven.com/a/metal_trash_can) | GurJas Studios | Poly Haven | glTF · 2K |
| [fire hydrant](https://polyhaven.com/a/fire_hydrant) | Gonçalo Felício | Poly Haven | glTF · 2K |
| [flower gazania](https://polyhaven.com/a/flower_gazania) | James Ray Cock, Jenelle van Heerden | Poly Haven | glTF · 2K |
| [weed plant 02](https://polyhaven.com/a/weed_plant_02) | Rob Tuytel, Rico Cilliers | Poly Haven | glTF · 2K |
| [croissant](https://polyhaven.com/a/croissant) | Greg Zaal, Dario Barresi | Poly Haven | glTF · 2K |
| [book encyclopedia set 01](https://polyhaven.com/a/book_encyclopedia_set_01) | John Malcolm | Poly Haven | glTF · 2K |
| [water manhole cover](https://polyhaven.com/a/water_manhole_cover) | Raunox | Poly Haven | glTF · 2K |
| [industrial wall lamp](https://polyhaven.com/a/industrial_wall_lamp) | Kuutti Siitonen | Poly Haven | glTF · 2K |
| [man in raincoat](https://mint.gg/free-3d-models/man-in-raincoat) | Mint | Mint | GLB |
| [woman in casual clothes](https://mint.gg/free-3d-models/woman-in-casual-clothes) | Mint | Mint | GLB |
| [young man in leather jacket](https://mint.gg/free-3d-models/young-man-in-leather-jacket) | Mint | Mint | GLB |
| [realistic young woman in hoodie](https://mint.gg/free-3d-models/realistic-young-woman-in-hoodie) | Mint | Mint | GLB |
| [korean man in casual clothes](https://mint.gg/free-3d-models/korean-man-in-casual-clothes) | Mint | Mint | GLB |
| [man in casual clothes](https://mint.gg/free-3d-models/man-in-casual-clothes) | Mint | Mint | GLB |
| [tourist with camera](https://mint.gg/free-3d-models/tourist-with-camera) | Mint | Mint | GLB |
| [man drinking coffee](https://mint.gg/free-3d-models/man-drinking-coffee) | Mint | Mint | GLB |
| [woman in raincoat](https://mint.gg/free-3d-models/woman-in-raincoat) | Mint | Mint | GLB |
| [woman with shopping bags](https://mint.gg/free-3d-models/woman-with-shopping-bags) | Mint | Mint | GLB |
| [man sitting on chair](https://mint.gg/free-3d-models/man-sitting-on-chair) | Mint | Mint | GLB |
| [old man sitting on bench](https://mint.gg/free-3d-models/old-man-sitting-on-bench) | Mint | Mint | GLB |
| [hiker with backpack](https://mint.gg/free-3d-models/hiker-with-backpack) | Mint | Mint | GLB |
| [walking pedestrian man](https://mint.gg/free-3d-models/walking-pedestrian-man) | Mint | Mint | GLB |
| [electric taxi car](https://mint.gg/free-3d-models/electric-taxi-car) | Mint | Mint | GLB |
| [city transit bus](https://mint.gg/free-3d-models/city-transit-bus) | Mint | Mint | GLB |

## 合并漫游版与精修层

- `studio-board.gz` 保存调整前 Silverville-3D 合并网页的内嵌纸样，含与街景对应的 348 个编号。保持与 `district.gz` 相同的旧城区版本。
- `use-faces.json.gz` 由[原城区面段重建](../../live/closeup/uses/README.md)产生。用途色取自上方纸样的图例。只用于外轮廓，不写入立面材质。
- `studio-detail.gz` 和 `detail-views.json` 由 [Silverville 自建几何与机位](../../live/detail/README.md)生成。风机检修件、站名牌、果筐、屋顶构件、商铺器具和植被均按本项目坐标建模。未下载额外图像或第三方模型。[UE5 交付素材表](../../live/detail/ASSETS.md)列出原城市的引用及限制。
