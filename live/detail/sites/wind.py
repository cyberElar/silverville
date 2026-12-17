"""E1 三台风机的静态附件。沿用 energy.js 的 utility 局部坐标，机头朝 -Y。"""

import math as _m


_Y = 22.0
_AMBER = "#f7ba4a"
_TEAL = "#287f7a"
_IVORY = "#fffaf0"


def _prism(k, base, delta, mat, tier=1, caps=None):
    """截面法向与拉伸方向相同，凹轮廓传入已分解的端面。"""
    n = len(base)
    vertices = base + [tuple(a + b for a, b in zip(p, delta)) for p in base]
    faces = []
    for face in caps or (range(n),):
        faces.extend([tuple(reversed(face)), tuple(i + n for i in face)])
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(vertices, faces, mat, tier=tier)


def _ring(k, x, profile, mat, tier=1):
    # (半径, 标高) 逆时针闭合截面。原塔筒是顶点落在轴线上的十六棱台。
    vertices, faces = [], []
    n = len(profile)
    for i in range(16):
        a = i * _m.tau / 16
        vertices.extend((x + r * _m.cos(a), _Y + r * _m.sin(a), z) for r, z in profile)
        for j in range(n):
            u, v = i * n, (i + 1) % 16 * n
            t = (j + 1) % n
            faces.append((u + j, v + j, v + t, u + t))
    k.mesh(vertices, faces, mat, tier=tier)


def _tower(k, x, h):
    # 钢座顶面是外接半径 2.05 的正十二边形，法兰外径限制在其内切圆内。
    _ring(k, x, [(1.65, 1.595), (1.966, 1.595), (1.966, 1.677),
                 (1.942, 1.701), (1.65, 1.701)], "zinc", 0)
    for i in range(2, 23):  # 门槛下留出检修平台的宽度
        a = i * _m.tau / 24
        u, v = x + 1.82 * _m.sin(a), _Y - 1.82 * _m.cos(a)
        k.cyl(u, v, 1.713, .088, .028, "steel", n=12, tier=2)
        k.cyl(u, v, 1.764, .066, .078, "iron", n=6, tier=2)
        k.cyl(u, v, 1.818, .036, .036, "zinc", n=10, tier=2)

    # 原锥筒由 z=1.50、R=1.67 收至轮毂处 R=.71。环缝的两肩随锥度变化。
    def radius(z):
        return 1.67 - .96 * (z - 1.5) / (h - 1.5)

    for f in (1 / 3, 2 / 3):
        z = 1.5 + f * (h - 1.5)
        _ring(k, x, [(radius(z + dz) + dr, z + dz) for dr, dz in
                     ((-.01, -.08), (.024, -.08), (.043, -.04),
                      (.043, .04), (.024, .08), (-.01, .08))], "#adbfbe")

    # 偏航托圈从下往上扩口，止于机舱底板 h-1.18；避开前侧传动轴。
    _ring(k, x, [(.73, h - 1.64), (.806, h - 1.64), (.93, h - 1.49),
                 (.93, h - 1.41), (.73, h - 1.41)], "zinc", 0)
    _ring(k, x, [(.73, h - 1.414), (.889, h - 1.414), (.889, h - 1.32),
                 (.73, h - 1.32)], "rubber", 0)
    _ring(k, x, [(.73, h - 1.325), (.957, h - 1.325), (.99, h - 1.175),
                 (.73, h - 1.175)], "steel", 0)


