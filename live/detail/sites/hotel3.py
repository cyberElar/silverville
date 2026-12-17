"""东岸 H03。坐标取自原 926 地块版本，沿用地块局部坐标，单位为米。"""

# 用 lot[21]、原 _palette 和 _building 将 x/y/a 归零重放。seed 482573
# 得 recede、sign +1。依次为两圈水平退台和主屋面的外轮廓，非上层内边。
# xmin, xmax, ymin, ymax, 顶标高, 该段客房层数
_STEPS = (
    (-8.710000, 8.710000, -9.26000, 10.34000, 16.16414392523241, 3),
    (-6.562985, 8.331115, -7.38428,  9.37372, 27.30828785046482, 3),
    (-4.119830, 7.899970, -5.24984,  8.27416, 34.73771713395309, 2),
)
_RISE = (_STEPS[-1][4] - 5.02) / 8
_GAP = .11204517110831766  # 客房窗洞每边占开间的留墙比例
_FRONT = _STEPS[0][2]


def _edges(step):
    """逆时针走一圈。起点、切向、边长；正外挑在切向右手侧。"""
    x0, x1, y0, y1 = step[:4]
    return (
        (x0, y0, 1, 0, x1 - x0),
        (x1, y0, 0, 1, y1 - y0),
        (x1, y1, -1, 0, x1 - x0),
        (x0, y1, 0, -1, y1 - y0),
    )


def _run(k, edge, a, b, z, section, mat, tier=1, mitre=False):
    """沿墙拉伸凸截面。截面坐标为外挑、高差，逆时针；转角按外挑量斜切。"""
    x, y, tx, ty, length = edge
    verts = []
    for end, slope in ((a, -1), (b, 1)):
        corner = mitre and end in (0, length)
        for u, v in section:
            s = end + slope * u if corner else end
            verts.append((x + tx * s + ty * u, y + ty * s - tx * u, z + v))
    n = len(section)
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i + n, j + n, j))
    k.mesh(verts, faces, mat, tier=tier)


def _rect(u0, u1, z0, z1):
    return ((u0, z0), (u1, z0), (u1, z1), (u0, z1))


def _cornice(k, edge, z):
    length = edge[4]
    bay = length / 6
    # 石挑檐在窗间墙上分缝，两端与相邻立面共用 45° 接口。
    bed = ((0, -.182), (.248, -.182), (.294, -.136), (.294, -.060), (0, -.060))
    for i in range(6):
        a = i * bay + .006 if i else 0
        b = (i + 1) * bay - .006 if i < 5 else length
        _run(k, edge, a, b, z, bed, 'stone', 0, True)

    # 背折边只压入屋面 112 mm，最窄退台宽 379 mm。水向内走，外口下翻。
    cap = ((-.112, 0), (.350, 0), (.350, .061), (-.112, .028))
    _run(k, edge, 0, length, z, _rect(0, .324, -.060, 0), 'iron', 0, True)
    _run(k, edge, 0, length, z, cap, 'patina', 0, True)
    _run(k, edge, 0, length, z, _rect(.324, .350, -.090, 0), 'brass', 0, True)

    knee = ((0, -.548), (.064, -.548), (.234, -.283), (.234, -.244), (0, -.244))
    joint = ((-.112, .028), (.350, .061), (.350, .084), (-.112, .051))
    for i in range(1, 6):
        s = i * bay
        _run(k, edge, s - .111, s + .111, z, knee, 'stone')
        _run(k, edge, s - .154, s + .154, z, _rect(0, .268, -.244, -.182), 'stone')
        _run(k, edge, s - .019, s + .019, z, joint, 'zinc')
        _run(k, edge, s - .019, s + .019, z, _rect(.350, .366, -.090, .084), 'zinc', 2)


