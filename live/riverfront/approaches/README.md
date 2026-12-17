# T2、T5 近岸立交｜Riverside interchanges

精细城区的 `crossings.build_crossings` 一次生成主桥和接线。两座桥上下各 4 车道，每层每向 2 条。北桥双拱有四处支撑，两处落到岸地，两处落到河床。按 `V` 选择「北桥立交」或「南桥立交」，沿上层弯匝道看坡脚怎样转进横街。1∶1200 手工版另用四条直坡。 / Press `V` to inspect both interchanges. Each deck has two lanes each way. The twin northern arches rest on four supports, two on land and two on the riverbed. The physical board uses four straight ramps.

| 上层匝道 / Ramp | 接收道路 / Street | 中线平面里程 / Plan length (m) |
| --- | --- | ---: |
| T2W | `market street` | 198.06 |
| T2E | `east bank` | 262.13 |
| T5W | `market street` | 198.94 |
| T5E | `university street` | 198.33 |

四条匝道都从上层 Z = 7.03 m 降至路面 Z = 0.07 m，坡脚最后 **12.05 m** 落平。每处都在图框内接路，可左转或右转进出。途中跨越其他道路时保持分层。 / All four ramps descend from Z = 7.03 m to street level at Z = 0.07 m. The final **12.05 m** is level. Each junction allows left and right turns in and out within the map. Intermediate crossings stay grade-separated.

[plan.py](../../plan.py) 把 [layout.json](layout.json) 写入 `riverfront.approaches`。`arms` 按离桥方向记录 `[里程, X, Y, Z]`，单位为米。`supports` 给出柱脚，`turns` 给出四个路口的进出转向线。每条车道宽 3 m。末端由 [mouths.py](mouths.py) 和 [ground.py](../../ground.py) 铺设平交路面，衔接匝道和接收道路。

[生成入口](__init__.py) 调用 [model.py](model.py) 和 [signs.py](signs.py) 添加引道、护栏、支承和标线。场景脚本无需重复调用。用同版 `plan.json` 和 `ground.json` 运行 `python -B live/riverfront/approaches/test_mouths.py <生成目录>`，检查四个路口的铺装和 16 条转弯轨迹。面数以当次构建统计为准。 / Use matching plan and ground files to check all four junctions and 16 turning paths. Read mesh counts from the current build.

示意车演示横街、上层和下层之间的行驶路线。未实测交通信号配时，也未做桥梁承载力验算。 / The cars illustrate routes between streets and decks. Signal timings are unmeasured and structural capacity is unverified.

<details>
<summary>历史试验存档 · 3.61 km 板外方案已停用，以下步骤不适用于板内版本</summary>

## T2、T5 旧版上层引道候选

这是精细城区的可选静态叠加层。首期继续使用原来的封闭端和下层交通。候选只含四条引道，单开时中间留空的位置由同版城区的主桥补齐。请把预览入口标为「上层接路设想」，关闭时恢复原网格。

## 生成

在仓库根目录执行。使用 Python 3.14、NumPy、Shapely 2 和项目现有的 UE 导出器。校验脚本另需 Pillow。示例使用独立暂存区，换机后可把 $base 指向同版规划及静态合包所在目录。输出目录内的同名候选文件会被更新。

~~~powershell
$base = 'tmp/scratch/riverfront/masterstage/tmp/live'
$dest = 'tmp/scratch/riverfront/uppermodel'
$env:PYTHONPATH = (Resolve-Path tmp/live-py).Path
python -B live/riverfront/approaches/build.py --plan "$base/plan.json" --out $dest
python -B live/ue5/validate.py $dest --report "$dest/validation.json"
~~~

- 只需携带 **SVB_UpperApproaches.glb**。四个根节点各有一个独立网格，材质内嵌，无纹理、外链、动画或主桥副本。另存的同名 .gltf 和 .bin 是静态合包与校验用的等价中间文件。两者与 GLB 选一种导入即可。
- Blender 按米导入，世界 X 向东、Y 向北、Z 向上。节点变换为单位矩阵。glTF 使用 (X,Z,−Y)，与城区 Base 模块相同。UE 试导时使用与 Base 相同的 glTF 场景导入设置，保持世界原点及相同比例，关闭网格合并、自动居中。若已由导入器完成米至厘米转换，避免再乘 100。未在 UE 中试导。
- 网页可以直接内嵌 GLB 字节，交给 GLTFLoader.parse。各节点的 extras.source 为下表代号。按根节点开关整条引道，命中材质子网格时向上找到该节点。以同一座桥的东西两条引道同时显示作为贯通演示。
- audit.json 记录规划与 GLB 的 SHA-256、三角面数、按世界米表示的两端中心和几何复核结果。道路中心坐标取铺装端边中点。

