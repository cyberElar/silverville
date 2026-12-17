# 三维城区建筑用途面段

从仓库根目录执行。需要 Python 3.10+、NumPy、Node.js 和仓库锁定的 Three.js。程序优先使用当前 Python 环境，也可使用 [Live 构建说明](../../README.md) 中安装到 `tmp/live-py` 的 NumPy。无需 Blender、已合并的 3D 页面或旧面段表。

```powershell
# 完整重算并校验，不写文件
python -B live/closeup/uses/rebuild.py --check

# 校验通过后原子替换 tmp/live/closeup/face-runs.json
python -B live/closeup/uses/rebuild.py

# 将通过核验的轮廓表同步到 assets/closeup/use-faces.json.gz
python -B live/closeup/uses/rebuild.py --publish

# 回归测试，不改输入或输出文件
python -B live/closeup/uses/test_audit.py -v
```

**警告：部分用途依靠生成脚本的调用行号识别。** 只运行 `rebuild.py` 作为入口。它先比对 [baseline.py](baseline.py) 中的源码行数和 SHA-256，统一换行符后连同注释一起检查。同一行改内容也会中止。不能自动接受新哈希。校验失败时进程返回非零，原表仍可能存在，请勿把旧表当作新结果。

## 更换城区资产时

1. 备齐同一布局的 `assets/closeup/district.gz`、`assets/closeup/surfaces.gz` 和 `output/live/Silverville-Live.html`。运行 `--check`。程序读取 Live 的 `routes` 和动态网格，按 [合并版打包顺序](../../studio/bundle.mjs) 计算完整网格哈希。可在打包合并版前运行。
2. 如果源码变化，先检查差异。对 [civic.mjs](civic.mjs) 的 `plots` 检查 `src/civic.js`、`src/energy.js` 中各地块回调的调用行范围和设备底座排除行。对 [replay.py](replay.py) 的 `Fixtures.add` 检查 `live/railway.py`、`live/promenade.py` 里的站房、舞台和售卖亭调用行。两处都按 **从 1 开始、含两端** 的源文件行号匹配。核对用途后再手动更新规则和 `SOURCES` 中对应的行数、哈希。其他生成器变化也需复核顶点、材质和导出顺序。
3. 再跑 `--check`。若报告资产变化，核实来源后手动更新 `ASSETS` 中对应条目。哈希以解压后的字节为准，单纯改变 gzip 压缩参数无需改表。切勿直接使用压缩文件本身的哈希。
4. 再次运行 `--check`。检查各用途面数、覆盖、顶点冲突和网格哈希。新输出与 `OUTPUT` 不同时会打印候选摘要并拒绝写出。确认差异符合建模变更后才更新 `OUTPUT`，再运行校验、回归测试和默认写出命令。若遇几何或用途冲突，须先修正规则。下游需同步绑定新网格和新表。

## 分类与格式

- `sha256` 对应解压后的静态城区，`sha256Mesh` 对应完整的动态加静态网格。消费前核对版本，仅应用于 `kind === 0 && street && !glass && !surface` 的同名批次，并检查 `geo.index.count === triangles * 3`。
- `batches[name].runs` 中每项为 `[首个三角面序号, 三角面数, 用途标识]`。序号从 0 开始，索引数组区间为 `[3*start, 3*(start+count))`。所有原模型表面保留原色。仅用这些面构建独立的可见轮廓。数字是 `model.lots` 下标，字符串是公共设施编号、`T1`、`bandstand`、`kiosk85` 或 `kiosk63`。六处精细商铺仍用数字，见 `replay.SHOPS`，其中 330 的原始类型为 `loft`。
- [replay.py](replay.py) 只在内存里重放几何生成函数。住宅与普通楼按毫米整数顶点查地块，检查每个三角形三个顶点归属一致并核对逐地块面数。公共建筑按局部坐标逐面逐顶点复核，容差 2 mm。精细商铺选石墙、后墙和高处屋顶，避开玻璃、室内陈设和街面。车站和河心岛只选指定结构。
- [geometry.py](geometry.py) 检查面索引、材质一致性、禁染材质、发光顶点及跨标签共享顶点。当前基准含 926 个地块、105 个批次、40,076 段、282,630 个选中三角面。用途来自模型标签，背景楼的具体经营用途无法由几何推断。
