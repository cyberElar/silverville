"""O03 · 逐层收分的遮阳翼与第十八标准层空中大堂。单位为米。"""

from random import Random as _Random


_SKY = 17  # 从首层大堂顶板开始，标准层序号从零起算


def _envelope(lot):
    """仅重放 facades._building 中 O03 的 chisel 分支，保留逐层折线。"""
    rng = _Random(lot['seed'])
    # stone, pane, frame, roof, paint, plant，随后是 high 与 spire 两次选型。
    for count in (7, 8, 7, 4, 6, 4, 5):
        rng.randrange(count)
    mode = rng.choice(('chisel', 'fold', 'cut'))
    rng.randrange(7)  # trim
    roof = lot['h'] - rng.uniform(2.4, 5.)
    base = .16 + 4.86
    floors = round((roof - base) / rng.uniform(3.4, 4.02))
    rng.uniform(.085, .208)
    rng.uniform(.07, .22)
    gap = rng.uniform(.028, .074)
    sign = rng.choice((-1, 1))
    taper = rng.uniform(.14, .34)
    w, d = lot['w'] - 1.58, lot['d'] - 1.74 - .66
    bays = (round(w / 2.62), round(d / 2.62)) * 2
    # lod 0 的原始面数预算足够，不触发减列。校核最窄处完整框宽。
    if (mode != 'chisel' or floors != 24 or bays != (11, 10, 11, 10)
            or min(w / bays[0], d / bays[1]) * (1 - taper) * 2 * gap < .12):
        raise ValueError('O03 幕墙分格已变动')

    def station(side, column, level):
        # u 面向建筑看向右，v 从楼心向外。倾斜窗格在上下板之间线性插值。
        inset = (level / floors) ** 2 * taper
        x, y = inset * w * .35 * sign, .54 + inset * d * .16
        u, v = ((x, -y), (y, x), (-x, y), (-y, -x))[side]
        span, depth = (d, w) if side % 2 else (w, d)
        u += (column / bays[side] - .5) * span * (1 - inset)
        v += depth * .5 * (1 - inset)
        return u, v, base + (roof - base) * (level / floors)

    return station, floors


def _point(side, u, v, z):
    return ((u, -v, z), (v, u, z), (-u, v, z), (-v, -u, z))[side]


def _solid(k, rings, mat, tier):
    """两端截面按朝向第二端的逆时针顺序排列。"""
    a, b = rings
    n = len(a)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(a + b, faces, mat, tier=tier)


def _shade(k, station, side, col, floors, reach, finish):
    # 每层独立挤压翼板，板缝让位于楼板连接座。弯折处用同一组板边坐标定位。
    levels = [station(side, col, i) for i in range(floors + 1)]
    lobby = side % 2 == 0
    for i, (a, b) in enumerate(zip(levels, levels[1:])):
        low = .338 if lobby and i in (_SKY, _SKY + 1) else .018
        high = .292 if lobby and i + 1 in (_SKY, _SKY + 1) else .018
        blade = .77 if lobby and i == _SKY else reach

        def section(t, outline):
            u, v, z = (p + (q - p) * t for p, q in zip(a, b))
            return [_point(side, u + x, v + y, z) for x, y in outline]

        start, end = low / (b[2] - a[2]), 1 - high / (b[2] - a[2])
        # 榫入连接座的深色腹板与外包折角帽分开，帽沿比腹板宽。
        web = ((-.031, .057), (-.031, blade - .078),
               (.031, blade - .078), (.031, .057))
        nose = ((-.046, blade - .084), (-.046, blade - .024),
                (-.022, blade), (.022, blade),
                (.046, blade - .024), (.046, blade - .084))
        body = 'patina' if finish == 'copper' else 'iron'
        _solid(k, (section(start, web), section(end, web)), body, 0)
        inset = .012 / (b[2] - a[2])
        _solid(k, (section(start + inset, nose), section(end - inset, nose)),
               'brass' if lobby and i == _SKY else finish, 1)

    for i, (u, v, z) in enumerate(levels):
        if lobby and i in (_SKY, _SKY + 1):
            # 挑檐上下分座，避免翼板穿过金属面板。上座向内跟随收分。
            offsets = (-.302, .347)
        else:
            offsets = (.122,) if i == 0 else (-.122,) if i == floors else (0.,)
        for dz in offsets:
            a, b = (levels[i - 1], levels[i]) if dz < 0 else (levels[i], levels[i + 1])
            du, dv = ((b[j] - a[j]) * dz / (b[2] - a[2]) for j in (0, 1))
            pos = _point(side, u + du, v + dv + .038, z + dz)
            w, d = (.112, .104) if side % 2 else (.104, .112)
            k.box(*pos, w, d, .132 if len(offsets) == 2 else .184, 'zinc', tier=0)
            if i < 3:
                # 沿街可见的下三排穿销，穿过底座两颊与腹板，避开板缝。
                pin = _point(side, u + du, v + dv + .069, z + dz + .048)
                k.cyl(*pin, .021, .128, 'steel', n=6, axis='Y' if side % 2 else 'X', tier=2)


