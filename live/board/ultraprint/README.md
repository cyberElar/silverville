# Silverville · Ultra 滨河街区 R2 · 1∶2000

[高楼位置对照](../../../output/Silverville-Riverfront.html)默认比较同一套 1∶2000 沙盘调整前后的位置。16 栋高楼在住宅后方沿街布置，B2 园区与全部 600 户原位保留。两岸分工不变。已备好上一版零件的团队只需更新底图和位置表。请认准第一张左上角的“滨河街区 R2”。

[交付目录](../../../output/Silverville-Ultra-Print/)中的文件与 1∶1200 手工版分开使用。当前图幅 760 × 570 mm，每板 380 × 570 mm。两张约 400 × 600 mm 的板竖放，长边相接。按成品尺寸 100% 输出，勿在切片软件里再除以 2000。

## 印制与装配

- 给模型店 [Silverville-Bambu-2000.zip](../../../output/Silverville-Ultra-Print/Silverville-Bambu-2000.zip)。只用这一套 11 个拓竹工程，每盘一次。01、02、06、07、09、10、11 用 0.2 mm 喷嘴，03、04、05、08 用 0.4 mm，常规层高均为 0.10 mm。普通 PLA，按项目颜色绑定耗材。机器以 P1S 为参考，实际设备、温度和料盘由店方复切确认。若店方只有 0.4 mm，改用 Alternatives 内的 Only04 整包。两个版本均已切片，未实机试印。
- 给纸张店 [Banks_A2_x3.pdf](../../../output/Silverville-Ultra-Print/Maps/Banks_A2_x3.pdf)。单面 A2 彩印，先量 50 mm 校准尺。西、东两岸按曲线裁纸，河面先铺，岛另贴。板面中缝保持直线。要拆开运输时，河心岛和越过中缝的纸边先试拼，保持可拆。直拼选 Board_A2_x2.pdf，大幅面选 Ground.pdf，三者择一。
- [装配指南](../../../output/Silverville-Ultra-Print/Assembly-Guide.pdf)第 5 页是 1∶1 认件图。用 [Sorting.pdf](../../../output/Silverville-Ultra-Print/Sorting.pdf) 和商家下板前的照片辨认件号。网页支持在本地搜索门牌、下载单件、分解桥梁、查看 116 处路口。
- 356 件正式件含 273 件主体、20 件桥梁、39 件高架城铁、4 件滨水小品、20 件光伏站亭。主体覆盖 348 个地址号。住房为 200 户独栋、100 户联排、6 栋公寓共 300 户。联排按 25 段打印。28 件备用已加入商家包，包含 12 栋独栋、4 座城铁墩、4 个层间墩、2 条拱、4 座站亭与 2 座售卖亭。
- 商家盘号以 Bambu-Items.csv、Bambu-Plates.csv 和 Teams/ 为准。Parts.csv 另外记录单件尺寸、角度和通用 23 盘的热床位置。Single_3MF 为材料分体的通用 3MF，其他软件可能需要手工绑定颜色。Single_STL 是同件的单色并体。Plates/TestOnly 仅作样件，包含部分正式件和截短的桥面。避免重复下单。
- Silverville-Assembly.blend 是毫米制打印件装配参考，含贴图和 11 个机位。Silverville-Ultra-Civic.blend 是同步 C3 和办公区的米制精修副本，保留独立课堂场景。Preview 的 01–11 是实体装配效果，12–15 是精修街区。第 15 张使用日景光照，原场景保留傍晚光照。

## 数据与例外

本次调整见 [waterfront.json](waterfront.json)。O01 与 O16 在银溪站北侧，O02 在北桥东侧。原有 11 栋未编号低层楼换到腾出的地块，移栽 46 棵树。16 个楼门接入人行道，O06、O08、O12、O14 前留小广场。商家盘号与所有单体尺寸保持不变。原始 Live 的 400 m 距岸检查仅用于重建旧版数据，当前网页和图纸在读取该归档后应用新坐标。

[装配指南第 7 页](../../../output/Silverville-Ultra-Print/Assembly-Guide.pdf)给出两岸摆位和日照取舍。[逐栋表](../../../output/Silverville-Ultra-Print/Maps/Office-Moves.csv)的距岸从楼心算到主岸，住宅净距从沙盘上的外轮廓起算。精修版的地块边界与打印占地有差异，两个口径分别保存在 Checks.json。春分投影只标记 16 栋高楼的影子与住宅用地在平面上相交超过 1 m² 的门牌，不能据此推断室内采光或实际温度。

原始地块来自 `assets/closeup/studio-board.gz` 和 `output/live/Silverville-Live.html`，按 348 个具名地址转换。原归档平面坐标到图纸毫米为 `x = 380 + 0.9 (u − 420)`、`y = 285 + 0.9 (v − 297)`。世界米坐标为 `X = 2 (x − 380)`、`Y = 2 (308.4 − y)`。图纸原点在左上，角度从向东起逆时针计。道路保留精修版线位，路口另做让行、标线、信号与横道设计。未做交通工程认证或车流预测。

