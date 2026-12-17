"""O16 · 南面分跨遮阳翼、折面窗间肋和临街大堂。局部米制坐标。"""


# plan.lots[394]：仅清零 x、y、a 离线重放 facades._building。
# seed 960680 → tower / lod 1 / chisel / sign -1。预算裁减后每面三跨。
_W, _D, _CY = 24.4012, 25.5562, .54
_BASE, _ROOF, _FLOORS = 5.02, 101.06489372845618, 26
_TAPER = .19263506616201326
_RISE = (_ROOF - _BASE) / _FLOORS
_FRONT = _CY - _D / 2
_AWNING = 12.444612
_TOP, _SOFFIT = 4.22053, 3.93379


def _edge(side, level):
    """每个楼板断面，返回面向立面时的横向中心、向外距离、开间。"""
    t = _TAPER * (level / _FLOORS) ** 2
    x, y = -.35 * _W * t, _CY + .16 * _D * t
    u, v = ((x, -y), (y, x), (-x, y), (-y, -x))[side]
    span, depth = (_D, _W) if side % 2 else (_W, _D)
    return u, v + depth * (1 - t) / 2, span * (1 - t) / 3


def _prism(k, side, start, delta, mat, tier):
    # (u, v, z) 为左手系。起截面按 uv 或 vz 逆时针，法线朝拉伸反向。
    def xyz(u, v, z):
        x, y = ((u, -v), (v, u), (-u, v), (-v, -u))[side]
        return x, y, z

    du, dv, dz = delta
    n = len(start)
    vertices = [xyz(u + s * du, v + s * dv, z + s * dz)
                for s in (0, 1) for u, v, z in start]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i + n, j + n, j))
    k.mesh(vertices, faces, mat, tier=tier)


def _shades(k, side, floor, lower, upper):
    """仅在玻璃上缘以上的 0.095 层高内生根，背切面随当层墙面倾斜。"""
    center, wall, bay = upper
    head = _BASE + (floor + 1) * _RISE
    slope = (wall - lower[1]) / _RISE
    south = side == 2
    # 南面首层后退 660 mm，向上收分后才逐步加深。其余三面为短挑檐。
    reach = min(.92, .545 + (_CY + _D / 2 - wall) * .65) if south else .245
    nose = wall + reach
    seat = -.147 if south else -.114
    # 上表面外排水，折下前缘，底部斜收。内端埋入不透明横带 7 mm。
    section = [(wall + slope * seat - .007, seat),
               (nose - .054, seat), (nose, seat + .028),
               (nose, -.057), (nose - .022, -.039),
               (wall - slope * .022 - .007, -.022)]
    finish = 'brass' if floor in (7, 16) else ('porcelain' if south else 'patina')
    for j in (-1, 0, 1):
        width = bay - .048
        x = center + j * bay - width / 2
        _prism(k, side, [(x, v, head + z) for v, z in section],
               (width, 0, 0), finish, 0)
    if not south:
        return

    # 跨中和两端均承托。拼缝处共用加宽托肋，两翼之间留 48 mm 热胀缝。
    web = [(wall - slope * .303 - .007, -.303),
           (wall + reach * .77, -.184), (wall + reach * .77, seat),
           section[0]]
    for j in range(-3, 4):
        x = center + j * bay / 2
        if abs(j) == 3:
            x -= .12 * j
        width = .164 if abs(j) == 1 else .086
        _prism(k, side, [(x - width / 2, v, head + z) for v, z in web],
               (width, 0, 0), 'iron', 1)


def _fins(k, side, floor, lower, upper):
    # 窗间墙宽 = 2 * .03669298680191718 * bay，最窄仍有 481 mm。
    # 只在亮窗分割结束后的规则立面使用竖肋；逐层直线放样，不能插值二次曲线。
    depth = .212 if side == 0 else .435
    profile = [(-.168, -.007), (.168, -.007), (.168, .057),
               (.058, depth), (-.058, depth), (-.168, .057)]
    for j in (-.5, .5):
        a = lower[0] + j * lower[2]
        b = upper[0] + j * upper[2]
        t = .032 / _RISE
        u = a + (b - a) * t
        v = lower[1] + (upper[1] - lower[1]) * t
        z = _BASE + floor * _RISE + .032
        delta = ((b - a) * (1 - 2 * t), (upper[1] - lower[1]) * (1 - 2 * t),
                 _RISE - .064)
        _prism(k, side, [(u + x, v + y, z) for x, y in profile],
               delta, 'patina', 0)
        if side == 0:
            cap = [(-.043, 0), (.043, 0), (.032, .024), (-.032, .024)]
            _prism(k, side, [(u + x, v + depth + y, z) for x, y in cap],
                   delta, 'brass', 1)