def _glyphs():
    # 6 × 8 立体槽字。相邻笔划共边，O 和 B 的内孔保留通透。
    def strip(*pairs):
        return [(a, b, d, c) for (a, b), (c, d) in zip(pairs, pairs[1:])]

    half_b = strip(((0, 4), (1, 4)), ((0, 4.5), (1, 4.5)), ((0, 8), (1, 7)),
                   ((5, 8), (4.5, 7)), ((6, 7), (5, 6.5)),
                   ((6, 4.8), (5, 5)), ((5, 4), (4.5, 4.5)),
                   ((1, 4), (1, 4.5)))
    return {
        'S': strip(((6, 8), (6, 7)), ((1, 8), (1.5, 7)), ((0, 7), (1, 6.5)),
                   ((0, 4.5), (1, 5)), ((1, 3.5), (1.5, 4.5)),
                   ((4.5, 3.5), (5, 4.5)), ((5, 3), (6, 3.5)),
                   ((5, 1.5), (6, 1)), ((4.5, 1), (5, 0)), ((0, 1), (0, 0))),
        'K': [((0, 0), (1, 0), (1, 3), (0, 3)),
              ((0, 3), (1, 3), (2.25, 4.25), (1, 4.5), (0, 4.5)),
              ((0, 4.5), (1, 4.5), (1, 8), (0, 8)),
              ((1, 4.5), (2.25, 4.25), (6, 8), (4.5, 8)),
              ((1, 3), (4.55, 0), (6, 0), (2.25, 4.25))],
        'Y': [((2.5, 0), (3.5, 0), (3.5, 3.7), (2.5, 3.7)),
              ((2.5, 3.7), (3.5, 3.7), (3, 5)),
              ((2.5, 3.7), (3, 5), (1.25, 8), (0, 8)),
              ((3, 5), (3.5, 3.7), (6, 8), (4.75, 8))],
        'L': strip(((0, 8), (1, 8)), ((0, 0), (1, 1)), ((6, 0), (6, 1))),
        'O': strip(((0, 1), (1, 1.5)), ((0, 7), (1, 6.5)),
                   ((1, 8), (1.5, 7)), ((5, 8), (4.5, 7)), ((6, 7), (5, 6.5)),
                   ((6, 1), (5, 1.5)), ((5, 0), (4.5, 1)), ((1, 0), (1.5, 1)),
                   ((0, 1), (1, 1.5))),
        'B': half_b + [tuple((x, 8 - y) for x, y in face) for face in half_b],
    }


