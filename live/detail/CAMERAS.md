# 在 UE 5.4+ 放置 24 台银溪特写相机

**尚未在 Unreal Editor 实测。** 已用普通 Python 校验 U01–U24 和四组轴映射，并模拟编辑器调用。首次放置请在测试关卡副本中试放 3 台，复核构图后再补齐。

## 离线预检

在仓库根目录用 PowerShell 运行，只需 Python 3.9+ 标准库。

```powershell
python -B live/detail/unreal_cameras.py
python -B live/detail/unreal_cameras.py --dry-run --views assets/closeup/detail-views.json --limit 3
```

离线包可将 `unreal_cameras.py` 与 `detail-views.json` 放在同一目录，在该目录运行 `python -B .\unreal_cameras.py --dry-run`。查找顺序为显式 `--views`、脚本同目录、仓库的 `assets/closeup/detail-views.json`。显式路径相对于当前工作目录解析，在 UE 中建议传绝对路径。

默认和 `--dry-run` 都只读，不加载 Unreal。输出依次为镜头名称、焦距、机位和目标点。省略 `--axes` 显示 Blender 米值，指定后显示 UE 厘米值。`--limit N` 要求正整数，按文件顺序显示或处理前 N 条，仍先校验完整的 24 条记录，包括唯一编号、名称、坐标、正焦距、非零视线，以及源角度与目标方向是否一致。

## 先核准轴向

相机使用与 [Detail 导入脚本](unreal_import.py) 相同的 Blender 世界坐标。按 [UE5.md 第 3 节](UE5.md) 对照已导入网格的候选轴向、Base 市政枢轴和北岸书店。**沿用实际放置 Detail 时确认的同一个 `--axes` 值。** 相机脚本无法从镜头文件推断场景方向，也不会检查关卡中的网格。若场景还有额外的平移、旋转或缩放，请先核对场景变换。

| `--axes` | Blender 世界点 (x, y, z) 米 → UE 世界点（厘米） |
|---|---|
| `X-NegY` | 100 × (x, −y, z) |
| `NegX-Y` | 100 × (−x, y, z) |
| `Y-X` | 100 × (y, x, z) |
| `NegY-NegX` | 100 × (−y, −x, z) |

机位和目标点分别转换，不再叠加分块原点。用转换后的目标点减去机位，得到 UE 相机 +X 方向上的视线向量，横滚为零。源 `yaw` 和 `pitch` 是弧度，只用于校验。每台相机沿用 `lens` 的毫米焦距（本批 22–45 mm），使用 36 × 20.25 mm 全画幅 16∶9 画幅，手动对焦距离取机位到目标点的直线距离。

## 可选的编辑器操作

启用 **Python Editor Script Plugin** 和 **Editor Scripting Utilities**。打开目标关卡副本，加载相关子关卡和 World Partition 单元，退出 PIE，等资源扫描结束。在 **Output Log → Python** 中逐行执行。按实际位置修改脚本路径，将占位文本替换为已核准的轴向。未替换时参数检查会阻止放置。

```python
import runpy
cameras = runpy.run_path(r"D:\projects\silverville\live\detail\unreal_cameras.py")["main"]
args = ["--axes", "<已核准的轴向>"]
cameras(args + ["--dry-run", "--limit", "3"])
cameras(args + ["--place", "--limit", "3"])
```

在 Outliner 搜索 `SVD U01`，通过 **Pilot** 查看市政厅钟塔（32 mm）。再检查 U02 河湾市集果摊（29 mm）和 U03 北岸书店（45 mm），核对朝向、画幅、对焦点及前景遮挡。确认后在同一会话执行以下命令，补齐其余 21 台相机。

```python
cameras(args + ["--place"])
```

- 只有 `--place` 加明确的 `--axes` 才会新建 `CineCameraActor`。名称含镜头编号、地点代号和中英文标题。脚本不创建目标物，不读写 Level Sequence，不自动保存关卡或资源。
- 按已加载 Actor 的稳定标签 `SVD_Camera_U01` 至 `SVD_Camera_U24` 查重，忽略大小写。已有标签会跳过，保留手动改名、位置和镜头设置。若标签被删除或相关单元未加载，可能产生重复。更换轴向或数据后重跑也不会更新旧相机，请在干净副本中重新核对。
- 每次放置使用一次编辑器事务。中途出错可能留下部分相机，先检查日志并撤销本次放置，或关闭副本放弃未保存的更改。确认无误后再手动保存。