def _stairs(k, x):
    # 支路顶 .315，九级升至 1.80。上平台前缘到门扇净深 1.30，留足外开空间。
    y0, run, rise = 16.24, .33, .165
    end = y0 + 8 * run
    for i in range(8):
        y, z = y0 + i * run, .315 + (i + 1) * rise
        k.box(x, y + .16, z - .023, 1.50, .32, .046, "zinc", tier=0)
        k.box(x, y + .034, z - .0045, 1.46, .049, .015, _AMBER, tier=2)
    k.box(x, end + .71, 1.766, 1.55, 1.42, .068, "steel", tier=0)
    k.box(x, end + .035, 1.7955, 1.46, .05, .015, _AMBER, tier=2)
    for s in (-1, 1):
        u = x + s * .77
        # 外置斜梁。起端埋入支路，末端与平台边梁搭接。
        _prism(k, [(u - .03, y0, .31), (u - .03, end, 1.63),
                   (u - .03, end, 1.84), (u - .03, y0, .52)], (.06, 0, 0), "iron", 0)
        k.box(u, 19.56, 1.678, .075, 1.38, .128, "iron", tier=0)
        k.box(u, 19.12, 1.297, .09, .09, .655, "zinc", tier=0)
        k.box(u, 19.12, .963, .22, .22, .04, "steel", bevel=.006, tier=0)
        k.beam((u, 19.12, 1.15), (u, 19.78, 1.64), .033, "zinc")
        for y, z in ((y0 + .06, .51), (y0 + 4 * run, 1.14), (end, 1.8), (20.16, 1.8)):
            k.cyl(u, y, z + .468, .033, 1.064, "steel", n=10)
        for dz, r, mat in ((.50, .022, "steel"), (1., .04, _AMBER)):
            k.beam((u, y0 + .06, .51 + dz), (u, end, 1.8 + dz), r, mat)
            k.beam((u, end, 1.8 + dz), (u, 20.16, 1.8 + dz), r, mat)


def _door_hardware(k, x):
    # 三副合页的两翼分别压在门框、门扇上，销轴在密封条外侧。
    for z in (2.092, 2.86, 3.56):
        for dx, width in ((-.551, .053), (-.454, .102)):
            k.box(x + dx, 20.165, z, width, .032, .119, "zinc", bevel=.005)
            for dz in (-.036, .036):
                k.cyl(x + dx, 20.144, z + dz, .012, .014, "steel",
                      n=6, axis="Y", tier=2)
        k.cyl(x - .517, 20.144, z, .023, .138, "steel", n=12)
        for dz in (-.072, .072):
            k.cyl(x - .517, 20.144, z + dz, .026, .012, "iron", n=12, tier=2)

    # 回弯执手下留出独立锁芯及拨钥匙的位置。
    u = x + .371
    k.box(u, 20.161, 2.803, .105, .041, .266, "iron", bevel=.008)
    k.cyl(u, 20.134, 2.85, .042, .019, "steel", axis="Y")
    k.cyl(u, 20.094, 2.85, .022, .068, "zinc", axis="Y")
    k.cyl(u - .07, 20.062, 2.85, .018, .172, "steel", axis="X")
    k.cyl(u - .14, 20.08, 2.85, .017, .045, "steel", axis="Y")
    k.cyl(u, 20.132, 2.731, .025, .022, "brass", axis="Y", tier=2)
    k.box(u, 20.119, 2.731, .008, .008, .028, "iron", tier=2)

    # 黄底触电警示牌。闪电轮廓共用一圈侧壁，正面朝 -Y。
    for y, r, depth, mat in ((20.181, .149, .018, "iron"),
                             (20.165, .124, .009, _AMBER)):
        _prism(k, [(x - r, y, 3.268 - r*.56), (x + r, y, 3.268 - r*.56),
                   (x, y, 3.268 + r*1.16)], (0, -depth, 0), mat, 2)
    bolt = [(-.046, 3.258), (.001, 3.258), (-.023, 3.212),
            (.045, 3.282), (-.002, 3.282), (.029, 3.36)]
    _prism(k, [(x + u, 20.158, z) for u, z in bolt], (0, -.008, 0), "iron", 2,
           caps=((0, 1, 4), (0, 4, 5), (1, 2, 3), (1, 3, 4)))


