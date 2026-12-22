"""H02 · 西岸精品酒店。坐标为地块 20 的局部米制坐标。"""

from math import atan2 as _atan2, hypot as _hypot
from random import Random as _Random


def _envelope(lot):
    # facades._building 的 hotel / lod 0 分支。材料抽签也会推进几何随机流。
    rng = _Random(lot["seed"])
    for count in (7, 8, 7, 4, 6, 4):  # stone, pane, frame, roof, paint, plant
        rng.randrange(count)
    mode = rng.choice(("fold", "recede", "slab", "cut", "chisel"))
    rng.randrange(7)  # trim
    w, d = lot["w"] - 1.58, lot["d"] - 1.74 - .66
    roof = lot["h"] - min((lot["h"] - .16) * .12, rng.uniform(2.4, 5.))
    lobby = min(roof - .16, 4.86)
    floors = round((roof - .16 - lobby) / rng.uniform(3.4, 4.02))
    rng.uniform(.085, .208)
    rng.uniform(.07, .22)
    gap = rng.uniform(.092, .175)
    sign = rng.choice((-1, 1))
    cut = rng.uniform(.17, .37)
    if mode != "cut" or floors != 9:
        raise ValueError("H02 facade profile changed")
    # 依次取环上 5、0、1 号顶点。cut 在楼板处一次退台，窗墙本身垂直。
    chain = ((-.5, -.5 + cut), (-.5 + cut, -.5), (.5, -.5))

    def ring(t):
        inset = .1 if t > .82 else 0.
        dx, dy = inset * w * .35 * sign, inset * d * .16
        return tuple((x * w * (1 - inset) + dx,
                      y * d * (1 - inset) + .54 + dy) for x, y in chain)

    return w, lobby, roof, floors, gap, ring


def _prism(k, at, a, b, section, mat, tier):
    """沿开间挤出。截面按 (向外距离, 高度) 逆时针，左端法线为负沿街向。"""
    n = len(section)
    verts = [at(u, s, z) for u in (a, b) for s, z in section]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i + n, j + n, j))
    k.mesh(verts, faces, mat, tier=tier)


def _shade(k, x, y, tx, ty, head, half_glass, rows):
    # 斜切面也使用真实边的单位切向，正法向朝街。最低锚板比窗头高 50 mm。
    angle = _atan2(ty, tx)

    def at(u, s, z):
        return (x + tx * u + ty * s, y + ty * u - tx * s, head + .29 + z)

    half = half_glass + .115
    pitch = .228
    nose = .05 + (rows - 1) * pitch + .202
    for side in (-1, 1):
        u = side * (half_glass + .025)
        # 两片扁钢托臂承接每道叶片的平底折边。根部加焊三角肋，留出扳手空间。
        k.box(*at(u, .012, -.06), .146, .03, .36, "iron", rz=angle, tier=0)
        end = nose - .05
        k.box(*at(u, (.025 + end) / 2, -.041), .064, end - .025, .082,
              "patina", rz=angle, tier=0)
        _prism(k, at, u - .012, u + .012,
               ((.025, -.171), (.304, -.103), (.304, -.080), (.025, -.080)),
               "iron", 1)
        for z in (-.205, .071):
            k.beam(at(u, .025, z), at(u, .048, z), .018, "steel", n=6, tier=2)

    for i in range(rows):
        s = .05 + pitch * i
        # 有坡度的封闭铝翼，尾部留 26 mm 通风、清洗缝。前缘用铜绿收边。
        profile = ((s, .065), (s + .118, -.002), (s + .202, -.002),
                   (s + .202, .027), (s + .023, .109), (s, .109))
        _prism(k, at, -half, half, profile,
               "patina" if i == rows - 1 else "#c09361", 0)
    # 连续下翻滴水边避开臂端。
    k.box(*at(0, nose - .014, -.016), 2 * half - .012, .022, .032,
          "brass", rz=angle, tier=1)


def _rooms(k, lobby, roof, floors, gap, ring):
    base = .16 + lobby
    ground = ring(0.)
    for edge, rows in ((0, 4), (1, 3)):
        a, b = ground[edge:edge + 2]
        # 原 frontage 在退台之前定列数，两个高层也沿用；本楼未触发面数压缩。
        count = round(_hypot(b[0] - a[0], b[1] - a[1]) / 3.12)
        for floor in range(floors):
            before, after = floor / floors, (floor + 1) / floors
            z0, z1 = base + (roof - base) * before, base + (roof - base) * after
            head = z0 + .824 * (z1 - z0)
            a, b = ring(after)[edge:edge + 2]
            dx, dy = b[0] - a[0], b[1] - a[1]
            span = _hypot(dx, dy)
            half_glass = span / count * (.5 - gap)
            for j in range(count):
                t = (j + .5) / count
                _shade(k, a[0] + dx * t, a[1] + dy * t, dx / span, dy / span,
                       head, half_glass, rows)


