# Silverville 长边沙盘 · 1∶1600 R3

课堂讲解见[建城思路](../../../docs/planning/r3/README.md)、[四种能源与晚高峰](../../../docs/planning/r3/energy.md)、[个人问题](../../../docs/planning/r3/roles.md)和[评分表](../../../docs/planning/r3/rubric.md)。[打印手册](../../../output/pdf/Silverville-Defense-R3.pdf)与[可编辑稿](../../../output/Silverville-Defense-R3.docx)独立于送印包。

## 从上一套 1∶1600 更新

只更换 [08 盘四条弯引道](../../../output/Silverville-Print-1600/Silverville-R3-Only-08.zip) 和 [三页 A2 底图](../../../output/Silverville-Print-1600/Silverville-Paper-1600.zip)。初次下单直接发完整 11 盘即可。旧版 333 件正式件和 28 件备用仍可用，其中 25 件改了摆位。打开 [变更表](../../../output/Silverville-Print-1600/Planning/Change-List.csv) 查看原位和新坐标。B2、岛片和 T3 两段仍可拆。组员此前确认两块板由教师发放或认可，实测每块约 60 × 40 cm，误差约 1 cm。保留 760 × 570 mm 图幅。项目书两页的通用上限表述有出入，这里只依据本组的实板。

R3 在引道下留出贯通空腔。T2E 顶板下有固定纵肋，请保留。实体压住的过街白纹面积已降至 0，J077–080 的四个低端进口改按信号分时交替通行。小客车平面试走只证明测试轮廓可通过。参见 [桥下核查图](../../../output/Silverville-Print-1600/Maps/Road-Proof.pdf) 和 [现场核对手册](../../../output/Silverville-Print-1600/Planning/R3-Field-Notes.pdf)。

两段 T3 不改长度，分别向岛内移 11.5 和 10.0 mm。岛内补路约 6.52 mm，T4E 绕开城铁 09 号墩。L18 的 R073 与 L19 同向接排，留 0.45 mm 纸面接缝。E1 机头与 E2 坡面低边都朝南，图上朝右略偏上。G1 配电，E3 是候选配额，S2 屋顶有光伏。二十个站亭的绿色通道和橙色上下车区保持空置。V1、V2 是 6E 的两对地面标记，无需加印站亭。

## 课堂复算

- 从装配页点“规划”进入 [出行](../../../output/Silverville-Print-1600/Planning/Mobility.html) 和 [电力](../../../output/Silverville-Print-1600/Planning/Energy.html)，切换前后的选件与镜头保留。旧版进度保留 08 盘以外已清点记录。独立网页和整合页均可断网使用。
- [出行清单](../../../output/Silverville-Print-1600/Planning/Journeys.csv)按 306 个住宅门牌、600 户计算。图上东岸 242 户、西岸 358 户。与上游、下游两块板的分工区别开。步行按实际铺装、门前接线、过街白纹和岛桥路径用三角网边中点近似。公共通道内收筛查按净宽 1.22 m。车行按道路轴线、坡脚绕行与医院回车道计算。封桥时上下层一起关闭，行人若经车桥须预留受控过街时段。未模拟车队、室内、图外或实际到达时限。
- W1 是站前急救预留点，XW 是西岸出图交接位置。W2、E5 是待核高程和容量的集合候选地。图例中供水、污水、备用电、物资和线路均按课堂方案表达，仍须确认接收、许可、场址和运营条件。
- [能量表](../../../output/Silverville-Print-1600/Planning/Energy-Hourly.csv)按 27 组假设各推演 72 小时。初始光伏假设合计 96.84 kWp。未干预日 19 时缺 150 kW，移峰和双储能只在相应条件下补足。地面遮挡见 [35 方向日照对比](../../../output/Silverville-Print-1600/Planning/Sunlight.csv)。等权角度抽样不等于年均发电损失。

