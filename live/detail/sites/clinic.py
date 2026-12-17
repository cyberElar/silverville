"""C4 综合医院。米制地块局部坐标，门厅朝 -Y，屋面标高含广场的 0.36 m。"""

import math as _math


_BLUE = "#14587b"
_GUIDE = "#edaf35"
_DOOR = -5.0
_POSTS = (-15, -11, 1, 5)


def _prism(k, section, delta, mat, tier=1):
    """截面按沿挤出方向的外法线排序。"""
    n = len(section)
    vertices = list(section) + [tuple(a + b for a, b in zip(v, delta)) for v in section]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    k.mesh(vertices, faces, mat, tier=tier)


def _approach(k):
    # 横道宽 4.6，车道从 -18.30 开始。坡脚埋进铺地 15 mm，消除共面底。
    # 主坡净长 1.50，高差 0.10，两侧三角扇坡收至广场。
    x = _DOOR
    vertices = [(x + s * w, y, z)
                for w, y, z in ((3.68, -18.30, .345), (2.30, -16.575, .345),
                                (2.30, -18.30, .460))
                for s in (-1, 1)]
    k.mesh(vertices, [(0, 2, 3, 1), (0, 1, 5, 4), (4, 5, 3, 2),
                      (0, 4, 2), (1, 3, 5)], "concrete", tier=0)

    # 右门扇前的触觉引导，避开 (-5.6,-16) 的访客及原有 88 mm 铺装缝。
    guide = x + .59
    for i in range(-2, 3):
        u = guide + i * .075
        for a, b in ((-17.68, -16.82), (-16.78, -16.055), (-15.945, -15.16)):
            za, zb = (.366 + max(0., -y - 16.8) / 15 for y in (a, b))
            _prism(k, [(u - .017, a, za), (u - .017, a, za - .018),
                       (u - .017, b, zb - .018), (u - .017, b, zb)],
                   (.034, 0, 0), _GUIDE)
    for y0 in (-18.14, -15.05):
        for row in range(4):
            y = y0 + .078 * row
            h = .36 + max(0., -y - 16.8) / 15
            for col in range(-5, 6):
                k.cyl(guide + col * .078, y, h - .002, .017, .016, _GUIDE,
                      n=10, top=.012, tier=2)

    # 利用 shop() 右侧宽 140 mm 的实心门梃安装大面板开门钮。
    u = x + 1.5
    k.box(u, -14.507, 1.31, .13, .054, .31, _BLUE, bevel=.009)
    k.cyl(u, -14.546, 1.30, .054, .024, "steel", axis="Y")
    k.cyl(u, -14.566, 1.30, .042, .016, "porcelain", axis="Y", tier=2)
    k.box(u, -14.543, 1.415, .055, .018, .018, "light", tier=2)
    for z in (1.18, 1.44):
        k.cyl(u, -14.539, z, .007, .01, "steel", n=6, axis="Y", tier=2)


def _access_decal(k, x, z):
    # 圆贴朝 -Y。两扇的轮椅都朝右，只有滑移箭头镜像。
    k.cyl(x, -14.394, z, .216, .016, "porcelain", n=32, axis="Y")
    k.cyl(x, -14.410, z, .195, .016, _BLUE, n=32, axis="Y")
    y = -14.426
    k.cyl(x - .036, y, z + .119, .033, .016, "porcelain", axis="Y")

    # 同一平面内沿折线两侧放样。轮圈在膝部留口，避免小图标糊成实心圆。
    angles = [_math.pi * (.67 + 1.22 * i / 16) for i in range(17)]
    rim = [(x - .037 + r * _math.cos(a), v, z - .053 + r * _math.sin(a))
           for a in angles for r, v in ((.100, y + .008), (.100, y - .008),
                                        (.076, y - .008), (.076, y + .008))]
    faces = [(0, 1, 2, 3)]
    for i in range(0, len(rim) - 4, 4):
        for j in range(4):
            a, b = i + j, i + (j + 1) % 4
            faces.append((a, a + 4, b + 4, b))
    end = len(rim) - 1
    faces.append((end, end - 1, end - 2, end - 3))
    k.mesh(rim, faces, "porcelain")
    # 折角在同一条斜缝拼合，避免笔画端头重叠闪烁。
    def back_edge(h):
        return -.010 - .013 * h / .079, h

    for panel in (
        [(-.049, .079), (-.031, -.025), (-.010, 0), (-.023, .079)],
        [back_edge(.033), (.046, .033), (.046, .057), back_edge(.057)],
        [(-.031, -.025), (.060, -.025), (.077, 0), (-.010, 0)],
        [(.060, -.025), (.103, -.116), (.116, -.084), (.077, 0)],
        [(.103, -.116), (.149, -.095), (.139, -.074), (.116, -.084)],
    ):
        _prism(k, [(x + u, y + .008, z + h) for u, h in panel],
               (0, -.016, 0), "porcelain")


