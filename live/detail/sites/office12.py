"""O12 / lane 26。局部 -Y 临街，首层原金属雨棚两侧续接玻璃廊。"""

from random import Random as _Random


def _envelope(lot):
    # facades._building 的 tower / lod 0 分支。材质抽签也会改变后续轮廓。
    rng = _Random(lot['seed'])
    for size in (7, 8, 7, 4, 6, 4):
        rng.randrange(size)
    mode = rng.choice(('fold', 'recede', 'slab', 'cut', 'chisel'))
    rng.randrange(7)  # trim
    w, d = lot['w'] - 1.58, lot['d'] - 1.74 - .66
    roof = lot['h'] - min((lot['h'] - .16) * .12, rng.uniform(2.4, 5.))
    base = .16 + 4.86
    floors = round((roof - base) / rng.uniform(3.4, 4.02))
    rng.uniform(.085, .208)
    rng.uniform(.07, .22)
    gap = rng.uniform(.028, .074)
    sign = rng.choice((-1, 1))
    taper = rng.uniform(.14, .34)
    cols = round(w / 2.62), round(d / 2.62)
    # 3168 < 8600，原版不会触发减列、减层。其他楼型不能套用此分格。
    if (mode, floors, cols, sign) != ('chisel', 17, (10, 9), 1):
        raise ValueError('O12 幕墙轮廓已变更')
    rings = []
    for i in range(floors + 1):
        t = i / floors
        inset = t * t * taper
        rings.append((inset * w * .35 * sign, .54 + inset * d * .16,
                      w * (1 - inset), d * (1 - inset), base + (roof - base) * t))
    return rings, cols, gap


def _loft(k, sections, mat, tier, closed=False):
    """各截面从推进方向的前端看为逆时针。"""
    n = len(sections[0])
    size = n * len(sections)
    faces = [] if closed else [tuple(reversed(range(n))), tuple(range(size - n, size))]
    for a in range(0, size if closed else size - n, n):
        for j in range(n):
            u, v = a + j, a + (j + 1) % n
            faces.append((u, v, (v + n) % size, (u + n) % size))
    k.mesh([p for section in sections for p in section], faces, mat, tier=tier)


def _span(k, point, left, right, profile, mat, tier):
    # 沿街坐标、向外距离、高度构成左手系。将截面从右推向左。
    _loft(k, [[point(x, depth, h) for depth, h in profile]
              for x in (right, left)], mat, tier)