[团队制作包](../../../output/Silverville-Print-1600/Silverville-Workshop-1600.zip)供组员离线解压。初次查看建议先打开[成品俯视图](../../../output/Silverville-Print-1600/Preview/01-Board.jpg)和[装配手册](../../../output/Silverville-Print-1600/Assembly-Guide-1600.pdf)。[完整目录](../../../output/Silverville-Print-1600/)另有商家备选配置、单件文件和其他纸张版式。旧的 [1∶2000 套件](../ultraprint/README.md)仍可独立使用。

## 更新课堂答辩稿

正文在 [docs/planning/r3](../../../docs/planning/r3/) 的五篇 Markdown。修改时先核对 R3 的地址、出行和逐小时电力表。保留各标题前的定位标记，方便评分表跳题。手册使用本版已有的两张模型渲染、双语图例和现场图解，不依赖教师课件。

从仓库根目录运行下列命令，或用已装有 python-docx、pypdfium2 和 Pillow 的 Python 直接运行脚本。默认写入 `tmp/scratch/defense-r3/Silverville-Defense-R3.docx`，也可在脚本名后指定另一份 DOCX 路径。

```powershell
uv run --no-project --python 3.12 --with python-docx --with pypdfium2 --with Pillow python live/board/print1600/defense.py
```

在 Word 中全选并按 F9 更新目录页码，核对 A4 分页、题号跳转、图表和来源。若分页变化，同步调整 `guide()` 的预览页码。核对无手改遗漏后将可编辑稿保存至 `output/Silverville-Defense-R3.docx`，按标题建立书签，导出 `output/pdf/Silverville-Defense-R3.pdf`。答辩稿不参与模型制作包重建。

## 印制与分工

- 给模型店发送 [11 盘彩色拓竹工程](../../../output/Silverville-Print-1600/Silverville-Bambu-1600.zip)和[询价文字](../../../output/Silverville-Print-1600/询价消息.txt)。P1S 参考配置使用普通 PLA、AMS、0.10 mm 常规层高，每个工程印一次。01、02、06、07、09、10、11 盘用 0.2 mm 喷嘴，03、04、05、08 盘用 0.4 mm。若店方只能用 0.4 mm，改发 [Only04 整套](../../../output/Silverville-Print-1600/Alternatives/Silverville-Bambu-1600-Only04.zip)，两套只选一套。店方须按实际机型复切，并复核细件、支撑、料塔、换色和发货时间。
- 给纸张店发送 [沿岸版 A2 三张](../../../output/Silverville-Print-1600/Silverville-Paper-1600.zip)。100% 实际大小，哑光单面彩印。先检查每张 50 mm 标尺和两个方向的图幅尺寸。每块板的净面至少 380 × 570 mm。底板约 400 × 600 mm 时，上下各留约 15 mm，外侧约 20 mm，纸张贴紧中缝。第 3 页蓝色矩形为 356 × 170 mm，由纸图顶部下量 195 mm 定位。先铺水面，后贴两岸，岛片单独剪。只裁纸。也可选 Maps/Board_A2_x2.pdf 直拼或 Maps/Ground.pdf 单张整图，避免重复印制。
- [清点卡和袋签](../../../output/Silverville-Print-1600/Teams/Workcards-A4.pdf)按实物外形认件，[分盘图](../../../output/Silverville-Print-1600/Sorting-1600.pdf)对应未重排时的热床俯视图。[试拼纸](../../../output/Silverville-Print-1600/Maps/Alignment-A4.pdf)与手册中的原大模板按 A4 单面打印。交通图和展示图为缩印说明。预算、耗材、分盘验收、正式件状态见 [Materials-1600.xlsx](../../../output/Silverville-Print-1600/Materials-1600.xlsx)，报价留空，默认两人和已有两块底板均可改。
- [离线网页](../../../output/Silverville-Print-1600/Silverville-Print-1600.html)内置图纸、337 份独立彩色 3MF 和 337 份单色 STL。通过件号和门牌查询，分组备份、合并本机进度。团队包不再重复放 674 个单件。原目录的 Standard_3MF 是无备用件的 12 盘通用格式，08 盘拆成两盘。若补件，按件号使用 Single_3MF 或 Single_STL。STL 是毫米坐标，导入时指定毫米。
- [装配 Blender](../../../output/Silverville-Print-1600/Silverville-Assembly-1600.blend)和 Preview 中的 10 张图都来自装配件，地面贴图已打包。第 1–10 帧分别为十个静态机位。显示板厚 4 mm 是视觉示意，所有安装高度从贴纸顶面起算。学校展示可另用 [英文与中文图例](../../../output/Silverville-Print-1600/Teams/Display-A4.pdf)和[路口放大图](../../../output/Silverville-Print-1600/Maps/Junctions.pdf)。