def _sliding_entry(k):
    # civic.js / shop(-5,13.5,12)：原深色玻璃外面 Y=-14.386，
    # X=±1.42，Z=.51..3.62。利用原玻璃，保留 ±.25 的两根拉手。
    x = _DOOR
    k.box(x, -14.431, .357, 2.84, .194, .018, "steel", bevel=.003)
    k.box(x, -14.409, 2.003, .016, .046, 3.234, "rubber", tier=0)
    for s in (-1, 1):
        mid = x + s * .714
        # 下部刷条、抗撞踢板、上吊轨及错台的压玻条。
        k.box(mid, -14.417, .376, 1.412, .038, .020, "rubber")
        k.box(mid, -14.423, .486, 1.412, .074, .20, "steel", bevel=.009, tier=0)
        k.box(mid, -14.415, 3.565, 1.412, .058, .11, "steel", bevel=.006, tier=0)
        for u, width in ((.034, .052), (1.384, .072)):
            k.box(x + s * u, -14.416, 2.048, width, .060, 2.924,
                  "steel", bevel=.006, tier=0)
        for u in (.070, 1.338):
            k.box(x + s * u, -14.397, 2.048, .020, .022, 2.924, "rubber")
        for h in (.596, 3.50):
            k.box(x + s * .704, -14.397, h, 1.248, .022, .020, "rubber")
        for u in (.105, 1.32):
            for h in (.486, 3.565):
                k.cyl(x + s * u, -14.464 if h < 1 else -14.448, h,
                      .014, .008, "zinc", n=8, axis="Y", tier=2)
        for h in (1.612, 2.248):
            k.cyl(x + s * .25, -14.3905, h, .039, .009,
                  "zinc", n=12, axis="Y", tier=2)

        # 双高度防撞标识。上排中断让开把手，贴纸与两侧色带之间留透明缝。
        k.box(x + s * .704, -14.394, 1.265, 1.248, .016, .051, "porcelain")
        k.box(x + s * .704, -14.394, 1.214, 1.248, .016, .025, "glass")
        h = 2.035
        _access_decal(k, x + s * 1.005, h)
        for a, b in ((.335, .761), (1.249, 1.328)):
            k.box(x + s * (a + b) / 2, -14.394, h, b - a, .016, .15, "glass")
            for dz in (-.090, .090):
                k.box(x + s * (a + b) / 2, -14.394, h + dz,
                      b - a, .016, .030, "porcelain")
        for u in (.448, .565):
            for t in (-1, 1):
                shape = [(-.009, .046), (.047, 0), (.093, 0), (.009, .070)]
                points = [(x + s * (u + a), -14.402, h + t * b) for a, b in shape]
                _prism(k, points if s == t else points[::-1], (0, -.016, 0), "porcelain")

    # 原门楣外表面 Y=-14.50，顶标高 3.795。检修盖板止于上亮窗下方。
    k.box(x, -14.563, 3.705, 2.836, .126, .170, "steel", bevel=.012, tier=0)
    for s in (-1, 1):
        k.box(x + s * .810, -14.636, 3.651, 1.15, .020, .021, "iron")
        k.cyl(x + s * 1.349, -14.632, 3.734, .016, .012, "iron",
              n=8, axis="Y", tier=2)
    # 双向感应器的下斜观察窗、遮檐和就绪灯，避开右梃现有开门钮。
    k.box(x, -14.688, 3.706, .446, .124, .134, "iron", bevel=.021)
    _prism(k, [(x - .175, -14.786, 3.723), (x - .175, -14.766, 3.661),
               (x - .175, -14.750, 3.661), (x - .175, -14.750, 3.723)],
           (.35, 0, 0), "solar")
    k.box(x, -14.773, 3.735, .384, .046, .024, "rubber", bevel=.004)
    k.cyl(x + .197, -14.756, 3.701, .012, .012, "light", axis="Y", tier=2)