def _curtain(k, rings, side, cols, gap):
    # 四面都按从街上看向右取切向。窗缝沿上下两环的对应点直线插值。
    tx, ty = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
    levels = []
    for x, y, w, d, z in rings:
        length, depth = (w, d) if side % 2 == 0 else (d, w)
        levels.append((x + ty * depth / 2, y - tx * depth / 2, length, z))
    pitch = levels[-1][2] / cols
    half = min(.046, pitch * gap - .008)
    reach = (.245, .18, .105, .105)[side]
    for j in range(cols + 1):
        edge = j in (0, cols)
        a = half / 2 if edge else half
        shift = a + .004 if j == 0 else -a - .004 if j == cols else 0.
        # 压盖两侧各露出 7 mm 框肩，外缘再斜切。转角只占原边框的一半模数。
        shoulder = a - .007
        face = shoulder - .006
        profiles = (
            (((-a, -.004), (-a, reach - .022), (a, reach - .022), (a, -.004)),
             'iron', 0),
            (((-shoulder, reach - .022), (-face, reach), (face, reach),
              (shoulder, reach - .022)), 'brass' if edge or side == 0 and j % 2 else 'zinc',
             0 if side < 2 else 1),
        )
        for profile, mat, tier in profiles:
            sections = []
            for x, y, length, z in levels:
                axis = length * (j / cols - .5) + shift
                sections.append([(x + (axis + u) * tx + v * ty,
                                  y + (axis + u) * ty - v * tx, z)
                                 for u, v in profile])
            _loft(k, sections, mat, tier)

    if side >= 2:
        return
    # 西、南两面在每层玻璃上方的实墙条内设挑檐。檐根随本层幕墙斜率，
    # 不在相邻楼层之间用二次曲线近似。支座最低点高于 .905 窗顶。
    throw = .46 if side == 0 else .55
    for lo, hi in zip(levels, levels[1:]):
        x, y, length, z = (p + (q - p) * .972 for p, q in zip(lo, hi))
        drift = ((hi[0] - lo[0]) * ty - (hi[1] - lo[1]) * tx) / (hi[3] - lo[3])

        def point(u, v, h, slide=0.):
            r = reach + v + drift * h
            u += slide * h
            return x + u * tx + r * ty, y + u * ty - r * tx, z + h

        end = length / 2 - .018
        blade = ((0, -.028), (throw, -.069), (throw, -.023), (0, .059))
        _span(k, point, -end, end, blade, 'zinc', 0)
        lip = ((throw, -.094), (throw + .024, -.094),
               (throw + .024, -.023), (throw, -.023))
        _span(k, point, -end, end, lip, 'brass', 1)
        web = ((0, -.205), (throw, -.085), (throw, -.069), (0, -.028))
        for j in range(1, cols, 2):
            def axis(level):
                return level[0] * tx + level[1] * ty + level[2] * (j / cols - .5)

            slide = (axis(hi) - axis(lo)) / (hi[3] - lo[3])
            u = length * (j / cols - .5)
            _span(k, lambda t, r, h: point(t, r, h, slide), u - .027, u + .027,
                  web, 'iron', 1)


def _coping(k, ring, height):
    # chisel 顶面低端被截至屋面深度的 12%。收边顺实际坡面，四角斜接。
    x, y, w, d, roof = ring
    sections = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        section = []
        for r, h in ((.085, -.004), (-.095, -.004), (-.095, .064), (.085, .064)):
            u = sx * (w / 2 + r)
            z = roof + (height - roof) * (.56 + .88 * u / w)
            section.append((x + u, y + sy * (d / 2 + r), z + h))
        sections.append(section)
    _loft(k, sections, 'brass', 0, closed=True)


def _drain(k, x, wall):
    # 沿最外侧 130 mm 实墙转回立管，留出抱箍、清扫口和接地套筒。
    y = wall - .105
    k.cyl(x, y, 2.184, .042, 3.528, 'zinc', tier=1)
    k.cyl(x, wall - .71, 3.948, .042, 1.21, 'zinc', axis='Y', tier=1)
    k.cyl(x, wall - 1.315, 3.978, .052, .060, 'iron', tier=1)
    for depth in (.105, 1.315):
        k.cyl(x, wall - depth, 3.948, .051, .102, 'zinc', axis='X', tier=1)
    for z in (.77, 2.15, 3.68):
        k.box(x, wall - .029, z, .072, .062, .088, 'iron', tier=1)
        k.cyl(x, y, z, .053, .042, 'brass', tier=1)
        k.cyl(x, y - .054, z, .012, .016, 'steel', n=6, axis='Y', tier=2)
    k.cyl(x, y, .29, .055, .26, 'iron', tier=1)
    k.cyl(x, y - .048, .53, .044, .05, 'iron', axis='Y', tier=2)
    k.cyl(x, y - .078, .53, .035, .018, 'brass', n=8, axis='Y', tier=2)


