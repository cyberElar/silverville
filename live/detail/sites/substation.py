"""G1 · 原 utility 地块局部米制坐标。只增补 src/energy.js 的配电场。"""

from math import ceil


_PAD = .49
_TEAL = '#206963'
_AMBER = '#ffbd35'
_FRONT = -26.7
_ROOF = 5.1


def build(k):
    _fence(k)
    for x in (25.2, 34.8):
        _warning(k, x)
    for x in (24, 30, 36):
        _roof_vent(k, x)
        _cabinet(k, x)


def _fold(k, start, end, section, mat, tier=1, *, front=False):
    """逆时针凸截面沿 +X 拉伸。正面零件改用 XZ 截面，向 -Y 拉伸。"""
    if front:
        verts = [(u, -s, z) for s in (start, end) for u, z in section]
    else:
        verts = [(s, u, z) for s in (start, end) for u, z in section]
    n = len(section)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j+n, i+n))
    k.mesh(verts, faces, mat, tier=tier)


def _pickets(k, a, b, across, *, along_x):
    # 一片可拆的栅芯。每根扁钢独立封闭，净空透景，保留真实投影。
    count = ceil((b-a) / .16)
    vertices, faces = [], []
    for i in range(count):
        t = a + (b-a)*(i+.5)/count
        x, y, w, d = (t, across, .019, .029) if along_x else (across, t, .029, .019)
        base = len(vertices)
        vertices.extend((x+dx, y+dy, z) for z in (.71, 2.55)
                        for dx, dy in ((-w, -d), (w, -d), (w, d), (-w, d)))
        faces.extend(tuple(base+j for j in face) for face in (
            (3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
            (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))
    k.mesh(vertices, faces, 'zinc', tier=1)


def _fence(k):
    # 场坪 x=20..40, y=-29.55..8.45。门正对两台设备基础间 3.20 m 的横巷。
    left, right = 20.4, 39.6
    posts = set()

    def run(across, start, end, bays, along_x):
        step = (end-start)/bays
        for i in range(bays+1):
            t = start+i*step if i < bays else end
            posts.add((t, across) if along_x else (across, t))
            if i == bays:
                break
            mid = t+step/2
            for z in (.68, 2.58):
                if along_x:
                    k.box(mid, across, z, step-.116, .078, .088, 'iron', tier=0)
                else:
                    k.box(across, mid, z, .078, step-.116, .088, 'iron', tier=0)
            _pickets(k, t+.06, t+step-.06, across, along_x=along_x)

    for y in (-28.8, 8.0):
        run(y, left, right, 6, True)
    run(right, -28.8, 8.0, 12, False)
    run(left, -28.8, -11.05, 6, False)
    run(left, -7.85, 8.0, 5, False)
    for x, y in sorted(posts):
        k.box(x, y, .511, .28, .28, .042, 'zinc', tier=0)
        k.box(x, y, 1.592, .12, .12, 2.136, _TEAL, tier=0)
        k.box(x, y, 2.676, .16, .16, .044, 'steel', bevel=.008)
        for s in (-1, 1):
            k.cyl(x+s*.096, y+s*.096, .548, .021, .034, 'iron', n=6, tier=2)

    # 接至原检修道右边线 x=19.35。只铺草带的 650 mm 缺口，不占车道。
    _fold(k, 8.1, 10.8, [(19.35, .2), (20, .2), (20, _PAD), (19.35, .325)],
          'concrete', 0, front=True)
    for y, s in ((-11.05, 1), (-7.85, -1)):
        # 两扇门停在开启位置，铰轴内偏，门扇不扫过柱脚。
        v = y+s*.075
        for z in (.68, 2.58):
            k.box(21.34, v, z, 1.42, .092, .10, _TEAL, tier=0)
            k.box(20.505, y+s*.035, z, .12, .10, .06, 'iron')
            k.cyl(20.55, v, z, .057, .207, 'steel', n=12)
            k.box(20.606, v, z, .094, .066, .082, 'zinc')
        for x in (20.65, 22.03):
            k.box(x, v, 1.63, .08, .09, 2.025, _TEAL, tier=0)
        _pickets(k, 20.69, 21.99, v, along_x=True)
        k.bar((20.65, v+s*.047, .69), (22.03, v+s*.047, 2.57), .036, .062, 'steel')
        k.box(22.03, v-s*.054, 1.53, .068, .025, .28, _AMBER)
        for z in (1.43, 1.63):
            k.cyl(22.03, v-s*.088, z, .018, .052, 'iron', n=8, axis='Y', tier=2)
        k.cyl(22.03, v-s*.113, 1.53, .017, .226, 'iron', n=8, tier=2)


def _warning(k, x):
    # 临街两跨的搪瓷警示牌，背后横夹条跨接多根栅条。
    for z, width in ((1.43, .85), (1.84, .39)):
        k.box(x, -28.847, z, width, .04, .065, 'steel')
    for r, d, mat in ((.58, 28.865, 'iron'), (.50, 28.885, _AMBER)):
        _fold(k, d, d+.02, [(x-r, 1.67-r*.58), (x+r, 1.67-r*.58),
                             (x, 1.67+r*1.15)], mat, front=True)
    _fold(k, 28.905, 28.922, [(x-.145, 1.63), (x+.012, 1.63),
                               (x+.105, 1.975), (x-.015, 1.975)], 'iron', front=True)
    _fold(k, 28.905, 28.922, [(x-.09, 1.45), (x+.146, 1.71),
                               (x+.005, 1.71)], 'iron', front=True)
    for dx in (-.365, .365):
        k.cyl(x+dx, -28.912, 1.43, .017, .016, 'steel', n=6, axis='Y', tier=2)


def _roof_vent(k, x):
    # 原柜顶 4.95 × 4.30，双面排风帽四周留检修空间。
    y = -24.7
    k.box(x, y, _ROOF+.035, 3.04, 1.68, .07, 'zinc', tier=0)
    k.box(x, y, 5.26, 2.74, 1.40, .18, _TEAL, tier=0)
    k.box(x, y, 5.65, 2.54, .96, .60, 'rubber', tier=0)
    for s in (-1, 1):
        k.box(x+s*1.31, y, 5.65, .08, 1.38, .60, 'zinc', tier=0)
        for dy in (-.68, 0, .68):
            k.cyl(x+s*1.44, y+dy, 5.185, .029, .036, 'steel', n=6, tier=2)
        # 叶片外缘向下，后侧镜像后恢复截面绕序。
        for i in range(5):
            z = 5.37+i*.115
            section = [(y+s*u, z+h) for u, h in
                       ((.49, .087), (.68, 0), (.68, .026), (.49, .113))]
            _fold(k, x-1.27, x+1.27, section[::s], 'steel')
        k.box(x, y+s*.696, 5.65, .055, .05, .60, _TEAL)
        rail = [(y+s*u, z) for u, z in
                ((.49, 5.95), (.69, 5.95), (.69, 5.98), (.49, 6.02))]
        _fold(k, x-1.27, x+1.27, rail[::s], 'iron', tier=0)
        # 双坡帽盖压住端板，檐下折边挡雨。
        cap = [(y+s*u, z) for u, z in
               ((0, 6.118), (.86, 5.946), (.86, 5.99), (0, 6.162))]
        _fold(k, x-1.48, x+1.48, cap[::s], _TEAL, tier=0)
        k.box(x, y+s*.842, 5.912, 2.96, .036, .076, 'zinc')
        end = [(y-.84, 5.95), (y+.84, 5.95), (y, 6.118)]
        _fold(k, x+s*1.31-.04, x+s*1.31+.04, end, 'zinc', tier=0)
    k.box(x, y, 6.17, 3.0, .126, .038, 'steel', bevel=.006)


def _cabinet(k, x):
    # 保留正面原深色条窗 (z=3.11..3.79)，检修门与遮雨板分处窗下、窗上。
    y = _FRONT
    k.box(x, y-.028, 1.755, 2.86, .056, 2.39, 'iron', tier=0)
    for s in (-1, 1):
        mid = x+s*.69
        k.box(mid, y-.084, 1.755, 1.358, .056, 2.29, 'zinc', bevel=.01, tier=0)
        for z in (.875, 1.755, 2.635):
            k.box(x+s*1.372, y-.119, z, .115, .03, .15, 'iron')
            k.cyl(x+s*1.372, y-.154, z, .033, .19, 'steel', n=10)
            for dx in (-.044, .044):
                k.cyl(x+s*1.372+dx, y-.14, z, .009, .014, 'steel', n=6,
                      axis='Y', tier=2)
        # 下部进气百叶与屋顶排风配对，手柄留出手套握持间隙。
        k.box(mid, y-.128, 1.106, 1.04, .032, .65, 'iron')
        for i in range(6):
            z = .808+i*.099
            _fold(k, mid-.49, mid+.49, [(y-.224, z), (y-.144, z+.046),
                                          (y-.144, z+.07), (y-.224, z+.024)], 'steel')
        for z in (1.58, 1.89):
            k.cyl(x+s*.143, y-.17, z, .022, .12, 'iron', n=10, axis='Y')
        k.cyl(x+s*.143, y-.23, 1.735, .022, .35, 'steel', n=10)
        # 原柜侧面 x=±2.30，折边竖缝收于原屋檐下端 4.70。
        for dy in (.14, 1.38, 2.62, 3.86):
            k.box(x+s*2.324, y+dy, 2.61, .048, .075, 4.14, 'steel')
            for z in (.67, 2.61, 4.55):
                k.cyl(x+s*2.355, y+dy, z, .017, .018, 'iron', n=6,
                      axis='X', tier=2)
        k.box(x+s*1.53, y-.025, 4.04, .095, .05, .42, 'zinc')
        k.bar((x+s*1.53, y-.05, 3.89), (x+s*1.53, y-.402, 4.155),
              .066, .046, 'steel')
    _fold(k, x-1.74, x+1.74, [(y-.48, 4.14), (y, 4.236),
                               (y, 4.28), (y-.48, 4.184)], _TEAL, tier=0)
    k.box(x, y-.46, 4.111, 3.48, .04, .068, 'zinc')
