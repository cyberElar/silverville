"""SILVER STUDIO · 雨棚下的扇形廊灯与窗下银饰，使用 Frontage 局部米制坐标。"""

import math as _m


_RAIL_Y = -1.28
_SLOPE = .46 / 1.42  # Frontage.build 的黄铜撑杆从 (-.14, 2.22) 到 (-1.56, 2.68)
_RAIL_Z = 2.22 + (-_RAIL_Y - .14) * _SLOPE
_CLAMP_HALF = .0355
_PITCH = _m.pi / 12


def _plate(k, outline, delta, mat, tier, *, fan=False):
    """从 delta 的正端看轮廓为逆时针。扇壳从轴心 0 分片封口。"""
    n = len(outline)
    points = outline + [(x + delta[0], y + delta[1], z + delta[2])
                        for x, y, z in outline]
    faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    caps = [(0, i, i + 1) for i in range(1, n - 1)] if fan else [tuple(range(n))]
    for face in caps:
        faces.append(face[::-1])
        faces.append(tuple(i + n for i in face))
    k.mesh(points, faces, mat, tier=tier)


def _clamp(k, x, side):
    # 斜孔随撑杆走向，内径 40 mm。朝跨内的平面承接横梁，外侧留拆装空间。
    c = 1 / _m.hypot(1, _SLOPE)
    s = _SLOPE * c

    def point(u, v, t):
        return x + u, _RAIL_Y + v*s - t*c, _RAIL_Z + v*c + t*s

    vertices = []
    faces = []
    # 让孔壁与半径 20 mm 的包络圆相切，容纳原八棱杆任意转角。
    bore = .020 / _m.cos(_m.pi / 16)
    for i in range(16):
        a = i * _m.tau / 16
        u, v = _m.cos(a), _m.sin(a)
        outer = _CLAMP_HALF / max(abs(u), abs(v))
        for t, r in ((-.032, outer), (.032, outer), (.032, bore), (-.032, bore)):
            vertices.append(point(r*u, r*v, t))
        for j in range(4):
            b, d = 4*i, 4*((i + 1) % 16)
            f = (j + 1) % 4
            faces.append((b+j, d+j, d+f, b+f))
    k.mesh(vertices, faces, 'zinc', tier=0)
    for t, v in ((-.016, -.026), (.016, .026)):
        k.cyl(*point(side*(_CLAMP_HALF+.0035), v, t), .008, .007, 'brass', n=12, axis='X', tier=2)
        k.cyl(*point(side*(_CLAMP_HALF+.0115), v, t), .0065, .009, 'iron', n=6, axis='X', tier=2)


def _bracket(k, x):
    # 两片折臂将灯壳吊在横梁内侧。最上缘低于该处斜篷，检修螺母向下。
    y, z = _RAIL_Y, _RAIL_Z
    k.box(x, y, z+.028, .092, .036, .022, 'brass', bevel=.003, tier=0)
    # 沿 Y-Z 剖面逐段放样，折角处共用截面，避免内部封面。
    sections = [(y-.014, z+.039, y+.014, z+.039),
                (y-.014, 2.716, y+.014, 2.690),
                (-.966, 2.716, -.966, 2.690)]
    vertices = []
    for ya, za, yb, zb in sections:
        vertices.extend([(x-.021, ya, za), (x+.021, ya, za),
                         (x+.021, yb, zb), (x-.021, yb, zb)])
    faces = [(3, 2, 1, 0), (8, 9, 10, 11)]
    for base in (0, 4):
        for i in range(4):
            a, b = base+i, base+(i+1) % 4
            faces.append((a, b, b+4, a+4))
    k.mesh(vertices, faces, 'iron', tier=0)
    for u in (x-.032, x+.032):
        k.cyl(u, y, z-.021, .011, .008, 'steel', n=12, tier=2)
        k.cyl(u, y, z-.030, .008, .010, 'brass', n=6, tier=2)
    for v in (-1.107, -1.008):
        k.cyl(x, v, 2.720, .013, .008, 'zinc', n=12, tier=2)
        k.cyl(x, v, 2.729, .009, .010, 'steel', n=6, tier=2)


