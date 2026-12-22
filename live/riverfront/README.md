# 银溪滨水住区、南北分区和双层桥

**当前演示为滨河街区 R2**。打开[对照页](../../output/Silverville-Riverfront.html)默认显示 1∶2000 打印版。编号写字楼 O01–O16 与河岸的中心距离中位数由 408.4 m 调整到 192.7 m。住宅在第一排，办公楼沿后侧街道和车站布置，急救、学校、工业和能源位置不变。详见[共用布局与验收](../board/ultraprint/README.md)。下文的办公外移和 400 m 是早期 Live 基线与首期手作版的历史记录。

## 上课怎么讲

打开[合并页](../../Silverville-3D.html)按 `V`。在同一比例下对照调整前后的布局，点建筑查看距岸距离。切到「实物沙盘」看两块板的摆法。[独立对照页](../../output/Silverville-Riverfront.html)也可离线打开。 / Press `V` in the combined demo to compare layouts. Select a building to check its distance to the bank. The standalone comparison also works offline.

**实景讲解｜Live walkthrough**　合并页顶部的 10 个实景机位中，有 5 个支持图解。按 `V` → 点选「北双层桥」「南双层桥」「北桥立交」「南桥立交」或「铁路隔音」→ 按 `J` 或点「图解」。选机位和打开图解都会自动跳到演示时刻。按 `P` 暂停或继续，按 `J` 收起图解。齿轮可切换中英文。 / Five of the ten views offer diagrams. Press `V` → choose North bridge, South bridge, North ramps, South ramps or Rail barriers → press `J` or click Explain. Selecting a view or opening its diagram jumps to the cue. Press `P` to pause or resume and `J` to hide the guide. Choose English or Chinese in settings.

