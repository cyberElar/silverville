# 资料与复算依据

[建城思路](README.md) · [能源问题](energy.md) · [个人问题](roles.md) · [评分表](rubric.md)

**引用时先分清三件事。** 老师的材料决定任务，Silverville 的图纸和试算描述这座假想城市，外部文献支持科学原理与参考数值。展示时在图表旁标作者、年份和表号，口头说明来源。以下按用途列出 APA 条目，末页引用按作者排序，只列实际使用的文献。统计年份和出版年份分开写。

<a id="model"></a>
## 课程与 R3 模型

**课堂出处。** APES City Planning/Alternative Energy Project（2026–27 学年）第 1–2 页规定建城清单和模型，第 3–4 页列题目，第 4–7 页给分，第 8–10 页说明职业和 AI 规则，第 11–13 页是合同。Unit 6 Powerville & Slides 第 8–10 张对应展示、职业和合同，第 12–13 张是当年区位图。第 11 张为上一学年。原件、签字与个人记录仅在班内保留。

**模型图注示范。** “Source. Silverville project team (2026), R3, Journeys.csv. Distances follow the modeled paths. Counts are weighted by homes.” 若展示自己重新计算的比例，在图注补上分子、分母、情景及是否含桥梁关闭。照片和模型渲染分开标注。

Silverville project team. (2026). *Silverville 1∶1600 R3* [City model, maps, and scenario data]. GitHub. <https://github.com/cyberElar/silverville/tree/0a0dfd921aa1f91a492dd0b24a604599c3e6861e/output/Silverville-Print-1600>

| 哪项结论 | 从哪里复核 |
|---|---|
| 住房、方位和数量 | [地址表](../../../output/Silverville-Print-1600/Addresses.csv)按“户数”求和，再按“分工”汇总。对照[零件表](../../../output/Silverville-Print-1600/Parts.csv)的件号，公寓按套数，联排按住户。板向和有效尺寸见[搭建说明](../../../live/board/print1600/README.md) |
| 道路和过街 | [通行报告](../../../output/Silverville-Print-1600/Planning/RoadCheck.json)的 48 条下层与 24 条引道轨迹合计 72 条。[站点表](../../../output/Silverville-Print-1600/Planning/Stops.csv)区分 20 亭和 4 个地面站位 |
| 步行、封桥和公平性 | [逐户表](../../../output/Silverville-Print-1600/Planning/Journeys.csv)中平均距离 = Σ(距离 × 户数) ÷ 可达户数。空值不算零米，先报可达与受阻户数。逐户表已四舍五入，汇总优先用[原始路网统计](../../../output/Silverville-Print-1600/Planning/Mobility.json) |
| 光伏和发电 | [遮挡记录](../../../output/Silverville-Print-1600/Planning/Sunlight.json)比较 former-E2 与 E2。[输入与汇总](../../../output/Silverville-Print-1600/Planning/Energy-Checks.json)查 inputs、cases、summary。[逐时表](../../../output/Silverville-Print-1600/Planning/Energy-Hourly.csv)按场景和日筛选，正缺口 × 1 h 求和 |
| 供水、住房和学校 | [现场图解](../../../output/Silverville-Print-1600/Planning/R3-Field-Notes.pdf)第 4、7、8 页。户均人数、学龄比例、净面积率、用水和服务容量均为课堂假设 |
| 区域与运行安排 | [双语图例](../../../output/Silverville-Print-1600/Teams/Display-A4.pdf)第 1–3 页。配电、热网、供排水、接驳、转运和集合点是方案，不代表获准运营 |

**版本检查。** 本版的屋顶光伏在 S2，供水调查点是 IN，W1 是急救预留点，W2 是集合候选地。1∶1200 首期的 S3 屋顶、五片光伏、14 站和 298.1 kWh 不可代入本版。规划审查存档反映修正前状况，整改以 [R3 变更表](../../../output/Silverville-Print-1600/Planning/Change-List.csv)为准。

<a id="history"></a>
## Q1 能源发展史

American Society of Mechanical Engineers. (n.d.). *#100 Belle Isle gas turbine*. <https://www.asme.org/about-asme/engineering-history/landmarks/100-belle-isle-gas-turbine>

