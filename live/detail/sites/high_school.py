"""S3 高中。沿用 civic.js 的 sports 局部坐标，操场在 -Y 一侧。"""

import math as _m


_ROOF = .36 + 3 * 4.1 + .86
_TOWER = _ROOF + 4.1
_BLUE = '#21526b'
_OCHRE = '#e69d39'


def _prism(k, loop, delta, mat, tier):
    """拉伸凸轮廓，沿 delta 的反方向看，首圈顶点逆时针排列。"""
    n = len(loop)
    points = loop + [tuple(a + b for a, b in zip(p, delta)) for p in loop]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(points, faces, mat, tier=tier)


def _rim(k, point, inner, outer, height, count, mat, tier):
    """空心圆框。point 将局部圆面与轴向映到设备坐标。"""
    vertices, faces = [], []
    for i in range(count):
        a = _m.tau * i / count
        for r, z in ((inner, 0), (outer, 0), (outer, height), (inner, height)):
            vertices.append(point(r * _m.cos(a), r * _m.sin(a), z))
        p, q = i * 4, (i + 1) % count * 4
        for j in range(4):
            t = (j + 1) % 4
            faces.append((p + j, q + j, q + t, p + t))
    k.mesh(vertices, faces, mat, tier=tier)


def _shades(k, nx, ny, rows):
    # 外法向 n 与沿墙方向 u 组成右手系。原立柱间距长边 5，端面 6。
    ux, uy = ny, -nx
    bays, span = (10, 50) if ny else (2, 12)
    stations = [span * (i / bays - .5) for i in range(bays + 1)]
    stations[0] += .52
    stations[-1] -= .52
    reach = rows * .38 + .18
    axis = 'Y' if ny else 'X'

    for level in range(1, 4):
        # 层间实墙外挑 .26，顶层檐口外挑 .55；固定点均高于窗顶。
        z = .36 + level * 4.1
        offset = .55 if level == 3 else .26
        x = -6 + nx * (25 + offset)
        y = 23 + ny * (6 + offset)

        def at(u, v, h):
            return x + ux*u + nx*v, y + uy*u + ny*v, z + h

        def block(u, v, h, w, d, height, mat):
            k.box(*at(u, v, h), w if ny else d, d if ny else w, height, mat, tier=0)

        # 首层中央四跨留给原陶土色雨棚，避免在柱间重复设檐。
        skip = ny == -1 and level == 1
        for i, u in enumerate(stations):
            if skip and 3 < i < 7:
                continue
            block(u, .03, .43, .29, .06, .68, 'zinc')
            block(u, (.06 + reach) / 2, .35, .12, reach - .06, .18, _BLUE)
            k.beam(at(u, .06, .65), at(u, reach - .15, .43), .031, 'steel', tier=1)
            for h in (.17, .68):
                k.cyl(*at(u + .085, .078, h), .033, .036, 'steel', n=6, axis=axis, tier=2)

        # 端头插接在悬臂内侧；前缘下压，排水方向朝外。
        for i, (a, b) in enumerate(zip(stations, stations[1:])):
            if skip and 3 <= i < 7:
                continue
            for j in range(rows):
                v = .14 + .38 * j
                profile = [(0, .38), (.30, .29), (.34, .31), (.34, .35),
                           (.05, .44), (0, .43)]
                loop = [at(a + .06, v + dv, h) for dv, h in profile]
                length = b - a - .12
                _prism(k, loop, (ux * length, uy * length, 0),
                       'patina' if j == rows - 1 else 'porcelain', 0)


def _entry(k):
    # portal(-6,-17,12,4.25) 的玻璃外表面 y=16.6，雨棚底 z=4.26。
    for side in (-1, 1):
        x = -6 + side * .39
        for z in (1.54, 2.28):
            k.cyl(x, 16.565, z, .084, .07, 'iron', axis='Y')
            k.cyl(x, 16.46, z, .035, .14, 'brass', axis='Y')
        k.cyl(x, 16.39, 1.91, .043, 1.05, 'brass')
        # 在门旁固定玻璃上加防撞标记，中央双扇保持通透。
        for i in range(5):
            k.cyl(-6 + side * (2.26 + .29*i), 16.588, 2.04,
                  .071, .024, 'porcelain', n=12, axis='Y', tier=2)
        for dx in (1.25, 4.16):
            lx = -6 + side*dx
            k.cyl(lx, 14.68, 4.205, .226, .11, _BLUE)
            k.cyl(lx, 14.68, 4.134, .175, .032, 'light', tier=2)

    # 雨棚正中嵌校徽，双页书的书脊朝下，日轮独立于书页。
    k.box(-6, 12.764, 4.61, 1.54, .072, .62, _BLUE, bevel=.013, tier=0)
    for s in (-1, 1):
        page = [(-6 + s*u, 12.728, z) for u, z in
                ((.023, 4.38), (.61, 4.50), (.61, 4.70), (.023, 4.56))]
        _prism(k, page if s > 0 else page[::-1], (0, -.037, 0), 'porcelain', 1)
    k.cyl(-6, 12.706, 4.735, .116, .044, _OCHRE, n=24, axis='Y')


