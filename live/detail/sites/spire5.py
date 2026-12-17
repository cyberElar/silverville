"""O05 · 双列折翼塔冠与悬吊式入口雨棚，单位为米。"""

from math import dist as _dist


# 离线重放 facades._building，lot[18] 只将 x、y、a 置零。
# seed 275618 → chisel，sign=-1。取最后一个 roof 面四角，包含低边的
# 0.12 * roof_depth 限幅。这里是实际封顶平面，不是顶层玻璃的上沿。
_HIGH_X, _HIGH_Z = -12.624191809995, 118.0
_LOW_X, _LOW_Z = 9.890420256638, 115.507571051900
_FRONT, _BACK = -8.957565387959, 11.153897321070
_SLOPE = (_LOW_Z - _HIGH_Z) / (_LOW_X - _HIGH_X)

# 同一次重放的首层石材横带及两只原有盒体（雨棚、封边）。
_WALL, _BAY = -11.26, 2.642
_HALF = 13.4742 / 2
_TOP, _SOFFIT = 4.07716 + .28674 / 2, 4.07716 - .28674 / 2
_FASCIA = -12.61 - .075 / 2


def _roof(x):
    return _HIGH_Z + (x - _HIGH_X) * _SLOPE


def _prism(k, section, y0, y1, mat, tier):
    """沿 Y 拉伸逆时针 XZ 凸截面，首面朝街。"""
    n = len(section)
    v = [(x, y, z) for y in sorted((y0, y1)) for x, z in section]
    f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        f.append((i, i + n, j + n, j))
    k.mesh(v, f, mat, tier=tier)


def _foot(k, x, y, w, d, tier):
    # 防水墩底随坡，上面找平。每个支座独立，坡降方向不设连续挡水坎。
    a, b = x - w / 2, x + w / 2
    z = _roof(x) + .165
    _prism(k, [(a, _roof(a)), (b, _roof(b)), (b, z), (a, z)],
           y - d / 2, y + d / 2, 'zinc', tier)
    k.box(x, y, z + .019, w - .044, d - .044, .038, 'iron', bevel=.005, tier=tier)
    for dx in (-1, 1):
        for dy in (-1, 1):
            u, v = x + dx * (w / 2 - .091), y + dy * (d / 2 - .091)
            k.cyl(u, v, z + .043, .034, .010, 'steel', n=12, tier=2)
            k.cyl(u, v, z + .061, .024, .026, 'brass', n=6, tier=2)
    return z + .038


def _pin(k, point, wall=0):
    """双耳座和横销。wall 为从销心指向竖向承托面的 Y 符号，0 表示落地。"""
    x, y, z = point
    for side in (-1, 1):
        u = x + side * .042
        if wall:
            k.box(u, y + wall * .036, z, .022, .152, .094, 'iron', bevel=.004)
        else:
            k.box(u, y, z - .036, .022, .094, .152, 'iron', bevel=.004)
        k.cyl(x + side * .062, y, z, .031, .018, 'brass', n=6, axis='X', tier=2)
    k.cyl(x, y, z, .054, .058, 'zinc', axis='X')
    k.cyl(x, y, z, .020, .106, 'steel', axis='X')


def _tie(k, a, b, radius):
    # 两端止于眼环，靠下端设置可拆张紧套和锁母。
    length = _dist(a, b)

    def at(t):
        return tuple(u + (v - u) * t / length for u, v in zip(a, b))

    # 中距保留整根拉杆；锁母及套筒作为外件套在杆上。
    k.beam(at(.042), at(length - .042), radius, 'steel', n=12)
    k.beam(at(.175), at(.379), radius + .010, 'zinc', n=10, tier=2)
    for s in (.151, .379):
        k.beam(at(s), at(s + .024), radius + .016, 'brass', n=6, tier=2)


def _wing(k, x, y, outward, height):
    z = _foot(k, x, y, .88, .62, 0)
    # 翼根 560 mm，翼尖 240 mm。迎街面和背街面均有斜切的黄铜灯槽。
    dx = -.125 * height
    tip = z + height
    section = [(x - .28, z), (x + .28, z),
               (x + dx + .12, tip - .18), (x + dx - .12, tip)]
    _prism(k, section, y - .115, y + .115, 'patina', 0)
    face = y + outward * .115

    def line(offset, width, bottom, top, depth, thickness, mat, tier):
        # 左边随翼片真实斜率走，灯槽两端均退离切口。
        def edge(rise):
            return x - .28 + offset + (dx + .16) * rise / height
        p, q = edge(bottom), edge(top)
        _prism(k, [(p, z + bottom), (p + width, z + bottom),
                   (q + width, z + top), (q, z + top)],
               face + outward * depth, face + outward * (depth + thickness), mat, tier)

    line(.030, .105, .090, height - .18, 0, .036, 'brass', 0)
    line(.055, .055, .178, height - .27, .036, .019, 'light', 1)

    # 朝屋面内侧拉结，不穿过翼片。铰点随翼片向高边偏移。
    u = x + .69 * dx
    inset = 1.38 + .18 * height
    v = y - outward * inset
    base = _foot(k, u, v, .42, .42, 1)
    upper = (u, y - outward * (.115 + .112), z + .69 * height)
    lower = (u, v, base + .112)
    _pin(k, upper, outward)
    _pin(k, lower)
    # 两耳内净宽 62 mm，杆身两侧各留 2 mm。
    _tie(k, lower, upper, .029)


