# 银溪平原能建在哪里？从 A02 走到医院

**先在图上找 A02 和 A03。** A02 比 A03 更靠近北桥。北桥一关，哪栋去医院绕得更远？再问，知道楼离水多远，能不能决定地基挖多深？

首期把两岸六栋临河公寓和东岸 C4 医院作为候选位置，西北 P6 先开放为草地、保留发展选择。下表是按首期文件复算的**模型结果**。后面的取样和实验是建议，尚无本地测量、钻探或洪水调查结果。

## 1　先量平面，再画剖面

打开[互动沙盘](../../../Silverville-A2.html)，北在上，银溪向南流，南风向北吹。先标西北 P6 草地，再标北部上游两岸的 F1、F2 农田，最后找东南下游东岸的 E3 微型核电候选地。水流箭头只说河水往哪走，不能据此给两岸街道画排水坡。

| 对象 | 图上最短间距 mm | 折算水平距离 m | 两桥通行，驾车到 C4 | 仅关北桥 T2，驾车到 C4 |
|---|---:|---:|---:|---:|
| 西岸 A01 | 29.23 | 35.1 | 363.6 m 经 T2 下层 | 680.7 m 经 T5 下层 |
| 西岸 A02 | 29.25 | 35.1 | 367.9 m 经 T2 下层 | 641.8 m 经 T5 下层 |
| 西岸 A03 | 31.84 | 38.2 | 495.8 m 经 T2 下层 | 508.8 m 经 T5 下层 |
| 东岸 A04 | 30.69 | 36.8 | 354.4 m 同岸 | 354.4 m 同岸 |
| 东岸 A05 | 38.34 | 46.0 | 209.3 m 同岸 | 209.3 m 同岸 |
| 东岸 A06 | 34.88 | 41.9 | 291.5 m 同岸 | 291.5 m 同岸 |
| 东岸 C4 医院 | 75.66 | 90.8 | 终点 | 终点 |
| 西北 P6 草地 | 250.17 | 300.2 | 未设住宅起点 | 同左 |
| 上游西岸 F1 地界 | 48.17 | 57.8 | 未设住宅起点 | 同左 |
| 上游东岸 F2 地界 | 37.15 | 44.6 | 未设住宅起点 | 同左 |
| 下游东岸 E3 建筑底面 | 12.07 | 14.5 | 未设住宅起点 | 同左 |

**复核水平距离。** [首期总图](../../../output/Silverville-Plan.json) 的 `revision` 为 `phase1-1200`。从有效图幅左上角起量，X 向右、Y 向下。取 `blocks` 的建筑底面、`reserve` 地界或 `farms` 的地块边界，到 `zones` 中 P3 的 `lines[0]` 河道外缘，求两轮廓间最短直线。逐段比较端点到对方线段的垂距，垂足落在段外就量到最近端点，两边交换再取最小值。按未舍入的毫米数乘 1.2 得米。A02 的东南角约 (318.75, 199.50)，最近河缘约 (347.46, 205.10)，连线略向南。实物先验 50 mm 校准尺，再用透明纸复量到毫米即可。[布局校验](../../../live/board/phase1/plan.py) 要求六栋公寓的底面到水面净距至少 35 m 且不足 47 m。这只是本版布局条件，没有法规效力。

E3 量到的是图示河缘。`micro` 只圈出模型用地。W0 是上游公共供水调查方向，W1 和 W2 是拟议核查点，都不能当取水口量间距。上表也无法给出洪水位、污染路径或安全结论。[水源与下游协商](water-energy.md)

**同一栋楼有三种量法。** A05 底面最靠水处距岸 46.0 m，楼中心距岸 59.0 m，沿步行路网到东岸上岛入口却要走 125.4 m。入口是东岸步道和上岛主径的交点。[社区测距](community.md)按户统计。表中最后两列另用车行路网，不能由退距推算。步行从 A02 到 C4 经 T2 下层步道约 306.0 m，驾车经下层为 367.9 m。

**在剖面上换两种箭头。** 沿 A02 到河岸的连线画概念剖面，未测值写“？”。

| 要回答的事 | 起点和终点 | 还缺什么 |
|---|---|---|
| 水平退距 setback | 平面上，从当地指定的岸线量到规定的建筑或开发边界 | 核定基线、用途和宽度。图示 P3 未必是高水线或岸顶，间距中还有道路，不能全算植被缓冲带。[5] |
| 基础埋深 embedment depth | 在楼下竖直向下，从标明的室外地坪量到浅基础底面 | 地层、荷载和基础方案。另标地下水位，钻孔深度和桩长各记一栏。[3–4] |
| 洪水标高 flood elevation | 用统一高程基准标洪水水面、地面、最低楼面、设备和道路低点 | 美国 FEMA 的 BFE 是每年有 1% 概率达到或超过的基准洪水水面标高。当地要求的额外安全高度 freeboard 另查。[6–7] |

有相同基准、单位和该处对应水面资料时，**楼面余高＝楼面标高－情景水面标高**。若水能到达该点，**地面积水深＝max(0，水面标高－地面标高)**。正余高仍要对照适用标准。纸板厚度、楼块高度和图上离水距离都不能填进这两式。