def _dial_mark(k, z, a, start, end, width, y, depth, mat, tier):
    s, c = _m.sin(a), _m.cos(a)
    loop = [(25 + r*s + t*c, y, z + r*c - t*s) for r, t in
            ((start, -width/2), (start, width/2), (end, width/2), (end, -width/2))]
    _prism(k, loop, (0, -depth, 0), mat, tier)


def _clock(k):
    # 钟壳背面 y=18.32，两侧立柱与斜撑共用长条基座，留出背部检修位置。
    z = _TOWER + 2.52
    for x in (23.96, 26.04):
        k.box(x, 19.47, _TOWER + .135, .74, 3.14, .27, 'concrete', bevel=.04, tier=0)
        for y in (18.46, 20.61):
            k.box(x, y, _TOWER + .31, .52, .53, .08, 'zinc', tier=0)
            for dx in (-.19, .19):
                for dy in (-.19, .19):
                    k.cyl(x + dx, y + dy, _TOWER + .38, .035, .06, 'iron', n=6, tier=2)
        k.box(x, 18.46, _TOWER + 1.835, .24, .28, 2.97, _BLUE, tier=0)
        k.beam((x, 20.61, _TOWER + .35), (x, 18.56, z + .51), .092, 'zinc')
    k.box(25, 18.46, z + .18, 1.84, .18, .17, 'zinc')
    k.box(25, 18.61, z - .28, .87, .58, .68, 'iron', bevel=.055)
    k.box(25, 18.93, z - .28, .79, .06, .59, 'zinc', tier=2)

    k.cyl(25, 18.12, z, 1.94, .4, _BLUE, n=64, axis='Y', tier=0)
    k.cyl(25, 17.884, z, 1.784, .072, 'porcelain', n=64, axis='Y', tier=0)
    _rim(k, lambda u, v, h: (25 + u, 17.92 - h, z + v),
         1.79, 1.94, .195, 64, 'brass', 0)
    for i in range(60):
        a = _m.tau * i / 60
        hour = i % 5 == 0
        length = .32 if hour else .095
        _dial_mark(k, z, a, 1.705 - length, 1.705, .115 if hour else .034,
                   17.848, .036, _BLUE if hour else 'zinc', 1 if hour else 2)
    # 两针分层，静态表盘 10:08。
    for angle, length, width, y in ((304, 1.01, .145, 17.791), (48, 1.35, .088, 17.727)):
        _dial_mark(k, z, _m.radians(angle), -.18, length, width, y, .046, _BLUE, 0)
    k.cyl(25, 17.746, z, .135, .204, 'copper', n=24, axis='Y', tier=0)


def _fan(k, x, y, z):
    def local(u, v, h):
        return x + u, y + v, z + h

    k.cyl(x, y, z + .023, 1.025, .046, 'rubber', n=32, tier=0)
    _rim(k, local, 1.03, 1.11, .36, 32, 'zinc', 0)
    k.cyl(x, y, z + .16, .232, .228, 'steel', n=16)
    for i in range(7):
        a = i * _m.tau / 7
        c, s = _m.cos(a), _m.sin(a)
        # 带后掠角的斜桨叶，外缘与导风筒之间留间隙。
        blade = [local(r*c - t*s, r*s + t*c, .16 + t*.31)
                 for r, t in ((.205, -.064), (.865, -.28), (.94, .052), (.205, .082))]
        _prism(k, blade, (0, 0, .038), 'iron', 1)
    k.cyl(x, y, z + .385, .116, .05, 'zinc', tier=2)
    for i in range(8):
        a = i * _m.tau / 8
        c, s = _m.cos(a), _m.sin(a)
        k.beam(local(.105*c, .105*s, .376), local(1.07*c, 1.07*s, .376),
               .02, 'steel', tier=2)
        k.cyl(*local(1.07*c, 1.07*s, .39), .031, .06, 'iron', n=6, tier=2)
    for i in range(7):
        r = .215 + .124*i
        _rim(k, lambda u, v, h: local(u, v, .392 + h), r, r + .024, .024, 32, 'steel', 2)


