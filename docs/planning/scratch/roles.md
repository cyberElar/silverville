# Silverville｜Q12 个人反思与三种规划视角

[短会与正式排练](review.md) · [首期沙盘](../../../Silverville-A2.html) · [Q1–Q11 能源研究](energy.md) · [评分要求](rubric-check.md)

**两人共同研究、搭建、整合和演示。** 三个视角都用同一座城练习，两人都要能独立回答。明早请老师确认每人现场答哪些题、能否接答。正式汇报先按题序完成 Q1–Q11，再到每人的 Q12a 和 Q12b。下面的英文是练习材料，按自己理解改讲。

## Q12a｜每人一分钟，私下各填一份

只填亲历的事。可以写核验后没有发现错误，也可以写仍然无法判断。不要替同伴写答案。姓名、原始记录和填写后的个人稿留在本地。

| 时间 | 本人用英语准备的内容 | 私下填写 |
| --- | --- | --- |
| 0–15 秒 | **What did you use AI for?** 哪一步用了什么帮助？哪项选择由你自己做？ | ______ |
| 15–40 秒 | **How did you check it?** 指出原始出处和页段、重算步骤或实物测量。结果如何？哪一点仍不确定？ | ______ |
| 40–60 秒 | **What helped, what was missing, and who decides?** 对环境决策有什么帮助？遗漏了谁或什么风险？哪些判断不能交给 AI？ | ______ |

**个人贡献另记，不占用同伴的反思时间。** *What did you personally contribute, and how did it change the project?* 私下各自记下研究证据 ______、亲手搭建或调整的部件编号 ______、怎样接入整座城 ______、本人能演示或复查的结果 ______。没有完成的部分留空。不能用职业名称、讲稿或模型自动生成的结果代替个人经历。

## Q12b｜用三种视角回答同一个问题

**What makes Silverville a place where people can get around, spend time outside and afford to stay?** 每段先指模型，再讲选择、代价和验证办法。加粗问题供互相抽问，追问留作备用。

### 1 · Transportation & Infrastructure Planner｜交通与基础设施

**The mayor asks how residents can reach City Hall without driving. What changes if the south bridge closes?**

在第 4 站指西岸 A03 和东岸市政厅 C1。手指沿 T3W → P1 → T3E 走一遍，再沿南桥 T5 走一遍。汽车不能上岛。T2、T5 各有上下两层，每层四车道，双向各两条。下层转入两岸滨河路，上层沿直坡接回板内市政路。T6 是铁路。

> From A03, it’s about a 326-metre walk across the island to City Hall. The drive via the lower deck of the south bridge is about 335 metres. Walking gives residents a way to make this trip without burning fuel. If the south bridge closes, drivers have to go north, adding about 191 metres. People can still walk across the island if the footbridges are open. Signs at both entrances would help visitors find the route.

| [承载力试算](../../../Silverville-Capacity.html) · A03 → C1 | 步行 Walk | 驾车 Drive |
| --- | --- | --- |
| 首期，两座车桥开放 | T3，325.6 m | T5 下层，334.5 m |
| 只关闭 T5 | T3，325.6 m | T2 下层，525.6 m |

**Do eight lanes double the traffic we can handle?**

*Each bridge has four lanes on each deck. The lower deck connects to riverside streets. Through traffic and buses use the upper deck, with ramps down to city streets on both banks. The roads cross at different heights, so drivers cannot switch levels there. Each entrance has its own signal. In our morning example, the shared street beyond the exits limits the combined flow.*

**Does the shorter route save time or cut emissions?**  
*At our assumed walking speed, the walk takes about 4.3 minutes before delays. We need crossing times, parking times and evidence that people actually switch from driving.*

复算用 325.6 ÷ 75 m/min。保持 A03 为起点，把终点从 C1 换到西侧 O01，步行 502.1 m（约 6.7 分钟），换到东侧 O10 则过岛走 501.8 m（约 6.7 分钟）。若桥头拥堵或步桥封闭，结论会变。公共交通也受影响，模型中 U3 经南桥上层，U1 经北桥上层，U2 留在西岸。关闭 T5 时 U3 暂停，A03 到 C1 的公交方案改用 U1，含步行和等候由约 11.9 分钟增至 13.2 分钟。首期步行到最近运营公交站户均 157.1 m，最远 302.4 m。关南桥后，400 m 内能到站的由 600 户降至 594 户。别用“暴雨断路”代替单桥试验，那会同时改变其他条件。[路线算法](../../../live/board/phase1/travel.mjs) · [首期设定](../../../live/board/phase1/living.mjs)

