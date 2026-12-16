"""学校小件包。local_mesh 使用图纸坐标，generate 单独处理打印床坐标。"""
from math import degrees

import numpy as np

from parkforms import bench, riprap


BED = 100
BRIDGES = ('T3W', 'T3E')
DEMO = ('D001', 'L01', 'A01', 'P8', 'E3')


def local_mesh(item):
    """返回 (vertices, faces)，相对纸样包围盒左上角，毫米，Y 向下，Z 向上。"""
    points = np.asarray(item['points'], dtype=float)
    if points.ndim != 2 or points.shape[1] != 2 or len(points) < 3 or not np.isfinite(points).all():
        raise ValueError(f"{item['id']} 的轮廓无效")
    xy = points - points.min(axis=0)
    if item['kind'] == 'stone':
        return riprap(xy)
    if item['kind'] != 'seat':
        raise ValueError(f"未知河岸件类型 {item['kind']}")
    if not np.allclose(xy.max(axis=0), [6.4, 3.4], atol=1e-5, rtol=0):
        raise ValueError(f"{item['id']} 长椅应为 6.4 × 3.4 mm")
    vertices, faces = bench()
    if item.get('flip'):
        vertices[:, :2] = [6.4, 3.4] - vertices[:, :2]
    return vertices, faces


def _bed_mesh(vertices, faces):
    # 从上方看，纸样 Y 向下，打印床 Y 向上。反射后同步恢复三角面朝向。
    out = vertices.copy()
    out[:, 1] = vertices[:, 1].max() - vertices[:, 1]
    return out, faces[:, [0, 2, 1]]


def _building(code):
    from solids import PRINT, geometry, loft, public

    if code != 'P8':
        return geometry(code, 1)
    # 仅示范盘补齐凉亭悬檐下的斜面，保留原底面、檐口和屋脊高度。
    b = PRINT[code]
    w, d = b['w'], b['d']
    slope = loft(1, 1, .8, w-2, d-2, 1.2, w, d)
    raw = (public(code, w, d, b['h']) + slope).simplify(1e-6).to_mesh64()
    return np.array(raw.vert_properties[:, :3]), np.array(raw.tri_verts, dtype=int)


def _check(code, mesh, outline=None):
    import trimesh
    import shapely as sh

    vertices, faces = mesh
    obj = trimesh.Trimesh(vertices, faces, process=False)
    assert obj.is_volume and obj.euler_number == 2 and obj.is_winding_consistent, code
    assert obj.nondegenerate_faces().all() and obj.unique_faces().all(), code
    assert np.allclose(obj.bounds[0], 0, atol=1e-8), code
    bottom = obj.triangles[:, :, 2].max(axis=1) < 1e-8
    assert bottom.any() and (obj.face_normals[bottom, 2] < -.99999).all(), code
    # 河岸件上部只能收进；示范楼允许不超过 45° 的逐层外扩。
    limit = -2**-.5 if code in DEMO else 0
    assert obj.face_normals[~bottom, 2].min() >= limit - 1e-6, code
    if outline is not None:
        floor = sh.union_all(sh.polygons(obj.triangles[bottom, :, :2]))
        expected = sh.Polygon(outline - outline.min(axis=0))
        assert expected.is_valid and floor.symmetric_difference(expected).area < 1e-8, code
        assert floor.boundary.hausdorff_distance(expected.boundary) < 1e-8, code


