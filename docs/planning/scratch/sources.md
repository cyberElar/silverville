# Silverville · 能源资料与核对表

[城市设计](README.md) · [Q1–11 能源问答](energy.md) · [Q12 展示视角](roles.md) · [评分自查](review.md)

**2026-12-16 核对。** 按用途列 APA 条目，末尾中文注明查找位置和适用范围。引用时把统计年份、资料发布日期和课堂假设分开。例句可用 “In 2025, U.S. utility-scale wind generators had a capacity factor of 33.8% (U.S. Energy Information Administration, 2026c, Table 4.08.B).” 计算图另标小组计算及假设。

## Silverville

**Q6、Q11 的数字来自本地模型。** 两人共同核对。以下文件能重现课堂结果，不能证明实际供电、采购或许可。

| 查什么 | 查哪里 | 复算位置 |
|---|---|---|
| 总图与场址 | [总图数据](../../../output/Silverville-Plan.json) · [地块尺寸](../../../live/board/phase1/sites.json) | 1∶1200，模型 1 mm² 对应 1.44 m²。E2、E2B 在西南，E2C–E2E 在东南，合计 37,500 × 1.44 = 54,000 m²。S3 占地 30 × 10.5 × 1.44 = 453.6 m² |
| 住户与功率 | [情景参数](../../../live/board/phase1/living.mjs) | 查 `base`、`homes`。200 户独栋、100 户联排、300 套公寓，户均 4、2.5、2 人。每户 0.85 kW、每人 0.4 kW、非住宅 830 kW 均为 19 时假设 |
| 逐时供电 | [电力计算](../../../live/board/phase1/power.mjs) | 查 `hours`、`power`、`missing`。默认无交易、储能、移峰或故障。全日正缺口只有 148.1 和 150 kW，各 1 h，合计 298.1 kWh。仅将 `move` 改为 100 后余 98.1 kWh |
| 核电份额 | 同上，查 `nuclear`、`fault` | 本区分配值 800 kW 与厂商 5 MWe 属不同口径。仅模拟 E3 晚间停供，19 时缺 950 kW。G1 只约束输送，不发电 |
| 上下游与供水 | [布局](../../../live/board/phase1/plan.py) 的 `FARM_SHAPES`、`MICRO` 和[水系标记](../../../live/board/phase1/riverpark.py) | 北部 F1、F2 共 10,252.8 m²。W0 指向上游供水调查，W1 在工业区下游，南界 W2 拟联测东南岸 E3 下游水质。地界、调查点均不能证明水源安全或粮食产量 |
| 双层桥与需求 | [车桥接路](../../../live/board/phase1/network.py) · [通勤分流](../../../live/board/phase1/travel.mjs) · [物资与雨洪](../../../live/board/phase1/living.mjs) | T2、T5 每桥上下各四车道。`upper_links()` 连两岸坡脚，`lower_ends()` 接滨河路。查各层进口、`regionalCap` 共享支路、`viaPark` 过岛人次和 `rainBudget` 的陆上增量、桥面及引道总径流 |

## History

