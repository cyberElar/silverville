"""旧城区 B1。采用 market 父组局部坐标，顾客从 -Y 侧看向柜台。"""

import math as _m


def _turned(k, x, y, profile, mat, tier, n=12):
    """沿 (半径, 高度) 轮廓车削。首末圆封口，允许灯罩及秤盘向内折返。"""
    circle = [(_m.cos(i * _m.tau / n), _m.sin(i * _m.tau / n)) for i in range(n)]
    points = [(x + r * u, y + r * v, z) for r, z in profile for u, v in circle]
    faces = [tuple(reversed(range(n)))]
    for base in range(0, len(points) - n, n):
        for i in range(n):
            a, b = base + i, base + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range(len(points) - n, len(points))))
    k.mesh(points, faces, mat, tier=tier)


def _panel(k, x, y, z, outline, depth, mat, tier, *, radial=False):
    """沿 Y 挤出正视图逆时针轮廓。带凹口的果标从内部中心点放射剖分。"""
    n = len(outline)
    points = [(x + u, y + offset, z + v)
              for offset in (-depth / 2, depth / 2) for u, v in outline]
    faces = []
    if radial:
        points.extend(((x, y - depth / 2, z), (x, y + depth / 2, z)))
    else:
        faces.extend((tuple(range(n)), tuple(reversed(range(n, n * 2)))))
    for a in range(n):
        b = (a + 1) % n
        faces.append((a, a + n, b + n, b))
        if radial:
            faces.extend(((2 * n, a, b), (2 * n + 1, b + n, a + n)))
    k.mesh(points, faces, mat, tier=tier)


def _brace(k, x, y, z, side, rise, half, depth, mat, tier):
    # 45° 斜撑，竖切面贴柱内侧，平切面顶住梁底。
    outline = [(0, -half), (-side * (rise + half), rise),
               (-side * (rise - half), rise), (0, half)]
    if side > 0:
        outline.reverse()
    _panel(k, x, y, z, outline, depth, mat, tier)


# 各果种从着地圈到果肩的截面，以及梗窝的深度。橘扁圆，梨收颈，苹果有五瓣果肩。
_FRUIT = (
    (('#ffab23', '#ffcd51', '#ff9426'), ((.039, 0), (.082, .017), (.116, .052),
        (.126, .078), (.130, .106), (.127, .133), (.117, .158), (.084, .199), (.036, .218)), .009),
    (('#b6cf42', '#d6db58', '#a0c738'), ((.044, 0), (.088, .016), (.117, .057),
        (.122, .081), (.120, .104), (.112, .135), (.099, .164), (.068, .216),
        (.059, .258), (.032, .277)), .006),
    (('#ef482c', '#ff6642', '#d92b34'), ((.052, 0), (.085, .019), (.114, .070),
        (.124, .098), (.129, .127), (.128, .154), (.121, .179), (.092, .213), (.052, .222)), .025),
)


