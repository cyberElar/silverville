# Silverville 街景特写与河流平原

在 Blender 5.3 打开项目目录下的 `output/models/Silverville-Closeup.blend`。该文件已内嵌资源，保留两分钟时间轴及独立的课堂沙盘场景。默认机位 D1 对准街边长椅，按数字小键盘 0 进入相机，按 F12 渲染。使用实体模式调整镜头更省显存。部分环境集合在编辑视口中隐藏，正式渲染会显示完整树木和远景。

## 设计范围

课件第 12、13 页右上角地块为本次依据。选址内采用宽阔的河流平原，保留向南的水流、向北的风向和河心公园。住宅临河，主要写字楼沿两侧外围干路布置。两个双层公路桥各有四车道上层、四车道下层和两端接地的引道。F1 和 F2 位于上游，E3 位于下游。向外延长河道，增加草甸、河岸林带、季节性水湾和农田。平原边界、树木、局部高程与水湾均为设计假设。地形并未用水位或实测土壤数据校准，不能据此报告防洪能力。

街边、球场和公园共放置 50 张独立长椅，20 座候车亭各有 2 张长椅。另有 32 组双分类桶、23 辆停放的自行车、52 处检修井盖、11 套户外折叠桌椅。410 名循环步行者沿用原来各自的轨迹。导入的人物为静态网格，六款步行模型使用本项目生成的 共享的步行动作循环。各镜头中也有固定姿态的顾客、游客和乘客。这些人物服务于展示，数量不代表人口调查。

## 摄影机

时间轴每 120 帧切换一次。Q 组以原来的 12 个城市视角为主，D 组包含人物、街具和湿地特写。摄影集静帧统一使用动画第 84 帧的交通状态，Q2 使用第 26 帧以避开镜头前的行人。下表列出时间轴切换点。

| 城市 | 帧 | 细节 | 帧 |
| --- | ---: | --- | ---: |
| [Q3 北桥拱廊](../../assets/closeup/plates/Q3.jpg) | 1 | [D1 沿街长椅](../../assets/closeup/plates/D1.jpg) | 121 |
| [Q7 联排小街](../../assets/closeup/plates/Q7.jpg) | 241 | [D2 街角单车](../../assets/closeup/plates/D2.jpg) | 361 |
| [Q1 北岸书店](../../assets/closeup/plates/Q1.jpg) | 481 | [D3 露台早餐](../../assets/closeup/plates/D3.jpg) | 601 |
| [Q8 北桥入口](../../assets/closeup/plates/Q8.jpg) | 721 | [D4 橱窗里的藏书](../../assets/closeup/plates/D4.jpg) | 841 |
| [Q2 蓝调时刻](../../assets/closeup/plates/Q2.jpg) | 961 | [D5 河漫滩湿地](../../assets/closeup/plates/D5.jpg) | 1081 |
| [Q9 河心公园](../../assets/closeup/plates/Q9.jpg) | 1201 | [D6 平原上的城市](../../assets/closeup/plates/D6.jpg) | 1321 |
| [Q4 雨棚下](../../assets/closeup/plates/Q4.jpg) | 1441 | [D7 橱窗前](../../assets/closeup/plates/D7.jpg) | 1561 |
| [Q10 晚班城铁](../../assets/closeup/plates/Q10.jpg) | 1681 | [D8 咖啡时间](../../assets/closeup/plates/D8.jpg) | 1801 |
| [Q5 街对面](../../assets/closeup/plates/Q5.jpg) | 1921 | [D9 分类回收](../../assets/closeup/plates/D9.jpg) | 2041 |
| [Q11 银溪暮色](../../assets/closeup/plates/Q11.jpg) | 2161 | [D10 河畔小憩](../../assets/closeup/plates/D10.jpg) | 2281 |
| [Q6 河岸散步](../../assets/closeup/plates/Q6.jpg) | 2401 | [D11 等候 6A 路](../../assets/closeup/plates/D11.jpg) | 2521 |
| [Q12 版画橱窗](../../assets/closeup/plates/Q12.jpg) | 2641 | [D12 窗边暖光](../../assets/closeup/plates/D12.jpg) | 2761 |

## 从源码重建

工程约 312 MB，作为本地交付物保留，不加入普通 Git 历史。网页可以只使用已生成的浏览器数据和照片离线重建。要重新建模，先按[雨后版说明](../README.md)准备 `output/models/Silverville-After-Rain.blend`，备份任何手工修改的同名输出。从仓库根目录执行以下 PowerShell 命令，`$blender` 指向本机 Blender 5.3。

```powershell
python -B live/closeup/fetch.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P live/closeup/library.py
& $blender -b --factory-startup --disable-autoexec output/models/Silverville-After-Rain.blend --python-exit-code 1 -P live/closeup/city_details.py
& $blender -b --disable-autoexec output/models/Silverville-Closeup.blend --python-exit-code 1 -P live/closeup/album.py -- --verify
& $blender -b --disable-autoexec output/models/Silverville-Closeup.blend --python-exit-code 1 -P live/closeup/album.py
& $blender -b --factory-startup --disable-autoexec output/models/Silverville-Closeup.blend --python-exit-code 1 -P live/closeup/viewer.py
python -B live/closeup/contacts.py
npm run build:studio
npm test
```

下载阶段使用系统的 curl.exe，校验[素材来源与清单](../../assets/closeup/SOURCES.md)。中间文件保存在 `tmp/live/closeup`。导出浏览器贴图和缩略图需要 FFmpeg。单独更新一张时，可在 `album.py` 命令最后添加 `-- D1`，之后重做缩略图和网页。添加 `-- --preview D1` 仅生成低采样校样，输出至 `tmp/scratch/detail/proofs`。如果改了城市几何或时间轴，重新导出对应全部机位。

浏览器读入的是降采样贴图、近距离显示的街具和静态顾客、原有的实时交通与步行模型。摄影集使用 Blender 的完整几何和光照。不同画质的反射、树叶、阴影和少量细节会有差异。
