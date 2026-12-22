"""老城区无编号高楼。所有尺寸均为原立面坐标系中的米。"""
from math import cos as _cos, hypot as _hypot, sin as _sin, tau as _tau
from random import Random as _Random


_CODES = frozenset('X' + str(i) for i in (
    322, 323, 329, 339, 345, 351, 362, 374, 383, 384, 413, 416, 444, 461,
    488, 498, 507, 532,
))


def _envelope(lot):
    # 同 facades._building 的高层分支，choice 必须消耗同样的随机位数。
    rng = _Random(lot['seed'])
    lod, height = lot['lod'], lot['h']
    hotel = lot['type'] == 'hotel'
    for size in (7, 8, 7, 4, 6, 5):  # stone, pane, frame, roof, paint, plant
        rng.choice(range(size))
    mode = rng.choice(('fold', 'recede', 'slab', 'cut', 'chisel'))
    if lod == 2 and mode in ('fold', 'cut'):
        mode = 'chisel'
    rng.choice(range(7))  # trim
    front = .55 if lod == 2 else 1.74
    w = lot['w'] - (.54 if lod == 2 else 1.58)
    d = lot['d'] - front - .66
    cy = (front - .66) * .5
    depth = min((height - .16) * .12, rng.uniform(2.4, 5.))
    lobby = min(height - depth - .16, 4.86)
    n = round((height - depth - .16 - lobby) / rng.uniform(3.4, 4.02))
    floors = min(n, (50, 26, 3)[lod])
    rng.uniform(.085, .208)
    rng.uniform(.07, .22)
    rng.uniform(*((.092, .175) if hotel else (.028, .074)))
    sign = rng.choice((-1, 1))
    cut = rng.uniform(.17, .37) if mode in ('fold', 'cut') else 0.
    slant = mode in ('fold', 'chisel')
    inset = rng.uniform(.14, .34) if slant else {'recede': .145 + .165, 'cut': .1}.get(mode, 0.)

    # 连同背街各边重放预算裁减。X416 正面从四格缩为两格，门在右格。
    pitch = (3.12 if hotel else 2.62, 4.28, 99)[lod]
    span, side = w * (1 - cut), d * (1 - cut)
    edges = [_hypot(w * cut, d * cut), span, side] if cut else [side, span]
    cols = [max(1, round(e / pitch)) for e in edges] * 2
    while (floors + 1) * sum(4 * c + 6 for c in cols) > (8600, 1995, 182)[lod]:
        if max(cols) > 1 and (lod == 0 or sum(cols) > 2 * len(cols)):
            cols[cols.index(max(cols))] -= 1
        else:
            floors -= 1
    if floors < 1:
        raise ValueError('Expected a high-rise lot with an upper storey')
    centre = cut * w * .5
    bay = span / cols[1]
    door = centre + (bay * .5 if cols[1] % 2 == 0 else 0.)
    width = min(.51 * w, .87 * span) if lod != 2 else .24 * w
    entry = (cy - d * .5, lobby, centre, width, door, bay)
    roof = (inset * w * .35 * sign, cy + inset * d * .16,
            w * (1 - inset), d * (1 - inset), height,
            sign * depth if slant else 0., cut if slant else 0.)
    return entry, roof