## 2　哪些证据会让我们换位置？

- **平原较好建吗？** 同样大小的水平场坪，原地面起伏小，通常可少挖少填。但局部洼地若没有出水口，暴雨后仍可能积水。[1] 在六栋公寓入口、C4 门前和两桥引道标待测点。拿到等高线或测量高程后，算坡度＝高差 ÷ 水平长度 × 100%，沿低点追到排水口。未拿到就留空。纸条的 6% 是模型引道坡度，不能当作地面实测坡度。
- **冲积土 alluvium 一定湿或坚实吗？** “冲积”讲沉积来源。USGS 在俄克拉荷马和得州记录到砂砾与粉土、黏土分层或呈透镜体。非饱和带也含水，地下水位会随降雨和河流变化。[2] 两岸分别索取钻孔柱状图，按深度对齐土层、密实或软硬状态、取样日期与含水率，另列同井丰枯期水位。一次雨后表土湿，不能判定楼底全年饱和，也不能判定承载力。
- **地基多深？** 地基是承受荷载的土或岩，基础把荷载传给它。要分别查会不会剪切破坏（bearing capacity）、会沉多少（settlement）、各处沉得是否一样（differential settlement）。同一楼下若一侧有软夹层，平均沉降小也可能倾斜。请专业人员结合勘探、强度和压缩试验、荷载、地下水及适用的冻胀条件比较浅基础、改良地基、深基础或改址。桥台还要另查冲刷 scour。现图不能给出埋深米数。[3–4]
- **离水多远才够？** 先查当地河岸条例，再叠加历年岸线变化、岸坡稳定、生态缓冲带和洪水范围。美国案例可查同一版本的洪水保险费率图 FIRM 与洪水研究 FIS，核对断面和高程基准。[5–6] 若 C4 或唯一进出通道受淹，优先比较洪泛区外能保持通行的院址，再评估原址抬高关键设备、保护备用供电和替代通道。医院要能持续服务。[8–9]

每份证据记下**地点、日期、来源、单位、能否代表本地**。没有对应真实场址就列为待查。外地资料只用来说明机制或查法。

## 3　两人用模型做三个选择

**甲摆公寓，乙查冲突。** 用 19.5 × 15 mm 纸片复制 A03，保持朝向和 Y 不变，每次从原位向西试移 5 mm、20 mm、70 mm。按上法复算，距 P3 从 38.2 m 分别变为约 44.2 m、62.2 m、122.1 m。移 20 mm 已超出本版临河范围。移 70 mm 时，纸片西边到 X＝215.25，压住 D073 和 D075，两栋东边均在 X＝218.75，横向重叠 3.5 mm。淘汰这个摆法。小移方案仍需查道路、邻楼和入口，保留每栋 50 户。换手在 A02 向西、A05 和 A06 向东试摆，记录间距和冲突。移动量只是课堂变量。

**乙查医院路线，甲找反例。** 在[承载力页](../../../Silverville-Capacity.html)的“通勤与桥梁”选起点和 C4，点“驾车”。从“改班次与路口”只改“桥梁状态”，依次试两桥通行、北桥封闭、南桥封闭。对照上表，步行里程在网页上显示整米，驾车里程和表中数据保留一位小数。表中采用[路网算法](../../../live/board/phase1/travel.mjs)读取的原始路线长度。

- 北桥关闭，A01 多走 **317.1 m**，A02 多走 **273.9 m**，A03 只多 **13.0 m**。单关南桥，六条路线长度均与两桥通行时相同。A04–A06 是同岸对照。
- T2、T5 各有两层，每层四车道、双向各两条。下层接两岸滨河路，上层向两端平伸 15 mm 越过岸路，再沿 6% 直坡落到板内市政路。上层与岸路的投影交叉处没有路口，不能在桥下换层。关桥时整座退出，不能改走同桥上层。T3 上岛全程步行，不能补车桥。用纸条同时遮住两座车桥，指出图内西岸车辆去 C4 的断点。双桥封闭是桌面推演。单桥试算也只改通行条件，未模拟洪水淹路或救护车到达时间。[9]

**共同决定 P6 首期用途。** 西北 P6 为 80 × 81 mm，折算 96 × 97.2 m＝9,331.2 m²，约 0.93 ha。先保留开放草地，可供活动，给未来开发留选择。若以后硬化一半，可增加约 4,666 m² 硬化面，也会减少可入渗面积。[10] 例如假设均匀降雨 10 mm，这半块地接到的雨量为 4,665.6 × 0.010 ≈ 46.7 m³。两种方案落雨总量相同，**不能把 46.7 m³ 全算作新增径流**。先查土壤入渗、压实情况和溢流去向，再讨论开发。P6 未按蓄洪池设计。

## 4　课堂小试与答辩

以下数值只为重复实验设定。先写预测，各组独立重做 3 次，报告原始值、中位数和范围。差异小于读数精度或方向反复，就报告结果不确定。