Office of Nuclear Energy. (2023, December 20). *7 moments in December that changed nuclear energy history*. U.S. Department of Energy. <https://www.energy.gov/ne/articles/7-moments-december-changed-nuclear-energy-history>

University of Strathclyde. (n.d.). *Papers of James Blyth*. <https://www.strath.ac.uk/professionalservices/library/researchrevise/collections/archivesspecialcollections/items/papersofjamesblyth/>

U.S. Department of Energy. (n.d.). *The history of solar*. <https://www1.eere.energy.gov/solar/pdfs/solar_timeline.pdf>

U.S. Energy Information Administration. (n.d.-b). *Natural gas timeline*. Energy Kids. <https://www.eia.gov/kids/history-of-energy/timelines/natural-gas.php>

<a id="technology"></a>
## Q2、Q3、Q5、Q6 用途与场址

Office of Nuclear Energy. (2022, March 16). *3 surprising ways to use nuclear energy*. U.S. Department of Energy. <https://www.energy.gov/ne/articles/3-surprising-ways-use-nuclear-energy>

U.S. Department of Energy. (2026a, August 26). *Small wind guidebook*. <https://www.energy.gov/cmei/systems/windexchange/small-wind-guidebook>

U.S. Department of Energy. (2026b, December 18). *Solar photovoltaic system cost benchmarks*. <https://www.energy.gov/cmei/systems/solar-photovoltaic-system-cost-benchmarks>

U.S. Energy Information Administration. (n.d.-a). *History of wind power*. <https://www.eia.gov/energyexplained/wind/history-of-wind-power.php>

U.S. Energy Information Administration. (n.d.-e). *Solar explained*. <https://www.eia.gov/energyexplained/solar/>

U.S. Energy Information Administration. (2023, October 31). *How electricity is generated*. <https://www.eia.gov/energyexplained/electricity/how-electricity-is-generated.php>

U.S. Energy Information Administration. (2024c, October 31). *Use of natural gas*. <https://www.eia.gov/energyexplained/natural-gas/use-of-natural-gas.php>

U.S. Environmental Protection Agency. (2026e, December 23). *What is CHP?* <https://www.epa.gov/chp/what-chp>

<a id="data"></a>
## Q4、Q5、Q9 费用、效率和容量因子

