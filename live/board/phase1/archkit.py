"""T2 北桥可选双拱。用 phase1 的依赖运行 archkit.py --out <独立目录>。

打印坐标 (X, Y, Z) = (向东, 向上, 片厚)，单位 mm。预览按整桥装配坐标输出。
与 bridgeprint 共用毫米制 3MF 写入和回读，不读取成品或中间模型。
"""
from pathlib import Path

import manifold3d as m
import numpy as np
import shapely as sh
import trimesh

import plan
import plates
from drawing import Book, INK, LINE, MUTE, RUST, SAND, TEAL, WASH, WHITE, fit


T2 = next(b for b in plan.BRIDGES if b['id'] == 'T2')
TRAY = '06_T2_Arches.3mf'
THICK = 1.2
RIB, HANGER = 2., 1.4
GAP, TIE = .8, 1.6
FOOT = T2['padSize'][0] - .4
# 图板 Y 向南。保留精细桥两座拱顶相反的偏移，取消向车道上空的内倾。
SIDES = [('T2_North_High', -1, 30.), ('T2_South_Low', 1, 22.)]


def _seats(side):
    """返回两脚中心相对上片西端和桥轴线的位置。"""
    seats = sorted((T2['w']/2+x, y) for x, y in T2['pads'] if side*y > 0)
    (a, y), (b, other) = seats
    assert (T2['w'], T2['d'], T2['h'], T2['lanesPerDeck']) == (78, 15, 6.6, 4)
    assert y == other and abs(y)+T2['padSize'][1]/2 == T2['d']/2
    assert 0 < FOOT/2 < min(a, T2['w']-b) and THICK < T2['padSize'][1]
    assert abs(y)-THICK/2 >= T2['lanesPerDeck']*T2['laneWidth']/2+T2['separator']
    return a, b, y


def _profile(side, height):
    """一根等宽拱肋、七根吊杆、下弦和两只脚合为同一平面轮廓。"""
    a, b, _ = _seats(side)
    span = b-a
    spring = GAP+TIE/2
    t = np.linspace(0, 1, 97)
    f = 4*t*(1-t)*(1+side*.43*(2*t-1))
    z = spring+(height-spring-RIB/2)*f/f.max()
    rib = sh.LineString(np.column_stack((span*t, z))).buffer(RIB/2, join_style='mitre')
    pieces = [rib, sh.box(0, GAP, span, GAP+TIE)]
    for x in (0, span):
        pieces.append(sh.box(x-FOOT/2, 0, x+FOOT/2, GAP+TIE+.4))
    for j in range(12, 96, 12):
        x = t[j]*span
        pieces.append(sh.box(x-HANGER/2, spring, x+HANGER/2, z[j]))
    shape = sh.union_all(pieces, grid_size=.0001)
    assert shape.is_valid and len(shape.interiors) == 8
    assert np.allclose(shape.bounds, [-FOOT/2, 0, span+FOOT/2, height], atol=.002)
    return sh.orient_polygons(shape)


def _contours(profile):
    for ring in [profile.exterior, *profile.interiors]:
        yield np.asarray(ring.coords)[:-1] + [FOOT/2, 0]


def _mesh(profile):
    section = m.CrossSection(list(_contours(profile)))
    raw = section.extrude(THICK).to_mesh64()
    return raw.vert_properties[:, :3].round(6), raw.tri_verts.astype(np.int32)


def _installed(vertices, side):
    # 与 bridgeprint 一致，图板横距转成北向 Y。绕 X 转 +90°，保留面绕序。
    a, _, offset = _seats(side)
    x, up, depth = vertices.T
    return np.column_stack((x+a-FOOT/2, T2['d']/2-offset+THICK/2-depth, up+T2['h']))


def preview():
    """返回可直接 JSON 序列化的 North 高拱、South 低拱，无文件读写。

    整桥西南底角为原点，X 向东、Y 向北、Z 向上，单位 mm。脚底 Z=6.6。
    直接加入场景即可。若挂在 bridgeview 的 upper 组下，局部 Z 需减去 5.8。
    """
    parts = []
    for _, side, height in SIDES:
        vertices, faces = _mesh(_profile(side, height))
        parts.append(dict(name='North' if side < 0 else 'South',
                          vertices=_installed(vertices, side).round(6).tolist(),
                          faces=faces.tolist()))
    return parts


