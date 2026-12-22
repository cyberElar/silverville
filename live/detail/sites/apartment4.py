"""A04 • 斜对置通风口、石窗台下的折边与西南入口。单位为米。"""

from random import Random as _Random


_BASE = .16  # neighborhood._Lot.pt
_ENAMEL = '#234544'
_BRONZE = '#584b40'


def _press(k, points, cells, offset, mat, tier):
    """沿背面方向拉伸已分成凸面的截面。共边不上侧壁，保留字孔。"""
    n = len(points)
    vertices = points + [(x + offset[0], y + offset[1], z + offset[2])
                         for x, y, z in points]
    faces, rim = [], set()
    for cell in cells:
        faces.append(cell)
        faces.append(tuple(i + n for i in reversed(cell)))
        for a, b in zip(cell, cell[1:] + cell[:1]):
            if (b, a) in rim:
                rim.remove((b, a))
            else:
                rim.add((a, b))
    faces.extend((a, a + n, b + n, b) for a, b in sorted(rim))
    k.mesh(vertices, faces, mat, tier=tier)


def _fold(k, x, y, z, normal, width, section, mat, tier=1):
    """从墙面向外依次给出各折点的下、上缘 (挑出距离, 相对高度)。"""
    nx, ny = normal
    points = [(x + nx * v + ny * width / 2, y + ny * v - nx * width / 2, z + h)
              for pair in section for v, h in pair]
    cells = [(i, i + 2, i + 3, i + 1) for i in range(0, len(points) - 2, 2)]
    _press(k, points, cells, (-ny * width, nx * width, 0), mat, tier)


def _sill(k, x, y, floor, normal, opening):
    # Gardens.sill 的砂岩板中心高 .43-.041，厚 .094，外缘挑出 .205。
    z = floor + .43 - .041 - .094 / 2
    nx, ny = normal
    _fold(k, x, y, z, normal, opening + .205 - .12, (
        ((.134, -.018), (.134, 0)),
        ((.194, -.018), (.202, 0)),
        ((.214, -.039), (.232, -.032)),
        ((.214, -.065), (.232, -.065)),
    ), _BRONZE, 0)

    # 长窗另加中央托臂。顶板止于滴水折边之前，避免形成回水桥。
    for t in ((-.36, 0, .36) if opening > 3 else (-.33, .33)):
        u = x - ny * opening * t
        v = y + nx * opening * t
        k.box(u + nx * .065, v + ny * .065, z - .012,
              .13, .13, .024, 'zinc', bevel=.004)
        _fold(k, u, v, z, normal, .04, (
            ((0, -.174), (0, -.024)),
            ((.032, -.174), (.032, -.024)),
            ((.118, -.047), (.118, -.024)),
        ), 'iron', 2)


def _vent(k, side, x, y, z):
    """两侧端墙错位布置低进、高排风口，向阳的 +X 端加深雨眉。"""
    normal = (side, 0)
    reach = .365 if side > 0 else .245
    k.box(x + side * .012, y, z, .024, 1.16, .54, 'rubber', tier=0)
    for s in (-1, 1):
        jamb = y + s * .61
        k.box(x + side * .075, jamb, z, .15, .06, .54, _ENAMEL, tier=0)
        k.box(x + side * .075, y, z + s * .29, .15, 1.28, .04, _ENAMEL, tier=0)
        # 雨眉侧撑压在边框上，留出正面抽换百叶芯的位置。
        _fold(k, x, jamb, z, normal, .032, (
            ((.15, .108), (.15, .31)),
            ((reach - .04, .235), (reach - .04, .275)),
        ), 'zinc')
        for h in (-.198, .064):
            k.cyl(x + side * .156, jamb, z + h, .013, .012,
                  'steel', n=6, axis='X', tier=2)

    _fold(k, x, y, z, normal, 1.37, (
        ((0, .31), (0, .336)),
        ((.15, .31), (.15, .336)),
        ((reach - .04, .275), (reach - .026, .301)),
        ((reach - .022, .228), (reach, .232)),
    ), 'patina', 0)
    _fold(k, x, y, z, normal, 1.28, (
        ((0, -.332), (0, -.31)),
        ((.15, -.332), (.15, -.31)),
        ((.182, -.356), (.195, -.336)),
    ), 'zinc')
    for i in range(6):
        _fold(k, x, y, z - .225 + .09 * i, normal, 1.16, (
            ((.036, .020), (.036, .040)),
            ((.112, -.028), (.128, -.018)),
            ((.112, -.042), (.13, -.042)),
        ), 'stone' if side > 0 else 'steel')