def _pier(k, x):
    # 两扇入口侧边各有 846 mm 实墙。柱脚和压顶均收在墙内，压顶低于雨棚。
    for bottom, top, w, d, mat in ((.18, .52, .736, .225, 'iron'),
                                  (.52, 3.735, .62, .15, 'stone'),
                                  (3.735, 3.874, .72, .208, 'patina')):
        k.box(x, _FRONT - d / 2 + .006, (bottom + top) / 2,
              w, d, top - bottom, mat, bevel=.012, tier=0)
    for dx in (-.25, -.168, .168, .25):
        k.box(x + dx, _FRONT - .168, 2.1275, .042, .048, 3.155,
              'patina', bevel=.006)
    k.box(x, _FRONT - .185, 2.16, .193, .082, 1.28, 'iron', bevel=.012)
    k.box(x, _FRONT - .236, 2.16, .105, .02, 1.066, 'light', bevel=.003)
    for z in (1.58, 2.74):
        k.cyl(x, _FRONT - .232, z, .019, .012, 'brass', n=6, axis='Y', tier=2)


def _stay(k, x):
    """两端双耳销接，调节套筒在靠墙侧，外端落在既有雨棚顶面。"""
    y, z = _FRONT, _TOP
    k.box(x, y - .019, 4.763, .26, .05, .39, 'iron', bevel=.007)
    k.box(x, y - 1.12, z + .018, .26, .265, .036, 'iron', bevel=.006)
    for dx in (-.054, .054):
        k.box(x + dx, y - .132, 4.763, .032, .176, .142, 'zinc', bevel=.006)
        k.box(x + dx, y - 1.12, z + .123, .032, .144, .174, 'zinc', bevel=.006)
    a, b = (x, y - .151, 4.763), (x, y - 1.12, z + .15)
    for p in (a, b):
        k.cyl(*p, .036, .172, 'steel', n=12, axis='X')
    p1, p2 = [tuple(c + (d - c) * t for c, d in zip(a, b)) for t in (.24, .43)]
    for start, end, radius, mat in ((a, p1, .025, 'steel'), (p1, p2, .042, 'brass'),
                                    (p2, b, .025, 'steel')):
        k.beam(start, end, radius, mat, n=10)
    for dx in (-.094, .094):
        for dz in (-.15, .15):
            k.cyl(x + dx, y - .054, 4.763 + dz, .021, .02,
                  'steel', n=6, axis='Y', tier=2)
        k.cyl(x + dx, y - 1.12, z + .046, .02, .02, 'steel', n=6, tier=2)


def _lobby(k):
    for x in (-_W / 6, _W / 6):
        _pier(k, x)
    # 原雨棚底到玻璃顶仅 104.49 mm。木衬与线灯各自从底板固定。
    span = _AWNING / 4
    for j in range(4):
        x = (j - 1.5) * span
        _stay(k, x)
        for i in range(5):
            y = _FRONT - .68 - (i - 2) * .244
            k.box(x, y, _SOFFIT - .018, span - .038, .218, .036,
                  'iron' if i == 2 else 'oak', bevel=.005)
        k.box(x, _FRONT - .68, _SOFFIT - .048, span - .268, .062, .024,
              'light', bevel=.004, tier=2)


def build(k):
    lot = k.lot
    if k.code != 'O16' or lot['seed'] != 960680:
        return
    if (lot['type'], lot['lod'], lot['w'], lot['d'], lot['h']) != (
            'tower', 1, 25.9812, 27.9562, 105.65):
        raise ValueError('O16 包络已变更，需重新采样 facades._building')
    for side in range(4):
        lower = _edge(side, 0)
        for floor in range(_FLOORS):
            upper = _edge(side, floor + 1)
            if side == 2 or floor < 8:
                _shades(k, side, floor, lower, upper)
            else:
                _fins(k, side, floor, lower, upper)
            lower = upper
    _lobby(k)