def _plant(k):
    # 风冷机组。长向两根基础梁，两排隔振垫，开门侧朝 -Y。
    x, y, z = -20, 23, _ROOF
    for dy in (-1.05, 1.05):
        k.box(x, y + dy, z + .145, 6.8, .7, .29, 'concrete', bevel=.044, tier=0)
        for dx in (-2.67, 0, 2.67):
            k.box(x + dx, y + dy, z + .35, .48, .36, .12, 'rubber', tier=0)
            for sign in (-1, 1):
                k.box(x + dx, y + dy + sign*.235, z + .316, .32, .11, .052,
                      'zinc', tier=2)
                k.cyl(x + dx, y + dy + sign*.23, z + .359, .032, .034,
                      'steel', n=6, tier=2)
        k.box(x, y + dy, z + .49, 6.32, .32, .16, 'iron', tier=0)
    k.box(x, y, z + 1.46, 6.24, 2.86, 1.78, 'zinc', bevel=.052, tier=0)
    k.box(x, y, z + 2.41, 6.46, 3.06, .12, 'porcelain', bevel=.02, tier=0)
    for dx in (-1.51, 1.51):
        _fan(k, x + dx, y, z + 2.47)

    # 进风格栅与压缩机检修门分区。格栅叶片向室外下斜。
    for side in (-1, 1):
        for dx in ((-1.48, 1.48) if side == 1 else (-1.48,)):
            k.box(x + dx, y + side*1.47, z + 1.45, 2.74, .08, 1.48, 'iron')
            for end in (-1, 1):
                k.box(x + dx + end*1.33, y + side*1.59, z + 1.45,
                      .08, .16, 1.48, 'steel')
            for i in range(9):
                h = z + .835 + .164*i
                loop = [(x + dx - 1.29, y + side*v, h + t) for v, t in
                        ((1.51, 0), (1.66, -.085), (1.66, -.04), (1.51, .045))]
                _prism(k, loop if side == 1 else loop[::-1], (2.58, 0, 0), 'steel', 1)
    for dx in (.775, 2.185):
        k.box(x + dx, y - 1.476, z + 1.46, 1.38, .092, 1.57, 'concrete', bevel=.017)
        k.box(x + dx - .42, y - 1.548, z + 1.84, .36, .052, .18, _BLUE, tier=2)
        for h in (.94, 1.96):
            k.cyl(x + dx + .53, y - 1.56, z + h, .059, .076, 'iron', axis='Y', tier=2)
            k.box(x + dx - .685, y - 1.558, z + h, .086, .072, .22, 'steel', tier=2)

    # 端面隔离开关与穿屋面套管，给柜门及四周维修通道留空。
    k.box(x + 3.31, y, z + 1.35, .38, .68, .92, 'porcelain', bevel=.045)
    k.cyl(x + 3.545, y, z + 1.4, .196, .09, _OCHRE, axis='X')
    k.box(x + 3.635, y, z + 1.4, .09, .082, .31, 'red', bevel=.014, tier=2)
    k.cyl(x + 3.32, y, z + .09, .21, .18, 'rubber', top=.14)
    k.cyl(x + 3.32, y, z + .535, .069, .71, 'steel')
    for h in (.225, .841):
        k.cyl(x + 3.32, y, z + h, .099, .09, 'iron', n=8, tier=2)


def _hatch(k, x, y, z):
    # 铰链在远端，掀盖时两侧扶手不占用开口。
    k.box(x, y, z + .075, 2.23, 2.74, .15, 'iron', tier=0)
    k.box(x, y, z + .26, 1.92, 2.42, .22, 'concrete', tier=0)
    k.box(x, y, z + .45, 2.04, 2.54, .16, 'zinc', bevel=.025, tier=0)
    k.box(x, y, z + .555, 1.78, 2.28, .05, 'steel', bevel=.009)
    for sign in (-1, 1):
        k.cyl(x + sign*.63, y + 1.27, z + .393, .086, .37, 'iron', axis='X')
        k.box(x + sign*.63, y + 1.238, z + .295, .23, .056, .133, 'steel', tier=2)
        k.cyl(x + sign*.234, y - .94, z + .665, .028, .17, 'iron', tier=2)
        u = x + sign*1.31
        for dy in (-1.04, 1.04):
            k.box(u, y + dy, z + .06, .32, .32, .12, 'zinc')
            k.cyl(u, y + dy, z + .869, .052, 1.498, _OCHRE)
            for t in (-1, 1):
                k.cyl(u + t*.097, y + dy, z + .146, .027, .052, 'iron', n=6, tier=2)
        k.cyl(u, y, z + 1.618, .052, 2.18, _OCHRE, axis='Y')
        k.cyl(u, y, z + .89, .036, 2.04, 'zinc', axis='Y')
    k.cyl(x, y - .94, z + .75, .028, .524, 'iron', axis='X', tier=2)