def _print_part(path, profile, side):
    vertices, faces = _mesh(profile)
    # plates.stl 对普通小件要求零孔。这里单独回读带八个透孔的 STL。
    obj = trimesh.Trimesh(vertices, faces, process=False)
    path.write_bytes(obj.export(file_type='stl'))
    read = trimesh.load_mesh(path, process=True)
    assert read.is_volume and read.is_winding_consistent
    assert read.nondegenerate_faces().all() and read.unique_faces().all()
    assert read.euler_number == 2-2*len(profile.interiors)
    assert np.allclose(read.triangles, obj.triangles, atol=.00001, rtol=0)
    assert abs(read.volume-profile.area*THICK) < .002
    # 转回装配方向，量上片接触面。只有两脚可触面，且完全在实际墩顶投影内。
    a, b, offset = _seats(side)
    y = T2['d']/2-offset
    upright = m.Manifold(m.Mesh64(_installed(read.vertices, side),
                                  np.ascontiguousarray(read.faces, dtype=np.uint64)))
    assert upright.status() == m.Error.NoError and len(upright.decompose()) == 1
    assert abs(upright.bounding_box()[2]-T2['h']) < 1e-6
    feet = sorted(c.bounds() for c in upright.slice(T2['h']+.01).decompose())
    assert len(feet) == 2 and np.allclose(feet, [
        (x-FOOT/2, y-THICK/2, x+FOOT/2, y+THICK/2) for x in (a, b)
    ], atol=.00001, rtol=0)
    return vertices, faces


def _templates(p, profiles):
    p.section(48, '01   原大侧片   /   Trace or cut', '西在左，东在右    W to E    ·    各一片 / One each')
    for (name, side, height), x, title in zip(SIDES, (19, 113), (
            '北侧高拱   /   N · HIGH', '南侧低拱   /   S · LOW'), strict=True):
        a, b, _ = _seats(side)
        p.text(x, 57, title, 3.7, 'bold', TEAL)
        p.text(x+T2['w'], 57, f'H {height:g} mm', 3.35, 'num', MUTE, 'right')
        path = p.c.beginPath()
        for ring in _contours(profiles[name]):
            pts = ring*[1, -1] + [x+a-FOOT/2, 94]
            path.moveTo(*pts[0])
            for point in pts[1:]:
                path.lineTo(*point)
            path.close()
        p.paint(path, WASH, INK, .16)
        for u in (x+a, x+b):
            p.line([(u, 95.5), (u, 101)], RUST, .24)
        p.line([(x+a, 99), (x+b, 99)], RUST, .18)
        p.rect(x+T2['w']/2-9, 96, 18, 6, WHITE)
        p.text(x+T2['w']/2, 100.1, f'{b-a:g} mm', 3, 'num', RUST, 'center')
        p.text(x+a, 105.5, 'W', 3, 'num', MUTE, 'center')
        p.text(x+b, 105.5, 'E', 3, 'num', MUTE, 'center')


def _placement(p):
    p.section(119, '02   上片俯视   /   Top view', '原大定位，勿剪    Actual size · Do not cut')
    x, y = 19, 140
    w, d = T2['w'], T2['d']
    pw, pd, _ = T2['padSize']
    half = T2['laneWidth']*T2['lanesPerDeck']/2
    p.rect(x, y-d/2, w, d, WASH, INK, .2)
    p.rect(x, y-half, w, 2*half, WHITE, MUTE, .14)
    for v in (-half/2, 0, half/2):
        p.line([(x, y+v), (x+w, y+v)], MUTE, .15, [2, 1] if v else None)
    a, b, v = _seats(1)
    assert _seats(-1) == (a, b, -v) and w-b == a
    for side, label in [(-1, 'N   /   HIGH'), (1, 'S   /   LOW')]:
        p.text(x+w/2, y+side*12+1, label, 3, 'num', TEAL, 'center')
        for u in (a, b):
            p.rect(x+u-pw/2, y+side*v-pd/2, pw, pd, WHITE, INK, .13)
            p.rect(x+u-FOOT/2, y+side*v-THICK/2, FOOT, THICK, RUST)
    for u, label in [(x-4, 'W'), (x+w+4, 'E')]:
        p.text(u, y+1, label, 3.1, 'num', INK, 'center')
    p.rect(111, 126, 3.6, 1.8, RUST)
    p.text(117, 128, '四脚对准墩心   /   Center feet over pads', 3.45, 'bold', INK)
    p.text(111, 135, f'从桥端量 {a:g}，从长边向内量 {d/2-abs(v):g}。', 3.3, 'cn', INK)
    p.text(111, 140.5, f'{a:g} mm from each end, {d/2-abs(v):g} mm from each side.', 3.25, 'en', MUTE)
    p.text(111, 149, '高拱顶偏西，低拱顶偏东。保持竖直。', 3.3, 'cn', INK)
    p.text(111, 154.5, 'Stand upright. High peak west, low peak east.', 3.25, 'en', MUTE)