| 分组 | 主体 | 配件 | 上板件数 | 住房 |
| --- | ---: | ---: | ---: | ---: |
| 上游左板 | 150 | 45 | 195 | 366 |
| 下游右板 | 122 | 16 | 138 | 234 |
| 合板后 | 1 | 3 | 4 | 0 |
| 合计 | 273 | 64 | 337 | 600 |

住房共 200 户独栋、100 户联排、6 栋公寓各 50 户。联排按 25 段制作，朝向与分户顺序见 Teams/Workcards-A4.pdf。主体覆盖 348 个地址。配件有 20 件车桥与步行桥、20 件城铁、4 件滨水小品、20 座站亭。商家包另含 28 件备件。Teams/Matching.csv 根据有色网格的顶点和三角形逐一核对，列出可互换件号。总件数与地址分开记录在 Parts.csv、Addresses.csv、Bambu-Items.csv。

## 图幅、接缝与取舍

- 以有效纸图左上角为原点，单位 mm，向右为 X 正向，向下为 Y 正向。摆放角以向右为零，逆时针为正。1 mm 对应城市 1.6 m。有效全图 760 × 570 mm 覆盖 1216 × 912 m，河流沿长边由左向右，东岸在上，北向略偏左下。中缝 X = 380 mm。
- 原始街区来自 `assets/closeup/studio-board.gz`、`output/live/Silverville-Live.html` 与 `ultraprint` 的 C3 和 R2 迁址数据。将原 1∶2000 图幅绕中心逆时针转 94.5°、三轴等比放大 1.25 倍，再将原图中心放在 (359.32, 280.64) mm。完整变换见 longboard.py。原版漫游与精修场景仍保留原有范围。
- 为适应新边界，B3 工业区与 E4 燃气热电联产移入左板设施区，将 20 座站亭移入加宽铺装区，F1、F2 保留面积并在左板重排，重整外围绿地及铁路端部。保留滨河 16 栋办公楼及前排居住布局，仅将 R073 与 L19 邻接。C3 保留在医院以东，原址留作市政广场。路网按新范围重新计算 80 个路口，含 4 个下层桥口和 4 个上层引道落地点。Maps/Junctions.csv 按地理方向说明各进口规则。
- 五段城铁梁和 15 个高度 9 mm 的独立墩都在左板，轨顶 11.05 mm。08、09、13 号墩由相邻梁共用。车桥有 8 个 3.75 mm 层间墩，上层顶高 6.75 mm。桥面、引道、拱肋和墩均独立。9 处水平接缝设计值约 1.25 mm，模型中最小约 1.15 mm。两侧各外扩 0.35 mm 的平面假设下还余约 0.45 mm。实际翘曲、热缩与胶层需要收货后试拼。
- 只有 B2 的打印件跨缝。P1 岛纸也跨缝，三件亭子随岛收纳。B2、岛片及两段 T3 步行桥保留可拆。先拆步行桥和 B2 再移岛，不要硬折。另有 Q1 岸边码头。正式纸图省去悬空部分，只保留接地框。