def _door(k, x):
    # 门套背面深入锥筒两侧的折面。外包边与门扇之间留 16 mm 的密封槽。
    k.box(x, 20.373, 2.824, 1.18, .31, 2.066, "iron", bevel=.034, tier=0)
    k.box(x, 20.205, 2.82, .998, .053, 1.965, _IVORY, bevel=.01, tier=0)
    for s in (-1, 1):
        k.box(x + s * .55, 20.201, 2.814, .07, .058, 2.008, "steel", bevel=.009)
        k.box(x + s * .507, 20.21, 2.82, .02, .029, 1.976, "rubber")
    k.box(x, 20.201, 3.837, 1.17, .058, .046, "steel", bevel=.007)
    # 门槛上沿比门底低 10.5 mm，迎水面斜向平台；不侵入开门弧线。
    _prism(k, [(x - .536, 20.055, 1.794), (x - .536, 20.259, 1.794),
               (x - .536, 20.259, 1.827), (x - .536, 20.136, 1.827),
               (x - .536, 20.055, 1.811)], (1.072, 0, 0), "steel")
    k.box(x, 20.171, 1.953, .901, .02, .164, "steel", bevel=.004)
    for dx in (-.405, 0, .405):
        for z in (1.903, 2.003):
            k.cyl(x + dx, 20.158, z, .011, .009, "zinc", n=8, axis="Y", tier=2)

    # 下进风百叶：折边侧框、暗色背网和向外落水的叶片。
    k.box(x, 20.164, 2.267, .609, .039, .324, "iron")
    for s in (-1, 1):
        k.box(x + s * .307, 20.133, 2.267, .029, .095, .331, "steel")
    for i in range(4):
        z = 2.138 + i * .071
        _prism(k, [(x - .295, 20.088, z), (x - .295, 20.151, z + .04),
                   (x - .295, 20.151, z + .058), (x - .295, 20.088, z + .018)],
               (.59, 0, 0), "zinc")
    k.box(x, 20.123, 2.44, .67, .117, .023, "steel", bevel=.004)
    k.box(x, 20.075, 2.419, .67, .019, .023, "zinc")
    _door_hardware(k, x)
    # 顺坡雨眉前沿下折；两侧三角撑落在门框上，不压门扇。
    _prism(k, [(x - .67, 19.9, 3.917), (x - .67, 20.55, 4.044),
               (x - .67, 20.55, 4.09), (x - .67, 19.9, 3.963)], (1.34, 0, 0), _TEAL)
    k.box(x, 19.908, 3.9, 1.34, .026, .052, "steel")
    for s in (-1, 1):
        u = x + s * .566
        k.beam((u, 20.24, 3.695), (u, 19.956, 3.938), .022, "zinc")


def _fence(k, x):
    # 在原二十边形台面内退 360 mm 锚固；正对支路的两跨敞开。
    posts = []
    for i in range(1, 20):
        a = i * _m.tau / 20
        u, v = x + 3.74 * _m.sin(a), _Y - 3.74 * _m.cos(a)
        posts.append((u, v))
        k.box(u, v, .968, .195, .165, .044, "zinc", rz=a, tier=0)
        k.cyl(u, v, 1.54, .043, 1.12, "iron", n=10, tier=0)
        k.cyl(u, v, 2.1, .053, .053, _AMBER, n=10, top=.041)
        for d in (-.069, .069):
            k.cyl(u + d * _m.cos(a), v + d * _m.sin(a), 1.001, .018, .026,
                  "steel", n=6, tier=2)
    for i, ((u, v), (p, q)) in enumerate(zip(posts, posts[1:])):
        a = (i + 1.5) * _m.tau / 20
        k.box((u + p) / 2, (v + q) / 2, 1.066, _m.hypot(p - u, q - v) - .073,
              .03, .14, _TEAL, rz=a)
        for z, r, mat, tier in ((1.382, .018, "steel", 1), (1.711, .019, "steel", 1),
                                (2.066, .031, _AMBER, 0)):
            k.beam((u, v, z), (p, q, z), r, mat, tier=tier)


def _outline(w, d, c):
    """机舱 XZ 截面，w、d 是半宽、半高，c 为边角折边。"""
    return [(w, -d+c), (w, d-c), (w-c, d), (-w+c, d),
            (-w, d-c), (-w, -d+c), (-w+c, -d), (w-c, -d)]