C3 是用户批准的规划变更。中心移至图纸 (556, 340) mm，即世界 (352, −63.2) m，角度 −1.66822 rad。新院落和原址广场统一用 `civic-location.json` 和 `civic_site.py`。与最近编号住宅的净距只作项目内比较。原 Ultra 的背景街景继续保留在精修版里，实体用地面图表达未编号的背景地块。

9 段城铁梁和 30 个独立墩沿精修模型的 396 个轨道采样点分段。墩位沿线避开路面与直缝，墩帽加宽，轨顶统一到 8.84 mm。车桥有 8 个通用层间墩。桥端对引道和铁路接头各留约 1 mm 平搭胶缝，车站敞口每侧留 1 mm。上岛步行桥各搭岛约 1.45 mm。T2W、T3E、T5E、T6 跨缝，最后装。U04、U09、U14、U15、U19、U20 站亭沿人行道小幅移动，避开匝道和标线，原有交通模拟和需求统计保持原始站位。E1 将三台风机合为一件，精细立面、轨距、栏杆和屋面等按可印尺寸取舍。

## 重建和验收

从项目根目录用 PowerShell 执行。Python 3.12 依赖参见 [requirements.txt](../schoolkit/requirements.txt)，另需 Windows 微软雅黑、Arial、`pdftoppm`、Node 依赖和 Blender 5.3。反复生成前先保存交付目录内可能存在的手工编辑。普通网页开发可直接使用现有贴图、Parts.csv 和原大 PDF，无须重切片。

```powershell
$src = 'live/board/ultraprint'
$python = 'python'
& $python -m pip install -r live/board/schoolkit/requirements.txt
foreach ($job in 'civic_site','waterfront_site','manufacture','boardmap','banks','inspect_kit','junctions.test','proof','roadbook','studio_assets','waterfront_check') {
    & $python -B "$src/$job.py"
    if ($LASTEXITCODE -ne 0) { throw $job }
}
node live/board/ultraprint/bundle.mjs
npm run build:studio
npm test
```

只调整位置且原通用打印件齐全时，可将上面循环中的 manufacture 改为单独执行 `python -B live/board/ultraprint/manufacture.py --positions-only`。脚本会逐字节核对 740 个网格、排盘和试件文件。若迁移对象本身有变化，另按[精修网页说明](../../studio/CIVIC.md)更新建筑网格索引。

运行 Blender 时将 `$blender` 设为本机已安装的可执行文件路径。先生成 C3 中间场景，再迁移高楼。两步都要求本地暂存目标不存在，已有成果请先另存。发布前会验证源文件、目标坐标与地面几何。仅核查迁址逻辑时可在相应 Blender 命令末尾追加 `-- --check-only`。

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$src/assembly.py"
& $blender -b --factory-startup --disable-autoexec output/Silverville-Ultra-Print/Silverville-Assembly.blend --python-exit-code 1 -P "$src/check_assembly.py"
& $blender -b --factory-startup --disable-autoexec output/models/Silverville-Ultra.blend --python-exit-code 1 -P "$src/relocate_blend.py"
& $blender -b --factory-startup --disable-autoexec tmp/scratch/ultraprint/blendcity/Silverville-Ultra-Civic.blend --python-exit-code 1 -P "$src/move_offices_blend.py"
& $python -B "$src/publish_waterfront.py"
& $blender -b --factory-startup --disable-autoexec output/Silverville-Ultra-Print/Silverville-Ultra-Civic.blend --python-exit-code 1 -P "$src/skyline.py"
```

本轮使用 [Bambu Studio 02.09.02.65 的官方 Windows ZIP](https://github.com/bambulab/BambuStudio/releases/tag/v02.09.02.65)，官方压缩包 SHA-256 为 `bd011efb3be7dcd3038e78b24469db97e57c21fe08599ad658668261b3f0cd9b`。将 `BAMBU_STUDIO` 设为可执行文件完整路径，脚本从旁边的 resources 读取匹配的内置机型和耗材模板。两种喷嘴分开运行，配置和中间切片只进本地 tmp。

```powershell
& $python -B "$src/bambu.py" --diameter 0.2
& $python -B "$src/bambu.py" --diameter 0.4
foreach ($job in 'traces','ship','sorting','guide','postflight') {
    & $python -B "$src/$job.py"
    if ($LASTEXITCODE -ne 0) { throw $job }
}
```

`inspect_kit.py` 回读网格和热床布局，验证各接触面、轨头、碰撞、图纸缩放。`proof.py` 比对分岸图、原大图、墩脚与水域。`traces.py` 按喷头偏移还原每件各颜色的正向挤出位置，核对逐层路径。`postflight.py` 从最终两个 ZIP 解出 3MF，按实体坐标、三角面和色槽逐一比对，并生成分组清单和独立纸样。关键结果见输出目录的 Checks.json。