def _entrance(k, trim, y, lobby, cx, width, door, bay):
    shallow = k.lot['lod'] == 2
    z = .16 + lobby * .806
    bottom, top = z - .0295 * lobby, z + .0295 * lobby
    reach = .43 if shallow else 1.37
    if shallow:
        # 单格玻璃上方只剩 550 mm 退距，后缘直接锚入实体过梁。
        k.box(cx, y - reach / 2, z, width, reach, .059 * lobby, 'iron', tier=0)
        k.box(cx, y - reach - .019, z + .025, width, .038, .19, trim, tier=0)
    # 避开原三折标识。拉杆两端设耳板、销轴及可调套筒。
    anchor = .16 + .943 * lobby
    for fraction in (-.445, -.155, .155, .445):
        x = cx + width * fraction
        foot = y - reach * .81
        k.box(x, y - .021, anchor, .21, .042, .32, 'iron')
        k.box(x, y - .09, anchor, .056, .096, .125, 'zinc')
        for dz in (-.114, .114):
            k.cyl(x, y - .052, anchor + dz, .021, .02, 'steel', n=6, axis='Y', tier=2)
        k.box(x, foot, top + .019, .18, .195, .038, 'zinc')
        k.box(x, foot, top + .094, .056, .113, .112, 'iron')
        a, b = (x, y - .092, anchor), (x, foot, top + .099)
        for p in (a, b):
            k.cyl(*p, .031, .102, trim, n=10, axis='X', tier=2)
        k.beam(a, b, .021, 'steel')
        k.beam(*(tuple(u + t * (v - u) for u, v in zip(a, b)) for t in (.53, .71)),
               .036, 'zinc', n=6, tier=2)

    # 灯槽嵌在两排木饰面之间，最低点高于原窗头。
    for row in range(2 if shallow else 6):
        k.box(cx, y - (.07 + row * .15), bottom - .021,
              width - .10, .108, .042, 'oak' if trim == 'brass' else 'walnut')
    spacing = min(.24 * bay, width * .155, width / 2 - abs(door - cx) - .24)
    for side in (-1, 1):
        x = door + side * spacing
        line = y - (.357 if shallow else 1.105)
        k.cyl(x, line, bottom - .029, .068, .058, 'iron', n=12)
        k.cyl(x, line, bottom - .068, .052, .02, 'light', n=12, tier=2)


def _ring(k, x, y, z, r, wall, h, mat, tier, flare=0.):
    # 开口风筒及护圈，内外壁和两道端面均闭合。
    n = 24
    verts = [(x + radius * _cos(_tau * i / n), y + radius * _sin(_tau * i / n), level)
             for radius, level in ((r, z), (r + flare, z + h),
                                   (r + flare - wall, z + h), (r - wall, z))
             for i in range(n)]
    faces = []
    for j in range(4):
        a, b = j * n, (j + 1) % 4 * n
        for i in range(n):
            t = (i + 1) % n
            faces.append((a + i, a + t, b + t, b + i))
    k.mesh(verts, faces, mat, tier=tier)


def _fan(k, x, y, z, r):
    _ring(k, x, y, z, r, .039, .22, 'steel', 0, .045)
    k.cyl(x, y, z + .015, r - .055, .03, 'rubber', n=24)
    k.cyl(x, y, z + .10, r * .22, .14, 'zinc', n=12, top=r * .17)
    for i in range(6):
        angle = i * _tau / 6
        k.box(x + .48 * r * _cos(angle), y + .48 * r * _sin(angle), z + .10,
              .68 * r, .20 * r, .037, 'iron', rz=angle + .17, tier=2)
    # 护网横筋支承于筒口，叶轮在下方独立留空。
    k.cyl(x, y, z + .229, .095, .039, 'iron')
    for i in range(8):
        dx, dy = _cos(i * _tau / 8), _sin(i * _tau / 8)
        k.beam((x + .09 * dx, y + .09 * dy, z + .229),
               (x + (r + .027) * dx, y + (r + .027) * dy, z + .229), .012, 'iron')
    for radius in (.36, .64, .86):
        _ring(k, x, y, z + .24, radius * r, .015, .016, 'zinc', 2)


def _unit(k, x, y, z, width, length, height, trim):
    k.box(x, y, z + height / 2, width, length, height, 'iron', tier=0)
    k.box(x, y, z + height + .04, width + .095, length + .024, .08, 'zinc', tier=0)
    for side in (-1, 1):
        edge = x + side * width / 2
        for end in (-1, 1):
            k.box(edge + side * .035, y + end * (length / 2 - .052),
                  z + height / 2, .07, .104, height, 'steel')
        # 折板百叶向外下倾，背后保留进气暗缝。
        for i in range(6):
            level = z + height * (.17 + .135 * i)
            k.bar((edge, y, level), (edge + side * .115, y, level - .078),
                  length - .23, .029, trim if i == 5 else 'zinc')
    _fan(k, x, y, z + height + .08, .36 * min(width, length))