def _leaf(k, x, y, z, a, length, lift, color):
    # 叶脊横切面折成菱形，叶根贴果梗，叶尖偏向一侧。
    c, s = _m.cos(a), _m.sin(a)
    section = ((0, 0, 0), (.48, -.26, lift), (.48, 0, lift + .015),
               (.48, .26, lift), (.48, 0, lift - .009), (1, .09, lift + .014))
    v = [(x + length * (c * r - s * w), y + length * (s * r + c * w), z + h)
         for r, w, h in section]
    faces = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
             (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    k.mesh(v, faces, color, tier=2)


def _fruit(k, x, y, kind, row, i):
    colors, profile, dimple = _FRUIT[kind]
    size = .951 + .084 * _m.sin(i * 1.7)
    a = i * 2.4
    c, s = _m.cos(a), _m.sin(a)
    n = (16, 12, 10)[row]
    base = 2.365
    crown = profile[-1][1]
    lean = (.006, .026, .012)[kind]
    # 前排保留两层过渡果腹；接地小圈和梗窝半采样，将三角面留给侧面轮廓。
    if row:
        profile = profile[:3] + profile[4:5] + profile[6:]
    vertices, faces = [], [tuple(reversed(range(n // 2)))]
    for ring, (radius, height) in enumerate(profile):
        t = height / crown
        count = n // 2 if ring in (0, len(profile) - 1) else n
        for j in range(count):
            theta = j * _m.tau / count + a
            lobes = .036 * _m.cos(5 * (theta - a)) if kind == 2 else 0
            r = size * radius * (1 + lobes)
            vertices.append((x + r * _m.cos(theta) + c * lean * t * t,
                             y + r * _m.sin(theta) + s * lean * t * t,
                             base + size * height))
        if ring == 0:
            continue
        # 相邻圈的顶点数比为 1:2、1:1 或 2:1。仅在对应边实际前进时生成三角形。
        upper = len(vertices) - count
        lower = upper - (n // 2 if ring == 1 else n)
        for j in range(n):
            b0 = lower + j * (upper - lower) // n
            b1 = lower + ((j + 1) % n) * (upper - lower) // n
            t0 = upper + j * count // n
            t1 = upper + ((j + 1) % n) * count // n
            if b0 != b1:
                faces.append((b0, b1, t1))
            if t0 != t1:
                faces.append((b0, t1, t0))
    tip = len(vertices)
    u, v, z = x + c * lean, y + s * lean, base + size * (crown - dimple)
    vertices.append((u, v, z))
    for j in range(count):
        faces.append((tip - count + j, tip - count + (j + 1) % count, tip))
    k.mesh(vertices, faces, colors[(i * 5 + row) % 3], tier=1 if row == 0 else 2)

    h = (.045, .064, .075)[kind]
    k.beam((u, v, z - .005), (u + .019 * c, v + .019 * s, z + h),
           .009, '#74422a', n=5, tier=2)
    root = (u + .014 * c, v + .014 * s, z + h * .72)
    _leaf(k, *root, a, .099, .022, '#71ad39')
    if row == 0 or i % 4 == 0:
        _leaf(k, *root, a + 2.52, .081, .012, '#419354')


def _label(k, x, y, kind):
    # 米白搪瓷框、墨绿底、果种浮雕。没有价格或虚构的文字。
    for w, h, depth, mat in ((.42, .161, .022, 'porcelain'), (.391, .137, .017, '#17483f')):
        cut = .051
        rim = ((-w + cut, -h), (w - cut, -h), (w, -h + cut), (w, h - cut),
               (w - cut, h), (-w + cut, h), (-w, h - cut), (-w, -h + cut))
        _panel(k, x, y - depth / 2, 2.119, rim, depth, mat, 1)
        y -= depth
    for side in (-1, 1):
        k.box(x + side * .25, y - .009, 2.119, .156, .018, .019, '#ffdc82', tier=2)

    # 从右下向上勾半边，镜像得到完整剪影。苹果的两瓣果肩之间留梗窝。
    profile = (
        ((.042, -.09), (.083, -.062), (.099, -.006), (.079, .046), (.035, .069)),
        ((.041, -.095), (.077, -.067), (.079, -.018), (.047, .032), (.027, .079)),
        ((.039, -.09), (.078, -.062), (.107, .013), (.092, .055), (.053, .076), (.014, .052)),
    )[kind]
    outline = profile + tuple((-r, h) for r, h in reversed(profile))
    _panel(k, x, y - .0095, 2.119, outline, .019,
           ('#ffb62a', '#cfed56', '#ff5344')[kind], 1, radial=True)
    _panel(k, x, y - .01, 2.119, ((0, .081), (.066, .085), (.105, .117),
                                   (.048, .112)), .02, '#92d755', 2)
    if kind == 0:
        for dx in (-.061, 0, .061):
            k.beam((x + dx, y - .026, 2.044 + abs(dx) * .52),
                   (x + dx * .21, y - .026, 2.114 + abs(dx) * .12),
                   .008, 'porcelain', n=5, tier=2)
    else:
        k.beam((x - .045, y - .026, 2.069), (x - .061, y - .026, 2.107),
               .011, 'porcelain', n=6, tier=2)


def _crate(k, x, y, j, seed):
    # 原色块 1.21 × 1.91，顶面 2.345。浅木侧条、衬纸和前板贴合三面。
    wood = '#e6ad69' if j % 2 else '#f0bf7a'
    k.box(x, y - 2.873, 2.1225, 1.22, .136, .445, wood, tier=1)
    k.box(x, y - 1.85, 2.355, 1.21, 1.91, .02, '#f1d8a4', tier=1)
    k.box(x, y - 2.873, 2.368, 1.31, .136, .046, '#ffda93', tier=1)
    for s in (-1, 1):
        # 外格靠柱的一侧留出原柱占据的 y=-2.715…-2.485。
        start = -2.465 if (j, s) in ((0, -1), (5, 1)) else -2.805
        for height, mat in ((2.011, 'oak'), (2.25, wood)):
            k.box(x + s * .63, y + (start - .895) / 2, height, .05, -.895 - start, .222, mat)
        k.box(x + s * .534, y - 2.959, 2.123, .082, .036, .43, 'oak')
        for z in (1.99, 2.266):
            k.cyl(x + s * .534, y - 2.987, z, .024, .02, 'brass', n=6, axis='Y', tier=2)
    _label(k, x, y - 2.941, j % 3)
    inset = .11 if j == 0 else -.11 if j == 5 else 0
    for row in range(3):
        for col in range(3):
            i = seed + row * 3 + col
            u = x + inset + (col - 1) * .322 + .021 * _m.sin(i * 7)
            v = y - 2.558 + row * .321 + .018 * _m.cos(i * 5)
            _fruit(k, u, v, j % 3, row, i)


def _pendant(k, x, y, enamel):
    # 罩口高于原布帘下沿，灯泡藏在翻边内，接线盒贴棚底。
    k.cyl(x, y, 4.428, .142, .084, 'iron', n=12, tier=0)
    k.cyl(x, y, 4.255, .03, .15, 'brass', n=8, tier=0)
    _turned(k, x, y, ((.12, 4.035), (.33, 3.84), (.37, 3.84), (.37, 3.88),
                       (.15, 4.08), (.105, 4.10), (.105, 4.18)), enamel, 0, 16)
    _turned(k, x, y, ((.068, 3.77), (.146, 3.826), (.173, 3.93), (.112, 4.035)), 'light', 1)
    k.cyl(x, y, 4.358, .072, .056, 'steel', n=12, tier=0)


def _scale(k, x, y, angle):
    # 弹簧秤挂在台内，读数面朝外。三根吊索落在秤盘卷边上。
    k.cyl(x, y, 4.43, .13, .08, 'iron', n=12)
    k.cyl(x, y, 4.154, .027, .472, 'steel', n=8)
    k.cyl(x, y, 3.61, .31, .19, 'brass', n=24, axis='Y')
    k.cyl(x, y - .111, 3.61, .267, .032, 'porcelain', n=24, axis='Y')
    for i in range(-4, 5):
        a = i * _m.pi / 6
        inner = .185 if i % 2 == 0 else .208
        k.beam((x + inner * _m.sin(a), y - .136, 3.61 + inner * _m.cos(a)),
               (x + .24 * _m.sin(a), y - .136, 3.61 + .24 * _m.cos(a)),
               .01, 'iron', n=6, tier=2)
    k.beam((x, y - .154, 3.61), (x + .202 * _m.sin(angle), y - .154,
                                3.61 + .202 * _m.cos(angle)), .012, 'red', n=6, tier=2)
    k.cyl(x, y - .156, 3.61, .038, .058, 'iron', n=10, axis='Y', tier=2)
    k.cyl(x, y, 3.262, .039, .084, 'steel', n=8)
    for i in range(3):
        a = i * _m.tau / 3
        k.beam((x, y, 3.232), (x + .36 * _m.cos(a), y + .36 * _m.sin(a), 2.958),
               .012, 'steel', n=6)
    _turned(k, x, y, ((.155, 2.814), (.37, 2.924), (.39, 2.966),
                       (.342, 2.966), (.149, 2.848)), 'steel', 1, 18)


def _basket(k, x, y, phase):
    # 外排转角悬盆在屋面投影内；盆沿三点吊挂，叶片从索间向外翻。
    k.cyl(x, y, 4.426, .112, .088, 'iron', n=10)
    k.cyl(x, y, 4.142, .022, .48, 'brass', n=8)
    for i in range(3):
        a = phase + i * _m.tau / 3
        k.beam((x, y, 3.92), (x + .396 * _m.cos(a), y + .396 * _m.sin(a), 2.61),
               .014, 'iron', n=6)
    _turned(k, x, y, ((.195, 2.222), (.308, 2.314), (.372, 2.535), (.424, 2.535),
                       (.424, 2.628), (.362, 2.628), (.362, 2.595)), 'red', 1)
    k.cyl(x, y, 2.61, .352, .03, 'walnut', n=12)
    for i in range(12):
        a = phase + (i + .5) * _m.tau / 12
        u, v = _m.cos(a), _m.sin(a)
        length = .50 + .12 * _m.sin(i * 2.1 + phase)
        crest = 2.88 + .12 * _m.cos(3 * i)
        # 菱形叶脉使上下表面均为实面，长叶越过盆口后向下弯曲。
        ring = ((.30, -.058, crest), (.30, 0, crest + .056),
                (.30, .058, crest), (.30, 0, crest - .036))
        leaf = ((.085, 0, 2.605), *ring, (length, 0, crest - .12))
        points = [(x + u * r - v * w, y + v * r + u * w, h) for r, w, h in leaf]
        faces = []
        for j in range(4):
            p, q = j + 1, (j + 1) % 4 + 1
            faces.extend(((0, p, q), (5, q, p)))
        k.mesh(points, faces, ('#469159', '#78a844', '#246751')[i % 3], tier=1 if i % 2 else 2)


def _stall(k, x, y, index):
    # 柜前包边和踢脚均止于柜身，不往人行区另加落地设施。
    k.box(x, y - 3.069, 1.831, 8.6, .088, .138, 'walnut', bevel=.014, tier=0)
    k.box(x, y - 3.086, .53, 8.56, .122, .165, 'iron', bevel=.016, tier=1)
    # 木板夹在踢脚与包边之间，压条跟随六只筐的分缝。
    for i in range(5):
        k.box(x, y - 3.052, .737 + i * .226, 8.55, .054, .214,
              ('#ca824b', '#da9557', '#e4a369')[i % 3], tier=1)
    for j in range(7):
        u = x + (j - 3) * 1.39
        k.box(u, y - 3.096, 1.189, .104, .034, 1.124, 'walnut', tier=1)
        for height in (.737, 1.641):
            k.cyl(u, y - 3.125, height, .028, .024, 'brass', n=6, axis='Y', tier=2)
    for j in range(6):
        _crate(k, x - 3.47 + j * 1.39, y, j, 37 * index + 11 * j)

    # 两根前柱净距 7.77。横梁靠棚底，斜撑和连接板收在柜台范围内。
    k.box(x, y - 2.6, 4.38, 7.77, .168, .18, 'walnut', tier=0)
    enamel = ('red', 'patina', 'iron', 'brass')[(index + int(index >= 4)) % 4]
    for s in (-1, 1):
        # 第二排靠两把咖啡伞的内柱，把连接板抬过伞裙，梁底标高保持不变。
        near_umbrella = y == -19 and abs(x + s * 4) == 13
        seat = 3.74 if near_umbrella else 3.54
        _brace(k, x + s * 3.885, y - 2.6, seat, s, 4.29 - seat, .084, .102, 'oak', 1)
        k.box(x + s * 4, y - 2.737, seat + .02, .2, .044, .38, 'brass')
        for z in (seat - .10, seat + .14):
            k.cyl(x + s * 4, y - 2.773, z, .035, .028, 'iron', n=6, axis='Y', tier=2)
        _pendant(k, x + s * 1.55, y - 2.035, enamel)
    if abs(x) == 30:
        _basket(k, x + _m.copysign(4.51, x), y - 1.44, .6 * index)
    else:
        _scale(k, x + _m.copysign(2.69, x), y - 2.30, -.86 + index * .23)


def _shop_shade(k, x, color):
    # 原篷下摆中心 y=7.42-1.73，底标高 4.85-.72-.27。按九道布幅收弧边。
    pitch = 12.9 / 9
    for i in range(9):
        outline = [(pitch * .496 * _m.sin(a * _m.pi / 10), -.158 * _m.cos(a * _m.pi / 10))
                   for a in range(-5, 6)]
        _panel(k, x + (i - 4) * pitch, 5.69, 3.86, outline, .058,
               'fabric' if i % 2 else color, 1)
    # 圆管托住斜布下表面，后端四副可拆支臂分别落在宽 .12 和 .14 的原窗框上。
    bottom = 4.85 + (5.87 - 7.42) * _m.tan(.27) - .08 / _m.cos(.27)
    h = bottom - .068 / _m.cos(.27)
    k.cyl(x, 5.87, h, .068, 12.83, 'brass', n=12, axis='X', tier=0)
    for offset in (-4.725, -1.5, 1.5, 4.725):
        u = x + offset
        face = 8.17 - (.18 if abs(offset) > 2 else .15)
        k.box(u, face - .029, 3.994, .114, .058, .48, 'iron')
        k.beam((u, face - .058, 3.952), (u, 5.87, h), .042, 'brass')
        for height in (3.827, 4.158):
            k.cyl(u, face - .07, height, .024, .024, 'steel', n=6, axis='Y', tier=2)


def _drip(k, x, y, z, width):
    # 贴于檐板正面上部的出挑压条，外沿向下折水，避开入口原金色横带。
    k.box(x, y - .086, z - .043, width, .172, .086, 'patina', tier=0)
    k.box(x, y - .15, z - .132, width, .044, .092, 'copper', tier=1)
    k.box(x, y - .029, z - .168, width, .058, .164, 'iron', tier=1)
    for s in (-1, 1):
        k.box(x + s * (width / 2 - .065), y - .19, z - .087, .102, .036, .158, 'brass', tier=2)


def _entrance(k):
    # 主雨棚底面 5.03-.315=4.715，门面最外框 y=5.19；不触及玻璃、拉手和门楣。
    _drip(k, 0, 1.70, 5.345, 17.2)
    for s in (-1, 1):
        x = s * 7.6
        # 四块压板抱住原 .33 方柱，保留柱芯。
        for t in (-1, 1):
            k.box(x, 2.3 + t * .2275, 4.615, .58, .125, .20, 'brass', bevel=.019, tier=0)
            k.box(x + t * .2275, 2.3, 4.615, .125, .33, .20, 'brass', bevel=.019, tier=0)
        _brace(k, x - s * .165, 2.3, 3.736, s, .875, .109, .125, 'patina', 0)
        k.box(x, 2.108, 3.78, .29, .054, .49, 'iron')
        for z in (3.622, 3.938):
            k.cyl(x, 2.06, z, .043, .042, 'brass', n=6, axis='Y', tier=2)
        k.box(s * 6.56, 2.3, 4.663, .39, .30, .104, 'brass', tier=0)
        # 侧翼顶板位于 y=9-.725，面向广场的露台栏板顶高 10.64+1.36。
        # 内端止于中厅第三层银色腰线 x=±(16.9/2+.105)，外端齐翼楼顶板。
        _drip(k, s * 23.14, 8.275, 10.64, 29.17)
        for i in range(-3, 4):
            k.box(s * 23 + 4 * i, 9.1, 12.055, 3.974, .33, .11, 'patina', bevel=.016, tier=1)
        _shop_shade(k, s * 16, '#c85b3d')
        _shop_shade(k, s * 30, '#409487')

    # 灯槽与木条各自贴在板底；外两根撑杆占用的区域留空。
    for i in range(-10, 11):
        x = i * .59
        if i % 4 == 0:
            k.box(x, 3.52, 4.656, .232, 2.88, .118, 'iron', tier=0)
            k.box(x, 3.52, 4.573, .146, 2.71, .048, 'light', tier=1)
            for s in (-1, 1):
                k.box(x, 3.52 + s * 1.396, 4.57, .186, .068, .054, 'brass', tier=2)
        else:
            k.box(x, 3.52, 4.639, .115, 2.88, .152, 'oak', bevel=.015, tier=1)


def build(k):
    if k.code != 'B1' or k.lot['type'] != 'market':
        return
    _entrance(k)
    for index in range(8):
        x = (-30, -17, 17, 30)[index % 4]
        _stall(k, x, -4 if index < 4 else -19, index)
