"""O04 · 削顶塔楼的西南遮阳翼和连续斜檐，单位米。"""


# 在 plan.lots[17] 上离线重放 facades._building，取得 chisel、sign=-1。
# 23 层的横向分格为南北各 12，东西各 10。玻璃从每层的 12% 开始。
_BASE = 5.02
_ROOF = 89.35595119142366
_TAPER = .1717143795976703
_RISE = (_ROOF - _BASE) / 23
_GOLD = '#bd9060'
_SILVER = '#d6d0be'


def _ring(i):
    """原 profile(i/23) 在楼板处的四条边，西、东、南、北。"""
    inset = (i / 23) ** 2 * _TAPER
    x, y = -.35 * 30.42 * inset, .54 + .16 * 25.6 * inset
    w, d = 15.21 * (1 - inset), 12.8 * (1 - inset)
    return x - w, x + w, y - d, y + d


def _edge(x, y, z, tx, ty, slope=0):
    # 沿建筑逆时针走，u 沿边、r 向外。斜檐连转角的出挑量也计入高差。
    def point(u, r, h):
        dx = tx * u + ty * r
        return x + dx, y + ty * u - tx * r, z + slope * dx + h

    return point


def _sweep(k, sections, mat, tier, closed=False):
    """各截面在 (r,h) 中逆时针，首截面法线为 -u。闭环共用斜接顶点。"""
    n = len(sections[0])
    last = (len(sections) - 1) * n
    faces = [] if closed else [tuple(range(n)), tuple(reversed(range(last, last + n)))]
    for a in range(0, last + (n if closed else 0), n):
        b = 0 if a == last else a + n
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, b + i, b + j, a + j))
    k.mesh([p for section in sections for p in section], faces, mat, tier=tier)


def _strip(k, point, a, b, profile, mat, tier, start=False, end=False):
    left = [point(a - r if start else a, r, h) for r, h in profile]
    right = [point(b + r if end else b, r, h) for r, h in profile]
    _sweep(k, (left, right), mat, tier)


def _seat(r):
    return .302 - .105 * r


def _bracket(k, point, axis, u, lean, blades):
    # 锚板背面按本层上下两圈线性插值。锚栓留在腹板两侧，可正面拆卸。
    plate = ((lean * .024, .024), (.054, .024), (.054, .397), (lean * .397, .397))
    _strip(k, point, u - .118, u + .118, plate, 'zinc', 0)
    for side in (-1, 1):
        k.cyl(*point(u + side * .079, .067, .228 + side * .085),
              .026, .026, 'steel', n=6, axis=axis, tier=2)

    tip = blades[-1][1] - .053
    low = _seat(tip) - .057
    web = ((.054, .082), (tip, low), (tip, _seat(tip)), (.054, _seat(.054)))
    flange = ((.054, .058), (tip, low - .024), (tip, low), (.054, .082))
    _strip(k, point, u - .047, u + .047, web, 'iron', 0)
    _strip(k, point, u - .073, u + .073, flange, 'zinc', 1)

    # 叶根压块跨越伸缩缝，顶面水平，外排加可见六角锁紧头。
    for a, b in blades:
        r = a + .043
        top = _seat(r) + .113
        clip = ((r - .031, _seat(r - .031) + .084),
                (r + .031, _seat(r + .031) + .084), (r + .031, top), (r - .031, top))
        _strip(k, point, u - .068, u + .068, clip, 'steel', 1)
        if b == blades[-1][1]:
            k.cyl(*point(u, r, top + .009), .019, .018, 'iron', n=6, tier=2)


def _shade(k, i, south, west, reach):
    x0, x1, y0, y1 = _ring(i)
    xn, _, yn, _ = _ring(i + 1)
    z = _BASE + i * _RISE
    pitch = (reach - .13 + .049) / 3
    blades = [(.13 + j * pitch, .13 + (j + 1) * pitch - .049) for j in range(3)]
    # 南面从西南角起，西面在西南角结束。转角斜接，保留约 14 mm 净缝。
    for point, axis, count, bay, lean in (
        (_edge(x0, y0, z, 1, 0), 'Y', south, (x1 - x0) / 12, (y0 - yn) / _RISE),
        (_edge(x0, y0, z, 0, -1), 'X', west, (y1 - y0) / 10, (x0 - xn) / _RISE),
    ):
        front = axis == 'Y'
        for j in range(count + 1):
            u = .205 if j == 0 else j * bay - (.26 if j == count else 0)
            _bracket(k, point, axis, u if front else -u, lean, blades)
        for j in range(count):
            a = j * bay + (.01 if j == 0 else .009)
            b = (j + 1) * bay - (.12 if j == count - 1 else .009)
            for inner, outer in blades:
                # 下翼缘随托臂找坡，收薄外缘。三道叶片之间留通风排水缝。
                profile = ((inner, .024), (inner + .026, 0), (outer - .04, 0),
                           (outer, .021), (outer, .045), (inner + .08, .084), (inner, .084))
                _strip(k, point, a if front else -b, b if front else -a,
                       [(r, _seat(r) + h) for r, h in profile],
                       _GOLD if outer == blades[-1][1] else _SILVER, 0,
                       start=front and j == 0, end=not front and j == 0)


def _cornice(k):
    x0, x1, y0, y1 = _ring(23)
    # _building 将低端钳到 roof_z + .12 * roof_depth，四角仍在同一坡面。
    high, low = 93., _ROOF + .12 * (93 - _ROOF)
    slope = (low - high) / (x1 - x0)
    sides = (
        (_edge(x0, y0, high, 1, 0, slope), x1 - x0, 12),
        (_edge(x1, y0, low, 0, 1, slope), y1 - y0, 10),
        (_edge(x1, y1, low, -1, 0, slope), x1 - x0, 12),
        (_edge(x0, y1, high, 0, -1, slope), y1 - y0, 10),
    )
    # 连续底托贴合原金属封檐。上表面向外找坡，外沿下折为滴水边。
    base = ((0, -.306), (.072, -.306), (.16, -.208), (.16, -.032), (0, -.012))
    _sweep(k, [[p(-r, r, h) for r, h in base] for p, _, _ in sides], 'iron', 0, True)
    nose = ((.16, -.151), (.323, -.151), (.394, -.118), (.394, -.066), (.16, -.032))
    lip = -.151 + (.375 - .323) * .033 / (.394 - .323)
    drip = ((.323, -.185), (.375, -.185), (.375, lip), (.323, -.151))
    for point, length, count in sides:
        bay = length / count
        for j in range(count):
            a, b = j * bay + .009, (j + 1) * bay - .009
            start, end = j == 0, j == count - 1
            _strip(k, point, a, b, nose, _SILVER, 0, start, end)
            _strip(k, point, a, b, drip, _GOLD, 1, start, end)
            u = (j + .5) * bay
            rib = ((.16, -.208), (.311, -.171), (.311, -.151), (.16, -.151))
            _strip(k, point, u - .043, u + .043, rib, 'zinc', 1)


def build(k):
    if k.code != 'O04' or k.lot != k.plan['lots'][17]:
        return
    if tuple(k.lot[f] for f in ('seed', 'type', 'lod', 'w', 'd', 'h')) != (
            257360, 'spire', 0, 32, 28, 93):
        return
    # 没有水平露台。沿第 9、18 层原深色窗槛做完整转角，临近高檐逐层放宽。
    for band in ((8, 12, 10, .81), (17, 12, 10, .99), (20, 4, 2, 1.08),
                 (21, 6, 4, 1.13), (22, 8, 6, 1.18)):
        _shade(k, *band)
    _cornice(k)
