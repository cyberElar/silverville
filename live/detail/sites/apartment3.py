"""旧城区 A03，大学街。坐标以地块中心为原点，负 Y 临街。"""

import math as _m
from random import Random as _Random


_CEDAR = ("#9d7452", "oak", "#b58760", "#a67a53")
_LEAVES = (("#426957", "#789954"), ("#41655e", "#87aa88"),
           ("#657736", "#a2ad56"))


def _whorl(k, x, y, z, radius, rise, angle, count, mat, tier):
    """一轮厚叶。沿叶脉在半程处起拱，每片叶有独立的封闭菱形截面。"""
    verts, faces = [], []
    for i in range(count):
        a = angle + i * _m.tau / count
        u, v = _m.cos(a), _m.sin(a)
        r = radius * (.92 + .08 * _m.sin(3 * a))
        h = rise * (.90 + .10 * _m.cos(5 * a))
        w = r * (.26 if count > 6 else .35)
        t = max(.008, .085 * r)
        stem = .09 * r
        j = len(verts)
        verts.extend(((x + stem*u, y + stem*v, z),
                      (x + .54*r*u - w*v, y + .54*r*v + w*u, z + .61*h),
                      (x + .54*r*u, y + .54*r*v, z + .61*h + t),
                      (x + .54*r*u + w*v, y + .54*r*v - w*u, z + .61*h),
                      (x + .54*r*u, y + .54*r*v, z + .61*h - t),
                      (x + r*u, y + r*v, z + h)))
        for s in range(4):
            b, c = j + 1 + s, j + 1 + (s + 1) % 4
            faces.extend(((j, c, b), (j + 5, b, c)))
    k.mesh(verts, faces, mat, tier=tier)


def _plant(k, x, y, z, radius, variant, bloom):
    outer, heart = _LEAVES[variant % 3]
    a = variant * 2.4
    h = radius * (1.37, 1.05, 1.62)[variant % 3]
    _whorl(k, x, y, z - .008, radius, h * .63, a, 9, outer, 0)
    _whorl(k, x, y, z - .006, radius * .62, h, a + .32, 6, heart, 1)
    if bloom:
        tip = z + h + .105
        k.cyl(x, y, (tip + z)/2, .008, tip - z, "green", n=7, tier=2)
        _whorl(k, x, y, tip - .005, .047, .031, a, 6,
               ("#efad49", "#e88a6e", "porcelain")[variant % 3], 2)
        k.cyl(x, y, tip + .006, .016, .022, "#c68326", n=9, tier=2)