def _sheet(path, profiles):
    p = Book(path, 'T2 北桥可选双拱 / Optional arches')
    p.head('T2 北桥双拱    /    Optional arches',
           '适配 78 × 15 mm 上片。三种做法任选一种。   Choose one method for the upper deck only.',
           'BRIDGE WORKSHOP', '1∶1200    /    A4    /    100%    /    mm')
    _templates(p, profiles)
    _placement(p)
    p.section(169, '03   选一种做法   /   Choose one', '仅作展示，不承重    Display only')
    rows = [
        ('透明片', 'FILM', '描出拱、吊杆和底边，只剪外轮廓。脚部两侧贴小卡片加厚至约 1 mm。',
         'Trace all lines. Cut only the outline. Reinforce both faces of each foot with card to 1 mm.'),
        ('纸卡', 'CARD', '贴在薄卡上，先挖白窗，再沿外线剪下。可叠粘至约 1 mm 厚。',
         'Mount on card. Cut the white windows first, then the outline. Layer to about 1 mm.'),
        ('学校打印', '3D PRINT', f'选 {TRAY} 或两份 STL。平放免支撑，建议 0.4 mm 喷嘴、0.2 mm 层高。',
         f'Use {TRAY} or both STLs in mm. Print flat, no supports. 0.4 mm nozzle, 0.2 mm layers.'),
        ('安装', 'FIT', '先干拼，再在四脚底部点胶。两片只粘上片，避开车道，勿粘引道。',
         'Dry-fit, then dab glue under the four feet only. Keep all lanes and ramps clear.'),
    ]
    for j, (cn, en, text, translation) in enumerate(rows):
        y = 175+17*j
        p.line([(12, y), (198, y)], LINE, .22)
        p.text(12, y+6.5, cn, 3.5, 'bold', TEAL)
        p.text(12, y+12, en, 2.95, 'num', TEAL)
        fit(p, 42, y+6.5, text, 156, 3.35)
        fit(p, 42, y+12, translation, 156, 3.25, 'en', MUTE)
    p.rect(12, 247, 186, 26, SAND, r=1.3)
    p.text(16, 254, '保留活动端    /    Keep one end free', 3.9, 'bold', RUST)
    p.text(16, 261, '整桥只固定一岸，板缝不点胶。拆板前揭开引道胶带，托住桥面抬起活动端，勿提拱。', 3.3, 'cn', INK)
    fit(p, 16, 267, 'Fix one bank only. Keep the seam free of glue. Release ramp tape and lift by the deck.',
        178, 3.3, 'en', INK)
    p.foot('原大打印，先量尺。   Print at 100%, no scaling. Check 50 mm.', True)
    p.c.save()


def paper(dest):
    """单独绘制北桥拱肋，手作包无需先生成或读入打印网格。"""
    sheet = Path(dest)/'Silverville-T2-Arches.pdf'
    _sheet(sheet, {name: _profile(side, height) for name, side, height in SIDES})
    return sheet


def generate(dest):
    """在独立目录生成四个文件，返回可供打包的路径，拒绝覆盖同名文件。"""
    dest = Path(dest)
    tray = dest/TRAY
    sheet = dest/'Silverville-T2-Arches.pdf'
    stls = {name: dest/'Arch_STL'/(name+'.stl') for name, _, _ in SIDES}
    files = (tray, sheet, *stls.values())
    for path in files:
        if path.exists():
            raise FileExistsError(path)
    (dest/'Arch_STL').mkdir(parents=True, exist_ok=True)
    profiles, meshes, spots = {}, {}, {}
    y = 20
    for name, side, height in SIDES:
        profiles[name] = _profile(side, height)
        meshes[name] = _print_part(stls[name], profiles[name], side)
        w, h, _ = np.ptp(meshes[name][0], axis=0)
        spots[name] = ((100-w)/2, y, w, h)
        y += height+7
    plates.write_plate(tray, spots, meshes, {k: 'mm' for k in meshes}, 100)
    _sheet(sheet, profiles)
    return files


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    for file in generate(cli.parse_args().out):
        print(file)