def _crown(k):
    # 两列渐低的翼片让出屋面中段，最低一片仍有独立检修余地。
    heights = (4.86, 4.48, 3.86, 3.02, 2.25, 1.71, 1.40)
    for direction, edge in ((-1, _FRONT), (1, _BACK)):
        for i, height in enumerate(heights):
            _wing(k, _HIGH_X + 1.51 + 1.43 * i, edge - direction * 1.32,
                  direction, height)


def _hanger(k, x):
    # 立面锚板落在 3.8293 至 5.02 的实墙带内。前座避开原有封边。
    high = 4.801
    low_y = _FASCIA + .235
    k.box(x, _WALL - .019, high, .254, .038, .314, 'iron', bevel=.006, tier=0)
    k.box(x, low_y, _TOP + .018, .254, .314, .036, 'iron', bevel=.005, tier=0)
    for side in (-1, 1):
        for end in (-1, 1):
            u = x + side * .087
            k.cyl(u, _WALL - .050, high + end * .115, .021, .024,
                  'steel', n=6, axis='Y', tier=2)
            k.cyl(u, low_y + end * .115, _TOP + .048, .021, .024,
                  'steel', n=6, tier=2)
    upper = (x, _WALL - .038 - .112, high)
    lower = (x, low_y, _TOP + .036 + .112)
    _pin(k, upper, 1)
    _pin(k, lower)
    _tie(k, lower, upper, .021)


def _eaves(k):
    # 墙脚泛水和斜折滴水鼻。原顶板和整条棕色封边均保留。
    k.box(0, _WALL - .013, _TOP + .083, 2 * _HALF, .026, .166, 'zinc')
    k.box(0, _WALL - .070, _TOP + .012, 2 * _HALF, .088, .024, 'steel')
    y, z = _FASCIA, 3.984
    # 沿 X 挤出的折边截面，外侧向下挑出，末端作毛细断水。
    yz = [(y, z), (y, z + .024), (y - .090, z - .006),
          (y - .090, z - .057), (y - .072, z - .057), (y - .072, z - .024)]
    v = [(x, a, b) for x in (-_HALF, _HALF) for a, b in yz]
    f = [(5, 2, 1, 0), (5, 4, 3, 2), (6, 7, 8, 11), (8, 9, 10, 11)]
    for i in range(6):
        j = (i + 1) % 6
        f.append((i, j, j + 6, i + 6))
    k.mesh(v, f, 'brass', tier=0)
    for side in (-1, 1):
        x = side * (_HALF + .014)
        k.box(x, -11.958, 4.077, .028, 1.364, .278, 'patina', bevel=.004)
        for dy in (-.565, 0, .565):
            k.cyl(x + side * .020, -11.958 + dy, 4.077, .026, .012,
                  'brass', n=8, axis='X', tier=2)


def _soffit(k):
    # 两道横龙骨下挂木条。中央门扇实测中心为 +1.321，并非雨棚中心。
    for y in (-11.469, -12.437):
        k.box(0, y, _SOFFIT - .012, 2 * _HALF - .092, .079, .024, 'iron', tier=0)
    pitch = _BAY / 14
    for i in range(-35, 36):
        x = i * pitch
        lamp = i in (-21, -7, 7, 21)
        if lamp:
            # 可从下方拆卸的线性灯，入口位加宽，取代一根木条。
            w = .157 if i == 7 else .109
            k.box(x, -11.953, _SOFFIT - .045, w, 1.166, .042,
                  'patina', bevel=.005, tier=0)
            k.box(x, -11.953, _SOFFIT - .075, w - .040, .888, .018,
                  'light', bevel=.003, tier=0)
        else:
            k.box(x, -11.953, _SOFFIT - .044, .091, 1.166, .040,
                  'oak', bevel=.005)
        for y in (-11.469, -12.437):
            drop = .071 if lamp else .069
            k.cyl(x, y, _SOFFIT - drop, .012, .010, 'brass', n=8, tier=2)


def build(k):
    lot = k.lot
    if k.code != 'O05' or lot['seed'] != 275618:
        return
    if (lot['type'], lot['lod'], lot['w'], lot['d'], lot['h']) != ('spire', 0, 28, 26, 118):
        raise ValueError('O05 包络已变更，需重新采样 facades._building')
    _crown(k)
    for i in range(-2, 3):
        _hanger(k, i * _BAY)
    _eaves(k)
    _soffit(k)
