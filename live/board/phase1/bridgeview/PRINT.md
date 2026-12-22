# Silverville 双层桥 · 1∶1200

最省事的做法是**打印两座桥的四片桥面，四条引道用纸折**。下层已经连好四个桥墩。学校若没有空机，只用随包两张 A4 纸样也能做完整套。

打开 Silverville-Bridges.html，默认看北桥 T2。点「北桥双拱」可隐藏或恢复两片选装拱，关闭时可看南桥 T5 的无拱做法。「爆炸分解」用虚线标示对位，「平放打印」展示方向，排盘以各自的 3MF 为准。「单色 / 三色」只切换桥面。拖动旋转，滚轮缩放，双击或按 R 回正。点 EN 切换英文。

## 先试，再选一套

| 文件 | 内容 | 打印次数 |
| --- | --- | --- |
| 00_Test_23mm.3mf | 两片 23 mm 短样。看细线、板厚、桥墩和上下对齐 | 试印 1 次，可跳过 |
| 00_Color_Test_23mm.3mf | 23 mm 三色试片，检查白箭头和黄色分隔线 | 多色时先打 1 片 |
| 01_Bridges_Flat.3mf | 单色。上下片正面朝上，四件共两座桥 | 选 01 或 02，整盘只打 1 次 |
| 02_Bridges_Color.3mf | 三色分件。每片一个组件，灰路面、白标线、黄中线 | 同上 |
| 05_One_Bridge_Color.3mf | 当擦拭塔或机器禁区占用位置时，一次打 1 座 | 代替 02，打 2 次 |
| Silverville-Bridges.pdf | 第 1 页是手工桥面，第 2 页是四条纸坡 | 打印了桥面就只印第 2 页 |
| 03_Ramps_125mm.3mf | 可选。四条完整引道已侧放，长 125 mm | 不用纸坡时选 03 或 04，整盘只打 1 次 |
| 04_Ramps_Split.3mf | 可选。四个 65 mm 高端加四个 60 mm 低端 | 同上 |
| 06_T2_Arches.3mf | 仅北桥可选。北高、南低两片拱 | 另打 1 次，或用下面的纸样 |
| Silverville-T2-Arches.pdf | A4 原大侧片与四脚定位，支持透明片、纸卡和打印件 | 选装时按 100% 印 1 张 |

使用 **Bambu Studio** 导入 3MF。保留毫米、原始比例和零件相对位置，选择校内实际机型、喷嘴、材料和打印板。文件是几何模型，需在切片软件中确认后再打印。没有绑定机器、料槽或 G-code。

## 三色怎么分配

1. 选 02。逐片展开零件列表。gray 对应灰色，white 对应白色，yellow 对应黄色。使用同种材质的三种颜色，确认切片预览里两条同向车道的箭头正确。
2. 标线和中线分别嵌入桥面的最后 0.4 mm。先确认四件各自的三种颜色没有被拆散。不同版本的导入器可能忽略通用 3MF 的颜色。若只见一种颜色，按部件名手动分配耗材。
3. 若导入器把标线摊开，用 Color_STL 备用。一次选中 Lower 文件夹内的三份 STL，作为一个对象的多个零件导入，保持共同坐标。再对 Upper 做同样的事。每组复制一份，得到两下两上。白线包含多个独立图案，不要逐个排列。
4. 手头只有一种耗材就用 01，凹槽可用细笔补色。八个供料位置不能保证免冲刷，换料、擦拭塔和用料估算以实机配置和切片结果为准。

## 尺寸与装配

