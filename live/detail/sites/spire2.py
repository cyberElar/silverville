"""O02 · 切角塔楼的幕墙压盖、层间滴水檐和入口悬吊节点。"""

from math import atan2 as _atan2, hypot as _hypot


# 在 lot 15 局部坐标重放 facades._building(seed=247127, lod=0)。
# cut 模式的第 27 层底边已在退台内侧。两圈都取自窗下墙的底边，
# 不在第 26 层与第 27 层之间插值。各面按起点到下一顶点排序。
_LOW = ((-9.447829006086144, -12.26), (15.21, -12.26),
        (15.21, 8.490835718468286), (9.447829006086144, 13.34),
        (-15.21, 13.34), (-15.21, -7.410835718468287))
_HIGH = ((-9.56774610547753, -10.5704), (12.6243, -10.5704),
         (12.6243, 8.105352146621458), (7.43834610547753, 12.4696),
         (-14.7537, 12.4696), (-14.7537, -6.206152146621458))
_BAYS = (9, 8, 3, 9, 8, 3)
_BASE = 5.02
_RISE = (117.0982629682803 - _BASE) / 32
_AWN_HALF = 15.5142 / 2
_SOFFIT = 4.07716 - .28674 / 2
_DECK = 4.07716 + .28674 / 2


def _prism(k, start, end, mat, tier):
    """截面沿挤出方向看向观察者时为逆时针。"""
    n = len(start)
    faces = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(start + end, faces, mat, tier=tier)


def _curtain(k, ring, first, stop):
    # 南向与西南角加深遮阳。其余面主要排水，端部退让切角拼缝。
    for side, (x, y) in enumerate(ring):
        bx, by = ring[(side + 1) % len(ring)]
        length = _hypot(bx - x, by - y)
        tx, ty = (bx - x) / length, (by - y) / length
        angle = _atan2(ty, tx)
        reach = (.365, .195, .145, .125, .215, .325)[side]

        def point(u, out, z):
            return x + tx*u + ty*out, y + ty*u - tx*out, z

        for floor in range(first, stop):
            z = _BASE + floor * _RISE
            head = z + _RISE
            # 窗顶在 head - .095 * _RISE。檐口上表面向外找坡，
            # 下表面在鼻端收窄，板底落在压盖顶标高。
            section = ((0, -.164), (reach - .045, -.164),
                       (reach, -.134), (reach, -.1), (0, -.073))
            _prism(k, [point(length - .065, o, head + h) for o, h in section],
                   [point(.065, o, head + h) for o, h in section],
                   'zinc' if (floor + 1) % 9 else 'brass', 0 if side in (0, 5) else 1)
            if side not in (0, 5):
                continue

            # 仅取内竖框中心线。最窄的上部切角竖框宽 308 mm。
            # 折边压盖在层间分段，底部由可拆的铸钢座承托。
            for j in range(1, _BAYS[side]):
                u = j * length / _BAYS[side]
                nose = .238 if side == 0 else .26
                rib = ((0, -.077), (.055, -.077), (nose - .02, -.04),
                       (nose, -.022), (nose, .022), (nose - .02, .04),
                       (.055, .077), (0, .077))
                _prism(k, [point(u + t, o, z + .168) for o, t in rib],
                       [point(u + t, o, head - .164) for o, t in rib],
                       '#b9ad94', 0)
                depth = nose + .026
                k.box(*point(u, depth / 2, z + .088), .21, depth, .16,
                      'brass' if (floor + 1) % 9 == 0 else 'iron', rz=angle, tier=1)
                if floor < 3:
                    for offset in (-.065, .065):
                        k.beam(point(u + offset, depth, z + .088),
                               point(u + offset, depth + .019, z + .088),
                               .021, 'steel', n=6, tier=2)
                    k.box(*point(u, depth + .009, z + .088), .064, .018, .032,
                          'rubber', rz=angle, tier=2)


def _eye(k, center, dy, dz):
    # 叉内的八角杆头与钢杆垂直相接。销轴穿入耳板的部分不重复建模。
    x, y, z = center
    corners = ((.05, -.021), (.05, .021), (.021, .05), (-.021, .05),
               (-.05, .021), (-.05, -.021), (-.021, -.05), (.021, -.05))

    def end(u):
        return [(x + u, y + a*dy - b*dz, z + a*dz + b*dy) for a, b in corners]

    _prism(k, end(-.028), end(.028), 'steel', 1)
    for s in (-1, 1):
        k.cyl(x + s*.068, y, z, .041, .024, 'brass', n=8, axis='X', tier=2)