def _rooms(k, edge, top, floors, southwest):
    # 原窗下、上边分别是层高的 .225 和 .824。窗台面向外放坡，
    # 金属覆面外口离墙 190 mm，滴水线不压到下一层窗头。
    bay = edge[4] / 6
    half = (.5 - _GAP) * bay + .054
    sill = ((0, -.164), (.122, -.164), (.190, -.126), (.190, -.074), (0, -.047))
    flashing = ((0, -.047), (.190, -.074), (.190, -.052), (0, -.025))
    bracket = ((0, .061), (.054, .061), (.398, .248), (.398, .292), (0, .292))
    blade = ((0, .292), (.520, .292), (.520, .336), (0, .369))
    for f in range(floors):
        ceiling = top - f * _RISE
        foot = ceiling - .775 * _RISE
        head = ceiling - .176 * _RISE
        for i in range(6):
            c = (i + .5) * bay
            a, b = c - half, c + half
            _run(k, edge, a, b, foot, sill, 'stone')
            _run(k, edge, a, b, foot, flashing, 'zinc', 2)
            # 西南向客房的独立挑板。退台下已有通长挑檐，省去该排。
            if southwest and f:
                _run(k, edge, a, b, head, blade, 'patina', 0)
                _run(k, edge, a, b, head, _rect(.520, .541, .233, .336), 'iron')
                for s in (a + .184, b - .184):
                    _run(k, edge, s - .032, s + .032, head, bracket, 'iron')


def _piers(k, edge, street):
    # 大堂窗间净石宽为开间的 .104，正面仅 302 mm。柱帽止于雨棚底下。
    bay = edge[4] / 6
    plinth = ((0, .397), (.182, .397), (.182, .461), (.124, .535), (0, .535))
    capital = ((0, 3.707), (.122, 3.707), (.205, 3.815), (.205, 3.871), (0, 3.871))
    for i in range(1, 6):
        s = i * bay
        _run(k, edge, s - .144, s + .144, 0, _rect(0, .196, .16, .397), 'stone', 0)
        _run(k, edge, s - .140, s + .140, 0, plinth, 'stone', 0)
        for row in range(6):
            h = .535 + row * .528
            _run(k, edge, s - .122, s + .122, h, _rect(0, .113, 0, .516), 'stone', 0)
        _run(k, edge, s - .131, s + .131, 0, _rect(0, .134, 3.691, 3.707), 'brass')
        _run(k, edge, s - .143, s + .143, 0, capital, 'stone')
        _run(k, edge, s - .143, s + .143, 0, _rect(0, .209, 3.871, 3.906), 'iron')

    # 大堂窗台分成两块落在原石裙上，避让第 4 格门洞及雨棚两端的花箱。
    stool = ((0, .398), (.105, .398), (.163, .458), (.163, .526), (0, .553))
    for i in range(6):
        if street and i == 3:
            continue
        c = (i + .5) * bay
        half = .448 * bay - .008
        for a, b in ((c - half, c - .006), (c + .006, c + half)):
            _run(k, edge, a, b, 0, stool, 'stone')
            _run(k, edge, a, b, 0, _rect(.163, .179, .446, .480), 'brass', 2)


def _lantern(k, x):
    # 两道独立夹座落在门框石材上，乳白灯管与防撞铜笼可从下端拆卸。
    y = _FRONT - .295
    for sign in (-1, 1):
        z = 2.31 + sign * .422
        k.box(x, _FRONT - .131, z, .196, .036, .168, 'iron', bevel=.006)
        k.box(x, _FRONT - .1675, z, .065, .037, .052, 'brass')
        k.box(x, y, z, .218, .218, .078, 'brass', bevel=.015)
        for dx in (-.068, .068):
            for dz in (-.052, .052):
                k.cyl(x + dx, _FRONT - .156, z + dz, .012, .014, 'steel',
                      n=6, axis='Y', tier=2)
    k.cyl(x, y, 2.31, .073, .766, 'light', n=16)
    for dx, dy in ((-.093, 0), (.093, 0), (-.052, -.076), (.052, -.076)):
        k.cyl(x + dx, y + dy, 2.31, .009, .766, 'brass', n=8, tier=2)
    k.cyl(x, y, 1.828, .066, .042, 'iron', n=12, tier=2)
    k.cyl(x, y, 2.788, .101, .034, 'iron', n=12, top=.061, tier=2)