def _cup(k, x, y, z, angle):
    # 外碗、卷边和内碗共用同轴圆环；杯口切向朝前，三杯同旋向。
    c, s = _m.cos(angle), _m.sin(angle)
    cx, cy = x + .57*c, y + .57*s
    k.beam((x + .075*c, y + .075*s, z), (cx - .142*c, cy - .142*s, z),
           .026, 'steel')
    vertices, faces = [], []
    rings = ((.052, -.107), (.121, -.057), (.165, .031), (.174, .087),
             (.146, .087), (.137, .04), (.102, -.037), (.044, -.077))
    n = 12
    for j, (r, d) in enumerate(rings):
        for i in range(n):
            a = _m.tau * i / n
            u = r * _m.cos(a)
            vertices.append((cx + u*c - d*s, cy + u*s + d*c, z - r*_m.sin(a)))
            if j:
                p, q = (j - 1)*n + i, (j - 1)*n + (i + 1) % n
                faces.append((p, q, q + n, p + n))
    faces += [tuple(reversed(range(n))), tuple(range(len(vertices) - n, len(vertices)))]
    k.mesh(vertices, faces, _OCHRE, tier=1)


def _weather(k):
    # 教学气象站在高翼后部，避开校钟及主楼排风，三点拉撑固定。
    x, y, z = 26.35, 25.64, _TOWER
    k.box(x, y, z + .15, 1.25, 1.25, .3, 'concrete', bevel=.045, tier=0)
    k.cyl(x, y, z + .368, .464, .136, 'iron', tier=0)
    k.cyl(x, y, z + 2.651, .111, 4.43, 'steel', top=.071, tier=0)
    for i in range(3):
        a = _m.tau * i / 3
        c, s = _m.cos(a), _m.sin(a)
        u, v = x + 1.91*c, y + 1.91*s
        k.box(u, v, z + .104, .51, .51, .208, 'concrete', bevel=.034)
        k.beam((u, v, z + .2), (x + .11*c, y + .11*s, z + 2.49), .046, 'zinc')
        k.cyl(x + .35*c, y + .35*s, z + .475, .047, .078, 'steel', n=6, tier=2)
        _cup(k, x, y, z + 5.016, a)
    k.cyl(x, y, z + 2.49, .151, .19, _BLUE)
    k.cyl(x, y, z + 5.016, .112, .3, 'iron')
    k.cyl(x, y, z + 5.196, .123, .06, 'steel', top=.061, tier=2)

    # 观测横臂两端分设通风辐射罩与集雨筒，中央抱箍下接记录器。
    k.box(x, y, z + 3.345, 3.21, .135, .142, _BLUE)
    k.box(x, y - .245, z + 1.35, .72, .296, .95, 'porcelain', bevel=.045)
    k.box(x, y - .416, z + 1.35, .64, .046, .87, 'zinc', tier=2)
    k.box(x, y - .452, z + 1.51, .44, .026, .235, 'glass', tier=2)
    for h in (1.02, 1.68, 3.203, 3.487):
        k.cyl(x, y, z + h, .142, .142, 'iron')
    u = x - 1.39
    k.cyl(u, y, z + 3.776, .118, .72, 'zinc')
    for i in range(7):
        k.cyl(u, y, z + 3.498 + i*.094, .331, .058, 'porcelain', top=.24)
    k.cyl(u, y, z + 4.172, .381, .072, 'porcelain', top=.24)
    u = x + 1.39
    k.cyl(u, y, z + 3.681, .244, .53, 'patina')
    k.cyl(u, y, z + 3.96, .233, .028, 'iron', n=20, tier=2)
    _rim(k, lambda a, b, h: (u + a, y + b, z + 3.946 + h),
         .239, .274, .21, 20, 'steel', 1)


def build(k):
    if k.code != 'S3' or k.lot['type'] != 'sports':
        return
    # lot.a=1.76，+Y 面朝西偏南，-Y 面朝东偏北，-X 为向阳端墙。
    _shades(k, 0, 1, 4)
    _shades(k, 0, -1, 2)
    _shades(k, -1, 0, 3)
    _entry(k)
    _plant(k)
    _hatch(k, -6, 23, _ROOF)
    _clock(k)
    _hatch(k, 21.95, 24.85, _TOWER)
    _weather(k)