- 两座桥的主体同形。每片长 78 mm，宽 15 mm，厚 0.8 mm。带柱下片总高 5.8 mm，加上上片后总高 6.6 mm，层间净高 5 mm。上下各 4 车道，每层每方向 2 条。
- 建议先用现有 PLA 配置试打 00。若实际为 0.4 mm 喷嘴，可先看 0.2 mm 层高的预览。轻薄件须检查首层和翘边，尤其要核对窄至约 0.4 mm 的单色箭头和凹线。三色标线按 0.5 mm 设计，箭头与中线之间保留至少 0.535 mm 灰底。部分喷嘴或切片配置会略去细线。切片后逐层查看，必要时改用单色后描线。
- 01 和 02 的四件几何都在 100 × 100 mm 范围内，实际还要给机器边界、裙边和擦拭塔留位置。立柱朝上，印完等板冷却。上下片都让箭头朝上，四角对准，用少量兼容胶粘住柱顶，先干拼一座。
- **纸坡**按 100% 实际大小单面打印，先量 50 mm 校准线。前 15 mm 保持水平，沿橙线只折一下，长段向外落地。纸长 125.2 mm 是展开长度，水平投影为 125 mm。按 T2W、T2E、T5W、T5E 对位，每条各加一个底垫。白箭头预告坡脚外的路口转向，四条坡都做直线。
- **打印坡**每条水平长 125 mm。侧躺打印，装配时把刻线面转到上面。03 的横垫和坡身一体成型。04 将每个头段和脚段的平端对接，不另加纸垫。坡脚最后 6 mm 保留 0.36 mm 工艺薄边。无论哪种坡，桥头端平挑越过滨河路，下层不被堵住。
- 东西板竖放拼好再装。T2 北桥和 T5 南桥各用一对上下片。只固定整桥的一端，用可移胶带接两侧坡。分板时先揭胶带，再拿起桥身，坡道留在各自板上。

## 仅北桥 T2 选装双拱

06 盘与 Arch_STL 中的 T2_North_High.stl、T2_South_Low.stl 是同一对拱，选一套平放打印即可。也可按单页纸样描透明片或剪纸卡。北侧高拱 30 mm，拱顶偏西。南侧低拱 22 mm，拱顶偏东。两片均竖直，装好后从底板到最高点约 36.6 mm。

每个脚心距桥端 2.5 mm，距长边 0.75 mm。先干拼，确认四脚正对四柱，只在脚底点胶粘上片。留出车道和引道。双拱只作展示，拆板时托桥面，勿提拱。

## 文件夹内的备用模型

Flat_STL 只有两种通用母件。Lower、Upper 各打印两次。Whole_STL 中的 T2、T5 是原来的整桥备用件，约 69 mm 无支撑跨度，建议先看支撑和拆除空间。优先用分件平打。Ramp_STL 的整坡与分段坡二选一，每种需四套。试印段不能代替正式桥。打印件与纸件任选，不要把同一座桥做两遍。

## English · Quick start

Open Silverville-Bridges.html offline and click EN. T2 arches are on by default. Switch them off to see the plain T5 bridge. Exploded shows alignment, Print shows orientation, and Ramps shows both approaches. Drag to rotate, scroll to zoom and double-click or press R to reset. Mono and Colour change the decks only.

Choose 01 for grey or 02 for three colours of the same filament type. Each tray makes both bridges. If the purge tower needs more space, print the single-bridge tray 05 twice instead of 02. Keep the lower posts facing up. Use millimetres at 100%. Glue each top plate to its four posts. Each deck has two lanes each way. The lower road connects to the bank roads.

Use sheet 2 of Silverville-Bridges.pdf for the four straight paper ramps, or print tray 03 or 04 once. Check the 50 mm scale. Keep the first 15 mm level and fold once. The white arrows show turns at the junction beyond the ramp.

For T2 only, print tray 06 once, print both files in Arch_STL once each, or trace Silverville-T2-Arches.pdf on film or card. The 30 mm north arch peaks west and the 22 mm south arch peaks east. Stand both upright. Centre the feet 2.5 mm from each end and 0.75 mm from each long edge, over the four posts. Glue only the feet to the upper deck. Keep one bank free and lift by the deck. The arches are for display only.

These files have been checked digitally. The printer model, nozzle, adhesion and finished fit still need an actual test print.