def _shell(k, x, h, y0, y1, outer, inner, mat, openings=None):
    """折边壳板。内外皮在开口处翻边相连，侧面和顶面均可留检修孔。"""
    verts = [(x + u, y, h + z) for size in (outer, inner)
             for y in (y0, y1) for u, z in _outline(*size)]
    faces = []

    def bridge(a, b):
        for i in range(4):
            j = (i + 1) % 4
            faces.append((a[i], a[j], b[j], b[i]))

    for i in range(8):
        j = (i + 1) % 8
        faces.extend([(i, j, j+16, i+16), (i+8, i+24, j+24, j+8)])
        face = (i, i+8, j+8, j)
        back = tuple(t + 16 for t in face)
        if not openings or i not in openings:
            faces.extend([face, back[::-1]])
            continue
        a, b, r = openings[i]
        start = len(verts)
        for w, d, _ in (outer, inner):
            for y, t in ((a, -r), (b, -r), (b, r), (a, r)):
                # 沿截面正向：右面向上，顶面向左，左面向下。
                u, z = {0: (w, t), 2: (-t, d), 4: (-w, -t)}[i]
                verts.append((x + u, y, h + z))
        rim = tuple(range(start, start + 4))
        lip = tuple(t + 4 for t in rim)
        bridge(face, rim)
        bridge(back[::-1], lip[::-1])
        bridge(rim, lip)
    k.mesh(verts, faces, mat, tier=0)


def _fairing(k, x, h):
    # 机体半宽/半高 1.325/1.18，原橙带为 1.34/1.20。接缝退进面板下，
    # 两侧压住底色；橙带前后的密封圈也覆盖原模型两道凸出的砖纹端面。
    wall = (1.321, 1.176, .018)
    cover = (1.370, 1.225, .075)
    edge = (1.355, 1.210, .047)
    seal = (1.361, 1.218, .033)
    bed = (1.317, 1.172, .015)
    # 机头最前端 Y=20.48。轴孔内切半径 .825，避开轮毂背面的回转包络。
    _shell(k, x, h, 20.48, 20.504, edge, (.825, .825, .483), _IVORY)
    _shell(k, x, h, 20.50, 20.955, cover, wall, _IVORY)
    _shell(k, x, h, 20.953, 20.979, edge, bed, "#59686c")
    _shell(k, x, h, 20.977, 23.110, cover, wall, _IVORY,
           {2: (21.4, 22.9, .64)})
    _shell(k, x, h, 23.108, 23.134, edge, bed, "#59686c")
    vent = (23.341, 24.659, .553)
    _shell(k, x, h, 23.132, 24.787, cover, wall, _IVORY, {0: vent, 4: vent})
    _shell(k, x, h, 24.785, 24.814, seal, bed, "iron")
    _shell(k, x, h, 24.812, 25.268, (1.385, 1.245, .075),
           (1.336, 1.196, .018), "#f04a20")
    _shell(k, x, h, 25.266, 25.295, seal, bed, "iron")
    _shell(k, x, h, 25.293, 25.4, cover, wall, _IVORY)

    # 独立尾盖压在深色密封垫上，四角快卸锁扣不跨越安全色带。
    for y, depth, size, mat in ((25.396, .023, edge, "iron"),
                                (25.417, .046, (1.333, 1.189, .103), _IVORY)):
        _prism(k, [(x + u, y, h + z) for u, z in reversed(_outline(*size))],
               (0, depth, 0), mat, 0)
    for s in (-1, 1):
        for dz in (-.965, .965):
            u = x + s * 1.115
            k.cyl(u, 25.47, h + dz, .057, .019, "zinc", axis="Y")
            k.cyl(u, 25.484, h + dz, .034, .014, "steel", axis="Y", tier=2)
            k.box(u, 25.492, h + dz, .041, .008, .009, "iron", tier=2)
        # 中段左右侧板的快卸紧固点沿上下翻边布置。
        for y in (21.112, 22.975):
            for dz in (-.965, .965):
                k.cyl(x + s * 1.376, y, h + dz, .042, .017, "steel", n=12,
                      axis="X", tier=1)
                k.cyl(x + s * 1.388, y, h + dz, .021, .011, "iron", n=6,
                      axis="X", tier=2)


