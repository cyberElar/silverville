# Silverville · UE5 离线包素材与许可说明

适用于 **Silverville-3D 滨水版 348 个编号**的静态基础城区（Base）和精修层（Detail）。以下据本地文件核对，网址仅供溯源，离线使用无需访问。包内路径从 `Base/`、`Detail/` 起算，`assets/`、`live/`、`blender/` 等为源仓库路径，单独复制离线包时可能没有这些目录。

**再发布前请区分权利范围。** 本地来源说明将下列 Poly Haven 素材与所选 Mint 模型标为 CC0。未见把 Silverville 整套场景、精修网格、原创图集、预览图或脚本统一授予公众使用的许可。若要公开分发、出售或将这些项目内容用于其他作品，请先向相应权利人确认授权。本文只记录来源，不代为授予权利。

## 包内有哪些素材

| 位置 | 内容与核对依据 |
| --- | --- |
| `Base/` | 由 Silverville 的 `output/models/Silverville-Closeup.blend` 第 121 帧导出。地面、道路、河岸、建筑、商铺、街具、固定人物、平原、树木与绿篱见 `README.md`、`layers.json` 和 `manifest.json`。110 个场景模块共用 `Textures/` 中的 143 张图片。动态交通和步行动画不在此层。 |
| `Base/Try_NorthQuay.glb` | 北岸书店试导单体，内嵌图片均能在上述 143 张中找到。`Blender-Readback.jpg` 是项目回读样图。场景索引、原型库和试导单体重复使用同一批素材。 |
| `Detail/` | Silverville 的 `live/detail/compile.py` 从滨水版 Live 路线及 `assets/closeup/studio-board.gz` 读取布局，按 `live/detail/sites/` 脚本生成建筑构件、站牌、桥岸和植被等，交由 `export_ue.py` 输出。核对 `placements.json`、85 个 `Tiles/*.glb` 和合并版 `Silverville_Detail.glb`，均未发现图片、纹理或外部资源引用。材质用颜色、金属度、粗糙度和发光等参数表达。 |

Base 的 glTF 版权栏指向 `Base/SOURCES.md`，请保留该说明。其引用的 Closeup 下载名录涵盖原工程 29 项模型、109 个源文件。核对时这 109 个文件与 `assets/closeup/models.json` 的 SHA-256 一致，143 张交付贴图与 `Base/manifest.json` 一致。哈希可验证文件对应关系，不能证明授权。

## Base 的 143 张共享贴图

| 来源 | 直接匹配原文件或内嵌图片 | 经项目处理 | 合计 |
| --- | ---: | ---: | ---: |
| Poly Haven 城市与街道路面等表面 | 15 张法线 | 18 张底色、18 张金属度与粗糙度合图 | 51 |
| Poly Haven 街具、植物与陈列模型 | 58 | 0 | 58 |
| Mint 静态人物 | 30 | 2 张毛衣改色底图 | 32 |
| Silverville 窗内与印刷图集 | 2 | 0 | 2 |
| **合计** | **105** | **38** | **143** |

直接匹配按图片字节的 SHA-256 统计，处理项按材质名及 `live/ue5/materials.py` 追溯。可从 glTF 的 `materials[].extras.blenderMaterial`、`finish` 和图片路径反查。城市底色经过调色，粗糙度按雨膜近似换算，法线采用 OpenGL 切线空间。原始扫描、网页缩略图和导出的贴图分开计。

### Poly Haven 城市表面

据 `assets/pbr/SOURCES.md` 和 `live/surfaces.py`。下表每个 ID 对应 `https://polyhaven.com/a/{ID}`，括号内是导出材质用途。除 `leafy_grass` 来自 `assets/pbr/` 外，均取自其 `streets/` 子目录。

| 作者 | 素材 ID 与用途 |
| --- | --- |
| Jenelle van Heerden、Sergej Majboroda | `asphalt_04`（路面、标线） |
| Amal Kumar | `worn_asphalt`（碎石地） |
| Charlotte Baglioni | `leafy_grass`（草地） |
| Dario Barresi、Charlotte Baglioni | `concrete_wall_006`（混凝土） |
| Dimitrios Savva | `rectangular_paving`（铺路砖）、`old_sandstone_02`（砌石）、`slate_floor_03`（板岩地面） |
| Rob Tuytel | `rock_05`（石材、花岗岩）、`grey_plaster_03`（灰泥）、`red_brick_03`（砖墙）、`roof_slates_03`（屋面）、`metal_plate_02`（铜、铁）、`fine_grained_wood`（木饰面） |
| Rob Tuytel、Dimitrios Savva | `wood_peeling_paint_weathered`（涂漆木作） |
| colormass、Rico Cilliers | `rough_linen`（织物） |