def _sign(k):
    # 两支吊杆落在中间一跨的顶板上，牌底离广场 3.06 m。
    x, y, z = _DOOR, -16.61, 3.82
    for u in (x - .64, x + .64):
        k.box(u, y, 4.765, .17, .145, .05, "iron", tier=0)
        k.cyl(u, y, 4.515, .023, .45, "steel", n=10, tier=0)
        k.cyl(u, y, 4.255, .041, .07, "zinc", n=10, tier=0)
    k.box(x, y, z, 1.74, .14, .8, _BLUE, bevel=.024, tier=0)
    k.box(x, y - .081, z, .024, .022, .55, "steel")

    # 朝向过街行人的高对比轮椅图形与直行箭头，弧段留出膝部开口。
    face = y - .088
    def stroke(a, b, r=.022):
        k.beam((x + a[0], face, z + a[1]), (x + b[0], face, z + b[1]),
               r, "light", n=8)

    k.cyl(x - .52, face, z + .237, .061, .036, "light", axis="Y")
    for path in (((-.525, .154), (-.49, -.026), (-.305, -.026),
                  (-.217, -.197), (-.15, -.172)),
                 ((-.503, .077), (-.351, .077)),
                 ((.43, -.236), (.43, .216)), ((.24, .035), (.43, .225), (.62, .035))):
        for a, b in zip(path, path[1:]):
            stroke(a, b, .031 if a[0] > 0 else .023)
    angles = [_math.pi * (.64 + 1.26 * i / 14) for i in range(15)]
    arc = [(-.493 + .168 * _math.cos(a), -.102 + .168 * _math.sin(a)) for a in angles]
    for a, b in zip(arc, arc[1:]):
        stroke(a, b)


def _canopy(k):
    # 原棚底 4.79。梁在柱面间分段，给 -18.32 的原灯带留出独立空间。
    y = -17.5
    for a, b in zip((-16.43, *_POSTS), (*_POSTS, 6.43)):
        left = a + (.17 if a in _POSTS else 0)
        right = b - (.17 if b in _POSTS else 0)
        x, w = (left + right) / 2, right - left
        for z in (4.425, 4.765):
            k.box(x, y, z, w, .34, .05, "steel", tier=0)
        k.box(x, y, 4.595, w, .045, .29, "iron", tier=0)
        for u in (left + .025, right - .025):
            for s in (-1, 1):
                k.box(u, y + s * .092, 4.595, .05, .139, .29, "zinc")
                for h in (4.495, 4.695):
                    k.cyl(u, y + s * .17, h, .018, .017, "steel", n=6,
                          axis="Y", tier=2)

    for x in _POSTS:
        # 分片柱脚包板绕开 340 方柱。柱头双侧加腋，不下探至行车空间。
        for s in (-1, 1):
            k.box(x + s * .23, y, .396, .12, .58, .072, "iron")
            k.box(x, y + s * .23, .396, .34, .12, .072, "iron")
            for t in (-1, 1):
                u, v = x + s * .229, y + t * .229
                k.cyl(u, v, .442, .037, .02, "steel", n=12, tier=2)
                k.cyl(u, v, .47, .026, .036, "zinc", n=6, tier=2)
            edge = x + s * .17
            points = [(edge, y - .055, 4.00), (edge + s * .69, y - .055, 4.40),
                      (edge, y - .055, 4.40)]
            _prism(k, points[::-1] if s > 0 else points, (0, .11, 0), "zinc")
        for v in (y - .188, y + .188):
            k.box(x, v, 1.23, .34, .036, .185, _GUIDE, bevel=.006)

    # 后端接门厅首层挑板外缘，前端搭接横梁上翼缘或柱头。
    ribs = (-15, -13, -11, -8.75, -6.5, -3.5, -1.25, 1, 3, 5)
    for x in ribs:
        _prism(k, [(x - .065, -17.33, 4.79), (x - .065, -17.33, 4.58),
                   (x - .065, -14.375, 4.48), (x - .065, -14.375, 4.79)],
               (.13, 0, 0), "steel")
        k.box(x, -14.42, 4.4625, .27, .09, .035, "iron")
        for s in (-1, 1):
            k.cyl(x + s * .098, -14.42, 4.4365, .016, .017, "zinc", n=6, tier=2)
    for a, b in zip(ribs, ribs[1:]):
        u = (a + b) / 2
        for v in (-14.99, -16.55):
            if u == _DOOR and v == -16.55:
                continue
            k.cyl(u, v, 4.743, .156, .094, "iron")
            k.cyl(u, v, 4.683, .133, .026, "steel")
            k.cyl(u, v, 4.661, .107, .018, "light", tier=2)
    _sign(k)