def _hanger(k, x, wall, top):
    # 上锚点避开三折标志。两端耳座、销轴与中间调长套筒同轴定位。
    high = (x, wall - .096, top + .664)
    low = (x, wall - 1.163, top + .085)
    k.box(x, wall - .019, high[2], .212, .044, .258, "iron", tier=0)
    k.box(x, low[1], top + .016, .222, .237, .036, "iron", tier=0)
    k.box(x, wall - .085, high[2], .071, .099, .111, "patina", tier=0)
    k.box(x, low[1], top + .080, .071, .111, .102, "patina", tier=0)

    def along(t):
        return (x, high[1] + (low[1] - high[1]) * t,
                high[2] + (low[2] - high[2]) * t)

    for a, b, r, mat in ((.034, .414, .021, "iron"), (.41, .59, .037, "brass"),
                         (.586, .961, .021, "iron")):
        k.beam(along(a), along(b), r, mat, n=10, tier=0)
    for p in (high, low):
        k.cyl(*p, .028, .109, "steel", n=12, axis="X", tier=1)
        for side in (-1, 1):
            k.cyl(x + side * .058, p[1], p[2], .032, .014, "brass",
                  n=6, axis="X", tier=2)
    for side in (-1, 1):
        for dz in (-.087, .087):
            k.cyl(x + side * .072, wall - .049, high[2] + dz,
                  .015, .020, "steel", n=6, axis="Y", tier=2)
        k.cyl(x + side * .078, low[1], top + .042, .016, .020,
              "steel", n=6, tier=2)


def _soffit(k, cx, wall, width, underside):
    # 原雨棚下皮至玻璃只有 104.49 mm，吊顶、灯具分别下挂 54 和 76 mm。
    for bay in range(-2, 3):
        span = width / 5
        x = cx + span * bay
        for side in (-1, 1):
            k.box(x + side * span * .38, wall - .65, underside - .012,
                  .05, 1.18, .028, "iron", tier=1)
        for j in range(8):
            k.box(x, wall - .190 - j * .138, underside - .039,
                  span - .032, .121, .03, "walnut" if j in (0, 7) else "oak",
                  bevel=.004, tier=1)
        for offset in (-.47, .47):
            y = wall - .190 - .138 * 4
            k.cyl(x + offset, y, underside - .062, .055, .020, "brass", tier=1)
            k.cyl(x + offset, y, underside - .072, .042, .008, "light", tier=2)
    k.box(cx, wall - 1.275, underside - .032, width - .032, .046, .068,
          "brass", tier=0)


def _jamb(k, x, wall, right):
    # 304 mm 石材窗间墙内的门套、竖向壁灯和右侧读卡器。
    k.box(x, wall - .048, 2.044, .224, .102, 3.76, "patina", bevel=.012, tier=0)
    for side in (-1, 1):
        k.box(x + side * .087, wall - .108, 2.044,
              .022, .022, 3.716, "brass", tier=1)
    k.box(x, wall - .113, 2.47, .14, .034, 1.16, "iron", bevel=.006, tier=1)
    k.cyl(x, wall - .220, 2.47, .053, .914, "light", n=16, tier=1)
    for side in (-1, 1):
        z = 2.47 + side * .487
        k.box(x, wall - .145, z, .085, .038, .046, "brass", tier=1)
        k.cyl(x, wall - .220, z, .073, .068, "brass", tier=1)
        for dx in (-.049, .049):
            k.cyl(x + dx, wall - .136, 2.47 + side * .551,
                  .009, .016, "steel", n=6, axis="Y", tier=2)
    for dx in (-.064, .064):
        k.cyl(x + dx, wall - .220, 2.47, .009, .915, "brass", n=8, tier=2)
    if right:
        k.box(x, wall - .123, 1.271, .136, .055, .245, "iron", bevel=.01, tier=1)
        k.box(x, wall - .157, 1.297, .102, .018, .126, "glass", tier=2)
        k.box(x, wall - .156, 1.192, .052, .016, .01, "green", tier=2)


def _entrance(k, w, lobby, ring):
    left, right = ring(0.)[1:]
    cx, wall = (left[0] + right[0]) / 2, left[1]
    span = right[0] - left[0]
    bay = span / round(span / 3.12)
    width = min(w * .51, span * .87)
    z, half = .16 + lobby * .806, lobby * .059 / 2
    for side in (-1, 1):
        for ratio in (.145, .415):
            _hanger(k, cx + side * width * ratio, wall, z + half)
        _jamb(k, cx + side * bay / 2, wall, side > 0)
    _soffit(k, cx, wall, width, z - half)
    # 自动门感应器留在首根木条后的 129.5 mm 空档内。下沿实墙按两扇门分踢板。
    head = .16 + .755 * lobby
    k.box(cx, wall - .026, head + .048, .436, .058, .078, "iron", bevel=.01, tier=1)
    k.box(cx, wall - .063, head + .048, .311, .020, .042, "glass", tier=2)
    leaf = bay * (1 - 2 * .052) * .479
    for side in (-1, 1):
        x = cx + side * (bay * (.5 - .052) - leaf / 2)
        k.box(x, wall - .012, .37, leaf - .026, .03, .364, "brass", bevel=.005, tier=1)
        for dx in (-.54, 0, .54):
            for dz in (-.14, .14):
                k.cyl(x + dx, wall - .031, .37 + dz,
                      .009, .012, "steel", n=6, axis="Y", tier=2)


def build(k):
    lot = k.lot
    if k.code != "H02" or lot["type"] != "hotel" or lot["seed"] != 890230 or lot["lod"] != 0:
        return
    w, lobby, roof, floors, gap, ring = _envelope(lot)
    _rooms(k, lobby, roof, floors, gap, ring)
    _entrance(k, w, lobby, ring)