原库还列有 `clean_asphalt`（Dimitrios Savva）、`concrete_pavement`（Charlotte Baglioni）和 `tree_bark_03`（Rob Tuytel）。未在本版共享贴图中匹配到这三套。树干材质虽标有 `bark`，但 `SVB_Trees.gltf` 和 `SVB_Hedges.gltf` 都没有引用图片。树木与绿篱几何见项目的 `blender/trees.py` 和 `live/streetscape.py`，精修行道树与湿地见 `quayplant.py`、`wetbanks.py`。

### Poly Haven 街具、植物与陈列

据 `assets/closeup/SOURCES.md` 与 `models.json`，素材页沿用上面的 Poly Haven 地址格式。项目调整尺寸、朝向和组合方式，例如把座椅模块装入候车亭。

| 作者 | 素材 ID 与用途 |
| --- | --- |
| James Ray Cock | `outdoor_table_chair_set_01`（露台桌椅） |
| Stuart Attenborrow | `modular_street_seating`（组合座椅） |
| Josh Dean | `street_lamp_01`、`street_lamp_02`（街灯） |
| Kuutti Siitonen | `industrial_wall_lamp`（壁灯） |
| Gonçalo Felício | `fire_hydrant`（消火栓） |
| Raunox | `water_manhole_cover`（井盖） |
| Rico Cilliers | `potted_plant_02`（盆栽） |
| James Ray Cock、Jenelle van Heerden | `flower_gazania`（花卉） |
| Rob Tuytel、Rico Cilliers | `weed_plant_02`（路缘杂草） |
| Greg Zaal、Dario Barresi | `croissant`（餐桌陈列） |
| John Malcolm | `book_encyclopedia_set_01`（书籍） |

原名录中的 `metal_trash_can`（GurJas Studios）未匹配到随包贴图。街边双联分类桶由 `live/closeup/furniture.py` 单独建模。候车亭、自行车、杯碟和招牌也有项目自制构件。

### Mint 人物

发布方为 **Mint**，单项出处为 `https://mint.gg/free-3d-models/{ID}`。本地说明将角色记为生成式三维素材，场景居民为虚构人物。以下 10 项在 `SVB_Visitors.gltf` 或 `SVB_Displays.gltf` 中可查到人物材质，贴图与源 GLB 内嵌图片匹配。

- `hiker-with-backpack`、`korean-man-in-casual-clothes`、`man-in-raincoat`、`man-sitting-on-chair`、`old-man-sitting-on-bench`
- `tourist-with-camera`、`woman-with-shopping-bags`、`man-drinking-coffee`、`walking-pedestrian-man`、`woman-in-raincoat`

两款毛衣配色均由 `man-sitting-on-chair` 派生。原名录中的另四名人物、出租车和公交车未匹配到本包贴图。角色名称中含有动作也不代表包内提供了动画。

## 城市图集、文字与天空

- **窗内陈设**由 Silverville 的 `live/interiors.py` 在 Blender 生成并渲染为 4 × 4 图集 `assets/pbr/rooms.jpg`，对应 `T_rooms_jpg_*`。
- **书脊、海报和瓶标**由 `live/press.ps1` 绘制成 `assets/pbr/press.png`，对应 `T_press_png_*`。脚本调用系统字体 Georgia 和 Arial，图集保存的是像素。Base 招牌等文字由 Blender 文本对象转为几何，Detail 站牌用 `sites/stops.py` 的点阵笔画生成凸字。两层均未附字体文件。本地未见字体再分发许可或各字形的单独授权证明。重制时请使用有相应用途授权的字体，另行嵌入或分发字体软件须核对其许可。
- **天空与网页素材**。原工程的 [Qwantani Sunset (Pure Sky)](https://polyhaven.com/a/qwantani_sunset_puresky) 由 Greg Zaal 拍摄、Jarod Guest 处理，`assets/sky/SOURCES.md` 记为 CC0 1.0。包中未见该 HDR 文件。网页用的 `assets/quay/`、`assets/closeup/` 摄影集和压缩材质包也未作为 UE5 贴图包随附。

## 许可依据与缺证

- **Poly Haven** 的本地清单注明 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)，并指向[素材许可页](https://polyhaven.com/license)。CC0 对声明者有权处置的版权及相关权利允许复制、修改、再分发和商用，不强制署名。以上保留作者信息便于追溯。
- **Mint** 的 CC0 记录来自 `Base/SOURCES.md` 和 `assets/closeup/SOURCES.md`，只涉及所选素材。原记录链接到[日常人物](https://mint.gg/free-3d-models/collection/everyday-people)、[现代人物](https://mint.gg/free-3d-models/collection/modern-everyday-people)及[城市街景](https://mint.gg/free-3d-models/collection/urban-street-and-city-assets)。本地名录列出发布方、网址与哈希，未附逐项授权书或许可页面存档。本次离线核对未验证网站现行条款。需要独立授权凭证时，请向发布方补证或替换相关素材。
- **其他权利**仍需分别核实。CC0 不授予商标或专利权，也不能代替第三方的肖像、隐私等许可。不得据此宣称原作者、素材平台或品牌为项目背书。仅有文件可下载、已收录进场景或用于课堂展示的事实，均不足以证明享有整包再发布权。