### 2 · Land Use & Environmental Planner｜用地与环境

**How would you keep the city cool, improve air quality and protect recreation if the town grows?**

第 1 站找西北 P6，首期保留约 0.93 ha 开放草地。北部上游两岸 F1、F2 另有 10,252.8 m² 农地，收成待核，采购照计。第 3 站从 P4、P5 两岸绿带指向无车的 P1、树荫座椅和 P8 凉亭。假设用一张纸盖住部分 P6，检查两岸步道、上岛入口和 P2、P2E 球场是否仍可到达。

> We would keep both river walks open, even if part of the northwest meadow were needed later. Trees shade walkers and release water vapour, which helps cool the air. Leaves can also trap some airborne particles. A lawn alone cannot give people that shade. We would compare shaded and exposed paths at the same time of day and check air quality near homes and schools. The island stays car-free, with places to sit without paying.

**Why put E3 by the river if the water flows downstream?**  
*Our proposed site is on the southeast bank, downstream of homes and farms. The reference design does not need river water for cooling. We would investigate a public water source upstream, check farm runoff and ask our downstream neighbor to test water quality with us. If flooding or drinking-water protection rules make the site unsuitable, we would compare an inland site or drop this proposal.*

第 5 站从 W0 指向板外上游公共水源调查区，沿河找农田和 B3 工业区下游的 W1，再指东南岸 E3 微型核电候选地与南界 W2。拟与邻城在 W2 联测 E3 下游水质。南风向北，河水向南。分别追问北侧空气暴露和下游取水风险。查排放与风况、地面高程和洪水范围，不能从箭头推断安全，也不能把整片平原判为淹没区。[EPA 树木与植被资料见评分稿来源 B](rubric-check.md) · [水源与场址](water-energy.md) · [洪水和土壤](agriculture.md)

### 3 · Economic & Community Development Planner｜经济与社区

**The city council wants to know who can afford to live here. Can families reach school and enjoy the waterfront? How could shops benefit?**

第 2 站找西岸 A01–A03 和东岸 A04–A06。六栋临河公寓共 300 套，楼栋朝河不保证每户有河景。A02、A03、A05、A06 有专用小路，A01、A04 经邻街接入。沿主街找西侧 M01、M02 和东侧 M03、M04，再问不进店的人可以在哪里坐。

> All six apartment buildings face the river. Both river walks and the island are public. In our model, 596 of 600 homes are within a 400-metre walk of an island entrance. We would check the routes from the other four homes on the east bank. Eight of our nine office buildings are on the outskirts, so some workers may travel farther. We would compare rent and utilities with household income and check travel costs separately.

**How would you check affordability?**  
*For each household, divide monthly rent and separately billed utilities by monthly household income. The U.S. housing cost burden threshold is over 30%. We don’t have local figures yet.*

**Would a busy street prove that local shops are doing well?**  
*We would count people passing by and people staying, then ask whether extra sales cover the cost of opening later. A homework table could become a chess table in the evening, inside a willing shop.*

建议把活动留在店内，主街、门前退让通道和桥头保持畅通。沿步行路网量到较近的上岛入口（主径与岸边步道的交点），户均 174.8 米，全镇 596/600 户在 400 米内，东岸 D112、D119、D123、D125 超出。这里统计户数，不能从房型推断收入。[社区页](community.md)有测距方法、住房负担和晚间观察方案。

**Would you build another school on P6?**  
*First check enrolment and spare classrooms at S1. With more people in the same 600 homes, the model puts the elementary school about 25 seats short. We would compare expanding S1 with using part of the meadow.*

第 7 站指西岸 S1 小学、S2 初中和东岸 S3 高中。同样 600 户，增加户均人数后，人口从 1,650 增至 2,050 人。小学需求按人口 × 17% × 50% 估算，从 140.25 增至 174.25。与假设的 150 席相比，新增情景缺 24.25 席，规划时向上取整为 25 席。真实年级人数和校内余量会改变选择。[人口和学位输入](../../../live/board/phase1/living.mjs)

**最后互换提问。** *Which piece of evidence would change your decision?* 随机挑一个视角，各自不看稿，用模型回答一次。需老师确认的合同和个人答题方式见[短会问题](review.md)。
