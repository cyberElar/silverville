"""T2W/T2E/T5W/T5E 共用的可选打印引道，单位 mm。纸样仍可单独搭建。

装配坐标沿 X 从上层桥端到坡脚，Y 向北，Z 向上。打印时绕 X 转 +90°，
以南侧面贴床。复位 (u,v,w) -> (u + x0, w, h - v)，坡脚段 (x0,h)
为 (65,3.6)，其余为 (0,6.6)。西岸再绕竖轴转 180°，桥端中心对齐。
"""
import math

import numpy as np


FLAT, RUN, WIDTH, HEIGHT = 15., 110., 15., 6.6
END = FLAT + RUN
GRADE = HEIGHT / RUN
SPLIT = 65.
SOFFIT = 5.8
PAD_START, INSET = FLAT - 2., (WIDTH - 13.) / 2
TOE = .36  # 末 6 mm 保留一条挤出线，底面一直贴板到 X=125。
LANE = 2.75
MID = WIDTH / 2
DEPTH = .18

# 与纸样一样，箭头距展开条的两端各 31 mm。正 Y 半幅朝桥，负 Y 半幅离桥。
_cos = RUN / math.hypot(RUN, HEIGHT)
ARROWS = (FLAT + (31 - FLAT) * _cos, END - 31 * _cos)


def _stations():
    cuts = {0., PAD_START, FLAT, SPLIT, 110., 112., END - TOE / GRADE, END}
    for i in range(22):
        start = 1.5 + 4.8 * i
        cuts.update(round(start + k, 5) for k in (0., .3, 2.7, 3.))
    for x in ARROWS:
        for k in (.4, .7, 2., 2.3):
            cuts.update((x - k, x + k))
    return sorted(cuts)


def _profile(x):
    """从南到北的面层折线。浅槽两壁放坡，侧打时无需跨越整条沟。"""
    z = max(TOE, min(HEIGHT, (END - x) * GRADE))
    depth = DEPTH * min(1., max(0., (112 - x) / 2))
    phase = (x - 1.5) % 4.8
    dash = min(1., max(0., min(phase, 3 - phase) / .3)) if x < 106 else 0.
    offset = x - min(ARROWS, key=lambda c: abs(x - c))
    points = [(y, z) for y in (0., INSET, WIDTH - INSET, WIDTH)]

    def groove(y, half, amount):
        points.extend([(y - half, z), (y - half + .2, z - amount),
                       (y + half - .2, z - amount), (y + half, z)])

    groove(MID, .4, depth)
    for sign in (-1, 1):
        groove(MID + sign * LANE * 2, .3, depth)
        groove(MID + sign * LANE, .3, depth * dash)
        t = -sign * offset
        half = np.interp(t, [.4, .7, 2.3], [.32, .84, .25])
        amount = depth * min(1., max(0., (2.3 - abs(t)) / .3))
        for lane in (.5, 1.5):
            groove(MID + sign * LANE * lane, half, amount)
    return sorted(points)


def _mesh(start, end):
    # 顶面、板底、横垫和楔体共边，分件仅在切口加端面，不叠放封闭实体。
    indices, faces = {}, []

    def vertex(x, y, z):
        return indices.setdefault((x, y, z), len(indices))

    def quad(a, b, c, d):
        faces.extend([(a, b, c), (a, c, d)])

    def wall(low, high):
        for j in range(len(low) - 1):
            quad(low[j], high[j], high[j+1], low[j+1])

    cuts = [x for x in _stations() if start <= x <= end]
    profiles = {x: _profile(x) for x in cuts}

    def row(x, level=None, pad=False):
        section = profiles[x][1:-1] if pad else profiles[x]
        if level == SOFFIT and x > PAD_START:
            section = section[:2] + section[-2:]  # 横垫内部没有板底
        return [vertex(x, y, z if level is None else level) for y, z in section]

    wall(row(start, SOFFIT if start == 0 else 0.), row(start))
    wall(row(end), row(end, 0.))
    for x, u in zip(cuts, cuts[1:]):
        a, b = row(x), row(u)
        wall(a, b)
        z = SOFFIT if u <= FLAT else 0.
        c, d = row(x, z), row(u, z)
        if PAD_START <= x < FLAT:
            # 两边各留 1 mm 挑边，中间 13 mm 的底面下移至板面。
            p, q = row(x, 0., pad=True), row(u, 0., pad=True)
            wall(d[:2], c[:2])
            wall(d[-2:], c[-2:])
            wall(q, p)
            quad(p[0], q[0], d[1], c[1])
            quad(p[-1], c[-2], d[-2], q[-1])
            if x == PAD_START:
                wall(p, c[1:-1])
            if u == FLAT:
                ground = row(u, 0.)
                wall(ground[:2], d[:2])
                wall(ground[-2:], d[-2:])
        else:
            wall(d, c)
        for j in (0, -1):
            edge = [d[j], b[j], a[j]]
            if x == FLAT:
                edge.append(vertex(x, 0. if j == 0 else WIDTH, SOFFIT))
            edge.append(c[j])
            for k in range(1, len(edge) - 1):
                tri = (edge[0], edge[k], edge[k+1])
                faces.append(tri if j == 0 else tri[::-1])

    return np.array(list(indices), dtype=float), np.array(faces, dtype=np.int32)


def assembled() -> tuple[np.ndarray, np.ndarray]:
    """返回一条装配姿态的完整引道，桥端中心为 (0, 7.5, 6.6)。"""
    return _mesh(0., END)


def geometry(split=False) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """返回侧躺、各自归零的打印件。小床分件沿 X=65 的平端面对接。"""
    parts = [('RampHead', 0., SPLIT), ('RampFoot', SPLIT, END)] if split else [
        ('Ramp125', 0., END)]
    result = {}
    for name, start, end in parts:
        vertices, faces = _mesh(start, end)
        x, y, z = vertices.T
        result[name] = np.column_stack((x - start, z.max() - z, y)), faces
    return result