def _trough(k, x, y, bottom, w, d, h, flare, mat):
    """折边种植槽，上口向内回折，再下翻到土面。四角按 +Z 看逆时针。"""
    verts, faces = [], [(3, 2, 1, 0)]
    for inset, dz in ((flare, 0), (0, h), (.023, h), (.023, h - .033)):
        verts.extend((x + sx*(w/2 - inset), y + sy*(d/2 - inset), bottom + dz)
                     for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
    for j in (0, 4, 8):
        for i in range(4):
            a, b = j + i, j + (i + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.append((12, 13, 14, 15))
    k.mesh(verts, faces, mat, tier=0)
    soil = bottom + h - .017
    k.box(x, y, soil - .008, w - .048, d - .048, .016, "#48392c", tier=0)
    return soil


def _wall_garden(k, x, wall, floor, face, style):
    # 窗间墙宽 5.1 × .22 = 1.122，含两旁石窗台仍余 .917。
    # 托架最下缘也高于栏杆。槽口距阳台面 1.555 m，背后留通风缝。
    z = floor + 1.33

    def out(distance):
        return wall + face * distance

    for dz in (-.175, .415):
        k.box(x, out(.016), z + dz, .766, .032, .072, "iron", tier=0)
    for i in range(-3, 4):
        crown = (.76 - abs(i)*.074, .64 + i*.046, .64 - i*.046)[style % 3]
        k.box(x + i*.115, out(.047), z + (crown - .24)/2,
              .102, .03, crown + .24, _CEDAR[(style + i) % 4], bevel=.004, tier=0)
    for side in (-1, 1):
        u = x + side*.23
        k.box(u, out(.074), z - .10, .059, .024, .23, "iron", tier=0)
        k.box(u, out(.23), z, .052, .288, .03, "iron", tier=0)
        k.beam((u, out(.086), z - .132), (u, out(.32), z - .015), .016, "zinc")
        k.box(u, out(.384), z + .026, .052, .020, .082, "iron", tier=2)
        for dist, dz in ((.092, -.19), (.068, .415)):
            k.cyl(u, out(dist), z + dz, .014, .012, "brass", n=6, axis="Y", tier=2)
    y = out(.245)
    soil = _trough(k, x, y, z + .015, .756, .284, .21, .038,
                   ("patina", "porcelain", "red")[style % 3])
    for j in (-1, 0, 1):
        _plant(k, x + j*.231, y, soil, .115 if j == 0 else .102,
               style + j, j == style % 3 - 1)


def _roof_bed(k, x, y, deck, style):
    # 三道橡胶隔振垫承托锌槽，架空排水。槽端留有带盖补水管。
    for dx in (-1.28, 0, 1.28):
        k.box(x + dx, y, deck + .018, .19, .99, .036, "rubber", tier=0)
        k.box(x + dx, y, deck + .073, .14, .95, .074, "iron", tier=0)
    soil = _trough(k, x, y, deck + .11, 3.16, 1.12, .35, 0, "zinc")
    for side in (-1, 1):
        for dx in (-1.45, 0, 1.45):
            k.box(x + dx, y + side*.577, deck + .284, .072, .034, .33, "iron")
            for dz in (.184, .384):
                k.cyl(x + dx, y + side*.628, deck + dz, .015, .012,
                      "steel", n=6, axis="Y", tier=2)
        for j in range(3):
            k.box(x, y + side*.608, deck + .184 + j*.10, 3.14, .028, .088,
                  _CEDAR[(j + style) % 4], bevel=.004, tier=1)
    pipe = x + (-1 if style % 2 else 1)*1.47
    k.cyl(pipe, y, soil + .068, .046, .136, "iron", n=12)
    k.cyl(pipe, y, soil + .148, .058, .024, "brass", n=12, tier=2)
    for row in (-1, 1):
        for j in range(6):
            u = x + (j - 2.5)*.481 + row*.047
            v = y + row*.26 + .026*_m.sin(j + style)
            variant = j + style*3 + row
            _plant(k, u, v, soil, .205 + .024*_m.cos(variant), variant,
                   (j + style + row) % 3 == 0)


def _address(k, wall):
    """门左侧木底牌。黄铜 A03 为有厚度的独立笔画。"""
    x, z = -1.763, 1.55
    k.box(x, wall - .019, z, .556, .038, .31, "iron")
    k.box(x, wall - .059, z, .634, .042, .386, "walnut", bevel=.007)
    for s in (-1, 1):
        for t in (-1, 1):
            k.cyl(x + s*.281, wall - .085, z + t*.157, .011, .01,
                  "brass", n=6, axis="Y", tier=2)

    def letter(points, front):
        # 仅对外轮廓和字腔封边，笔画接头没有内部重面。
        verts = [(x + u, wall - offset, z + v)
                 for offset in (.097, .08) for u, v in points]
        n = len(points)
        edges = [(f[j-1], b) for f in front for j, b in enumerate(f)]
        back = [tuple(i+n for i in reversed(f)) for f in front]
        sides = [(a, a+n, b+n, b) for a, b in edges if (b, a) not in edges]
        k.mesh(verts, front + back + sides, "brass", tier=1)

    letter([(-.244, -.099), (-.219, -.099), (-.199, -.035), (-.137, -.035),
            (-.117, -.099), (-.092, -.099), (-.155, .099), (-.181, .099),
            (-.192, -.013), (-.168, .062), (-.144, -.013)],
           [(0, 1, 2), (0, 2, 8), (0, 8, 7), (8, 9, 7), (7, 9, 6),
            (9, 10, 6), (10, 5, 6), (3, 5, 10), (3, 4, 5), (2, 3, 10, 8)])
    letter([(-.061, -.099), (.061, -.099), (.061, .099), (-.061, .099),
            (-.039, -.077), (.039, -.077), (.039, .077), (-.039, .077)],
           [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    letter([(.107, -.099), (.229, -.099), (.229, .099), (.107, .099),
            (.107, .077), (.207, .077), (.207, .011), (.107, .011),
            (.107, -.011), (.207, -.011), (.207, -.077), (.107, -.077)],
           [(0, 1, 10, 11), (1, 9, 10), (1, 6, 9), (1, 2, 6),
            (2, 5, 6), (2, 3, 4, 5), (6, 7, 8, 9)])


def _entrance(k, front):
    # 原锌雨棚底 .16 + 2.78 - .125。木条避开门楣，最低处高于门上亮窗。
    underside = 2.815
    for offset in (.25, .94, 1.63):
        k.box(0, front - offset, underside - .009, 3.19, .056, .018, "iron")
    for i in range(-13, 14):
        k.box(i*.118, front - .94, underside - .03, .097, 1.59, .024,
              _CEDAR[i % 4], bevel=.003, tier=1)
    for side in (-1, 1):
        x = side*1.79
        k.box(x, front - .88, underside - .07, .126, 1.76, .14, "oak", bevel=.01, tier=0)
        k.box(x, front - .025, 2.365, .164, .05, .59, "iron")
        k.box(x, front - 1.30, 2.655, .145, .25, .04, "iron")
        k.beam((x, front - .05, 2.19), (x, front - 1.30, 2.635), .042, "zinc", n=12)
        for z in (2.12, 2.57):
            for dx in (-.052, .052):
                k.cyl(x + dx, front - .06, z, .015, .02, "steel", n=6, axis="Y", tier=2)
    k.box(0, front - 1.876, 2.925, 4.42, .032, .174, "oak", bevel=.005, tier=0)
    k.box(0, front - 1.89, 2.825, 4.44, .060, .026, "patina")
    _address(k, front)


def build(k):
    lot = k.lot
    if k.code != "A03" or lot["seed"] != 104541:
        return
    # 与 _Lot.apartment 的前两次抽样和 _Lot.pt 的 Z 偏移保持一致。
    rng = _Random(lot["seed"])
    storey = rng.uniform(3.06, 3.45)
    setback = rng.randrange(6, 10)
    front, rear = -lot["d"]/2 + 3.25, min(lot["d"]/2 - 2.1, 8.6)
    pitch = min(lot["w"] - 4, 25.5) / 5
    _entrance(k, front)
    # (层索引，前后面，窗间墙相对开间数)，仅选已有阳台内的实墙。
    bays = ((1, -1, -.5), (1, 1, 1.5), (2, -1, -1.5), (3, -1, 1.5),
            (3, 1, -.5), (4, 1, -1.5), (5, -1, .5), (6, -1, -.5),
            (6, 1, .5), (7, -1, -1.5), (7, 1, .5), (7, -1, 1.5),
            (8, 1, 1.5), (9, -1, .5), (9, 1, -1.5))
    for style, (level, face, bay) in enumerate(bays):
        wall = (front if face < 0 else rear) - face*(1.32 if level >= setback else 0)
        _wall_garden(k, bay*pitch, wall, .16 + level*storey + .16, face, style)

    # 原锌面标高，机房前后各两槽，整个正 X 屋面留给光伏。
    for i, x in enumerate((-8.8, -4.6)):
        for sign in (-1, 1):
            _roof_bed(k, x, (front + rear)/2 + sign*4.48, .16 + 10*storey + .295,
                      2*i + (sign > 0))