def generate(folder, features):
    """在独立目录生成可直接打包的文件，返回盘数、件数和河岸实体体积统计。"""
    import plates
    from plan import savecsv
    from solids import PRINT, geometry

    meshes, labels, poses = {}, {}, {}
    for code in BRIDGES + DEMO:
        b = PRINT[code]
        meshes[code] = geometry(code, 1) if code in BRIDGES else _building(code)
        labels[code] = 'Footbridge' if code in BRIDGES else b['model']
        poses[code] = (b['x'], b['y'], 0, degrees(b['a']))
        _check(code, meshes[code])
    labels['P8'] = 'P8_Slope'

    river = list(BRIDGES)
    sample = ['T3W']
    stones = {}
    first = {}
    for item in sorted(features, key=lambda f: str(f['id'])):
        code, kind = str(item['id']), item['kind']
        if not code.strip() or code in meshes:
            raise ValueError(f"空白或重复的件号 {code!r}")
        points = np.asarray(item['points'], dtype=float)
        model = local_mesh(item)
        _check(code, model, points if kind == 'stone' else None)
        meshes[code] = _bed_mesh(*model)
        if kind == 'stone':
            # 只合并网格一致的模板。文件名与外部件号分离，件号保留在 3MF 和 CSV。
            key = (model[0].round(8).tobytes(), model[1].tobytes())
            labels[code] = stones.setdefault(key, f'Stone_{len(stones)+1:03d}')
        else:
            labels[code] = 'Seat'
        center = (points.min(axis=0) + points.max(axis=0)) / 2
        turn = 180 if kind == 'seat' and item.get('flip') else 0
        poses[code] = (*center, turn, 0)
        river.append(code)
        first.setdefault(kind, code)
    sample.extend(first[kind] for kind in ('seat', 'stone') if kind in first)

    stls, plates_dir = folder/'STL', folder/'3MF'
    for directory in (stls, plates_dir):
        directory.mkdir(parents=True, exist_ok=True)
    masters = {}
    for code in river + list(DEMO):
        masters.setdefault(labels[code], []).append(code)
    counts = []
    volume = 0.
    for name, ids in sorted(masters.items()):
        template = _bed_mesh(*bench()) if name == 'Seat' else meshes[ids[0]]
        part_volume = float(plates.stl(stls/(name+'.stl'), *template))
        demo = ids[0] in DEMO
        if not demo:
            volume += part_volume * len(ids)
        counts.append([name+'.stl', 0 if demo else len(ids), len(ids) if demo else 0, ' '.join(ids)])
    savecsv(folder/'模板数量.csv', ['STL', '河岸正式件数', '可选示范件数', '件号（不计试印）'], counts)

    def layouts(ids):
        sizes = {i: np.ptp(meshes[i][0][:, :2], axis=0) for i in ids}
        return list(plates.layouts(sizes, BED))

    test_plate, = layouts(sample)
    demo_plate, = layouts(DEMO)
    full = layouts(river)
    assert sorted(i for spots in full for i in spots) == sorted(river)
    batches = [('00_Test_Only', test_plate, '试印重复件')]
    batches.extend((f'{n:02d}_River', spots, '河岸正式件') for n, spots in enumerate(full, 1))
    batches.append(('99_Demo_Only', demo_plate, '可选示范（主盘已有）'))
    rows = []
    for name, spots, use in batches:
        filename = name+'.3mf'
        plates.write_plate(plates_dir/filename, spots, meshes, labels, BED)
        for code, (x, y, w, d) in spots.items():
            h = meshes[code][0][:, 2].max()
            rows.append([filename, code, labels[code]+'.stl', use,
                         *[round(float(q), 5) for q in (x, y, w, d, h, *poses[code])]])
    savecsv(folder/'排盘位置.csv',
            ['3MF', '件号', 'STL', '用途', '床左下Xmm', '床左下Ymm', '宽mm', '深mm', '高mm',
             '图上中心Xmm', '图上中心Ymm', 'STL转至本盘逆时针°', '本盘转至纸样逆时针°'], rows)

    (folder/'先读我.txt').write_text(f"""Silverville 学校打印 · 1∶1200 · 毫米
先选 3MF/00_Test_Only.3mf 试印 {'、'.join(sample)}。这 {len(sample)} 件均在河岸盘内，采用样件后请按件号扣除。
正式河岸共 {len(full)} 盘，选全部 *_River.3mf，共 {len(river)} 件，含 T3W、T3E 两座步行木桥。主盘 07_Bridges 已含这两件。
99_Demo_Only.3mf 可选，含独栋 D001、联排 L01、公寓 A01、凉亭 P8、微型核电 E3。主盘已有对应件，仅此版 P8 檐下加斜面。
只补个别件时才用 STL，数量见模板数量.csv。整盘按件号查看排盘位置.csv，自动重排会改变床上坐标。
图上坐标从左上向右、向下量至包围盒中心。床上坐标从左下向右、向上量至零件左下角。已转换方向，无需镜像。
3MF 已含长椅转向。从 STL 补件时按“STL转至本盘逆时针°”旋转。粘贴时从上方看，按最后一列角度旋转对齐纸样。
按 {BED} × {BED} mm 可用床面排版，边距 5 mm，件间约 4 mm。原大载入，底面朝下，先核对木桥 17 × 4.8 × 1.8 mm。
可从 0.4 mm 喷嘴、0.2 mm 层高、两道外墙、关闭支撑开始预览。核对首层、细栏、裙边及机器可用范围后再切片。
河岸正式件的封闭实体体积约 {volume/1000:.3f} cm³。耗材和工时以本机切片为准。仅做数字检查，未实机试印，不含 G-code。
""", encoding='utf-8-sig')
    return dict(stl=len(masters), plates=len(batches), river_plates=len(full),
                river_parts=len(river), test_parts=len(sample), demo_parts=len(DEMO),
                river_cm3=volume/1000)