def _offset_pipe(k, x, y, u, s):
    # 斜接截面沿相邻管段的角平分面相交，弯头和直管共用顶点。
    path = [(x, 5.07), (x, 4.09), (x - s * .18, 3.91),
            (u + s * .16, 3.88), (u, 3.72), (u, 3.57)]
    normals = []
    for (a, b), (c, d) in zip(path, path[1:]):
        length = _math.hypot(c - a, d - b)
        normals.append(((d - b) / length, (a - c) / length))
    n = 12
    vertices, faces = [], [tuple(reversed(range(n)))]
    for i, (a, b) in enumerate(path):
        p, q = normals[max(0, i - 1)], normals[min(i, len(normals) - 1)]
        factor = .071 / (1 + p[0] * q[0] + p[1] * q[1])
        for j in range(n):
            angle = _math.tau * j / n
            r = factor * _math.cos(angle)
            vertices.append((a + r * (p[0] + q[0]), y + .071 * _math.sin(angle),
                             b + r * (p[1] + q[1])))
            if i:
                m = (i - 1) * n
                v, w = m + j, m + (j + 1) % n
                faces.append((v, w, w + n, v + n))
    faces.append(tuple(range(len(vertices) - n, len(vertices))))
    k.mesh(vertices, faces, "steel")


def _rainwater(k, s):
    # 侧檐槽外翻边，落水管绕过端梁后贴外柱，在铺地内接雨水口。
    x = _DOOR + s * 11.62
    y = -17.5
    k.box(x, -16.52, 5.23, .24, 4.36, .04, "zinc", tier=0)
    k.box(x + s * .106, -16.52, 5.345, .028, 4.36, .19, "steel", tier=0)
    for v in (-18.685, -14.355):
        k.box(x - s * .014, v, 5.33, .212, .03, .16, "zinc")
    for v in (-18.42, -17.15, -15.88, -14.61):
        k.box(x, v, 5.19, .24, .06, .04, "iron")
        k.box(x + s * .135, v, 5.305, .03, .06, .27, "iron")
    u = _DOOR + s * 10.42
    k.cyl(x, y, 5.14, .079, .14, "zinc", top=.11)
    _offset_pipe(k, x, y, u, s)
    bottom = .59
    for z in (.92, 2.18, 3.543):
        top = z - .027
        k.cyl(u, y, (top + bottom) / 2, .071, top - bottom, "steel", n=12)
        k.box(u - s * .168, y, z, .164, .075, .054, "iron")
        k.cyl(u, y, z, .086, .054, "iron", n=12)
        k.cyl(u, y - .096, z, .017, .02, "zinc", n=6, axis="Y", tier=2)
        bottom = z + .027
    k.cyl(u, y, .40, .115, .08, "iron")
    k.cyl(u, y, .515, .091, .15, "zinc", n=12)


def _shades(k):
    # 主楼西南立面 39 m / 15 跨。只用左右各四跨，中央让开十字底板。
    # 在 440 / 800 mm 厚的层板端面安装，双叶下倾，投影不压窗头。
    for level in range(3, 7):
        z = .36 + 4.6 * level - .28
        for start in (1, 10):
            for i in range(start, start + 5):
                x = -24.5 + 2.6 * i
                k.box(x, -.905, z, .21, .06, .37, "zinc", tier=0)
                _prism(k, [(x - .036, -1.89, z - .086), (x - .036, -1.89, z - .14),
                           (x - .036, -.935, z - .175), (x - .036, -.935, z + .14)],
                       (.072, 0, 0), "iron", tier=0)
                for s in (-1, 1):
                    k.cyl(x + s * .074, -.947, z + s * .118, .018, .024,
                          "steel", n=6, axis="Y", tier=2)
                if i == start + 4:
                    continue
                # 挤压铝翼型，后缘留通风缝。截面在柱间终止，端头由夹板承托。
                for j in range(2):
                    back = -.99 - j * .454
                    high = z + .116 - j * .079
                    profile = [(-.414, -.134), (-.391, -.162), (-.058, -.074),
                               (0., -.032), (-.014, 0.), (-.35, -.092)]
                    _prism(k, [(x + .036, back + v, high + h) for v, h in profile],
                           (2.528, 0, 0), "porcelain" if j == 0 else "patina", tier=0)


