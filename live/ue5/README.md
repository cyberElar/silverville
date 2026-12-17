# Silverville 静态基础城区导出

本目录只处理旧版精细城区。输入锁定为 [Silverville-Closeup.blend](../../output/models/Silverville-Closeup.blend) 的 `01 • Silverville | Floodplain` 场景。输出在 [output/UE5/Base](../../output/UE5/Base/README.md)。与 Detail 协作时都使用旧版 348 编号方案所在的米制世界。没有读取 1∶1200 总图，也没有从几何分区反推地址。地块和地址数量不等同于导出节点数量。

## 重建

在仓库根目录使用 PowerShell 和 Blender 5.3.1。普通 Python 需要 NumPy 和 Pillow。验证脚本也会在 `tmp/live-py` 查找这两个依赖。Blender 使用内置 Python 和 NumPy。底色贴图在 FFmpeg 可用时采用 JPEG。为复现本次体量，请将 FFmpeg 放在 PATH。

```powershell
# 使用已有交付物重新校验，并在空场景中回读
& .\live\ue5\build.ps1 -VerifyOnly

# 由固定源工程重新生成。会覆盖 Base 目录中同名的导出文件
& .\live\ue5\build.ps1 -Blender 'D:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe' -Preview
```

下载到另一台电脑后，可仅对 Base 运行以下检查。只需安装 Python、NumPy 和 Pillow。无需启动 Blender 或 Unreal。

```powershell
python -B live/ue5/validate.py output/UE5/Base --report output/UE5/Base/validation.json
python -B live/ue5/check_release.py
```

原件 SHA-256 为 `91cc3c858cc1cfcdc3567614905b3dc827213df5eb908ca2b8900deaef8504de`。源文件不存在或哈希变化时，默认流程停止，避免把其他版本误作旧城导出。项目开始时未在 Base 中发现已有文件。再次生成时应使用专用输出目录，先另存手工改动。校验会报告残留的几何和旧贴图，不做自动删除。

## 导出约定

- `export_base.py` 运行在独立后台 Blender 中。只在内存中切换可见性、启用正式渲染的倒角、转换立体招牌并三角化多边形，结束后丢弃临时场景。真实树木、河岸植被及平原都取正式渲染对象。跳过预览树、动态交通、行走人物、尾迹与课堂场景。保留固定姿势的乘客和访客。叶轮保留第 121 帧的静态姿态及原始枢轴。
- `gltf.py` 输出 glTF 2.0 索引三角面。保留法线和材质边界，为有贴图的表面保留 UV，并为法线贴图生成切线。优先使用 `Silverville surface`，否则使用当前 UV。剔除零面积与极小碎面。所有节点在同一个世界，模型使用米。Blender 的 X 东、Y 北、Z 上转换为 glTF 的 `(X, Z, −Y)`，同时转换顶点与节点矩阵。矩阵采用 glTF 列优先存储。镜像五金件在合并到父物件时修正绕序及切线手性。
- 住宅按 384 m、一般楼群按 512 m、道路附属物按 768 m、外围平原按 4096 m 区分，文件名的 `m01` / `p00` 代表带符号的空间格编号，先东后北。按面中心归属，跨格的面保持完整，所以局部边界可以重叠。各格的局部坐标原点为格中心，场景节点自带平移。单独导入网格时需保留节点变换。六家商铺和八个公共地标独立。连续道路、河道、堤岸和桥轨等保留为语义模块，减少不必要的接缝。
- `materials.py` 将共享材质编译为 glTF 金属度与粗糙度格式。详见[材质映射说明](materials.md)。贴图以内容哈希去重。材质图中的程序效果存在近似，特别是粗糙度、玻璃和发光。
- `assemble.py` 将分区重新编入三个分层入口，复用原始二进制及贴图文件。另将书店单体完整打包为 GLB，便于试导。林木与绿篱单独加载。
- `instances.py` 额外输出七个原型入口和一张按 256 m 格子分组的放置表，便于后续使用 Unreal 的实例组件。不要把原型入口叠加到同一批已放置物件上。

## 验收

1. `validate.py` 独立读取每个模块的 JSON、二进制和图片，检查本地引用、越界、退化三角面、法线与切线、实例矩阵、UV 依赖和世界包围盒。按模块统计，不重复计算分层入口与示例。
2. `check_release.py` 检查所有文件哈希、每个模块的唯一层归属、原型清单与实例表、样例 GLB 内嵌的几何和图片字节。
3. `check_source.py` 对照源工程检查节点变换、实例表和七类几何的随机顶点。固定随机种子，每类 256 点，容差 2 mm。这里的采样验证不等于对每个地址重新核图。
4. `readback.py` 在空白 Blender 场景里依次导入样例和五组主场景。逐组检查物件数、共享网格数、三角面数、材质和世界包围盒。可选的 `preview.py` 只用导出资料重建 Q1 取景处的部分环境，使用简化天空和局部灯光。

这次验证止于 Blender 回读。后续还应在目标 UE 版本中检查多缓冲区导入、单位与轴向、透明排序、阴影、物件实例化、LOD、碰撞和实际帧率。
