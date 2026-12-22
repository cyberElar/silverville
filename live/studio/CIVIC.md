# C3 迁址与市政广场

精修网页使用 [C3 位置](../board/ultraprint/civic-location.json)及 [共用地面模型](../../assets/closeup/civic-site.json.gz)。新址在医院以东，支路 33 通往门前院落。1∶2000 底图中心为 X 556、Y 340 毫米，精修场景为 X 352、Y −63.2 米。旧址改为带铜嵌罗盘、座椅及树池的步行广场。

## 查看与重建

在三维沙盘搜索 C3，点「到这里」查看新院落入口，点「到原址看市政广场」看旧址。用 U 键比较基础与精修立面。A2 面板中的定位坐标、尺寸及 CSV 已换算为 1∶2000。搭建版用类别色和接地框，成品版使用 [打印包](../../output/Silverville-Ultra-Print/) 的 356 件几何，保留 348 个项目编号。

先按[打印版重建步骤](../board/ultraprint/README.md)生成 `Parts.csv`、`Maps/Banks_A2_x3.pdf` 和 `Maps/Ground.pdf`。确保 `civic_site.py`、`waterfront_site.py` 和 `studio_assets.py` 已生成共用场地、贴图与成品几何。以下命令从仓库根目录运行，只写指定的网页。

```powershell
node live/studio/bundle.mjs Silverville-3D.html
node --test live/studio/*.test.mjs
```

## 几何依据

- `civic-package.mjs` 在原有数据校验之后应用迁址，保留所有住宅的地块索引，移开新院内两棵原树。步行碰撞沿市政厅、法院和新院落分开设置。三维地面和纸面俯视图均取自同一份几何数据。
- `civic.js` 根据 `live/closeup/uses/civic.mjs` 标注的 `src/civic.js` 第 133–139 行，以及 `use-faces.json.gz` 的建筑外壳范围移动整组 228 个三角面。三档细节通过 `tmp/live/detail/sites/C3.npz` 和 `live/detail/web.py` 的打包顺序定位，分别移动 2,664、8,648、4,776 面，并独立执行距离裁剪。
- `civic-paper.mjs` 在归档查看器的内部坐标系中载入本轮的 `print-finish.gz` 与两张 WebP。25 个联排件按组成门牌分配三角面，合计 348 个主体名称和 83 个附属件。支撑与桥梁分开打印，铁路只在成品模型中架起。旧图坐标只用于投影和命中测试。
- 更换上游归档时须重新核对三角面及顶点区间、纸样脚本中的尺寸换算位置，再更新校验哈希。Live 原始场景、1∶1200 首期总图、既有摄影集均保留。

## 滨河办公楼

三维沙盘搜索 `Offices` 可选择 B2 办公园区和 16 座 O 编号办公楼。U14 随 O01 楼冠迁移。「滨河办公」实景机位从车站前方看向楼群。

网页和打印包共用 [waterfront.json](../board/ultraprint/waterfront.json)。迁移保留原地块下标与住宅门牌，包含 16 栋办公楼、11 栋换位的背景楼、46 棵原有树和 8 盏入口灯。模型世界坐标以东、北、上为正方向。46 棵树按原 3,647 个实例的序号迁移，随后处理 C3 原有树木。

`waterfront-index.json` 记录原始街区网格和三档细节的所有权。普通构建直接读取该索引。若需更换迁移对象，在保留原始 Ultra 的 `tmp/live/detail/manifest.json` 和对应 `sites/*.npz` 后运行 `python -B live/studio/waterfront_index.py`。脚本通过源建筑顶点、三角面和材质槽交叉核查，更新本目录索引。仅修改同一批建筑的目标坐标无需重建索引。

原建筑面段先完成旋转与位移，再按原始外壳遮罩生成分类轮廓，最后把跨分区的片段按地块重组。三档精修网格各自更新包围盒及裁剪范围。基础场地保留原有道路与地面，新铺装和街具来自 `assets/closeup/waterfront-site.json.gz`。