def _ring(k, x, y, z, r, width, h, mat, tier=2):
    # 开孔环，避免使用圆盘盖住轴流风口。各环面均为平面四边形。
    n = 24
    vertices, faces = [], []
    for i in range(n):
        a = _math.tau * i / n
        for radius, dz in ((r, 0), (r, h), (r - width, h), (r - width, 0)):
            vertices.append((x + radius * _math.cos(a), y + radius * _math.sin(a), z + dz))
        for j in range(4):
            p, q = 4 * i, 4 * ((i + 1) % n)
            t = (j + 1) % 4
            faces.append((p + j, q + j, q + t, p + t))
    k.mesh(vertices, faces, mat, tier=tier)


def _fan(k, x, y, roof):
    # mech() 既有十边形风口顶面 +2.46、轮毂顶面 +2.54、盖板顶面 +2.315。
    base = roof + 2.46
    _ring(k, x, y, base, .38, .064, .066, "iron", tier=1)
    for i in range(7):
        # 叶根嵌在轴套外缘，沿弦向起坡，叶尖从原风口和上方网罩之间扫过。
        a = i * _math.tau / 7
        c, s = _math.cos(a), _math.sin(a)
        section = [(.365, -.066), (.795, -.025), (.96, .064), (.933, .242),
                   (.753, .226), (.365, .081)]
        blade = [(x + u * c - v * s, y + u * s + v * c, base + .029 + .18 * v)
                 for u, v in section]
        _prism(k, blade, (0, 0, .021), "zinc")

    # 可拆卸网罩，四个支脚落在叶轮外侧的银色盖板上。
    z = base + .155
    _ring(k, x, y, z, 1.148, .046, .042, "iron", tier=1)
    for i in range(4):
        a = i * _math.pi / 2
        u, v = x + 1.125 * _math.cos(a), y + 1.125 * _math.sin(a)
        k.cyl(u, v, base + .005, .039, .30, "steel", n=10)
        k.cyl(u, v, z + .055, .026, .026, "steel", n=6, tier=2)
    for i in range(1, 9):
        _ring(k, x, y, z, .13 * i, .015, .022, "steel")
    for i in range(8):
        a = (i + .5) * _math.pi / 4
        k.beam((x + .07 * _math.cos(a), y + .07 * _math.sin(a), z + .034),
               (x + 1.104 * _math.cos(a), y + 1.104 * _math.sin(a), z + .034),
               .012, "zinc", n=8, tier=2)
    k.cyl(x, y, z + .034, .077, .034, "iron", n=12, tier=2)


def _plant(k):
    roof = .36 + 3 * 4.5 + .48
    for number, x in enumerate((22.65, 26, 29.35), 1):
        for y in (14.75, 17.25):
            _fan(k, x, y, roof)

        # 迎向低屋面空地的进气百叶和独立检修门。保留原机柜作暗色背衬。
        u, z = x - .435, roof + 1.08
        for s in (-1, 1):
            k.box(u + s * 1.09, 13.185, z, .08, .23, 1.76, "steel", tier=0)
            k.box(u, 13.185, z + s * .845, 2.10, .23, .07, "zinc")
        for i in range(11):
            h = z - .708 + .14 * i
            _prism(k, [(u - 1.05, 13.085, h), (u - 1.05, 13.085, h - .034),
                       (u - 1.05, 13.265, h + .06), (u - 1.05, 13.265, h + .094)],
                   (2.10, 0, 0), "porcelain")
        door = x + 1.125
        k.box(door, 13.266, z, .755, .068, 1.76, "zinc", bevel=.012, tier=0)
        for dz in (-.58, .58):
            k.cyl(door + .37, 13.223, z + dz, .03, .165, "steel", n=10)
        for dz in (-.10, .10):
            k.box(door - .275, 13.19, z + dz, .032, .084, .033, "iron", tier=2)
        k.cyl(door - .275, 13.148, z, .018, .23, "iron", n=8, tier=2)
        k.box(door, 13.218, z + .465, .29, .028, .146, "iron", tier=2)
        for i in range(number):
            k.box(door - .092 + i * .092, 13.195, z + .465,
                  .044, .018, .082, _GUIDE, tier=2)


def build(k):
    if k.code != "C4" or k.lot.get("type") != "hospital":
        return
    _approach(k)
    _sliding_entry(k)
    _canopy(k)
    for s in (-1, 1):
        _rainwater(k, s)
    _shades(k)
    _plant(k)
