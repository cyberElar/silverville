"""E3 双拱壳。坐标沿用 industry 父组，局部南向为 -Y。"""

import math as _m


_EAVE = 8.95
_PITCH = _m.pi / 12


def _lerp(a, b, t):
    return tuple(x + t * (y - x) for x, y in zip(a, b))


def _foot(a, b):
    """原折线与檐带顶面的交点。"""
    return _lerp(a, b, (_EAVE - a[2]) / (b[2] - a[2]))


def _crown(k, x, y, ridge, slope, cap):
    # 原顶盖底圈为十二边形。裙边跨过屋脊，两坡下口随屋面折下。
    lower, upper = [], []
    for i in range(12):
        u, v = _m.cos(i * 2 * _PITCH), _m.sin(i * 2 * _PITCH)
        lower.append((x + 1.48 * u, y + 1.48 * v, ridge - slope * abs(1.48 * v) - .012))
        upper.append((x + 1.23 * u, y + 1.23 * v, cap + .012))
    faces = [tuple(range(12, 24))]
    for i in range(12):
        j = (i + 1) % 12
        faces.extend([(i, j, j + 12), (i, j + 12, i + 12), (24, j, i)])
        k.beam(lower[i], lower[j], .048, 'patina', tier=1)
        k.beam(lower[i], upper[i], .031, 'brass', tier=1)
    k.mesh(lower + upper + [(x, y, ridge - .012)], faces, '#265e55', tier=0)


def _roof(k, x, y, r):
    # blocks.js 的球为零级正二十面体。A 是屋脊端，B 是南北折点，
    # C 是赤道顶点，D 位于 B 下方。只取高于原檐带的棱和面。
    phi = (1 + _m.sqrt(5)) / 2
    a = r / _m.hypot(1, phi)
    b = phi * a
    ridge = 8.2 + .68 * b
    _crown(k, x, y, ridge, .68 * (b - a) / b, 8.02 + .68 * r)

    def fold(p, q):
        k.beam(p, q, .067, '#b2cca4', n=10, tier=0)
        # 折边两端的短压箍，避开交汇处的盖片。
        for t in (.10, .90):
            k.beam(_lerp(p, q, t - .014), _lerp(p, q, t + .014),
                   .082, 'patina', n=10, tier=2)

    def seam(p, q):
        k.beam(p, q, .032, '#8ebe88', tier=1)

    def boss(p):
        k.cyl(*p, .155, .15, 'patina', n=8, top=.11, tier=1)
        k.cyl(p[0], p[1], p[2] + .094, .055, .038, 'brass', n=6, tier=2)

    for sx in (-1, 1):
        A = (x + sx * a, y, ridge)
        boss(A)
        fold((x + sx * 1.48, y, ridge), A)
        for sy in (-1, 1):
            B = (x, y + sy * b, 8.2 + .68 * a)
            C = (x + sx * b, y + sy * a, 8.2)
            D = (x, y + sy * b, 8.2 - .68 * a)
            ac, bc, bd = _foot(A, C), _foot(B, C), _foot(B, D)
            fold(A, B)
            fold(A, ac)
            fold(B, bc)
            if sx == 1:
                boss(B)
                fold(B, bd)
            # 分面收边沿真实截线走，不在外缘再套一圈圆环。
            if sy == 1:
                k.beam(ac, (ac[0], 2 * y - ac[1], _EAVE), .057, 'patina', tier=1)
                seam(A, (ac[0], y, _EAVE))
            k.beam(ac, bc, .057, 'patina', tier=1)
            k.beam(bc, bd, .057, 'patina', tier=1)
            for t in (.43, .63, .82):
                seam((x + sx * a * t, y, ridge), _lerp(B, A, t))
            for t in (.2, .4, .6, .8):
                seam(_lerp(A, B, t), _lerp(ac, bc, t))
            for t in (.25, .50, .75):
                seam(_lerp(B, bc, t), _lerp(bd, bc, t))
            seam(_lerp(A, ac, .50), (ac[0], (y + ac[1]) / 2, _EAVE))


def _slab(k, corners, bottom, top, mat, tier):
    # 两侧平台互为镜像，先统一俯视绕序。
    p, q, s = corners[:3]
    if (q[0] - p[0]) * (s[1] - p[1]) < (s[0] - p[0]) * (q[1] - p[1]):
        corners = corners[::-1]
    vertices = [(x, y, h) for h in (bottom, top) for x, y in corners]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
    for i in range(4):
        j = (i + 1) % 4
        faces.append((i, j, j + 4, i + 4))
    k.mesh(vertices, faces, mat, tier=tier)