先从北桥的钢拱座看到桥墩，再看南桥上下层的分工。切到两个立交机位，沿箭头跟着示意车从上层经横街转回下层。最后在铁路旁指出透光上板和吸声下板。[五个机位的演示时刻](../detail/README.md#五个交通图解机位)可供排练。 / Trace the arch bearings to the piers, compare the two decks, then follow the arrows through the junctions to the lower return route. Finish at the railway by pointing out the clear upper panels and absorptive lower panels.

[铁路筛查表](../../output/live/Silverville-Rail.csv)含精细版 306 个住宅门牌。重建 plan.json 后，在仓库根目录执行 `python -B live/riverfront/rail_report.py`。先按外墙至最近轨道中心线的水平距离筛查，再根据住宅中心的轨道投影查同侧屏段。屏段序号对应 `railScreens` 数组从 1 起的顺序。

- **滨水住区**　住宅沿两岸道路布置。公寓享有开向河道的空间，两岸留给公众步行、骑行和护岸维护。桥、树和朝向会影响具体楼层的视野。
- **办公外移**　办公楼集中在两侧外围道路。精细城区保留 B2 服务中心街区，实体沙盘的 B2 在站西。两版各留一处近中心的就业节点。
- **农地与电站**　河从北往南流。沿上游找 F1 和 F2，在下游东岸找 E3。北端农田要控制泥沙、养分随雨水进入河流。微型核电的坐标只表示概念选址，仍需调查洪水位、用水、热排放、应急和下游邻城的条件。
- **上下分流**　T2、T5 上下各 4 车道，每层每向 2 条。精细版的 4 辆示意车从横街转上弯匝道，过桥后经对岸横街转回下层。公交跨河走下层。实体版 U1、U3 走上层直坡，下层在滨河路转弯。两版的河心岛都不通机动车。
- **铁路隔音**　精细版 T6 两侧共 8 段、210 跨，长约 618 m。住宅轮廓到最近轨道中心线不超过 100 m 的有 222 户。按建筑中心投影检查同侧屏障。实体版底图用 5 段紫线示意，可加 5 条共 225 mm 的纸屏。没有实测声源，无法据此给出降噪量。

**English.** Public paths follow both banks. Most offices sit farther out. F1 and F2 lie upstream and the proposed E3 microreactor downstream. Each bridge carries four lanes per deck, two each way. Live cars take curved ramps and return below. Buses cross below in Live, while U1 and U3 use straight upper ramps on the physical board. The island is car-free. Live has eight rail barrier sections totaling about 618 m in 210 bays. The 100 m footprint test selects 222 of 600 homes. The board uses five optional paper strips totaling 225 mm. Noise reduction remains unmeasured.

## 量算口径

| 分布指标 / Measure | 1∶1200 实体版 / Board | 1∶1800 精细版 / Live |
| --- | ---: | ---: |
| 距岸不足 200 m 的住宅，改造前 → 后 / Homes under 200 m, before → after | 348 → 554 户 | 116 → 600 户 |
| 户数加权距岸中位数 / Median by household | 146.8 → 55.8 m | 266.7 → 55.5 m |
| 距岸至少 200 m 的办公楼 / Offices at least 200 m away | 0 → 9 栋，共 9 栋 | 12 → 28 栋，共 29 栋 |
| 户均步行到站 / Mean walk to a stop | 157.1 m | 200.4 m |
| 最远住宅到站 / Longest walk to a stop | 302.4 m | 395.6 m |
| 北端两个农地示范区 / Upstream farms | 10,252.8 m² | 8,967 m² |
| 门牌或设施号 / IDs | 343 | 348 |
| 联排下料段 / Row-house strips | 24 | 25 |
| 主体下料件 / Main pieces | 267 | 273 |

距岸量地块中心到较近主河岸的直线，排除岛岸。两版均为 600 户，公寓每栋计 50 户。精细版户均距岸 70.54 m。表中 200 m 用于统一比较。精细版 29 处办公高层中，B2 留在原址，O01–O16 和 12 处背景楼均距岸超过 400 m。实体版 9 处包括站西 B2 和外围 8 栋。 / Measure from lot centers to the nearer mainland bank. Each model has 600 homes, counting 50 per apartment block. The Live mean is 70.54 m. The table uses a common 200 m threshold. In Live, 28 of 29 office sites exceed 400 m, including all 16 O addresses and 12 background towers. The physical board has eight outer offices and B2 west of the station.

## 首期 1∶1200 双人手作｜Two-person bridge build

两桥上下层都用直裁桥面，上层接四条直纸坡。原大单面印[桥面纸样](../../output/pdf/Silverville-Bridges.pdf)和[引道纸样](../../output/pdf/Silverville-Ramps.pdf)。先量 50 mm 校准尺，再裁背卡。桥面和引道贴好后均厚约 0.8 mm。 / Cut straight decks for both levels and four straight ramps for the upper level. Print both templates single-sided at 100% and check the 50 mm scale before cutting.

1. 一个人切 4 片 78 × 15 mm 机动车桥面及 8 个 4 × 1.5 × 5 mm 桥垫。每桥用 4 垫叠两片，按图贴近四角，让车道中间留空。
2. 另一个人剪 4 条同样的 125.2 × 15 mm 引道，每条距桥端 15 mm 压一道折痕。每条下面加 1 个 13 × 2 mm 的横垫，高 5.8 mm，可叠 5 mm 泡沫和 0.8 mm 卡片。
3. 橙线靠桥的一侧垫高，长边自然斜落到外侧道路。底部薄边修齐，整桥只粘一边，用可移胶带接坡。合板后再对齐，拆板先揭胶带。不依赖 3D 打印。另有两片岛桥和一片铁路桥。

| 引道 | 桥端 X | 折线 X | 坡脚 X | 中心 Y |
| --- | ---: | ---: | ---: | ---: |
| T2W | 343 | 328 | 218 | 175.667 |
| T2E | 421 | 436 | 546 | 175.667 |
| T5W | 335 | 320 | 210 | 357.667 |
| T5E | 413 | 428 | 538 | 357.667 |

表内为整幅 760 × 570 mm 左上角起算的毫米数。每条板面投影长 125 mm，斜段水平长 110 mm，高差 6.6 mm，模型直坡 6%。薄卡片的厚度、折弯和胶层影响实际落点，粘之前先试摆一条。具体定位以[制作指南](../board/phase1/README.md)为准。

## 版本与重建

1. 926 个地块沿用索引、用途、宽深、种子和住宅号。[frontages.json](frontages.json) 记录 421 处移位，其中住宅 306 处，非住宅 115 处。[sites.json](sites.json) 定义 E3、F1/F2 和两座车桥。[接线布局](approaches/layout.json) 包含四条匝道、支撑、转弯线、lane 23 和地块 751 的步道。 / The 421 relocated lots include 306 residential and 115 other sites. Original lot indices and home IDs remain intact.
2. 实体版先按[首期构建顺序](../board/phase1/README.md)生成全幅地图、模型、路网、采购表、Word 草稿和打包文件。精细版先按 [Live](../README.md) 运行 `plan.py`、`mobility.py`、`ground.py`、`grid.py`、`study.py`。在根目录另运行 `python -B live/riverfront/commute.py --root .` 重算公交四案。立面、车站和灯具均沿用实际地块数据。
3. 在隔离生成目录运行 [atlas/build.py](atlas/README.md)，得到对应该版街景的内嵌双 A2 纸样。生成 After-Rain 和 Closeup 后，用 [cameras.py](cameras.py) 对齐迁移后的 Q7。再按[摄影版](../closeup/README.md)、[用途面段](../closeup/uses/README.md)和[精修工程](../detail/README.md)的顺序导出与核对。检查脚本接受 `--plan tmp/live/plan.json --study tmp/live/study.json`，需在 Blender 后台打开相应的 Closeup 或 Ultra，指定 `-P live/riverfront/check_blend.py`。
4. `npm run build:studio` 同时生成大合并版和独立规划对照页。原图来自提交 `858b7b4` 的两版公开总图，保存在 `compare/before.json.gz`。新图直接读取最新的 Live 路线、编号及实体总图。若从头复核，运行 `python -B live/riverfront/audit.py --ref 858b7b4 --after tmp/live/plan.json`，再把末项路径换为 `output/Silverville-Plan.json`。最后运行 `npm test`。
