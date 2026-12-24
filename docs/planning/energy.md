# 12 题证据自查与追问｜Energy Defense Audit

> **1∶1600 R3** 请用[新版能源问答](r3/energy.md)与[逐时复算](r3/energy.md#q11)。新版以 E2 地面和 S2 初中屋顶计光伏，原始负荷下全天缺电 318.6 kWh。下文仅比较首期和早期漫游。

> **版本说明｜Model versions**　实体搭建和首期试算见 [1∶1200 互动沙盘](../../Silverville-A2.html)、[承载力试算](../../Silverville-Capacity.html) 与 [案例和协商表](../../output/pdf/Silverville-Capacity.pdf)。[大合并版](../../Silverville-3D.html)采用精细城区和 1∶1800 叠图。 / Use the 1:1200 board for construction and first-phase calculations. The combined demo uses the detailed Live district and its 1:1800 overlay.

**课堂结论｜Working conclusion**　两版地图均标出 E1 风电、E2 光伏、E3 微型核电、E4 天然气。光、核、气对应课堂清单，陆上风电为另选的替代能源。以 600 户在高温日傍晚的用电检验组合，四类齐全仍可能有缺口。 / Both maps show E1 wind, E2 solar PV, E3 micro nuclear and E4 natural gas. Solar, nuclear and gas are on the class list. Onshore wind is the additional alternative. Test whether these sources can meet demand for 600 households on a hot evening.

这是一份备课核查表。每题先读英文问题，再用模型指出证据、解释局限并复算。题号按教师 PDF 第 3–4 页，评分看第 6–7 页。 / A rehearsal checklist. Use the model, explain the evidence and reproduce the calculations in your own words.

# 两版地图与供电假设｜Maps and supply assumptions

**沿河定位｜Read the map**　银溪自北向南流。北端上游两块农田 F1、F2，首期共 10,252.8 m²，精细城区共 8,967 m²。南端下游 E3 微型核电站只表示课堂概念选址。公共供水、农田径流和下游水质监测仍需与供水部门和邻城协调。 / The creek flows south. Upstream farms F1 and F2 cover 10,252.8 m² in phase one and 8,967 m² in Live. E3 at the southern end is a conceptual downstream site. Coordinate public water supply, farm runoff and downstream monitoring with the utility and neighboring communities.

**分开读数｜Read the two calculations separately**　首期按 24 个一小时段计算，表中取 19 时平均功率。大合并版只看一个无光小时，按该小时送达的电量计。两列均为教学假设。 / The first-phase column shows average power at 19:00 in a 24-hour model. The combined demo shows energy delivered during one sunless hour. Both columns use classroom assumptions.

| 项目 / Item | 首期板内出力 / Phase one, kW | 大合并版，G1 正常 / Combined demo, G1 online, kWh in 1 h |
|---|---:|---:|
| 需求 / Demand | 2,000 | 2,000 |
| 风电 / Wind | E1 · 100 | 区域购电 / Imported · 100 |
| 光伏 / Solar PV | E2 · 0 | 本地 / Local · 0 |
| 核电 / Nuclear | E3 微核份额 / Microreactor allocation · 800 | 区域购电 / Imported · 800 |
| 天然气 / Gas | E4 · 950（上限 / cap） | 区域购电 / Imported · 0–950 |
| 缺口 / Shortfall | **150** | **150–1,100** |

**首期实体｜First-phase board**　四种电源都在板内，G1 配电上限假设为 2,500 kW。三台 100 kW 风机按三分之一出力。五片地面光伏与 S3 屋顶按面积和时段估算，19 时为零。E3 的 800 kW 是分给本区的份额，整站额定功率未给出。E4 按剩余需求供电，上限 950 kW。 / All four sources are on the board. G1 can distribute up to 2,500 kW in the model. Three 100 kW turbines run at one third of rating. Five ground arrays and the S3 roof produce zero at 19:00. E3 contributes an assumed local share of 800 kW. Gas fills the remaining demand up to 950 kW. [参数 / Inputs](../../live/board/phase1/living.mjs) · [逐时公式 / Hourly balance](../../live/board/phase1/power.mjs)

**大合并版｜Combined demo**　[一小时试算](../../live/studio/research.js)只计经 G1 送达的三项区域购电和本地光伏。800 kWh 是该小时购入的核电量。地图上的 E3 只表示微堆概念选址，装机功率未定。板内风、核、气不再叠加。 / The [one-hour model](../../live/studio/research.js) counts three regional deliveries through G1 and local PV. The 800 kWh is nuclear energy purchased for that hour. E3 marks a proposed microreactor site with no specified rating. Local wind, nuclear and gas output is not added again.

**替代项｜Alternatives**　与煤比较同样的发电量，燃气的生命周期排放基准较低，仍有甲烷与燃料价格风险。本地风资源和区域风电购电份额都需核实。若与旧版沼气比较，还需有机废物流量、收集率和产气量。仅有河流不能证明水电可行，需流量与有效落差。 / Verify local wind resources and regional allocations separately. Compare wind and biogas again if feedstock or wind evidence changes. A river alone does not establish viable hydropower. [DOE hydropower](https://www.energy.gov/cmei/water/how-hydropower-works)

# 逐题核查｜Question by question

## 1　发展史｜Who developed it, and when?

**已有史料｜Supported.** 1821 年 William Hart 在纽约州 Fredonia 开凿专门取天然气的井，1949 年美国 Belle Isle 电站采用公用发电燃气轮机。1942 年 Fermi 团队实现受控自持链式反应，1951 年 EBR-I 发电点亮灯泡。1954 年贝尔实验室 Chapin、Fuller 和 Pearson 展示实用硅光伏电池。到 1887 年 James Blyth 在苏格兰 Marykirk 用风力发电照明。1949 年指美国公用燃气轮机案例，不能据此确定联合循环首次发电年份。 / Distinguish a fuel well, a turbine, a reactor experiment and a working electricity supply. A natural resource has no single inventor.

**追问｜Challenge**　开采、发明、首次发电和商业化分别发生在什么时候？ / Which milestone did each date actually mark? [EIA gas timeline](https://www.eia.gov/kids/history-of-energy/timelines/natural-gas.php) · [ASME Belle Isle](https://www.asme.org/about-asme/engineering-history/landmarks/100-belle-isle-gas-turbine) · [DOE nuclear history](https://www.energy.gov/ne/articles/7-moments-december-changed-nuclear-energy-history) · [APS solar history](https://www.aps.org/apsnews/2009/04/bell-labs-silicon-solar-cell) · [Strathclyde archive](https://www.strath.ac.uk/professionalservices/library/researchrevise/collections/archivesspecialcollections/items/papersofjamesblyth/)

## 2　用途与局限｜What does it do, and where does it struggle?

**可解释｜Supported.** 天然气燃烧驱动燃气轮机，排气余热再产生蒸汽发电。核裂变放热，经蒸汽和汽轮机发电。光伏将光能转为直流电，再逆变。风力通过转子带动发电机。四者供电都能驱动电机和热泵。天然气还可直接供热。风光受资源波动影响，热力电站要处理燃料、冷却和废热。 / Gas and nuclear use heat, PV converts light, and wind turns a rotor. Electricity can run a motor or heat pump. Explain each conversion and its local constraints.

**追问｜Challenge**　为什么不能把联合循环的蒸汽自动算成给医院供热？ / Where would useful heat actually go? 联合循环回收余热继续发电。热电联产还需可用热输出和用户。 [EIA combined cycle](https://www.eia.gov/tools/glossary/index.php?id=Combined+Cycle) · [EPA CHP](https://www.epa.gov/chp/what-chp)

## 3　技术演变｜How did the uses change?

**可解释｜Supported.** 天然气从照明扩展到燃气轮机发电，回收排气余热可多发一部分电。反应堆从验证自持反应扩展到以核热驱动蒸汽轮机供电。光伏从单个电池片走向组件串并联与逆变并网。风车从直接磨粉、抽水发展到带动发电机，输电网络使远处也能用电。 / Heat recovery, steam turbines, grid-connected inverters and electrical generators each expanded what the original resource could do.

**追问｜Challenge**　规模变大后，储能、输电或备用容量的需求怎么变？ / How does scaling up change storage, transmission or reserve needs? [DOE solar history](https://www1.eere.energy.gov/solar/pdfs/solar_timeline.pdf) · [EIA wind timeline](https://www.eia.gov/kids/history-of-energy/timelines/wind.php)

## 4　成本｜What do producers and users pay?

**有基准，缺本地报价｜Benchmarks available.** 美国新建电站假设，2023 年美元。建设按单位装机，固定运维按装机每年，可变运维按发电量。建设费不含建设期融资，运维不含燃料。 / U.S. reference plants, 2023 dollars. Overnight capital excludes construction financing. O&M excludes fuel.

| 参考技术 / Reference | 规模 MW | 建设 $/kW | 固定运维 $/kW·年 | 变动运维 $/MWh |
|---|---:|---:|---:|---:|
| 燃气联合循环 / NGCC | 627 | 921 | 15.51 | 3.33 |
| 核电 / Two AP1000 units | 2,156 | 7,861 | 156.20 | 2.52 |
| 陆上风电 / Wind | 200 | 1,489 | 33.06 | 0 |
| 大型光伏 / Utility PV | 150 AC | 1,502 | 20.23 | 0 |
| 煤电 / Coal | 650 | 4,103 | 61.60 | 6.40 |

风光可变运维栏为 0，仍有固定运维。屋顶另用 DOE 2025 Q1 美国住宅无储能光伏基准，2024 年美元。8 kW DC × $2.95/W × 1,000 W/kW = $23,600，年运维 8 × $34 = $272。不能直接用大型电站价格给学校屋顶报价。 / Keep rooftop and utility cost bases separate. [EIA, Table 1-2](https://www.eia.gov/analysis/studies/powerplants/capitalcost/pdf/capital_cost_AEO2025.pdf#page=24) · [DOE, Table 2](https://www.energy.gov/cmei/systems/solar-photovoltaic-system-cost-benchmarks)

**校舍面积反查｜School roof check**　同一 DOE 表 2 的学校屋顶示例为 250 kW DC，模拟市场价 $1.98/W，合计 $495,000，年运维 $10,000。以 21.1% 效率、1 kW/m² 测试辐照度估算，仅组件就需约 1,185 m²。S3 的 Live 两翼主体平面约 (50 + 11) × 12 × 0.68² ≈ 338 m²，尚未扣除通道和设备。故不能把 250 kW 案例直接装在 S3。先量实际可用屋面，再比较多个屋顶。 / The benchmark needs about 1,185 m² of modules. The modeled school wings total roughly 338 m² before access and equipment. Size a multi-roof option from measured space. See src/civic.js and live/plan.py.

2025 年全美居民平均电价示例 $0.1723/kWh。1 kWh = 3,600 kJ ≈ 3,412 Btu。相当于约 $0.0000479/kJ 或 $0.0000505/Btu。用 1,000 kWh 的估算支出是 $172.30。当地电价、需量费、购电合同与发电成本待查。 / This is a retail illustration for mixed grid power. A project estimate needs tariffs, output, financing, fuel and lifetime. [EIA, Table 2.4](https://www.eia.gov/electricity/Annual/table.php?t=epa_02_04.html)

**发一度电的成本｜Production cost illustration**　假设参考燃气机组容量因子 58.7%，燃料 $3/MMBtu，先计固定和变动运维 15.51 ÷ (8.76 × 0.587) + 3.33 ≈ $6.35/MWh，再计燃料 6.226 × 3 ≈ $18.68/MWh。合计约 $25.02/MWh（未四舍五入先求和），即 2.50 美分/kWh。未含资本回收、输配电、税费。 / This example assumes a fuel price and fleet-average utilization. It covers fuel and O&M only. [EIA plant data](https://www.eia.gov/analysis/studies/powerplants/capitalcost/pdf/capital_cost_AEO2025.pdf#page=24) · [EIA utilization](https://www.eia.gov/electricity/Annual/table.php?t=epa_04_08_a.html)

**追问｜Challenge**　低建设成本一定意味着电费更低吗？ / Does lower capital cost guarantee cheaper electricity? 还要看燃料、利用小时、融资和配网。可用折现总成本除以折现总发电量比较发电成本。

## 5　效率｜How much better for the same task?

**可复算｜Reproducible.** 每输出 1 kWh 电，参考机组的净热耗为燃气 6,226、煤 8,638、核电 10,608 Btu。按 3,412 ÷ 热耗，净热效率依次约 54.8%、39.5%、32.2%。燃气比煤高约 15.3 个百分点。同样发电量下，燃气比煤少用约 27.9% 输入热量。 / Compare equal electrical output. The gas benchmark uses about 27.9% less input heat than coal. [EIA conversion](https://www.eia.gov/tools/faqs/faq.php?id=107&t=10) [Heat rates, Table 1-2](https://www.eia.gov/analysis/studies/powerplants/capitalcost/pdf/capital_cost_AEO2025.pdf#page=24)

DOE 住宅光伏基准组件效率 20.4%。风轮捕获比例与整套系统净发电效率口径不同。比较四种电源每单位容量的年产出时，另用容量因子。2025 年美国公用事业规模数据为核电 91.1%、天然气联合循环 58.7%、风电整体 33.8%、大型光伏 24.0%。 / Capacity factor compares actual annual output with full-rated output over the same period. It is distinct from conversion efficiency. [EIA 4.08.A](https://www.eia.gov/electricity/Annual/table.php?t=epa_04_08_a.html) · [EIA 4.08.B](https://www.eia.gov/electricity/Annual/table.php?t=epa_04_08_b.html) 风电整体数据和大型光伏数据适用于全国机组利用率比较。银溪本地年发电量仍需风速与日照，并计系统损失。 / Local output requires site-specific weather and losses.

**追问｜Challenge**　核电热效率约 32%，容量因子却可达 91%，为什么？ / How can a plant have roughly 32% thermal efficiency and a 91% capacity factor? 两个分母分别为输入热量和满功率持续运行可发出的电量。

## 6　地点｜Where would we see these technologies?

**有案例，缺场址调查｜Examples available.** 燃气站靠近输气和电力网络，核电站要有冷却与输电条件。光伏可设于校园屋面与停车棚，陆上风场优先调查开阔风带。课堂先指认板内 E1–E4、G1 和 S3 屋顶，再说明下游选址仍待评估。 / Point out E1–E4, G1 and the S3 roof. The downstream E3 location still needs a site assessment. [TVA Allen near Memphis](https://www.tva.com/energy/our-power-system/natural-gas/allen-combined-cycle-plant)

**追问｜Challenge**　地图向北的箭头能证明发电量吗？ / Does an arrow prove viable wind output? 需轮毂高度的长期风速与机组功率曲线。实际参照可用德州 Comanche Peak 核电站、亚利桑那 Dysart 学区和 EIA 大平原风场基准。 [EIA Texas](https://www.eia.gov/nuclear/state/texas/) · [Dysart case](https://betterbuildingssolutioncenter.energy.gov/solutions-at-a-glance/public-private-partnership-results-solar-panels-arizona-school-district/printpdf)

## 7　环境效益｜What improves, and why?

**有比较基准｜Benchmarks available.** 每替代发电端 1 MWh 煤粉发电量，按 IPCC 2014 生命周期中位数，燃气、核电、屋顶光伏和陆上风电分别相差约 330、808、779、809 kg CO₂e。前提是实际替代煤电。用户侧电量需先换算输配损耗。风、光、核在运行时省去燃煤烟气来源，屋顶光伏还可减少额外占地需求。 / Multiply the difference in emission intensity by displaced generation. State the counterfactual. [IPCC, Table A.III.2](https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf#page=7)

**追问｜Challenge**　如果被替代的是低碳电源，减排量还一样吗？ / What changes if the displaced generator already has low emissions?

## 8　环境代价｜What impacts remain?

**有机制，缺本地量级｜Mechanisms supported.** 燃气有 CO₂、NOₓ 和上游甲烷排放。核电有用过燃料、采矿和冷却影响。光伏有制造、矿物与报废管理。风电有鸟蝠碰撞、栖息地和噪声风险。每项都要给出减缓措施和残余代价。 / Evaluate methane monitoring, fuel management, panel recovery and wildlife-sensitive siting. Explain what remains after mitigation.

**减缓也有代价｜Mitigation trade-offs**　燃气检测维修仍有残余泄漏。核电需长期管理废物与冷却条件。光伏回收需要收集成本。高风险时段风机限转可减少部分鸟蝠伤害，也会损失发电量。 / Monitor leaks, plan waste and cooling management, fund module collection and evaluate wildlife curtailment against lost generation. [EIA wind](https://www.eia.gov/energyexplained/wind/wind-energy-and-the-environment.php) · [EIA solar](https://www.eia.gov/energyexplained/solar/solar-energy-and-the-environment.php) · [DOE siting guide](https://www.energy.gov/sites/default/files/2025-10/land-based-wind-energy-siting-guide.pdf#page=31)

**追问｜Challenge**　哪些影响发生在别的社区？ / Which impacts occur outside Silverville? 区外购电也应核算上游影响。 [EIA gas](https://www.eia.gov/energyexplained/natural-gas/natural-gas-and-the-environment.php) · [EIA nuclear](https://www.eia.gov/energyexplained/nuclear/nuclear-power-and-the-environment.php) · [DOE wind](https://www.energy.gov/cmei/systems/windexchange/wind-energy-end-service-guide)

## 9　研究与未来用途｜What is being tested?

**有研究线索｜Research leads.** 燃气结合碳捕集要权衡能耗和成本。先进反应堆在探索工业用热。叠层光伏研究耐紫外和高温稳定性。风机复合材料叶片需要回收和再利用技术。 / Check carbon-capture penalties, industrial nuclear heat, tandem-PV durability and blade recycling. Distinguish a proposal, a permit, a trial and an operating plant. 燃气捕集是成本与性能研究，Long Mott 有建设许可，STACKED 是拟资助的耐久性测试，风机叶片回收是退役技术方向。 / A model, a permit, proposed testing and an emerging recycling pathway represent different evidence levels.

**追问｜Challenge**　哪项技术今天已经供电，哪项只拿到了许可？ / Which project has delivered power, and which only has approval? [NETL gas capture](https://www.netl.doe.gov/projects/files/MethodologyforEstimatingPerformanceandCostofNaturalGasCombinedCyclePlantswithCarbonCaptur_063023.pdf) · [DOE advanced reactor](https://www.energy.gov/ne/articles/dow-x-energy-receive-construction-permit-advanced-nuclear-project-texas) · [DOE STACKED](https://www.energy.gov/nepa/articles/cx-271042-stacked-stability-and-characterization-hole-transporting-layers-key) · [DOE end of service](https://www.energy.gov/cmei/systems/windexchange/wind-energy-end-service-guide)

## 10　长期价值｜Why keep using each source?

**条件性判断｜Conditional judgment**　核电的低碳稳定出力要抵得过融资与建设周期。光伏节省燃料和新增地面占地，但遇屋顶遮挡应换址。风电无需燃料，生态风险与输电投资可能限制选址。燃气可调节，只有在削峰、储能与低碳合同不足以提供同等可靠性时才保留相应份额。 / Weigh nuclear reliability against financing, PV against shading, wind against siting and transmission, and flexible gas against lower-carbon alternatives.

**追问｜Challenge**　燃气在什么条件下可以少用？ / What would let us reduce reliance on gas?

## 11　城市选择｜Why this portfolio here?

**首期逐时核对｜First-phase hourly check**　从 C4 医院、S3 校舍、G1 和 B3 说明关键服务与峰值需求。默认 1,650 人，G1 正常，无储能、移峰或邻城交易。18 时缺 148.1 kW，19 时缺 150 kW，各持续一小时，全天未供 **298.1 kWh**。优先比较降低制冷峰值和保护关键服务的方案。 / Use C4, S3, G1 and B3 to explain critical loads. The 1,650-person baseline assumes G1 online with no storage, load shifting or trading. Shortfalls of 148.1 kW at 18:00 and 150 kW at 19:00 each last one hour, leaving **298.1 kWh** unserved that day.

**大合并版单小时｜Combined demo, one hour**　需求 2,000 kWh，光伏为零。G1 正常时，区域风电送达 100 kWh、核电 800 kWh。缺口为 1,100 kWh 减去燃气实供量。燃气从 0 调到 950 kWh，缺口从 1,100 降至 150 kWh（7.5%）。断开 G1 后三项购电均为零，模型缺 2,000 kWh。医院备用时长未知。 / Demand is 2,000 kWh and PV contributes zero. With G1 online, wind delivers 100 kWh and nuclear 800 kWh. Raising gas delivery from zero to 950 kWh cuts the gap from 1,100 to 150 kWh (7.5%). Losing G1 cuts all three imports, leaving 2,000 kWh unserved in the model. Hospital backup duration is unknown.

若转移 150 kW 一小时，需核实可以推迟的具体负荷、小时内峰值及下一小时余量。医院关键负荷优先保护。 / Check peaks and rebound. Identify deferrable loads and protect essential hospital services.

**追问｜Challenge**　在大合并版例题中，假设 G1 是唯一外部接入点，若其断开，C4 还能运行多久？ / In the combined demo, can the hospital operate if all three regional imports stop? 当晚 E2 也为零，若没有备用和第二馈线，未削减的全城一小时缺口变成 2.00 MWh。白天并网光伏也需有可孤岛运行的设备。医院备用可用电量除以关键负荷才是简化时长上界，还要确认瞬时功率。当前时长未知。 [DOE microgrid](https://www.energy.gov/cmei/femp/articles/islanding-microgrid)

## 12　个人问答｜What can only you answer?

**本人完成｜Personal evidence required.** 各用 1 分钟讲实际使用 AI 的环节、独立核查的一项结论、AI 给环境决策带来的好处和局限。再答自己的职业情境题，指出本人制作的模型部件和一次真实取舍。 / Each person explains actual AI use, a verification step and a limitation. Follow with the assigned role prompt, the part you built and one trade-off you made.

- 交通角色向市长说明，首期 A03 到 C1 为什么步行经 T3 岛桥（325.6 m），驾车经 T5 下层接滨河路（334.5 m），坐 U3 则经 T5 上层。T2 上层走 U1。两桥每层 4 车道，每桥共 8 条，上下层都在板内接地。用[交通试算](simulations.md)比较车辆里程、载客率和增加班次的排放。精细版原公交走下层，上层 4 辆示意车不计作新增出行需求。 / Explain why the first-phase trip from A03 to C1 uses T3 on foot (325.6 m), the lower deck of T5 by car (334.5 m) and its upper deck by U3. U1 uses the upper deck of T2. Both bridges connect to streets on both levels with four lanes per deck, eight per bridge. Compare vehicle distance, occupancy and emissions from extra service. Live buses cross below. The four cars above illustrate movement and add no demand to the calculation.

- 环境角色解释，树荫能改变日晒多久，如何检验夜间温差、空气质量和休闲功能。 / Explain shade, nighttime heat, air quality and recreation.

- 社区角色向市议会解释，如何支持住房可负担性、商业和服务。600 户能证明数量，租金与家庭收入仍需证据。 / Defend affordability, commerce and access using more than housing counts.

# 建议排练｜Rehearsal budget

按三位同学试排 18 分钟。开场及模型定位 1 分钟，Q1–3 共 2.5 分钟，Q4–5 共 3 分钟，Q6–8 共 3 分钟，Q9–11 共 3.5 分钟。Q12 每人 1 分钟反思加 30 秒角色回答，共 4.5 分钟，最后 30 秒收束。两人时约 16.5 分钟。 / The same order fits about 18 minutes for three speakers or 16.5 for two. Integrate City Walk clips within the timed questions.

展示评分第 12 行是 APA 引用。涉及数据时画面放作者、年份和表号，口头说出机构与年份，末页给完整来源。以上链接为查证入口，最终引用格式与个人讲稿须由团队逐条核对。 / Give spoken and visual attribution, then a complete reference list. Verify the underlying tables and wording as a team.