def _stay(k, x, wall):
    # 吊点在首层石材竖框中心线上。上锚板避开原有三片式标志。
    upper = (x, wall - .148, 4.79)
    lower = (x, wall - 1.152, _DECK + .116)
    k.box(x, wall - .018, upper[2], .252, .036, .31, 'iron', tier=1)
    k.box(x, lower[1], _DECK + .017, .25, .326, .034, 'iron', tier=1)
    for s in (-1, 1):
        # 叉耳间净宽 56 mm。两端销轴沿街穿过叉耳。
        k.box(x + s*.042, wall - .122, upper[2], .028, .172, .126,
              'zinc', tier=1)
        k.box(x + s*.042, lower[1], _DECK + .104, .028, .128, .14,
              'zinc', tier=1)
        for t in (-1, 1):
            k.cyl(x + s*.088, wall - .046, upper[2] + t*.108,
                  .018, .020, 'steel', n=6, axis='Y', tier=2)
            k.cyl(x + s*.086, lower[1] + t*.114, _DECK + .044,
                  .018, .020, 'steel', n=6, tier=2)
    dy, dz = lower[1] - upper[1], lower[2] - upper[2]
    length = _hypot(dy, dz)
    for center in (upper, lower):
        _eye(k, center, dy / length, dz / length)

    # 同轴拉杆、双锁母及调节套筒。所有段在端面交接，避免套叠。
    def along(t):
        return (x, upper[1] + t*dy, upper[2] + t*dz)

    inset = .05 / length
    for a, b, radius, mat, n in ((inset, .405, .019, 'steel', 12),
                                 (.405, .428, .031, 'brass', 6),
                                 (.428, .572, .035, 'iron', 8),
                                 (.572, .595, .031, 'brass', 6),
                                 (.595, 1 - inset, .019, 'steel', 12)):
        k.beam(along(a), along(b), radius, mat, n=n, tier=1)


def _canopy(k):
    left, wall = _LOW[0]
    span = _LOW[1][0] - left
    center = left + span / 2
    pitch = span / _BAYS[0]
    # 原华盖保留整块面板与铜色正檐，仅补墙根泛水、滴边与侧封。
    k.box(center, wall - .016, _DECK + .046, 2*_AWN_HALF, .032, .092,
          'zinc', tier=1)
    k.box(center, wall - 1.342, _SOFFIT - .03, 2*_AWN_HALF, .038, .06,
          'brass', tier=0)
    for s in (-1, 1):
        k.box(center + s*(_AWN_HALF + .014), wall - .685, 4.07716,
              .028, 1.37, .28674, 'iron', tier=1)

    axes = [center + (i - 2.5)*pitch for i in range(6)]
    for x in axes:
        _stay(k, x, wall)
        k.box(x, wall - .68, _SOFFIT - .039, .106, 1.28, .078,
              'iron', tier=0)
        for out in (.148, 1.152):
            k.cyl(x, wall - out, _SOFFIT - .085, .022, .014,
                  'steel', n=6, tier=2)

    # 檐下木条与灯槽逐跨收口。最低螺母仍在首层玻璃顶 3.8293 m 以上。
    stops = [center - _AWN_HALF, *axes, center + _AWN_HALF]
    for a, b in zip(stops, stops[1:]):
        x, width = (a + b) / 2, b - a - .14
        for out in (.145, .32, .495, .885, 1.06, 1.235):
            k.box(x, wall - out, _SOFFIT - .021, width, .132, .042,
                  'oak', bevel=.006, tier=1)
        k.box(x, wall - .69, _SOFFIT - .024, width, .146, .048, 'iron', tier=1)
        k.box(x, wall - .69, _SOFFIT - .057, width - .106, .078, .018,
              'light', tier=1)
        for s in (-1, 1):
            k.cyl(x + s*(width/2 - .026), wall - .69, _SOFFIT - .054,
                  .012, .012, 'steel', n=8, tier=2)


def build(k):
    lot = k.lot
    if k.code != 'O02' or lot['seed'] != 247127:
        return
    if (lot['type'], lot['w'], lot['d'], lot['h'], lot['lod']) != ('spire', 32, 28, 122, 0):
        return
    _curtain(k, _LOW, 0, 26)
    _curtain(k, _HIGH, 26, 32)
    _canopy(k)