def _gallery(k, wall, w, side):
    # 原棚半宽 .255 W，外挑 1.3875 m。两翼各五块夹胶板，向外找坡 6%。
    inner, outer = .255 * w + .095, w / 2 - .18
    step = (outer - inner) / 5
    axes = sorted(side * (inner + j * step) for j in range(6))

    def point(x, depth, h):
        return x, wall - depth, h

    def strip(a, b, low, high):
        return ((a, low - .06 * a), (b, low - .06 * b),
                (b, high - .06 * b), (a, high - .06 * a))

    for a, b in zip(axes, axes[1:]):
        _span(k, point, a + .009, b - .009, strip(.066, 1.273, 4.2, 4.23), 'glass', 0)
    for x in axes:
        k.box(x, wall - .015, 4.029, .154, .034, .326, 'iron', tier=0)
        for dx in (-.054, .054):
            for z in (3.908, 4.131):
                k.cyl(x + dx, wall - .043, z, .014, .023, 'steel', n=6, axis='Y', tier=2)
        arm = ((.032, 3.911), (1.224, 4.023), (1.224, 4.18 - .06 * 1.224),
               (.032, 4.18 - .06 * .032))
        _span(k, point, x - .03, x + .03, arm, 'zinc', 0)
        _span(k, point, x - .036, x + .036, strip(.066, 1.224, 4.18, 4.2), 'rubber', 0)
        _span(k, point, x - .032, x + .032, strip(.066, 1.26, 4.23, 4.251), 'brass', 1)
        for r in (.16, .67, 1.18):
            k.cyl(x, wall - r, 4.257 - .06 * r, .013, .016, 'steel', n=6, tier=2)

    # 压墙泛水、开口接水槽及两端封板。外端比玻璃多伸出一截接回水弯头。
    _span(k, point, axes[0] - .032, axes[-1] + .032,
          ((-.004, 4.198), (.066, 4.19604), (.066, 4.228), (-.004, 4.275)), 'zinc', 1)
    a, b = sorted((side * (inner - .032), side * (w / 2 - .012)))
    for r, h, depth, height, mat in ((1.304, 4.018, .16, .02, 'iron'),
                                    (1.234, 4.067, .02, .078, 'zinc'),
                                    (1.374, 4.076, .02, .096, 'brass')):
        k.box((a + b) / 2, wall - r, h, b - a, depth, height, mat, tier=1)
    for x in (a + .009, b - .009):
        k.box(x, wall - 1.304, 4.067, .018, .12, .078, 'zinc', tier=1)
    _drain(k, side * (w / 2 - .065), wall)


def _entry(k, wall, w, base):
    # 原门在第 6 格，双扇分缝不在雨棚中心。仅加压条和嵌在原棚下的灯槽。
    bay = w / 10
    bottom, top = (.16 + t * (base - .16) for t in (.085, .755))
    soffit = .16 + (base - .16) * (.806 - .059 / 2)
    for x in (0., bay):
        k.box(x, wall - .046, (bottom + soffit) / 2, .132, .096,
              soffit - bottom, 'iron', tier=1)
        k.box(x, wall - .106, (bottom + soffit) / 2, .062, .024,
              soffit - bottom, 'brass', tier=1)
    k.box(bay / 2, wall - .025, (bottom + top) / 2, .068, .054, top - bottom,
          'zinc', tier=1)
    k.box(bay / 2, wall - .045, top + .043, bay - .132, .094, .086, 'iron', tier=1)
    for i in range(-2, 2):
        x = (i + .5) * bay
        k.box(x, wall - 1.09, soffit - .022, 1.78, .135, .044, 'iron', tier=1)
        k.box(x, wall - 1.09, soffit - .053, 1.62, .071, .018, 'light', tier=1)
        for dx in (-.852, .852):
            k.cyl(x + dx, wall - 1.09, soffit - .05, .014, .012, 'steel', n=6, tier=2)


def build(k):
    if k.code != 'O12' or k.lot['seed'] != 305393:
        return
    rings, cols, gap = _envelope(k.lot)
    _, cy, w, d, base = rings[0]
    wall = cy - d / 2
    for side in range(4):
        _curtain(k, rings, side, cols[side % 2], gap)
    _coping(k, rings[-1], k.lot['h'])
    for side in (-1, 1):
        _gallery(k, wall, w, side)
    _entry(k, wall, w, base)