def _nacelle(k, x, h):
    _fairing(k, x, h)
    # 前缘 Y=20.50，尾部橙色检修带 Y=24.80..25.28。进风口置于带前。
    for s in (-1, 1):
        u = x + s * 1.325
        k.box(u + s * .023, 24, h, .056, 1.33, 1.117, "iron", tier=0)
        for j in range(6):
            z = h - .431 + j * .17
            # 百叶向外下倾，截面在 XZ 平面，统一沿 +Y 拉伸。
            left, right = sorted((u + s * .042, u + s * .186))
            zl, zr = z + s * .045, z - s * .045
            _prism(k, [(left, 23.39, zl), (left, 23.39, zl + .038),
                       (right, 23.39, zr + .038), (right, 23.39, zr)],
                   (0, 1.22, 0), "steel")
        for v in (23.37, 24.63):
            k.box(u + s * .108, v, h, .19, .048, 1.12, _IVORY)
        k.box(u + s * .104, 24, h + .566, .23, 1.38, .051, _TEAL)
        for z in (-.84, 0, .84):
            # 两片铰链分别落在白色侧板和抬高 15 mm 的尾带上。
            k.box(u + s * .058, 24.736, h + z, .031, .115, .101, "zinc")
            k.box(u + s * .066, 24.864, h + z, .021, .115, .101, "zinc")
            k.cyl(u + s * .082, 24.8, h + z, .023, .124, "steel", n=10)
            for v in (24.726, 24.87):
                k.cyl(u + s * .085, v, h + z, .022, .027, "iron", n=6, axis="X", tier=2)

    # 顶部检修舱口、上翻止水边和两只回折拉手。
    roof = h + 1.18
    k.box(x, 22.15, roof + .047, 1.29, 1.51, .109, "zinc", tier=0)
    k.box(x, 22.15, roof + .112, 1.31, 1.53, .03, "rubber", tier=0)
    k.box(x, 22.15, roof + .169, 1.414, 1.63, .092, _IVORY, bevel=.018, tier=0)
    for s in (-1, 1):
        u = x + s * .427
        k.cyl(u, 22.963, roof + .135, .05, .234, "steel", axis="X", tier=2)
        for dx in (-.097, .097):
            k.cyl(u + dx, 21.55, roof + .26, .019, .1, "iron", n=8, tier=2)
        k.cyl(u, 21.55, roof + .31, .019, .222, "iron", axis="X", tier=2)

    # 尾部独立短桅，叉形超声测风探头无旋转件。另一侧为红色障碍灯。
    for s in (-1, 1):
        u = x + s * .74
        k.cyl(u, 24.15, roof + .04, .198, .095, "zinc", n=12, top=.157, tier=0)
    u = x - .74
    k.cyl(u, 24.15, roof + .264, .092, .36, "iron", n=12, tier=0)
    k.cyl(u, 24.15, roof + .526, .124, .18, "#ed3923", top=.106, tier=0)
    k.cyl(u, 24.15, roof + .63, .111, .037, "steel")
    u = x + .74
    k.cyl(u, 24.15, roof + .81, .062, 1.46, "steel", n=12, top=.044, tier=0)
    k.cyl(u, 24.15, roof + 1.565, .114, .096, "iron", n=12)
    for dx, dy in ((.18, 0), (-.18, 0), (0, .18), (0, -.18)):
        p = (u + dx, 24.15 + dy, roof + 1.752)
        k.beam((u, 24.15, roof + 1.57), p, .019, "zinc")
        k.cyl(p[0], p[1], p[2] + .025, .033, .069, "iron", n=10, tier=2)


def build(k):
    for x, h in ((-26.5, 38), (0, 42), (26.5, 38)):
        _tower(k, x, h)
        _stairs(k, x)
        _door(k, x)
        _fence(k, x)
        _nacelle(k, x, h)