| 节点 | 主桥端 XY，Z 为 7.03 m | 丁字口中心 XY，Z 为 0.07 m | 接收道路 | 长度 m |
|---|---|---|---|---:|
| T2W_Approach | 4.091，103.537 | −907.965，454.943 | lane 52 | 1099.43 |
| T2E_Approach | 119.743，117.789 | 928.010，99.916 | lane 61 | 866.89 |
| T5W_Approach | −136.379，−306.239 | −705.855，−499.989 | lane 24 | 615.24 |
| T5E_Approach | −14.844，−328.677 | 984.300，−336.712 | rim 1 | 1027.80 |

## 仅在预览中分离封闭端

在独立的 Blender 后台进程中运行以下命令。$blender 指向 Blender 5.3 可执行文件。脚本读取同一次构建的 plan.json 与 pack_live.py 生成的 geometry.gz，在内存中重建终端并输出匹配表，不保存场景。

~~~powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P live/riverfront/approaches/terminals.py -- "$base/plan.json" "$base/geometry.gz" "$dest/terminals.json"
~~~

1. 在静态合包**原始层**上匹配 name 和 payloadSHA256。摘要的输入是解压后该层紧跟 JSON 标头的连续字节，依次为顶点坐标、RGBA、三角形索引，总长 16 × 顶点数 + 12 × 三角形数。不要套在已合并、去重或重新排序的面上。
2. hideUpper 按端点列出从 0 开始的三角形区间 [a,b)，对应索引数组 [3a,3b)。将这些区间单独放入可见性组，预览时只隐藏已连接端的组。keepLower 标记必须保留的下层绿箭头和底板。当前每端分别为 1096、144 个三角形。摘要或匹配失败时保留原状，重新生成表。
3. Blender 源网格可直接调用 terminals.preview_polygons(plan, collection.objects)，返回按对象名、端点索引的原生 polygon 序号，每端 448 个。只在预览副本中按此分组。要给 UE 生成分组版城区时，在三角化和合批前分离这些面。UE 模块、网页层和 Blender 的面序不能互换。

识别依据限定为 crossings._terminal 实际发出的完整构件。最低顶点不低于上层铺装的构件进入上层组，最高顶点低于铺装的进入下层组，若单个构件跨界则停止。用 Blender 同法三角化，取每个三角形的三个顶点 round(1000 × (X,Z,−Y))，按字典序排序后精确匹配。每个指纹必须且只能命中一次。这个判据不对整座桥按高度裁切，因此保留侧栏、拱架和下层信号。

## 线位和复核范围

routes.json 来自本项目 upperinvest 的 geometry.json 和 audit.json。每行是离桥向外的 [里程, X, Y, Z]，支承记录包含里程和柱脚中心。start、end 是长坡起止里程，fillStarts 是挡墙段起点。重建不依赖研究目录。主桥切向和宽度取自当前 crossings._Deck。T2 西保留铁路下方的侧移。主桥宽度在前 30 m 收至 15 m，四条车道各宽 3 m。先等高跨越下层路口，离开原路后下降。支承采用路外双柱门架或独柱。来车单车道展开，离桥两车道分左右转。末端 12 m 用最高 Z 为 0.16 m 的抬升铺装跨过现有缘石并落到接收道路，附停止线、人行横道及导流线。此处为候选转接，未改原地面和交通。

构建检查引道平面、支点、横梁与规划地块、农地、E3 及入口、河面和研究公园范围的关系，检查长坡及支点与道路、人行道、滨岸路径等的平面关系。桥面与现有道路的高架交叠、坡脚与目标道路的平接为设计所需。距离统计中的 lotGapM 仅指引道轮廓至建筑框，柱脚和横梁另查。核对 200 个独栋、100 个联排和 6 个公寓地块。此候选不写入住宅、能源、农地或交通数据。

研究曾提示路灯和树冠可能重叠，T2 西铁路下方尤其敏感。**未验证车流、转弯轨迹、信号、灯具、树冠、实际净空、基础或承载力**。道路、建筑或铁路变化后应重新研究线位。候选不作为开放上层或拆除首期防护的依据。

</details>