def _sign(k, point, reach):
    glyphs = _glyphs()
    unit = .035
    left = -30.
    for letter in 'SKY LOBBY':
        if letter == ' ':
            left += 5
            continue
        verts, faces, edges, index = [], [], {}, {}
        for face in glyphs[letter]:
            ids = []
            for x, y in face:
                if (x, y) not in index:
                    index[x, y] = len(verts)
                    verts.extend(point((left + x) * unit, depth, (y - 4) * unit)
                                 for depth in (reach - .006, reach + .048))
                ids.append(index[x, y])
            (a, b), (c, d), (e, f) = face[:3]
            if (c - a) * (f - b) < (d - b) * (e - a):
                ids.reverse()
            faces.extend((tuple(reversed(ids)), tuple(i + 1 for i in ids)))
            for i, j in zip(ids, ids[1:] + ids[:1]):
                if (j, i) in edges:
                    del edges[j, i]
                else:
                    edges[i, j] = True
        faces.extend((i, j, j + 1, i + 1) for i, j in edges)
        k.mesh(verts, faces, 'light', tier=1)
        left += 7


def _cornice(k, station, side, level, head):
    """七跨挑檐，檐面向外找坡，内侧托梁与外侧箱梁之间布置八道挑肋。"""
    u, v, z = station(side, 5.5, level)
    pitch = (station(side, 9, level)[0] - u) / 3.5
    width = pitch * 7 + .48
    reach = (1.40 if side == 2 else 1.12) if head else .74

    def point(x, depth, height):
        return _point(side, u + x, v + depth, z + height)

    def box(x, y, h, w, d, t, mat, tier):
        k.box(*point(x, y, h), w, d, t, mat, tier=tier)

    def profile(x, span, coords, mat, tier):
        # v × z 指向 -u。沿 -u 挤出，外端与内端截面完全平行。
        _solid(k, [[point(pos, y, h) for y, h in coords]
                   for pos in (x + span / 2, x - span / 2)], mat, tier)

    box(0, .053, .025, width, .176, .46, 'zinc', 0)
    box(0, reach - .061, -.006, width, .122, .444, 'iron', 0)
    box(0, reach - .055, -.25, width + .028, .152, .058, 'brass', 1)
    profile(0, width + .066, ((-.032, .250), (reach + .036, .212),
                               (reach + .036, .259), (-.032, .297)), 'copper', 0)
    for j in range(8):
        x = (j - 3.5) * pitch
        profile(x, .102, ((.128, -.115), (reach - .109, -.115),
                          (reach - .109, .221), (.128, .250)), 'steel', 1)
        for dz in (-.133, .129):
            k.cyl(*point(x, reach + .005, dz), .041, .014, 'zinc',
                  n=12, axis='Y', tier=2)
            k.cyl(*point(x, reach + .022, dz), .026, .024, 'steel',
                  n=6, axis='Y', tier=2)

    # 留缝木条从下方检修，最外侧灯槽向下发光，避开玻璃反射面。
    rows = round((reach - .37) / .108)
    for j in range(rows):
        depth = .154 + (j + .5) * (reach - .37) / rows
        box(0, depth, -.146, width - .128, .073, .078, 'oak', 1)
    for j in range(7):
        x = (j - 3) * pitch
        box(x, reach - .153, -.166, pitch - .024, .078, .082, 'walnut', 1)
        box(x, reach - .162, -.217, pitch - .103, .046, .026, 'light', 2)
    if not head:
        _sign(k, point, reach)


def build(k):
    lot = k.lot
    if k.code != 'O03' or lot['seed'] != 554942:
        return
    station, floors = _envelope(lot)
    for side in range(4):
        if side % 2:
            # +X 朝西，低角度日晒侧加深。两端均退在地块边界内。
            for col in (2, 8):
                _shade(k, station, side, col, floors, .56 if side == 1 else .43, 'patina')
        else:
            for col in (2, 3, 8, 9):
                outer = col in (2, 9)
                _shade(k, station, side, col, floors, .46 if outer else .32,
                       'copper' if outer else 'porcelain')
            _cornice(k, station, side, _SKY, False)
            _cornice(k, station, side, _SKY + 1, True)