def _petal(angle, inner, outer, tip, half_width):
    # 两个方向共用一副裁片。沿半径放宽，末端收尖。
    return [(r*_m.sin(angle+a), r*_m.cos(angle+a)) for r, a in (
        (inner, -half_width), (outer, -half_width), (tip, 0),
        (outer, half_width), (inner, half_width))]


def _lantern(k, x, half):
    y, z = _RAIL_Y, _RAIL_Z
    k.box(x, y, z, 2*(half-_CLAMP_HALF), .042, .034, 'iron', bevel=.003, tier=0)
    for side in (-1, 1):
        _clamp(k, x + side*half, side)
        _bracket(k, x + side*.165)

    # 扇面朝街，背壳上平面承托在折臂下。下照光藏在放射状挡光肋之间。
    pivot = -.74
    shell = [(x, pivot, 2.660)]
    for i in range(-9, 10):
        a = i * _PITCH / 2
        r = .450 if i % 2 else .490
        shell.append((x+r*_m.sin(a), pivot-r*_m.cos(a), 2.660))
    _plate(k, shell, (0, 0, .030), 'steel', 0, fan=True)
    for i in range(-4, 5):
        a = i * _PITCH
        petal = _petal(a, .150, .415, .455, .068)
        lit = i % 2 == 0
        _plate(k, [(x+u, pivot-v, 2.643) for u, v in petal],
               (0, 0, .017), 'light' if lit else 'patina', 0 if lit else 1)
        # 各片可从下方卸下，压头在窄端的无光区。
        k.cyl(x+.132*_m.sin(a), pivot-.132*_m.cos(a), 2.655,
              .007, .010, 'brass', n=8, tier=2)
    for i in range(-5, 5):
        a = (i+.5) * _PITCH
        k.box(x+.274*_m.sin(a), pivot-.274*_m.cos(a), 2.636,
              .016, .330, .048, 'brass', rz=a)
    # 轴心上下夹盘，较宽的下盘托住扇根，逐级收进到乳白灯珠。
    back = [shell[0]]
    for i in range(16):
        a = (4.5+i) * _PITCH
        back.append((x+.077*_m.sin(a), pivot-.077*_m.cos(a), 2.660))
    _plate(k, back, (0, 0, .030), 'iron', 0, fan=True)
    k.cyl(x, pivot, 2.648, .096, .024, 'brass', n=32, tier=0)
    k.cyl(x, pivot, 2.618, .052, .036, 'light', n=24, top=.077, tier=0)
    k.cyl(x, pivot, 2.699, .091, .018, 'zinc', n=24)


def _relief(k, x):
    # 原酒红裙板前表面 y=-.124，黄铜窗台下沿 z=.397。保留底色作负形。
    y, z = -.124, .153
    for i in range(-4, 5):
        a = i * _PITCH
        shape = _petal(a, .073, .133, .154, .105)
        _plate(k, [(x+u, y, z+v) for u, v in shape[::-1]],
               (0, -.018, 0), 'steel' if i % 2 == 0 else 'patina', 1)
        k.cyl(x+.113*_m.sin(a), y-.022, z+.113*_m.cos(a),
              .007, .008, 'brass', n=10, axis='Y', tier=2)
    k.cyl(x, y-.010, z, .062, .020, 'brass', n=32, axis='Y')
    k.cyl(x, y-.030, z, .039, .020, 'steel', n=24, axis='Y', top=.049)
    k.cyl(x, y-.045, z, .016, .010, 'brass', n=8, axis='Y', tier=2)

    # 银色水纹的斜切端向扇心收拢。各道独立铆接，不越过两边花盆。
    for side in (-1, 1):
        for row, (start, end) in enumerate(((.107, .482), (.164, .612), (.197, .742))):
            h = .121 + row*.043
            wave = [(start, h-.009), (end-.049, h-.009),
                    (end, h+.009), (start+.026, h+.009)]
            _plate(k, [(x+side*u, y, v) for u, v in wave[::side]],
                   (0, -.016, 0), 'steel' if row != 1 else 'brass', 1)
            for u in (start+.046, end-.068):
                k.cyl(x+side*u, y-.020, h, .0065, .008, 'iron', n=8, axis='Y', tier=2)


def build(k):
    gap = (k.lot['w'] - .85) / 5
    for bay in (-2, -1, 1, 2):
        _lantern(k, bay*gap, (gap-.25)/2)
        _relief(k, bay*gap)
