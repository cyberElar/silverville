# Silverville 银溪河谷

查看[双语城市规划、模拟与答辩资料](docs/planning/README.md)。

本周实体初版使用 **[双人手工包](output/Silverville-Workshop.zip)**。先量单张底板，再看[采购表](output/Silverville-Supplies.xlsx)和[图解指南](output/pdf/Silverville-Workshop.pdf)。指南第 2 页列材料，第 6 页是展示图例，第 10 页画出了水面和河岸高差。小板与 A2 各有一套纸样，均可用 A4 拼贴。全程可以手工完成，[打印件](output/Silverville-Print.zip)仅供选用。[重建与核对方法](live/board/schoolkit/README.md)。

查位置和朝向可用 **[双 A2 互动沙盘](Silverville-A2.html)**。在 GitHub 文件页点 **Download raw file**，用 Chrome 或 Edge 打开下载的 HTML，单个文件即可离线使用。手工包采用新版风能、太阳能、核能和天然气。下方原版图纸与互动沙盘的 E3 仍为沼气，制作时请用手工包内的定位图和能源标牌。

搜索 `Apartments` 可同时高亮 6 栋公寓。点「搭建清单」按左右板导出 CSV。切换「搭建版」和「成品版」会保留镜头和选区，两版共用 348 个编号。

| 用途 | 文件 |
| --- | --- |
| 贴到底板上的定位图 | [两页 A2](output/pdf/Silverville-A2.pdf) |
| 分工、下料和剪标牌 | [两页 A4](output/pdf/Silverville-Key.pdf) |
| 编辑手工模型 | [双视图 Blender 文件](Silverville-A2.blend)，在右上角 View Layer 切换 |
| 在 Blender 中实时看城区 | [日间实时版](Silverville-Realtime.blend)，按 Z 选择「渲染」，空格播放 |
| 展示完整城区 | [精细 Blender 母版](Silverville-Live.blend) · [1080p 短片](Silverville-Live.mp4) · [离线漫游](Silverville-Live.html) |

两张 A2 竖放并排，整板为 840 × 594 mm。按 100% 实际大小单面打印，核对 50 mm 标尺。左页右边和右页左边各裁掉 6 mm 打印纸，沿板缝对齐，外侧各留 6 mm。旧版 Field Kit 和 Housing 表采用 600 × 450 mm 坐标。

## 本地开发

运行 `npm ci` 安装依赖，`npm start` 打开本地服务，`npm test` 核对地址、几何和交互。网页入口为 [localhost:5177](http://localhost:5177)。

重新生成双 A2 版需要先按 [Live 构建说明](live/README.md) 生成数据，执行到 `python -B live/study.py`。随后在项目根目录依次执行以下命令。布局使用 Shapely，底图使用 ReportLab、Poppler 的 pdftoppm 以及 Windows 的微软雅黑和 Arial 字体。Blender 命令使用 5.3 版可执行文件。

```powershell
python -B live/board/layout.py
python -B live/board/paper.py
blender -b --factory-startup --python-exit-code 1 -P live/board/model.py
npm run build:a2
```