_PIN_FLAT = .030


def _pin(k, x, y, z, du, dz):
    # 两耳板内净距 76 mm。八棱轴套的一对平面垂直于拉杆，轴头另置在耳板外。
    r, t = _PIN_FLAT, .022
    octagon = ((r, -t), (r, t), (t, r), (-t, r), (-r, t), (-r, -t), (-t, -r), (t, -r))
    section = [(u * du - v * dz, u * dz + v * du) for u, v in octagon]
    _run(k, (x, y, 1, 0, .076), -.038, .038, z, section, 'steel')


def _tie(k, x):
    # 既有雨棚顶 4.22053，石封边内沿 y=-10.5725。拉杆两端销轴沿 X。
    top = 4.22053
    k.box(x, _FRONT - .022, 4.817, .254, .044, .313, 'iron', bevel=.007)
    k.box(x, -10.383, top + .021, .254, .282, .042, 'iron', bevel=.007)
    high = (x, _FRONT - .145, 4.817)
    low = (x, -10.383, top + .133)
    for side in (-1, 1):
        xx = x + side * .050
        k.box(xx, _FRONT - .119, high[2], .024, .150, .108, 'brass', bevel=.004)
        k.box(xx, low[1], top + .109, .024, .112, .134, 'brass', bevel=.004)
        for end in (high, low):
            k.cyl(x + side * .071, end[1], end[2], .034, .018, 'brass', n=6, axis='X', tier=2)
        for delta in (-1, 1):
            k.cyl(x + side * .092, _FRONT - .054, high[2] + delta * .115,
                  .017, .020, 'steel', n=6, axis='Y', tier=2)
            k.cyl(x + side * .092, low[1] + delta * .099, top + .052,
                  .017, .020, 'steel', n=6, tier=2)
    du, dz = high[1] - low[1], low[2] - high[2]
    span = (du * du + dz * dz) ** .5
    inset = _PIN_FLAT / span
    for end in (high, low):
        _pin(k, *end, du / span, dz / span)

    def point(t):
        return (x, high[1] + t * (low[1] - high[1]), high[2] + t * (low[2] - high[2]))

    for start, stop, radius, mat in ((inset, .40, .021, 'steel'), (.40, .60, .036, 'brass'),
                                    (.60, 1 - inset, .021, 'steel')):
        k.beam(point(start), point(stop), radius, mat, n=10)


def _entrance(k):
    # _building 的 entry 是第 4 个开间；原雨棚却以整面墙居中。
    bay = _edges(_STEPS[0])[0][4] / 6
    for x in (0, bay):
        _lantern(k, x)
    for x in (-3.90, -1.30, 1.30, 3.90):
        _tie(k, x)
    # 下挂筒灯最低处高于原玻璃顶边 3.8293。
    for i in range(6):
        x = (i - 2.5) * bay / 2
        k.cyl(x, -9.975, 3.90879, .137, .050, 'iron')
        k.cyl(x, -9.975, 3.87379, .122, .020, 'brass', tier=2)
        k.cyl(x, -9.975, 3.85579, .093, .016, 'light', tier=2)


def build(k):
    lot = k.lot
    if k.code != 'H03' or (lot['type'], lot['seed'], lot['w'], lot['d'], lot['h'], lot['lod']) != (
            'hotel', 482573, 19, 22, 38, 0):
        return
    for step in _STEPS:
        for side, edge in enumerate(_edges(step)):
            _cornice(k, edge, step[4])
            if side in (0, 1):
                _rooms(k, edge, step[4], step[5], side == 1)
                if step == _STEPS[0]:
                    _piers(k, edge, side == 0)
    _entrance(k)