1. **P6 覆盖率与径流。** 两只相同浅盘设同样的低端出水口、坡度和接水杯。用同批等量土，统一初始含水量、厚度和压实方法。一盘裸土，另一盘沿坡向用防水薄片盖住一半，避免水绕到盘外。各用 60 秒均匀淋 200 mL 水，从开始计时 3 分钟。量出口水量，算收集比例＝出水 mL ÷ 200 × 100%。每轮换同条件新土，交换盘位。未收集水还可能留在表面，裸土也没有草根，不能据此给 P6 定径流系数。
2. **加水量与砂面下沉。** 每盒用同批洁净风干砂 500 g，分别加水 0、25、50 g，拌匀静置相同时间。用相同容器分层装至同一高度，记录能否做到、是否渗漏。把同一小平板置于中央，加同一个 500 g 砝码，量加载前和 60 秒后板面相对固定盒沿的高度差（mm）。比较加水量为初始砂样质量的 0%、5%、10% 时，下沉是否随之增大。风干砂仍可能含水，这三个百分数仅代表加水比例。若装填密实度不同就注明干扰。短时压痕不能换算公寓允许承载力、长期沉降或桩长。

原始记录每轮一行，写“试验与条件｜轮次｜实测读数及单位｜计算值｜异常｜会改变哪项选择”。建议一人操作、一人读数，第二项交换。以下为口头练习，实际分工按做过的工作填写。

- **甲问乙**：“C4 离河约 91 米，为什么还查桥头？”请用 A02 的绕行差值回答，再说出缺少哪个低点的标高。
- **乙问甲**：“把 A03 往后挪，基础就能挖浅吗？”请指出与 D073、D075 重叠的位置，再在剖面上分别指水平间距、基础底和洪水面。
- **两人各答**：“哪一条新证据会让你改变意见？”举一项具体结果和对应改法，例如拟建点下存在连续软层，就先比较换址与地基处理。

## 一手资料与复查位置（简式 APA）

1. U.S. Environmental Protection Agency. (2021). [*Land grading*](https://www.epa.gov/system/files/documents/2021-11/bmp-land-grading.pdf) (EPA-832-F-21-028U). 见 *Applicability* 与 *Siting and Design Considerations* 中 “Grading plans should specify” 段，核对高程、坡度和排水。
2. Ryder, P. D. (1996). [*Ground water atlas of the United States: Segment 4, Oklahoma, Texas*](https://pubs.usgs.gov/ha/ha730/ch_e/E-text1.html) (HA 730-E). USGS. 见 *Alluvial aquifers along major streams → Introduction* 第 2、4 段。另见 USGS Water Science School. (2026). [*Aquifers and groundwater*](https://www.usgs.gov/water-science-school/science/aquifers-and-groundwater). *Groundwater and aquifers* 中 “In the diagram below” 段和 *Pumping can affect the level of the water table* 首段。
3. City of Seattle. (2021). [*Seattle Building Code, Ch. 18: Soils and foundations*](https://www.seattle.gov/documents/Departments/SDCI/Codes/SeattleBuildingCode/2021SBCChapter18.pdf). §§ 1803.3、1803.6 第 5–7 项，核对勘察、基础建议和沉降报告。仅示范应问哪些问题。
4. Federal Highway Administration. (2002). [*Shallow foundations*](https://www.fhwa.dot.gov/engineering/geotech/pubs/010943.pdf) (GEC 6, FHWA-IF-02-054). 第 3–4 章讲选型与勘察。全文定位 “The depth and size of a shallow foundation” 段，核对剪切、沉降、冻深和冲刷。桥梁工程示例不提供住宅埋深。
5. Colorado Department of Local Affairs. (n.d.). [*Stream buffers and setbacks*](https://planningforhazards.colorado.gov/stream-buffers-and-setbacks). 见 *How it Works* 及 Pitkin County 案例中 “Setback requirements in addition” 段，核对高水线、岸坡、土壤和洪区等条件。
6. Federal Emergency Management Agency (FEMA), Emergency Management Institute. (n.d.). [*Glossary*](https://training.fema.gov/is/course/glossary.aspx). 查 *1-percent annual chance water-surface elevation*、*Base Flood Elevation*、*Flood Insurance Rate Map* 和 *Flood Insurance Study* 四词条。
7. FEMA. (2020, July 8). [*Freeboard*](https://www.fema.gov/about/glossary/freeboard). 定义 a、b，核对附加安全高度与地方规定。
8. FEMA. (2020, July 7). [*Critical facility*](https://www.fema.gov/about/glossary/critical-facility). 首段，医院选址、提高保护水平及服务连续性。
9. FEMA. (2005). [*Reducing damage from localized flooding: A guide for communities*](https://www.fema.gov/pdf/fima/FEMA511-07-Chapter6.pdf) (FEMA 511). 第 6 章 *Responding to the Threat*，p. 6-4，核对封路、应急通路和医院清单。
10. USGS Water Science School. (2018, June 5). [*Impervious surfaces and flooding*](https://www.usgs.gov/water-science-school/science/impervious-surfaces-and-flooding). 见 *Effects of impervious surfaces on streamflow* 中 “As watersheds are urbanized” 段。