- University of Strathclyde. (n.d.). *[Papers of James Blyth](https://www.strath.ac.uk/professionalservices/library/researchrevise/collections/archivesspecialcollections/items/papersofjamesblyth/).* 查 “Between 1885 and 1887”、Marykirk 小屋照明与 1891 年专利。
- U.S. Department of Energy. (n.d.). *[The history of solar](https://www1.eere.energy.gov/solar/pdfs/solar_timeline.pdf).* PDF 第 2–3 页，1839 年 Becquerel 与 1954 年 Chapin、Fuller、Pearson 两个条目。
- U.S. Department of Energy, Office of Nuclear Energy. (2023, December 20). *[7 moments in December that changed nuclear energy history](https://www.energy.gov/ne/articles/7-moments-december-changed-nuclear-energy-history).* 查 1942 和 1951 两节。Fermi 团队的链式反应和 EBR-I 点亮四盏灯是不同事件。
- U.S. Energy Information Administration. (n.d.-b). *[Natural gas timeline](https://www.eia.gov/kids/history-of-energy/timelines/natural-gas.php).* Energy Kids，1821 年 Fredonia、William Hart 条目讲的是天然气井。
- American Society of Mechanical Engineers. (n.d.). *[#100 Belle Isle gas turbine](https://www.asme.org/about-asme/engineering-history/landmarks/100-belle-isle-gas-turbine).* 1949 年条目，指美国公用事业发电应用。

## Data

- U.S. Energy Information Administration. (2026a, October 21). *[Electric power annual, Table 2.4. Average price of electricity to ultimate customers by end-use sectors](https://www.eia.gov/electricity/annual/table.php?t=epa_02_04.html).* 选 Total Electric Industry 下 2025 行，居民、商业、工业、合计分别为 17.23、13.37、8.51、13.56 美分/kWh。合计列在交通之后。
- U.S. Energy Information Administration. (2026b, October 21). *[Electric power annual, Table 4.08.A. Capacity factors for utility scale generators primarily using fossil fuels](https://www.eia.gov/electricity/annual/table.php?t=epa_04_08_a.html).* 2025 全年，Natural Gas → Combined Cycle → Capacity Factor，58.7%。
- U.S. Energy Information Administration. (2026c, October 21). *[Electric power annual, Table 4.08.B. Capacity factors for utility scale generators primarily using non-fossil fuels](https://www.eia.gov/electricity/annual/table.php?t=epa_04_08_b.html).* 2025 全年核电 91.1%、光伏 24.0%、风电 33.8%。取百分比列，勿取相邻的 MW 列。
- U.S. Energy Information Administration. (2024a, January 10). *[Capital cost and performance characteristics for utility-scale electric power generating technologies](https://www.eia.gov/analysis/studies/powerplants/capitalcost/pdf/capital_cost_AEO2025.pdf).* [报告说明](https://www.eia.gov/analysis/studies/powerplants/capitalcost/)列明受托方 Sargent & Lundy。[配套数据表](https://www.eia.gov/analysis/studies/powerplants/capitalcost/xls/capital-cost-assumption-tables.xlsx) Table 1 表头注明 2023 年美元。技术报告 Table 1-2 跨 PDF 第 24–25 页，案例 13 风、16 光、9 大型核电、6 联合循环燃气。案例 1 为煤电对照，7 为带捕集的燃气方案。建设费、固定运维、可变运维和净热耗率各有单位。
- U.S. Energy Information Administration. (n.d.-f). *[What is the efficiency of different types of power plants?](https://www.eia.gov/tools/faqs/faq.php?id=107&t=3).* 查 “3,412 Btu”，净发电效率约等于 3,412 除以每 kWh 热耗率。

**Q4 小组试算。** 30 年、5% 折现率、气价 3 美元/MMBtu、核燃料折价 0.75 美元/MMBtu 和每月 800 kWh 均由课堂设定。把参考建设费与全国容量因子合用，只能做敏感性比较。四个简化成本按风、光、大型核电、燃气顺序复算为 43.88、56.10、94.13、36.68 美元/MWh。不能标为 EIA 发布的度电成本。

## Technology

- U.S. Energy Information Administration. (2023, October 31). *[How electricity is generated](https://www.eia.gov/energyexplained/electricity/how-electricity-is-generated.php).* Q2 查涡轮机、光伏、联合循环和热电联供。核电蒸汽循环用于解释常规机组。
- U.S. Energy Information Administration. (n.d.-a). *[History of wind power](https://www.eia.gov/energyexplained/wind/history-of-wind-power.php).* Q2–3 查船帆、抽水、磨面和发电。
- U.S. Energy Information Administration. (n.d.-e). *[Solar explained](https://www.eia.gov/energyexplained/solar/).* Q2–3 查热利用和光伏发电。
- U.S. Energy Information Administration. (2024c, October 31). *[Use of natural gas](https://www.eia.gov/energyexplained/natural-gas/use-of-natural-gas.php).* Q2–3 查发电、工业、住宅和交通用途。
- U.S. Department of Energy. (2026a, August 26). *[Small wind guidebook](https://www.energy.gov/cmei/systems/windexchange/small-wind-guidebook).* Q5 查 “Betz limit”，理想风机取能上限 16/27，约 59.3%。
- U.S. Department of Energy. (2026b, September 2). *[Solar photovoltaic system cost benchmarks](https://www.energy.gov/cmei/systems/solar-photovoltaic-system-cost-benchmarks).* “Commercial PV System (CPV)” 的 2025 学校屋顶例子为 250 kW 直流系统、500 W 组件、效率 21.1%。不能直接当作 S3 的实装规格。
- Northern Power Systems. (n.d.). *[NPS 100C-21, Class II/A](https://northernpower.com/wp/wp-content/uploads/2025/11/brochure-NPS-100C-21_ed2020_light_ENG.pdf)* [Product brochure]. 第 2 页额定功率 100 kW，叶轮直径 20.7 m，轮毂高度可选 37、29、22 m。文件名含 ed2020，未以文件名或上传目录推定出版年。
- Westinghouse Electric Company. (n.d.). *[eVinci™ microreactor](https://westinghousenuclear.com/innovation/evinci-microreactor/).* 开头列 5 MWe，“Environmental Benefits” 第 2 项说明冷却和运行无需水。属于厂商设计说明，不证明当地许可、工期或全场用水量。
- Tripp, C., Guittet, D., King, J., & Barker, A. (2022). [A simplified, efficient approach to hybrid wind and solar plant site optimization](https://wes.copernicus.org/articles/7/697/2022/). *Wind Energy Science, 7*, 697–713. [https://doi.org/10.5194/wes-7-697-2022](https://doi.org/10.5194/wes-7-697-2022)　引言与 §2.3 讨论共址和风机投影。西南共路是本城提案，尚未测算节省或发电损失。

## Climate

- Schlömer, S., Bruckner, T., Fulton, L., Hertwich, E., McKinnon, A., Perczyk, D., Roy, J., Schaeffer, R., Sims, R., Smith, P., & Wiser, R. (2014). [Annex III: Technology-specific cost and performance parameters](https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf#page=7). In O. Edenhofer, R. Pichs-Madruga, Y. Sokona, E. Farahani, S. Kadner, K. Seyboth, A. Adler, I. Baum, S. Brunner, P. Eickemeier, B. Kriemann, J. Savolainen, S. Schlömer, C. von Stechow, T. Zwickel, & J. C. Minx (Eds.), *Climate change 2014: Mitigation of climate change* (pp. 1329–1356). Cambridge University Press. 查印刷页 1335、Table A.III.2 最右侧生命周期排放的中位数。粉煤、联合循环燃气、大型光伏、核电和陆上风电依次为 820、490、48、12、11 g CO₂e/kWh。Q7 降幅由小组计算。
- U.S. Energy Information Administration. (n.d.-g). *[Wind energy and the environment](https://www.eia.gov/energyexplained/wind/wind-energy-and-the-environment.php).* 运行排放、噪声和鸟兽碰撞。
- U.S. Energy Information Administration. (n.d.-d). *[Solar energy and the environment](https://www.eia.gov/energyexplained/solar/solar-energy-and-the-environment.php).* 材料制造、土地清理和栖息地。
- U.S. Energy Information Administration. (n.d.-c). *[Nuclear power and the environment](https://www.eia.gov/energyexplained/nuclear/nuclear-power-and-the-environment.php).* “Nuclear energy produces radioactive waste” 说明废物管理。
- U.S. Energy Information Administration. (2024b, April 16). *[Natural gas and the environment](https://www.eia.gov/energyexplained/natural-gas/natural-gas-and-the-environment.php).* 燃烧排放与生产、输送环节的甲烷泄漏。
- 污染径流与下游取水见[水源核验第 3、4、9、10 条](water-energy.md)，分别涉及水源保护、流量变化、工业雨水与应急联络。

## Research

- National Renewable Energy Laboratory. (2024, August 22). *[NREL advances method for recyclable wind turbine blades](https://www.nlr.gov/news/detail/press/2024/nrel-advances-method-for-recyclable-wind-turbine-blades)* [Press release]. 查 “prototype 9-meter blade”，证据到试制叶片为止。
- National Renewable Energy Laboratory. (2025, January 9). *[Improving tandem efficiency can lower solar photovoltaic module cost per watt](https://www.nlr.gov/news/detail/press/2025/improving-tandem-efficiency-can-lower-solar-photovoltaic-module-cost-per-watt)* [Press release]. 查 perovskite/silicon 与成本模型。
- U.S. Department of Energy, Office of Nuclear Energy. (2026, September 16). *[Westinghouse eVinci microreactor achieves criticality milestone](https://www.energy.gov/ne/articles/westinghouse-evinci-microreactor-achieves-criticality-milestone).* “The Heat is On” 和 “What’s Next?” 指向原型设计和后续许可。
- 燃气捕集见 [Data](#data) 中 EIA（2024a）的案例 6、7。两种参考设计的成本和净热耗率可比较，尚无本城碳捕集工程。

## Cases

[本地案例清单](../../../live/board/phase1/sources.json)按数组顺序共 8 条。第 7、8 条设备资料见 [Technology](#technology)。下面按原顺序说明前六条能用在哪里。

1. Hawaiian Electric. (n.d.). *[Power facts](https://www.hawaiianelectric.com/about-us/power-facts).* 查 “Kapolei Energy Storage”，185 MW、565 MWh。两者相除约 3.05 h，只是名义时长。Q11 若考虑储能，须同时检查放电功率、可用电量和充电时间。
2. Austin Energy. (n.d.). *[District energy & cooling](https://austinenergy.com/commercial/commercial-services/district-energy-cooling).* 查 “make ice or cold water during the night”。当地夜间蓄冷、次日使用。小组改为中午预冷，移峰时间与电量另设。
3. Gore, V. (2019). *[Solar emergency microgrids for Fremont fire stations: Demonstrating energy savings and grid resilience for critical facilities](https://www.energy.ca.gov/publications/2019/solar-emergency-microgrids-fremont-fire-stations-demonstrating-energy-savings)* (CEC-500-2019-054). California Energy Commission. 摘要涉及三座消防站和约 4–6 h 应急供电，不能推算 C4 医院保障时长。
4. Burlington Electric Department. (2026, June 1). *[Burlington Electric Department announces new hydroelectricity power purchase agreements with New England Reliable Hydropower Holdings subsidiary and Relevate Power](https://www.burlingtonelectric.com/hydropurchase-260601).* Relevate 一段给出 10 年、预计每年约 10,600 MWh。仅用来区分年电量与小时承诺。该水电项目和合约均不计入本城。
5. World Health Organization. (n.d.). *[Humanitarian emergencies](https://www.who.int/teams/environment-climate-change-and-health/water-sanitation-and-health/environmental-health-in-emergencies/humanitarian-emergencies).* “Water” 中的每人每日 15 L 是应急用水目标，不能当作平日用量或能源参数。
6. Federal Highway Administration. (n.d.). *[Appendix: Sample methodologies](https://www.fhwa.dot.gov/Environment/air_quality/conformity/research/sample_methodologies/emismeth07.cfm).* 交通资料，仅检索摘录可见 “Capacity equation for signalized arterials”，原页访问超时。正式引用前待核标题、日期和全文，不作 Q1–11 依据。

## Urban

- U.S. Environmental Protection Agency. (2026a, January 26). *[About smart growth](https://www.epa.gov/smartgrowth/about-smart-growth).* 查混合用地、紧凑开发及交通选择。
- U.S. Environmental Protection Agency. (2026b, December 4). *[Using trees and vegetation to reduce heat islands](https://www.epa.gov/heatislands/using-trees-and-vegetation-reduce-heat-islands).* 遮阴与蒸腾机制，无本市实测温度。

## 明早核对清单

- 对照实物确认西南两块、东南三块地面光伏和 S3 屋顶分开计数。查屋顶承重、可用面积、风速、投影和排水后才能估算实发电量。
- 若要把课堂情景改为供电承诺，还缺逐时电表数据、E3 可用性、气源合同、G1 可用容量和医院关键负荷记录。缺少当地电价、工程报价与治理成本时，只展示参考比较。