## 重建与验收

在仓库根目录使用 PowerShell。先确认已有输出不含需保留的手工修改，尤其是表格中的实收数、实时报价和进度。用独立工作副本重建更稳妥。切片数据和中间校样在 `tmp/scratch/print1600`。Python 3.12 需 [依赖清单](../schoolkit/requirements.txt)，Windows 需微软雅黑和 Arial。网页用仓库 Node 依赖。拓竹工程使用 [Bambu Studio 02.09.02.65 官方 Windows 发行版](https://github.com/bambulab/BambuStudio/releases/tag/v02.09.02.65)，程序旁保留对应的 resources 目录。设置环境变量 `BAMBU_STUDIO` 指向本机可执行文件。Blender 使用本机安装路径，Steam 版本可直接调用 exe。

```powershell
$src = 'live/board/print1600'
$python = 'python'
& $python -m pip install -r live/board/schoolkit/requirements.txt
foreach ($job in 'fabricate','fit','paper','check_maps','roadcheck','access_audit','mobility','energy_plan') {
    & $python -B "$src/$job.py"
    if ($LASTEXITCODE -ne 0) { throw $job }
}
& $python -B "$src/fabricate.py" --slice 0.2 --only 1 2 6 7 9 10 11
& $python -B "$src/fabricate.py" --slice 0.4
& $python -B "$src/orders.py"
node "$src/bundle.mjs"
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$src/assembly.py"
& $blender -b --factory-startup --disable-autoexec output/Silverville-Print-1600/Silverville-Assembly-1600.blend --python-exit-code 1 -P "$src/check_assembly.py"
& $blender -b --factory-startup --disable-autoexec output/Silverville-Print-1600/Silverville-Assembly-1600.blend --python-exit-code 1 -P "$src/suncheck.py"
foreach ($job in 'sortkey','guide','gauges','workcards','atlas','fieldproof') {
    & $python -B "$src/$job.py"
    if ($LASTEXITCODE -ne 0) { throw $job }
}
```

已有成品时 assembly.py 默认退出。只做校样可追加 `-- --draft`，已保护手工改动且确实要重建时再追加 `-- --replace`。工作表只在能解析 `@oai/artifact-tool` 的 Node 环境中重新生成。也可把 materials.mjs 复制到提供这一包的临时模块目录，仍从仓库根目录调用脚本。切勿用空表覆盖组员已经填过的副本。

```powershell
node "$src/materials.mjs"
& $python -B "$src/release.py"
node "$src/check_viewer.cjs"
node "$src/check_studies.cjs"
& $python -B live/board/ultraprint/junctions.test.py
npm test
```

`previous.json` 保存本次修订前的印件摘要与移位记录。若原有十盘未修改，保留原 Bambu 工程和复切结果并仅运行 `fabricate.py --slice 0.4 --only 8` 即可。重新导出所有 Bambu 文件时，软件版本或容器元数据可能导致文件摘要改变。此时须重新核查实际网格及成套变更范围，不应继续声称十盘逐字节相同。初次复原制作环境需保留与旧版对应的引道以外网格与工单。独立审查压缩包可用于核对旧能量表，缺失时仍能生成 R3 本身的模拟结果。

验收分成实际文件复读、模型空间干涉检查、拓竹复切并逐件检查分色路径、纸幅标尺复测、离线网页检查和 Blender 二次打开。release.py 复查件号、材料表、纸样、备件与归档字节，写出 [Checks.json](../../../output/Silverville-Print-1600/Checks.json) 和团队包。check_viewer.cjs 在提供 Playwright 与 Chromium 的环境中运行，可以追加从团队包解压出的 HTML 文件路径，断网测试七种视口、件号、英文搜索、图纸下载、分盘数量和进度合并。生产文件均为可编辑工程，无直接控制机器的 G-code。软件检查尚未涵盖实机试印和纸板实测。
