# 滨水住宅与外围办公对照页

从仓库根目录用 Node.js 22 或更新版本运行，无需安装包。两套图各自比较改造前后，生成的单文件 HTML 可复制到其他电脑离线打开。

```powershell
$old = 'D:\path\to\before'
$new = 'D:\path\to\after'
node live/riverfront/compare/build.mjs `
  --live-before "$old/tmp/live/plan.json" --live-after "$new/tmp/live/plan.json" `
  --board-before "$old/output/Silverville-Plan.json" --board-after "$new/output/Silverville-Plan.json" `
  --addresses "$old/assets/closeup/studio-board.gz" `
  --limit 200 --out "./Silverville-Compare.html"
```

四个总图参数均指向完整 JSON。把示例中的两个根目录替换成实际路径，也可分别指定文件。`--addresses` 读取原始纸样的压缩网页、解压网页或其中 `script#data` 的 JSON。仅有 306 个住宅编号的映射缺少办公楼信息。输出目录须已存在，`--out` 只新建文件。可用 `node --test live/riverfront/compare/plans.test.mjs` 验证计算。

## 课堂演示

- 切换精细城区或实物沙盘。各自的前后两图使用同一坐标范围。滚轮或加减按钮联动缩放，放大后可拖动。百分比按钮复位视野，Esc 清除筛选并复位。
- 点上方住宅或办公占比，高亮整类建筑。点下方图例单看一种建筑，再点一次恢复。筛选和范围开关只影响地图。
- 点建筑固定选择，虚线连接建筑中心和最近外岸。下方显示同一编号的前后距离。点空白处取消。分类数据表列出户数或栋数、命中比例、中位距离、平均距离和占比变化。
- `--limit` 默认 200 米，可按讨论需要修改。浅绿色范围为距岸带示意。住宅统计严格小于阈值的户数，办公统计大于等于阈值的栋数。该阈值是演示口径。

## 统计与图形

每个版本独立计算建筑中心到两条外岸折线的最短欧氏距离，不计河心岛和图幅封边。精细版使用 `river`，实物版拆分 `P3` 的两岸，毫米乘 1.2 换算成米。使用未舍入值分组和计算变化，最后才舍入显示。

住宅按 `units` 加权，未提供时取原纸样户数，再缺失时按独栋、联排各 1 户和公寓每栋 50 户计算。实物版按 `blocks` 统计，不再累加下料段。精细版办公合计包括所有 office、spire、tower。原纸样 B2 和带 source 的 O 编号另列为子集。实物版仅统计实际标为 B2 的建筑。

精细版沿用原始 lots 索引，需在改造中保留编号与索引的对应关系。未编号办公以 lot 索引关联。初始取景沿用 `live/board/layout.py` 图框，按两版住宅、办公和公共设施共同扩大。道路、河道、岛屿和步道来自各自总图。精细版车站预留地及 15 米岸带按 `live/plan.py` 绘制，实物版采用图中实际绿带多边形。公共设施符号及场地内部线条用于辨认用途。
