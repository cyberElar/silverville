# Silverville · Q1–11 能源研究草稿

[回到城市设计](README.md) · [Q12 个人答辩](roles.md) · [资料与复核记录](sources.md)

按教师项目书 pp. 3–4 的顺序横向比较四种能源。E1 为风电，E2 为光伏，E3 为微型核电概念，E4 为天然气。美国参考电站、城市选址和课堂假设分别标注。

## Q1. Who developed each energy source, and when?

| 能源 | 发展先驱、时间与意义 |
|---|---|
| Wind | James Blyth 于 1887 年前后在苏格兰 Marykirk 用风力发电并为住宅照明。更早的风车用于抽水、磨面 |
| Solar | Edmond Becquerel 在 1839 年发现光伏效应。1954 年 Bell Labs 的 Daryl Chapin、Calvin Fuller 和 Gerald Pearson 展示实用硅太阳能电池 |
| Nuclear | 1942 年 Enrico Fermi 团队实现首次人工可控自持核裂变链式反应。1951 年 EBR-I 用核能发电点亮灯泡 |
| Natural gas | 1821 年 William Hart 在纽约州 Fredonia 开掘早期专门生产天然气的井。20 世纪中期燃气轮机逐渐用于电力生产 |

这些是技术史里程碑。自然能源的利用过程跨越多代人。[历史资料](sources.md#history)

## Q2. What do we use each source for, and how?

| 来源 | 发电过程 | 热、机械运动及其他用途 | 适用与限制 |
|---|---|---|---|
| Wind | 空气动能 → 叶轮机械能 → 发电机输出电能 | 风帆、磨面、抽水可直接用风力。电力可驱动电机和热泵 | 平原和海岸较开阔。风速低、建筑造成强湍流时出力受限 |
| Solar | 光子在半导体中产生电流，直流通过逆变器转成交流 | 光伏可给电机、车辆、淡化设备供电。太阳能集热器另可直接加热水 | 适合少遮挡屋顶和开阔场地，普通光伏夜间无输出 |
| Nuclear | 裂变释放热能，常规机组用蒸汽推动涡轮发电 | 可供工业热、区域供热、制氢或船舶动力。微型机组的热转换方式依设计而异 | 适合长期稳定需求。许可、长期管理及资金条件会限制部署 |
| Natural gas | 化学能 → 热能 → 燃气轮机机械能 → 电。联合循环利用余热再发电 | 烹饪、供暖、工业热、发动机和化肥原料。对外供热另需热电联供设计 | 适合有可靠气源、负荷变化的场景。受燃料价格、管网和排放约束 |

在沙盘上用 E1–E4 指发电端，用 G1 指输配电，再指医院和住宅说明最终用途。上表列出技术可能用途，城市没有规划全部应用。[技术来源](sources.md#technology)

## Q3. How have their functions changed?

- **Wind** 从直接带动风车、船帆到并网供电，现代控制系统可根据风况调整出力。
- **Solar** 从晾晒、被动采暖发展到集热和半导体发电，既能建农场，也能覆盖 S3 屋顶。
- **Nuclear** 从实验反应堆发展到大规模持续发电，现在也在研究模块化、小型化和工业供热。
- **Natural gas** 从照明与烹饪发展到工业生产、供暖和联合循环发电，现代机组还能承担电网调节。

## Q4. What do consumers pay, and what does generation cost?

### a. 消费者零售价

[EIA 2025 年电价，Table 2.4](sources.md#data) 的全美平均值以美分/kWh 表示，居民 17.23，商业 13.37，工业 8.51，全部用户 13.56。假设居民每月用电 800 kWh，按均价计算为 800 × $0.1723 = **$137.84/月**。本市没有核定电价，不能把这张账单归给某台风机。

### b–c. 建设、生产和维护

[EIA 成本报告 Table 1-2](sources.md#data) 的参考参数，2023 年美元。原表仍待逐项复核。建设费按单位装机容量计，不含建设期融资。固定运维每年发生，可变运维随发电量变化，燃料另算。

| 美国参考技术 | 建设 $/kW | 固定运维 $/(kW·年) | 可变运维 $/MWh |
|---|---:|---:|---:|
| 陆上风电 | 1,489 | 33.06 | 0 |
| 大型光伏 | 1,502 | 20.23 | 0 |
| 大型常规核电 | 7,861 | 156.20 | 2.52 |
| 天然气联合循环 | 921 | 15.51 | 3.33 |

风光无需购买燃料，但要维护叶片、逆变器等。核能涉及燃料、专业人员和废物管理。燃气持续购买燃料。可变运维取零不代表免维护。参考项目规模远大于板内设施，尤其不能用大型常规核电给 E3 报价。

### d. J、kJ 与 BTU

1 kWh = 3.6 MJ = 3,600 kJ = 3,600,000 J ≈ 3,412 BTU。把每 kWh 的居民零售价除以相应能量单位数。

| 单位 | 每单位电能的美元价格 |
|---|---:|
| kWh | 0.1723 |
| MJ | 0.04786 |
| kJ | 0.00004786 |
| J | 0.00000004786 |
| BTU | 0.0000505 |

### 经济性比较练习

统一假设使用 30 年、折现率 5%，采用 Q5 的容量因子。燃气假定 $3/MMBtu，核燃料折算热量假定 $0.75/MMBtu。MMBtu 为一百万 BTU。

1. 资本回收系数 CRF = 0.05 ÷ (1 − 1.05⁻³⁰) ≈ 0.06505。
2. 每 kW 年发电量为 8.76 × 容量因子，单位 MWh。容量因子写成小数。
3. 简化度电成本 = (建设单价 × CRF + 固定运维) ÷ 每 kW 年发电量 + 可变运维 + 每 MWh 燃料费。
4. 燃气燃料费为 6.226 × 3 = $18.678/MWh，核燃料为 10.608 × 0.75 = $7.956/MWh。

| 课堂情景 | $/MWh | 美分/kWh |
|---|---:|---:|
| Wind | 43.88 | 4.39 |
| Solar PV | 56.10 | 5.61 |
| Conventional nuclear | 94.13 | 9.41 |
| Natural gas combined cycle | 36.68 | 3.67 |

假设下燃气成本最低。若气价增加 $2/MMBtu，每 MWh 成本会增加 $12.45，达到约 $49.13，高于风电示例。比较未完整计入储能、输电、排放外部性、建设融资和退役。情景结果不能用作本市采购报价或稳定供电成本排名。

## Q5. How efficient are these sources at the same task?

### 转换效率与热耗率

风机的 Betz 理论取能上限约 59.3%，实际系统更低。DOE 示例光伏组件效率约 21.1%。两者的输入分别是气流动能与入射太阳能。不能把理论上限、组件效率和燃料电站净效率直接排成优劣顺序。

同样发 1 kWh 电，参考热电机组效率约为 3,412 ÷ 热耗率（BTU/kWh）。

| 参考机组 | 热耗率 | 效率 |
|---|---:|---:|
| 联合循环天然气 | 6,226 | 54.8% |
| 煤电 | 8,638 | 39.5% |
| 常规核电 | 10,608 | 32.2% |

燃气高约 15.3 个百分点。按相同电量，输入热量少 (8,638 − 6,226) ÷ 8,638 ≈ **27.9%**。若任务是热水供应，应另外比较送到用户端的有用热量、设备效率与费用。

### Capacity factor 容量因子

[EIA 2025 年全美数据，Tables 4.8.A–B](sources.md#data)。容量因子是实际发电量与同期始终满功率发电量的比值。假设每项装机 1 MW，年发电量 = 1 MW × 8,760 h × 容量因子。

| 技术 | 容量因子 | 年发电量 MWh |
|---|---:|---:|
| Nuclear | 91.1% | 7,980 |
| Natural gas combined cycle | 58.7% | 5,142 |
| Wind | 33.8% | 2,961 |
| Solar PV | 24.0% | 2,102 |

核电年平均利用率较高，燃气可调，风光随天气变化。全国机组均值不能预测某个微型堆或某个无风晚上的可用功率。

## Q6. Where would we see these sources?

| 现实场景举例 | 现场指图 |
|---|---|
| Texas、Iowa 等平原上的成排风机，机组之间保留开阔地 | E1 南端迎风，风机约东西向展开 |
| California、Arizona、Nevada 等地的成片光伏阵列及屋顶系统 | E2 东南五块地，另指 S3 |
| Illinois、Pennsylvania 等州的核电设施与电网 | E3 仅借用持续供电概念，板内展示微型方案 |
| Texas、Florida 等地靠近气源、管网与电网的燃气设施 | E4 靠近东北工业区，实际管线待核实 |

这些是场景示例，未作州际排名。风机看风向、尾流和间距，光伏看日照、坡度与遮挡。两者有时可共用土地，本图分开选址方便看清这两组条件。

## Q7. What are the positive environmental effects?

- **Wind** 运行不烧燃料，冷却用水少，部分机组间土地可继续耕作。
- **Solar** 运行无直接燃烧排放。把组件装在 S3 屋顶可以利用已开发表面。
- **Nuclear** 生命周期碳排放低，能持续供电，单位发电量直接占地有较小的潜力。
- **Natural gas** 替代部分煤电时可减少燃烧 CO₂、硫氧化物及颗粒物，也可配合波动电源。甲烷泄漏会削弱气候收益。

[IPCC 第五次评估报告 Annex III，Table A.III.2](sources.md#climate) 的生命周期排放中位数草表。包含建设与燃料供应等环节，原始附件待复核。

| 技术 | g CO₂e/kWh | 对煤电的降幅 |
|---|---:|---:|
| Coal | 820 | 基准 |
| Natural gas | 490 | 40.2% |
| Utility solar PV | 48 | 94.1% |
| Nuclear | 12 | 98.5% |
| Onshore wind | 11 | 98.7% |

若 1,000 MWh 风电等量替代煤电，差额为 (820 − 11) × 1,000,000 g = **809 吨 CO₂e**。实际减排要看被替代的边际机组、供应链和调度。

## Q8. What are the negative effects, and what would mitigation cost?

| 来源与风险 | 可采取的措施 | 代价 |
|---|---|---|
| 风机与鸟类、蝙蝠碰撞 | 调查迁徙通道、必要时停机 | 监测与损失的发电量 |
| 风机噪声与阴影闪烁 | 核查住宅退距 | 减少可选用地 |
| 光伏占地、径流 | 利用屋顶，评估农光互补并留排水通道 | 安装复杂度和土地管理 |
| 组件制造及报废 | 回收玻璃、硅和金属 | 运输与回收费用 |
| 核废物与长期管理 | 按监管要求安排管理 | 长期资金及专业人员 |
| 核设施事故与场址风险 | 独立审查、洪水评估 | 建设和合规成本 |
| 燃气 CO₂ | 减少全年化石电量 | 需替代供电能力 |
| 甲烷泄漏 | 供应链监测与修复 | 检测和维护费用 |
| 氮氧化物 | 低排放技术与监测 | 设备及运行费用 |

河流平原还带来共同风险。住宅要检查退距，关键能源设施要评估洪水，医院要有备用供电，河心公园需要允许高水位期间关闭。上述代价是类别，尚无本地工程报价。

## Q9. What new functions and research directions are being explored?

| 能源 | 研究线索 | 可能增加的用途 |
|---|---|---|
| Wind | 浮式海上风电、可回收叶片、智能控制 | 用电制氢或海水淡化 |
| Solar | 钙钛矿与硅叠层电池、建筑一体化光伏 | 建筑表面发电、充电及制氢 |
| Nuclear | 小型模块化反应堆、微型堆，DOE 2024 年介绍的 eVinci 实验研究 | 工业热、区域供热及制氢 |
| Gas | 碳捕集与封存、甲烷监测和低碳燃料适配 | 提供调节能力和工业热能，同时评估残余排放 |

这些方向有的已示范，有的仍在研究。正式展示前需按发表日期核查各项进展。[研究入口](sources.md#technology)

城市发展设想分三步。先评估四源并网，再扩大屋顶光伏并评估储能和建筑节能，最后在可靠替代可用时逐步降低燃气年发电占比。现阶段没有净零或自给结论。

## Q10. Why should humans continue using these sources?

风能减少燃料消耗并创造维护岗位。光伏让学校、居民和集中电站都能参与供电。核能为工业、医院等连续需求提供低碳选项，同时需要承担长期成本。燃气可在灵活低碳电源不足时补缺，长期应避免燃料价格风险和高碳投资锁定。

> Wind and solar reduce fuel use. Nuclear energy can supply steady low-carbon electricity. Gas can help cover shortfalls while cleaner options develop. We should compare the total cost of keeping essential services running, including fuel, pollution and long-term waste management.

## Q11. Why choose this mix for Silverville?

南端开阔地对应 E1，完整东南地块和学校屋顶对应 E2。医院与公共服务需要持续用电，因此研究紧凑型 E3。E4 在风光不足时提供调节。四者满足不同目标，是否最优要用逐时负荷、价格、风光数据和替代组合验证。

### 夜间一小时压力测试

假定需求 2 MW，风电 0.10 MW，光伏 0，核电可分配 0.80 MW，燃气 0.95 MW。合计 1.85 MW，差 0.15 MW，持续一小时就是 **150 kWh**。若燃气也不可用，差额为 **1,100 kWh**。可考虑储能、联网购电或增加可用出力，尚未证实有这些余量。

5 MWe 是参考堆额定电功率，0.80 MW 是本例假定分给城区的功率。该数值没有模拟反应堆实际调节。若本地负荷较小，还要评估余电外送或重新选择装机规模。

> The south edge gives us room to study wind power. The southeastern plots and the high school roof serve different solar needs. The hospital gives us a reason to study steady generation, and gas could help during low output. In our one-hour example we still lack 150 kilowatt-hours. That gap tells us what to check before promising reliable service.

下一项为 [Q12 两人分别反思并回答角色问题](roles.md)。