def _access(k, x, y, z, width, height, side):
    # 只在阵列两端设检修门，铰链与锁扣均朝外。
    w, h = .46 * width, .78 * height
    k.box(x, y + side * .019, z, w, .038, h, 'zinc')
    k.box(x, y + side * .05, z, w - .09, .024, h - .09, 'steel')
    for dz in (-.31 * h, .31 * h):
        k.cyl(x - .5 * w + .044, y + side * .062, z + dz, .024, .118, 'iron', n=8, tier=2)
        k.cyl(x + .5 * w - .106, y + side * .076, z + dz, .031, .028, 'iron',
              axis='Y', n=6, tier=2)


def _plant(k, trim, tx, ty, rw, rd, h, rise, cut):
    # 平顶只用原机房顶面 (.465rw × .434rd)，让开低屋面花池及机组。
    # 斜顶设备沿高边走向布置，中心线取该直边的中点，避开两端切角。
    sign = 1 if rise >= 0 else -1
    x = tx + (.30 * rw * sign if rise else 0.)
    y = ty - sign * cut * rd * .5
    width = min(2.32, .128 * rw)
    length = min(6.48, .54 * rd * (1 - cut) if rise else .434 * rd - 1.70)
    count = 3 if length >= 5.7 else 2
    pitch = length / count
    height = .71 * width

    def bearing(u, v, w, d):
        # chisel 两端高差为 .88 depth。fold 的六角屋盖因低边抬高
        # 未必共面，任一三角剖分均在原坡面与两端连线之间。混凝土
        # 基脚穿入下界，水平压顶高于上界，避免依赖渲染器选择的对角线。
        drop = abs(rise) * (.5 - sign * (u - tx) / rw)
        half = abs(rise) * w / (2 * rw)
        low = h - (drop + half) * (1 if cut else .88)
        high = h - (drop - half) * .88
        cap = high + .145
        k.box(u, v, (low + cap) / 2, w, d, cap - low, 'concrete', tier=0)
        k.box(u, v, cap + .025, w + .048, d + .048, .05, 'zinc', tier=0)
        return cap + .05

    feet = [(u, bearing(u, y, .31, length + .08))
            for u in (x - .38 * width, x + .38 * width)]
    level = max(b for _, b in feet) + .18
    for j in range(count + 1):
        v = y - length / 2 + j * pitch
        if j == 0 or j == count:
            v += .13 if not j else -.13
        for u, base in feet:
            k.box(u, v, base + .02, .264, .244, .04, 'steel', tier=0)
            k.box(u, v, (level + base + .04) / 2, .122, .122, level - base - .04,
                  'iron', tier=0)
            for side in (-1, 1):
                k.cyl(u + side * .098, v, base + .055, .019, .03, 'iron', n=6, tier=2)
        k.box(x, v, level + .075, width + .06, .17, .15, 'zinc', tier=0)
        k.box(x, v, level + .175, width - .12, .162, .05, 'rubber', tier=0)
    deck = level + .20
    for i in range(count):
        _unit(k, x, y + (i + .5 - count / 2) * pitch, deck,
              width, pitch - .058, height, trim)
    for side in (-1, 1):
        _access(k, x, y + side * (length / 2 - .029), deck + height / 2, width, height, side)

    # 独立排风立管位于下坡侧，检修侧保留通道，风帽高于风机护网。
    u, v = x - sign * (width / 2 + 1.42), y + .28 * length
    base = bearing(u, v, .81, .81)
    lip = deck + height + .91
    k.cyl(u, v, base + .12, .37, .24, 'iron', top=.28, tier=0)
    k.cyl(u, v, (base + .24 + lip) / 2, .253, lip - base - .24, 'steel', n=24, tier=0)
    for z in (base + .29, (base + lip) / 2, lip - .045):
        _ring(k, u, v, z - .028, .277, .024, .056, trim, 1)
    k.cyl(u, v, lip + .012, .212, .024, 'rubber')
    for j in range(3):
        a = _tau * j / 3
        k.cyl(u + .232 * _cos(a), v + .232 * _sin(a), lip + .12, .019, .24,
              'iron', n=8, tier=0)
    k.cyl(u, v, lip + .31, .424, .14, 'zinc', top=.115, tier=0)


def build(k):
    if k.code not in _CODES:
        return
    entry, roof = _envelope(k.lot)
    trim = {'hotel': 'brass', 'office': 'patina', 'tower': 'steel'}[k.lot['type']]
    _entrance(k, trim, *entry)
    _plant(k, trim, *roof)