**核对表号。** [配套成本工作簿](https://www.eia.gov/analysis/studies/powerplants/capitalcost/xls/capital-cost-assumption-tables.xlsx)中的 Table 1 第 5、11、12、14、19、23 行依次是煤电、单轴联合循环、带捕集联合循环、大型核电、风、跟踪式光伏。采用表头的 2023 年美元。Q4 用展示表中已取整的建设费及两位小数运维费计算。2025 年均价读 Total Electric Industry 的 Residential 列，容量因子读百分比列。30 年、5%、气价、核燃料折价和每月 800 kWh 均为本组情景。

U.S. Energy Information Administration. (n.d.-f). *What is the efficiency of different types of power plants?* <https://www.eia.gov/tools/faqs/faq.php?id=107&t=3>

U.S. Energy Information Administration. (2024a, January 10). *Capital cost and performance characteristics for utility-scale electric power generating technologies*. <https://www.eia.gov/analysis/studies/powerplants/capitalcost/>

U.S. Energy Information Administration. (2026a, October 21). *Electric power annual, Table 2.4. Average price of electricity to ultimate customers by end-use sectors*. <https://www.eia.gov/electricity/annual/table.php?t=epa_02_04.html>

U.S. Energy Information Administration. (2026b, October 21). *Electric power annual, Table 4.08.A. Capacity factors for utility scale generators primarily using fossil fuels*. <https://www.eia.gov/electricity/annual/table.php?t=epa_04_08_a.html>

U.S. Energy Information Administration. (2026c, October 21). *Electric power annual, Table 4.08.B. Capacity factors for utility scale generators primarily using non-fossil fuels*. <https://www.eia.gov/electricity/annual/table.php?t=epa_04_08_b.html>

<a id="environment"></a>
## Q7、Q8、Q10 排放与环境风险

**读表位置。** IPCC 印刷页 1335 的 Table A.III.2 最右列依次列最小值、中位数、最大值。选择相同单位、相同生命周期范围的中位数，避免误取运行期排放。

Schlömer, S., Bruckner, T., Fulton, L., Hertwich, E., McKinnon, A., Perczyk, D., Roy, J., Schaeffer, R., Sims, R., Smith, P., & Wiser, R. (2014). Annex III: Technology-specific cost and performance parameters. In O. Edenhofer, R. Pichs-Madruga, Y. Sokona, E. Farahani, S. Kadner, K. Seyboth, A. Adler, I. Baum, S. Brunner, P. Eickemeier, B. Kriemann, J. Savolainen, S. Schlömer, C. von Stechow, T. Zwickel, & J. C. Minx (Eds.), *Climate change 2014: Mitigation of climate change* (pp. 1329–1356). Cambridge University Press. <https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf#page=7>

U.S. Energy Information Administration. (n.d.-c). *Nuclear power and the environment*. <https://www.eia.gov/energyexplained/nuclear/nuclear-power-and-the-environment.php>

U.S. Energy Information Administration. (n.d.-d). *Solar energy and the environment*. <https://www.eia.gov/energyexplained/solar/solar-energy-and-the-environment.php>

U.S. Energy Information Administration. (n.d.-g). *Wind energy and the environment*. <https://www.eia.gov/energyexplained/wind/wind-energy-and-the-environment.php>

U.S. Energy Information Administration. (2024b, April 16). *Natural gas and the environment*. <https://www.eia.gov/energyexplained/natural-gas/natural-gas-and-the-environment.php>

<a id="research"></a>
## Q9、Q11 原型与真实案例

Austin Energy. (2026, May 20). *District energy & cooling*. <https://austinenergy.com/commercial/commercial-services/district-energy-cooling>

Gore, V. (2019). *Solar emergency microgrids for Fremont fire stations: Demonstrating energy savings and grid resilience for critical facilities* (CEC-500-2019-054). California Energy Commission. <https://www.energy.ca.gov/publications/2019/solar-emergency-microgrids-fremont-fire-stations-demonstrating-energy-savings>

National Renewable Energy Laboratory. (2024, August 22). *NREL advances method for recyclable wind turbine blades* [Press release]. <https://www.nlr.gov/news/detail/press/2024/nrel-advances-method-for-recyclable-wind-turbine-blades>

National Renewable Energy Laboratory. (2025, January 9). *Improving tandem efficiency can lower solar photovoltaic module cost per watt* [Press release]. <https://www.nlr.gov/news/detail/press/2025/improving-tandem-efficiency-can-lower-solar-photovoltaic-module-cost-per-watt>

Office of Nuclear Energy. (2026, September 16). *Westinghouse eVinci microreactor achieves criticality milestone*. U.S. Department of Energy. <https://www.energy.gov/ne/articles/westinghouse-evinci-microreactor-achieves-criticality-milestone>

<a id="city"></a>
## 建城与 Q12 精明增长、降温和雨洪

**法规适用范围。** 美国联邦洪泛区管理规则对已划定的行洪区有专门条件。一般需水文及水力分析说明不会抬高基准洪水位，另有须事先申请和获批的调整程序。本组借此说明为什么要查行洪区。Silverville 尚未取得许可，50 m 观察带由小组自定。

Flood plain management criteria for flood-prone areas, 44 C.F.R. § 60.3(d)(3)–(4) (2026). <https://www.law.cornell.edu/cfr/text/44/60.3>

U.S. Environmental Protection Agency. (2026a, January 26). *About smart growth*. <https://www.epa.gov/smartgrowth/about-smart-growth>

U.S. Environmental Protection Agency. (2026b, November 19). *Benefits of green infrastructure*. <https://www.epa.gov/green-infrastructure/benefits-green-infrastructure>

U.S. Environmental Protection Agency. (2026c, May 15). *Benefits of trees and vegetation*. <https://www.epa.gov/heatislands/benefits-trees-and-vegetation>

U.S. Environmental Protection Agency. (2026d, March 1). *Stormwater discharges from industrial activities*. <https://www.epa.gov/npdes/stormwater-discharges-industrial-activities>

[返回评分表](rubric.md) · [回到银溪平原](README.md)