def _address(k, front):
    # 左门垛，四只隔墙柱使搪瓷背板与砖墙间留出排水缝。
    cx, cz = -1.965, 1.715
    for u in (-.508, .508):
        for h in (-.226, .226):
            k.cyl(cx + u, front - .023, cz + h, .038, .046, 'iron', axis='Y')
            k.cyl(cx + u, front - .110, cz + h, .016, .012,
                  'brass', n=8, axis='Y', tier=2)
    k.box(cx, front - .066, cz, 1.14, .04, .58, 'brass', bevel=.008, tier=0)
    k.box(cx, front - .095, cz, 1.098, .018, .538, _ENAMEL, bevel=.003, tier=0)

    def glyph(shift, outline, cells):
        points = [(cx + shift + u * .32, front - .135, cz + (h - .5) * .32)
                  for u, h in outline]
        _press(k, points, cells, (0, .031, 0), 'porcelain', 0)

    # 有字腔的实体 A、削角 0 和闭口 4。凸面沿笔画接缝分割。
    glyph(-.433, [
        (0, 0), (.18, 0), (.255, .25), (.545, .25), (.62, 0), (.8, 0),
        (.49, 1), (.31, 1), (.30, .405), (.50, .405), (.40, .765),
    ], [(0, 1, 2), (0, 2, 8), (0, 8, 10, 7), (2, 3, 9, 8),
        (3, 4, 5), (3, 5, 9), (9, 5, 6, 10), (7, 10, 6)])
    glyph(-.121, [
        (.17, 0), (.57, 0), (.74, .17), (.74, .83),
        (.57, 1), (.17, 1), (0, .83), (0, .17),
        (.245, .16), (.495, .16), (.57, .235), (.57, .765),
        (.495, .84), (.245, .84), (.17, .765), (.17, .235),
    ], [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)])
    glyph(.172, [
        (0, .22), (.47, .22), (.47, 0), (.64, 0), (.64, .22), (.785, .22),
        (.785, .38), (.64, .38), (.64, 1), (.47, 1), (0, .38),
        (.19, .38), (.47, .38), (.47, .754),
    ], [(0, 1, 12, 11), (0, 11, 10), (1, 2, 3, 4), (1, 4, 7, 12),
        (4, 5, 6, 7), (12, 7, 13), (7, 8, 9, 13), (10, 11, 13, 9)])


def _intercom(k, front):
    # 原壁灯正下方，键盘和感应区均在门把手一侧。
    x, z = 1.525, 1.365
    k.box(x, front - .043, z, .295, .086, .638, 'iron', bevel=.013, tier=0)
    k.box(x, front - .096, z, .261, .020, .598, 'steel', bevel=.004)
    _fold(k, x, front, z, (0, -1), .333, (
        ((0, .319), (0, .339)), ((.086, .319), (.086, .339)),
        ((.172, .29), (.178, .309)),
    ), _BRONZE)
    for depth, radius, length, mat in ((.116, .044, .020, 'iron'),
                                       (.134, .027, .016, 'glass')):
        k.cyl(x, front - depth, z + .216, radius, length, mat, axis='Y')
    for row in range(4):
        k.box(x, front - .111, z + .088 + row * .017, .146, .01, .008, 'iron', tier=2)
        for col in (-1, 0, 1):
            k.cyl(x + col * .062, front - .115, z + .036 - row * .053,
                  .019, .018, 'brass' if (row, col) == (3, 1) else _ENAMEL,
                  n=12, axis='Y', tier=2)
    k.box(x, front - .118, z - .217, .184, .024, .089, 'rubber', bevel=.004)
    k.box(x, front - .134, z - .217, .084, .008, .012, 'light', tier=2)
    for dx in (-.107, .107):
        for dz in (-.274, .274):
            k.cyl(x + dx, front - .111, z + dz, .009, .01,
                  'iron', n=6, axis='Y', tier=2)


