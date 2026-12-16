"""首期公园单件，单位 mm。左上为 XY 原点，Y 向下，Z 向上。"""
import manifold3d as m
import numpy as np


def _mesh(parts):
    solid = m.Manifold.batch_boolean(parts, m.OpType.Add)
    if solid.status() != m.Error.NoError or solid.volume() <= 0 or len(solid.decompose()) != 1:
        raise ValueError("公园构件必须为一个封闭实体")
    raw = solid.to_mesh64()
    return np.array(raw.vert_properties[:, :3]), np.array(raw.tri_verts, dtype=int)


def footbridge():
    """沿 X 贯通的步行桥。栏顶浅倒角分节，净宽全程 3.2。"""
    deck = m.Manifold.cube((17, 4.8, .8))
    # 在 XZ 平面画整条实栏，四段各降低一层，保留两端及中间的柱帽。
    profile = [(0, .8), (17, .8), (17, 1.8)]
    for x in (14.5, 10.5, 6.5, 2.5):
        profile.extend([(x+1.4, 1.8), (x+1.1, 1.6), (x-1.1, 1.6), (x-1.4, 1.8)])
    profile.append((0, 1.8))
    rail = m.CrossSection(profile).extrude(.8).rotate((90, 0, 0))
    return _mesh([deck, rail.translate((0, .8, 0)), rail.translate((0, 4.8, 0))])


def bench():
    """切角平台、实心座面与两端扶手。椅背靠小 Y，正面朝大 Y。"""
    platform = m.CrossSection([
        (.4, 0), (6, 0), (6.4, .4), (6.4, 3), (6, 3.4), (.4, 3.4), (0, 3), (0, .4)
    ]).extrude(.6)
    seat = m.Manifold.cube((5.6, 2.2, .4)).translate((.4, .4, .6))
    back = m.Manifold.cube((5.6, .8, .6)).translate((.4, .4, 1))
    arms = [m.Manifold.cube((.8, 1.2, .2)).translate((x, 1.2, 1)) for x in (.4, 5.2)]
    return _mesh([platform, seat, back, *arms])


def _windows(points):
    # 按边长加权估计岸线主轴，避免弯道内外两边采样数不同引起偏转。
    edges = np.roll(points, -1, axis=0) - points
    lengths = np.linalg.norm(edges, axis=1)
    valid = lengths > 0
    moment = edges[valid].T @ (edges[valid] / lengths[valid, None])
    axis = np.linalg.eigh(moment)[1][:, -1]
    normal = np.array([-axis[1], axis[0]])
    u, v = points @ axis, points @ normal
    count = max(1, round(np.ptp(u) / 2.45))
    stations = np.linspace(u.min(), u.max(), count+1)
    # 相邻石块共用同一斜切方向，缝宽约 0.48。仅切上层，底板始终取原轮廓。
    across = np.array([v.min()-.1, v.max()+.1])
    cuts = []
    for i, station in enumerate(stations):
        tilt = (0, .16, -.11, .08, -.18)[i % 5] if 0 < i < count else 0
        along = station + tilt * (across - across.mean())
        cuts.append(np.outer(along, axis) + np.outer(across, normal))

    for left, right in zip(cuts, cuts[1:]):
        a, b = left + .24*axis
        c, d = right - .24*axis
        yield m.CrossSection([a, c, d, b])


def _stones(bank, points):
    inset = bank.offset(-.14)
    index = 0
    for window in _windows(points):
        for piece in (inset ^ window).decompose():
            # 收进后切角放回，去掉细尖。凸包在凹岸处也必须完全落在底板内。
            radius = (.32, .24, .38)[index % 3]
            stone = piece.offset(-radius).offset(radius, m.JoinType.Square).hull().simplify(.05)
            # 顶面收至 80% 后，仍能容纳直径 0.816 mm 的圆，留出两道线宽。
            if stone.offset(-.51).is_empty() or not (stone - bank).is_empty():
                continue
            center = stone.to_polygons()[0].mean(axis=0)
            height = (.6, .4, .6, .6, .4)[index % 5]
            rock = stone.translate(-center).extrude(height, scale_top=(.8, .8))
            yield rock.translate((*center, .6))
            index += 1


def riprap(points):
    """沿任意朝向的简单岸线多边形生成连体石排，保留输入的 XY 坐标。"""
    xy = np.asarray(points, dtype=float)
    if xy.ndim != 2 or xy.shape[1] != 2 or len(xy) < 3 or not np.isfinite(xy).all():
        raise ValueError("需要有限的二维岸线多边形顶点")
    x, y = xy.T
    if x @ np.roll(y, -1) < y @ np.roll(x, -1):
        xy = xy[::-1]
    bank = m.CrossSection(xy)
    if bank.is_empty():
        raise ValueError("护岸轮廓面积为零")
    stones = list(_stones(bank, xy))
    if not stones:
        raise ValueError("护岸过窄，无法容纳可打印的石块")
    # 默认单精度布尔合并会抹平近共线的岸线折点。
    base = bank.extrude(.6).with_precision(m.MIN_RELATIVE_PRECISION)
    return _mesh([base, *stones])