def _gallery(k, x, y, r, side):
    # 以原 24 边形的一个面为一格，按弦插值，避免弧形甲板穿过檐口。
    def point(t, offset, z):
        i = int(t)
        u, v = _lerp([_m.sin(i * _PITCH), -_m.cos(i * _PITCH)],
                     [_m.sin((i + 1) * _PITCH), -_m.cos((i + 1) * _PITCH)], t - i)
        return x + side * (r + offset) * u, y + (r + offset) * v, z

    for start, end in ((.36, 1), (1, 2), (2, 3)):
        def panel(inner, outer, bottom, top, mat, tier):
            corners = [point(t, d, 0)[:2] for t, d in (
                (start + .002, inner), (start + .002, outer),
                (end - .002, outer), (end - .002, inner))]
            _slab(k, corners, bottom, top, mat, tier)

        panel(.23, 1.20, 8.86, _EAVE, 'zinc', 0)
        panel(1.20, 1.24, 8.78, 9.085, '#235a54', 0)
        panel(1.24, 1.26, 9.03, 9.068, 'brass', 2)

    # 斜托的端座与原上腰带面平行，螺帽沿端座切线排布。
    for t in (.46, 1.10, 1.90, 2.90):
        cx, cy, _ = point(t, .15, 7.75)
        angle = side * (int(t) + .5) * _PITCH
        u, v = _m.cos(angle), _m.sin(angle)

        def seat(out, dx=0):
            return cx + out * v + dx * u, cy - out * u + dx * v, 7.75

        k.beam(seat(0), seat(.085), .17, 'iron', n=12, tier=0)
        k.beam(seat(.07), point(t, 1.09, 8.81), .077, 'steel', tier=0)
        k.beam(point(t, .16, 8.79), point(t, 1.205, 8.79), .078, 'iron', tier=0)
        for dx in (-.116, .116):
            k.beam(seat(.085, dx), seat(.122, dx), .029, 'brass', n=6, tier=2)

    # 梯子在正南，栏杆于梯口断开，仅在平台远端折回。
    run = [(t, 1.07) for t in (.42, 1, 1.5, 2, 2.5, 2.94)] + [(2.94, .36)]
    for t, offset in run:
        px, py, _ = point(t, offset, 0)
        k.cyl(px, py, 8.971, .106, .042, 'iron', n=12, tier=0)
        k.cyl(px, py, 9.517, .038, 1.05, 'steel', n=10, tier=0)
        k.cyl(px, py, 9.04, .052, .096, 'patina', n=10, tier=2)
        for dx in (-.075, .075):
            k.cyl(px + dx, py, 9.004, .018, .024, 'brass', n=6, tier=2)
    for a, b in zip(run, run[1:]):
        k.beam(point(*a, 10.04), point(*b, 10.04), .045, 'steel', n=10, tier=0)
        k.beam(point(*a, 9.49), point(*b, 9.49), .026, 'iron', tier=1)


def _plaque(k, x, y, r, side):
    # 取梯侧第三个壁面中线，牌面宽度小于小罐单面净宽。
    angle = side * 2.5 * _PITCH
    u, v = _m.cos(angle), _m.sin(angle)
    wall = r * _m.cos(_PITCH / 2)

    def at(dx, out, dz):
        return x + u * dx + v * (wall + out), y + v * dx - u * (wall + out), 5.44 + dz

    def plate(dx, out, dz, w, d, h, mat, tier, bevel=0):
        k.box(*at(dx, out, dz), w, d, h, mat, rz=angle, bevel=bevel, tier=tier)

    for dx in (-.68, .68):
        plate(dx, .041, 0, .09, .082, .83, 'iron', 0)
    plate(0, .112, 0, 1.72, .06, 1.04, '#164b47', 0, .011)
    plate(0, .139, .542, 1.78, .278, .044, 'brass', 1, .007)
    for dx in (-.68, .68):
        for dz in (-.36, .36):
            k.beam(at(dx, .142, dz), at(dx, .17, dz), .028, 'steel', n=6, tier=2)

    # 镂断笔画的 E3 和双折叶浮雕，无字体或贴图依赖。
    for cx, direction in ((-.398, -1), (.044, 1)):
        for dz in (-.25, 0, .25):
            plate(cx, .164, dz, .342, .044, .078, 'porcelain', 1, .006)
        for dz in (-.125, .125):
            plate(cx + direction * .132, .164, dz, .078, .044, .154, 'porcelain', 1, .006)
    for outline, finish in (
        ([(.33, -.21), (.29, .064), (.59, .30), (.60, .037)], 'brass'),
        ([(.36, -.26), (.59, -.087), (.55, -.26), (.44, -.31)], '#82bf92'),
    ):
        base = [at(dx, .141, dz) for dx, dz in reversed(outline)]
        tip = at(sum(p[0] for p in outline) / 4, .227, sum(p[1] for p in outline) / 4)
        faces = [(3, 2, 1, 0)] + [(i, (i + 1) % 4, 4) for i in range(4)]
        k.mesh(base + [tip], faces, finish, tier=1)


def build(k):
    for x, y, r, side in ((-29, 18.5, 8.6, -1), (-9, 16, 7.6, 1)):
        _roof(k, x, y, r)
        for wing in (-1, 1):
            _gallery(k, x, y, r, wing)
        _plaque(k, x, y, r, side)