def _canopy(k, front):
    # 既有 4.42 × 1.86 m 雨篷底面。两侧托架将荷载传至门垛。
    z = _BASE + 2.78 - .25 / 2
    for s in (-1, 1):
        x = s * 2.025
        k.box(x, front - .026, z - .304, .186, .052, .452, _BRONZE, tier=0)
        k.box(x, front - .879, z - .039, .118, 1.758, .078, _BRONZE, tier=0)
        # 两对耳板夹住斜撑，轴心退离横梁，垫圈与螺帽均留在外侧。
        k.bar((x, front - .128, z - .410), (x, front - 1.092, z - .135),
              .068, .068, 'zinc')
        for end in (-1, 1):
            cheek = x + end * .046
            _fold(k, cheek, front, z, (0, -1), .024, (
                ((.052, -.48), (.052, -.33)),
                ((.185, -.45), (.185, -.36)),
            ), 'iron')
            _fold(k, cheek, front, z, (0, -1), .024, (
                ((1.014, -.167), (1.014, -.078)),
                ((1.106, -.196), (1.106, -.078)),
                ((1.173, -.155), (1.173, -.078)),
            ), 'iron')
            for dy, dz in ((.128, -.410), (1.092, -.135)):
                k.cyl(x + end * .064, front - dy, z + dz, .033, .012,
                      'steel', n=12, axis='X', tier=2)
                k.cyl(x + end * .080, front - dy, z + dz, .023, .020,
                      'brass', n=6, axis='X', tier=2)
        for dx in (-.065, .065):
            for dz in (-.504, -.146):
                k.cyl(x + dx, front - .062, z + dz, .016, .020,
                      'steel', n=6, axis='Y', tier=2)
        k.box(s * .94, front - 1.395, z - .028, 1.22, .145, .056,
              _ENAMEL, bevel=.009)
        k.box(s * .94, front - 1.395, z - .066, 1.12, .097, .02,
              'light', bevel=.004)


def build(k):
    lot = k.lot
    if k.code != 'A04' or lot.get('type') != 'apartment' or lot.get('seed') != 70685:
        return
    # 与 _Lot.apartment 前两次抽样一致。lot.h 是规划高度。
    rng = _Random(lot['seed'])
    height, setback = rng.uniform(3.06, 3.45), rng.randrange(6, 10)
    span = min(lot['w'] - 4, 25.5)
    front, rear = -lot['d'] / 2 + 3.25, min(lot['d'] / 2 - 2.1, 8.6)
    center = (front + rear) / 2
    for level in range(10):
        floor = _BASE + level * height
        retreat = 1.32 if level >= setback else 0
        pitch = (rear - front - 2 * retreat) / 3
        for side in (-1, 1):
            wall = side * span / 2
            _vent(k, side, wall, center - side * pitch / 2,
                  floor + (2.19 if side > 0 else 1.065))
            for j in (-1, 0, 1):
                _sill(k, wall, center + j * pitch, floor, (side, 0), pitch * .49)

            # 退台首层为通长阳台。其余层沿用原楼每三层换侧的悬挑范围。
            if level == setback:
                continue
            y = front + retreat if side < 0 else rear - retreat
            balcony = side * span * .21 * (1 if level % 6 < 3 else -1)
            opening = span / 5 * .78
            for j in range(-2, 3):
                x = j * span / 5
                if level == 0 and side < 0 and j == 0:
                    continue
                if level and abs(x - balcony) < span * .29 + (opening + .205) / 2:
                    continue
                _sill(k, x, y, floor, (0, side), opening)
    _address(k, front)
    _intercom(k, front)
    _canopy(k, front)
