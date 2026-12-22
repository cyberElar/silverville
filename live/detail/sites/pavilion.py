"""P1 河心岛音乐亭。沿用 promenade.bandstand 的西向舞台和东侧开口。"""

from math import cos as _cos, pi as _pi, sin as _sin


# 旧城区 site(-4, 7.8, -1) 的临路定位线。d 从台阶前缘向西递增。
_FRONT = -8.935083427185647
_Y = -4.0
_W = 10.9
_DECK = .267 + 2 * .144 + .193 / 2


def _arch(t, v):
    return (_FRONT - .17 - (_W - .57) * _sin(t * _pi / 2),
            _Y + v * (7.48 - .96 * t),
            .62 + (5.2 + 1.44 * _cos(3.32 * v) + .85 * v) * _cos(t * _pi / 2)
            + .92 * _sin(t * _pi) * (1 - v * v))


def _sweep(k, sections, mat, tier):
    """沿 +Y 放样。每截面在 XZ 平面从左下起顺时针，截面法向为 +Y。"""
    vertices = [p for ring in sections for p in ring]
    faces = [(3, 2, 1, 0)]
    for i in range(0, len(vertices) - 4, 4):
        for j in range(4):
            a, b = i + j, i + (j + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.append(tuple(range(len(vertices) - 4, len(vertices))))
    k.mesh(vertices, faces, mat, tier=tier)


def _section(x, y, bottom, top, width):
    l, r = x - width / 2, x + width / 2
    return ((l, y, bottom), (l, y, top), (r, y, top), (r, y, bottom))


def _eaves(k):
    # 避让原檐顶 r=.092 黄铜条及 d=.17 处的木肋端头。每片垂板独立拆装。
    for i in range(24):
        a = _arch(0, i / 12 - 1 + .0025)
        b = _arch(0, (i + 1) / 12 - 1 - .0025)

        def edge(f):
            return a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f

        # 折铜泛水的外沿挑出木面，板底浅拱以屋面实际直边为基准。
        _sweep(k, [_section(_FRONT - .114, y, z - .187, z - .133, .132)
                   for y, z in (edge(0), edge(1))], 'copper', 0)
        boards = []
        for j in range(9):
            u = j / 8
            y, z = edge(u)
            boards.append(_section(_FRONT - .115, y, z - .42 + .43 * u * (1 - u),
                                   z - .183, .072))
        _sweep(k, boards, 'walnut', 0)
        for f in (.22, .78):
            # 藏在板后的短木托，从檐底接住垂板，避开每第四片的纵肋。
            _sweep(k, [_section(_FRONT - .205, v, h - .308, h - .18, .122)
                       for v, h in (edge(f - .06), edge(f + .06))], 'oak', 1)
            y, z = edge(f)
            k.cyl(_FRONT - .072, y, z - .256, .021, .018, 'brass', n=8,
                  axis='X', tier=2)


def _light(k, a, b):
    """斜梁下的水平楔座及可调 U 形灯架，光轴向西下倾。"""
    x, y = a[0], (a[1] + b[1]) / 2
    z = min(a[2], b[2]) - .194 - .026
    _sweep(k, [_section(x, v, z, h - .19, .092) for _, v, h in (a, b)], 'zinc', 1)
    k.box(x, y, z - .023, .104, .35, .052, 'iron')
    for s in (-1, 1):
        k.box(x, y + s * .16, z - .17, .067, .026, .286, 'iron')
        k.cyl(x, y + s * .152, z - .264, .033, .078, 'brass', n=12, axis='Y')
        k.cyl(x, y + s * .197, z - .264, .022, .016, 'steel', n=6, axis='Y', tier=2)

    def axis(t):
        return x - .384 * t, y, z - .264 - .923 * t

    k.beam(axis(-.126), axis(.145), .126, 'iron', n=16)
    k.beam(axis(-.157), axis(-.124), .094, 'zinc', n=12)
    for d in (-.097, -.062, -.027):
        k.beam(axis(d), axis(d + .016), .135, 'zinc', n=16, tier=2)
    k.beam(axis(.14), axis(.184), .142, 'brass', n=16)
    k.beam(axis(.181), axis(.202), .125, 'rubber', n=16)
    k.beam(axis(.20), axis(.218), .107, 'light', n=16)


def _shoe(k, x, y, s, rear):
    if rear:
        # 后柱轴在第一级侧踏步上，距第二级仅 40 mm。用石墩补齐外侧高差。
        base = _DECK - .144
        k.box(x, _Y + s * 6.642, base - .072, .465, .209, .144, 'stone', tier=0)
    else:
        # 前柱在草地上，基石内缘与第一级台阶留 14 mm。
        base = .236
        k.box(x, y, base - .041, .465, .318, .082, 'stone', bevel=.009, tier=0)
    k.box(x, y, base + .015, .419, .294, .032, 'iron', bevel=.005, tier=0)
    k.cyl(x, y, base + .105, .14, .16, 'iron', n=12)
    k.cyl(x, y, base + .186, .149, .031, 'brass', n=12)
    for dx in (-.17, .17):
        for dy in (-.105, .105):
            k.cyl(x + dx, y + dy, base + .042, .017, .026, 'steel', n=6, tier=2)


def _truss(k, t, post_t):
    # 原肋沿 .1 的折点走向。横梁上皮咬入木肋下缘 19 mm，跨中用垫木接屋面。
    def seat(i):
        x, y, z = _arch(t, i / 12)
        return x + .16 * t, y, z - .22 * (1 - t) - .066

    def along(i, u):
        return tuple(a + (b - a) * u for a, b in zip(seat(i), seat(i + 1)))

    stations = [along(-12, .70)] + [seat(i) for i in range(-11, 12)] + [along(11, .30)]
    _sweep(k, [_section(x, y, z - .194, z, .16) for x, y, z in stations], 'walnut', 0)
    for i in range(-11, 11):
        pair = (along(i, .39), along(i, .61))
        _sweep(k, [_section(x, y, z - .008, z + .108, .102) for x, y, z in pair],
               'oak', 1)
        if t == .2 and i in (-8, -5, -2, 1, 4, 7):
            _light(k, along(i, .30), along(i, .70))

    for s in (-1, 1):
        x, y, z = _arch(post_t, s * .955)
        _shoe(k, x, y, s, post_t == .62)
        band = z - (.83 if post_t == .24 else .59)
        k.cyl(x, y, band, .155, .194, 'iron', n=12, tier=0)
        for dz in (-.084, .084):
            k.cyl(x, y, band + dz, .164, .027, 'brass', n=12)
        bx, by, bz = along(-12, .9) if s < 0 else along(11, .1)
        k.beam((x, y, band), (bx, by, bz - .099), .074, 'oak', n=8, tier=0)
        k.cyl(bx, by, bz - .099, .036, .195, 'brass', n=8, axis='X', tier=2)


def _diamond(k, x, y, z, half):
    """透空菱花，四条斜边在角点斜接。两面及内外侧壁共用顶点。"""
    vertices, faces = [], []
    for dy in (-.01, .01):
        for w, h in ((half - .004, .144), (half - .031, .107)):
            vertices.extend(((x - w, y + dy, z), (x, y + dy, z + h),
                             (x + w, y + dy, z), (x, y + dy, z - h)))
    for a in range(4):
        b = (a + 1) % 4
        faces.extend(((a, a + 4, b + 4, b), (a + 8, b + 8, b + 12, a + 12),
                      (a, b, b + 8, a + 8), (a + 4, a + 12, b + 12, b + 4)))
    k.mesh(vertices, faces, 'brass', tier=1)


def _balustrade(k, s):
    y = _Y + s * 6.13
    pitch = 1.38
    first = _FRONT - 1.14
    for i in range(7):
        x = first - i * pitch
        k.box(x, y, _DECK + .017, .176, .194, .036, 'zinc', tier=1)
        k.box(x, y, _DECK + .505, .08, .08, 1.01, 'iron', tier=0)
        for q in (-1, 1):
            k.cyl(x, y + q * .069, _DECK + .043, .014, .02, 'steel', n=6, tier=2)
        if i == 6:
            break
        clear = pitch - .08
        for z in (.128, .978):
            k.box(x - pitch / 2, y, _DECK + z, clear, .059, .058, 'iron', tier=0)
        step = clear / 12
        for j in range(1, 12):
            px = x - .04 - j * step
            k.box(px, y, _DECK + .553, .023, .024, .801, 'patina')
            if j % 2:
                _diamond(k, px, y + s * .021, _DECK + .553, step)
                for q in (-1, 1):
                    k.cyl(px, y + s * .035, _DECK + .553 + q * .125, .011, .014,
                          'copper', n=8, axis='Y', tier=2)
    k.box(first - 3 * pitch, y, _DECK + 1.042, 6 * pitch + .16, .118, .073,
          'oak', bevel=.013, tier=0)


def _bench(k, y):
    # 两组面朝台口的候场席。背板和背架同斜率，板缝排水，中央通道贯通。
    x = _FRONT - 8.04
    z = _DECK

    def back(v):
        return x - .244 - .18 * (v - .48)

    for j in range(5):
        k.box(x + (j - 2) * .102, y, z + .434, .093, 2.18, .045,
              'oak', bevel=.007, tier=0)
    for j in range(3):
        h = .565 + j * .132
        l, u = h - .057, h + .057
        _sweep(k, [((back(l) - .021, b, z + l), (back(u) - .021, b, z + u),
                    (back(u) + .021, b, z + u), (back(l) + .021, b, z + l))
                   for b in (y - 1.09, y + 1.09)], 'oak', 0)
    k.box(x, y, z + .311, .068, 1.66, .085, 'iron')
    for q in (-1, 1):
        b = y + .829 * q
        k.box(x, b, z + .016, .48, .126, .035, 'iron', tier=0)
        k.box(x - .017, b, z + .38, .546, .073, .07, 'iron', tier=0)
        for sign in (-1, 1):
            k.beam((x + sign * .148, b, z + .026), (x + sign * .066, b, z + .367),
                   .043, 'iron', tier=0)
            k.cyl(x + sign * .212, b, z + .042, .014, .021, 'steel', n=6, tier=2)
        k.beam((x - .272, b, z + .363), (x - .363, b, z + .869), .033, 'iron', tier=0)
        for j in range(5):
            k.cyl(x + (j - 2) * .102, b, z + .459, .011, .009, 'brass', n=10, tier=2)
        for j in range(3):
            h = .565 + j * .132
            k.beam((back(h) + .018, b, z + h), (back(h) + .029, b, z + h + .002),
                   .011, 'brass', n=10, tier=2)


def _monitor(k, y):
    # 原箱体底面 .67，原喇叭最外缘 x+.376。保护栅安在两只单元前方。
    x = _FRONT - _W * .32
    for s in (-1, 1):
        for q in (-1, 1):
            k.cyl(x + s * .256, y + q * .293, .662, .051, .023, 'rubber')
        k.box(x + .373, y + s * .281, 1.18, .084, .033, .915, 'iron')
        k.box(x + .395, y, 1.18 + s * .44, .048, .532, .036, 'zinc')
        for dz in (-.414, .414):
            k.cyl(x + .421, y + s * .281, 1.18 + dz, .013, .017, 'steel',
                  n=6, axis='X', tier=2)
        for dx in (-.084, .084):
            k.box(x + dx, y + s * .396, 1.33, .029, .062, .041, 'zinc', tier=2)
        k.cyl(x, y + s * .423, 1.33, .016, .188, 'rubber', axis='X', tier=2)
    for i in range(-5, 6):
        k.cyl(x + .402, y + i * .047, 1.18, .009, .856, 'iron', n=8, tier=2)


def build(k):
    _eaves(k)
    _truss(k, .2, .24)
    _truss(k, .5, .62)
    for s in (-1, 1):
        _balustrade(k, s)
        _bench(k, _Y + s * 2.73)
        _monitor(k, _Y + s * 4.7)
