"""D5 西侧回水湾东岸的田埂。旧城区世界坐标，单位米。"""

from math import cos as _cos, sin as _sin, tau as _tau
from random import Random as _Random


# plain.py 的第二圈田面约 .020，sky.js 在这里约 .09。
# 土坡、根系及桩脚均穿过两种地表。埂中心西弯，给旧水湾东岸留草带。
_TRACK = (
    (1208, -121.5), (1246, -121.5), (1256, -124), (1280, -134),
    (1304, -142), (1322, -146), (1344, -146), (1362, -142),
    (1380, -135), (1400, -124), (1410, -121.5), (1447, -121.5),
)

# 对照 wetlands 的树冠西界收短垄头，保留林缘回转带。
_LIMIT = (
    (1208, -51), (1318, -32), (1334, -36), (1356, -54),
    (1372, -67), (1385, -76), (1395, -84), (1414, -84),
    (1432, -97), (1447, -98),
)


def _at(line, y):
    for (a, x), (b, u) in zip(line, line[1:]):
        if a <= y <= b:
            return x + (u - x) * (y - a) / (b - a)
    raise ValueError(y)


def _loft(k, rings, mat, tier):
    """沿行进方向看向来处，截面逆时针。非平面侧壁拆三角。"""
    n = len(rings[0])
    vertices = [p for ring in rings for p in ring]
    faces = [tuple(reversed(range(n)))]
    for base in range(0, len(vertices) - n, n):
        for i in range(n):
            a, b = base + i, base + (i + 1) % n
            faces.extend(((a, b, b + n), (a, b + n, a + n)))
    faces.append(tuple(range(len(vertices) - n, len(vertices))))
    k.mesh(vertices, faces, mat, tier=tier)


def _track(k):
    # 两道碎石车辙之间保留草脊。南北端分别降坡接回原草甸。
    samples = [(1208, .008), (1210, .26)]
    samples.extend((y, .26) for y, _ in _TRACK[1:-1])
    samples.extend(((1445, .26), (1447, .008)))
    for offset, profile, mat in (
        (0, ((-1.91, -.05), (1.91, -.05), (1.32, .76),
             (1.10, .91), (0, 1), (-1.10, .91), (-1.32, .76)), '#87904e'),
        (-.83, ((-.24, .72), (.24, .72), (.19, 1.02), (-.19, 1.02)), '#aa9067'),
        (.83, ((-.24, .72), (.24, .72), (.19, 1.02), (-.19, 1.02)), '#a48960'),
    ):
        rings = []
        for y, h in samples:
            x = _at(_TRACK, y) + offset
            rings.append([(x - u, y, h + .26 * (v - 1) if offset else
                           (h * v if v > 0 else v)) for u, v in profile])
        _loft(k, rings, mat, 0)


def _fence(k, y0, bays, hardware):
    # 横板装在田侧，留 12 mm 胀缩缝。两段共用的柱各吃板约 64 mm。
    x = -119.5
    for i in range(bays + 1):
        y = y0 + 2.5 * i
        end = i in (0, bays)
        width = .19 if end else .14
        z = 1.49 if end else 1.37 + .018 * _sin(i * 4)
        k.box(x, y, (z - .55) / 2, .16, width, z + .55, 'walnut', tier=0)
        # 排水的双坡柱帽，木纹端面藏在挑檐下。
        w = width / 2 + .013
        _loft(k, [[(x + u, y + v, h) for v, h in
                   ((-w, z - .016), (w, z - .016), (w, z + .017),
                    (0, z + .066), (-w, z + .017))] for u in (-.096, .096)],
              '#77604a', 1)
        for h in (.55, 1.16):
            if i < bays:
                k.box(x + .102, y + 1.25, h, .046, 2.488, .145, 'oak', tier=0)
            if hardware:
                for v in (-.041, .041):
                    if (v < 0 and not i) or (v > 0 and i == bays):
                        continue
                    k.cyl(x + .13, y + v, h, .019, .012, 'iron', n=6, axis='X', tier=2)


def _gate(k):
    # 净开口 3.81 m。门扇向田内转开 90°，斜撑由下铰端托住自由端。
    y = 1222.5
    x0, x1 = -119.29, -115.85
    for x in (x0, x1):
        k.box(x, y, .91, .11, .09, 1.14, 'walnut', tier=0)
    for h in (.46, .9, 1.36):
        k.box((x0 + x1) / 2, y, h, x1 - x0 - .11, .09, .12, 'oak', tier=0)
    k.bar((x0, y - .073, .46), (x1, y - .073, 1.36), .058, .108, 'oak', tier=1)
    for h in (.46, 1.36):
        # 柱耳、转轴、套筒及压在内侧的长铰带。
        k.box(-119.409, y + .055, h - .078, .045, .076, .19, 'iron')
        k.box(-119.37, y + .056, h - .084, .096, .067, .034, 'iron')
        k.cyl(-119.37, y + .056, h, .013, .217, 'steel', n=10)
        k.cyl(-119.37, y + .056, h, .026, .128, 'iron', n=12)
        k.box(-119.09, y + .055, h, .56, .022, .067, 'iron')
        for x in (x0, x0 + .19, x0 + .41, x1):
            back = .108 if (x == x0 and h < 1) or (x == x1 and h > 1) else .051
            k.cyl(x, y - back, h, .021, .014, 'zinc', n=8, axis='Y', tier=2)
    # 停门柱与回钩，田间作业时防止门扇受风回摆。
    k.box(x1, y - .111, .37, .114, .116, 1.38, 'walnut')
    k.cyl(x1, y - .112, 1.08, .016, .058, 'steel', n=10, tier=2)
    k.beam((x1, y - .112, 1.1), (x1, y + .079, 1.1), .012, 'iron', tier=2)
    k.beam((x1, y + .079, 1.1), (x1, y + .079, 1.016), .012, 'iron', tier=2)


def _ridge(k, rng, y, start, end, crop):
    # 垄沟露出原田面，垄尾收窄降低。刈后草行单独起伏，不铺底板。
    soil = rng.choice(('#806044', '#72573f', '#8d6a49'))
    straw = rng.choice(('#bba059', '#d1b36d', '#b79953'))
    profile = ((-.58, -.04), (.58, -.04), (.45, .18), (.28, .31),
               (-.28, .31), (-.45, .18))
    if not crop:
        profile = ((-.77, -.04), (.77, -.04), (.47, .27), (.08, .41), (-.43, .29))
    rings = []
    count = max(2, round((end - start) / 7))
    for i in range(count + 1):
        x = start + (end - start) * i / count
        dy = .045 * _sin(x * .29 + y * .07)
        h = 1 if crop else rng.uniform(.75, 1.08)
        rings.append([(x, y + dy + u, v * h) for u, v in profile])
    def taper(ring, d):
        return [(x + d, y + (v - y) * .68, z * .32) for x, v, z in ring]

    rings.insert(0, taper(rings[0], -.58))
    rings.append(taper(rings[-1], .58))
    _loft(k, rings, soil if crop else straw, 0)
    if not crop:
        return
    # 两侧叶缘向外翻。以缺株打断连片冠层，近端留出单株的位置。
    x = start + (3.7 if y < 1231 else .22)
    color = rng.choice(('#69803d', '#597438', '#768b43', '#8c9845'))
    while x < end - 1:
        stop = min(end - .18, x + rng.uniform(9, 21))
        # 近处逐株起伏，远处按数株一簇保留不齐的轮廓。
        n = max(2, round((stop - x) / (.66 if y < 1231 and x < -107 else 2.47)))
        rings = []
        for i in range(2 * n + 1):
            u = x + (stop - x) * i / (2 * n)
            height = rng.uniform(.32, .5) if i % 2 else rng.uniform(.19, .27)
            width = rng.uniform(.39, .54) if i % 2 else rng.uniform(.27, .36)
            c = y + rng.uniform(-.06, .06)
            rings.append([(u, c + v * width, .25 + t * height)
                          for v, t in ((-.33, 0), (.33, 0), (1, .59),
                                       (.28, 1), (-.44, .89), (-1, .5))])
        _loft(k, rings, color, 0)
        x = stop + rng.uniform(.24, .79)


def _bale(k, x, y):
    # 圆捆横卧。压圆的端肩、沿切面盘卷的秸秆和绕筒身的两道捆带。
    z = .762
    circle = [(_cos(i * _tau / 20), _sin(i * _tau / 20)) for i in range(20)]
    _loft(k, [[(x + u, y + c * r, z + t * r) for c, t in circle]
              for u, r in ((-.67, .686), (-.60, .76), (.60, .76), (.67, .686))],
          '#c59b51', 0)
    for s in (-1, 1):
        band = []
        for c, t in circle:
            band.extend((x + .434 * s + a, y + c * r, z + t * r)
                        for a, r in ((-.018, .755), (.018, .755), (.018, .777), (-.018, .777)))
        faces = []
        for i in range(0, len(band), 4):
            for j in range(4):
                a, b = i + j, i + (j + 1) % 4
                faces.append((a, b, (b + 4) % len(band), (a + 4) % len(band)))
        k.mesh(band, faces, '#826637', tier=1)
        rings = []
        for i in range(49):
            angle = _tau * i / 16 + y
            r = .071 + .012 * i
            rings.append([(x + .67 * s + a, y + _cos(angle) * (r + d), z + _sin(angle) * (r + d))
                          for a, d in ((-.014, 0), (0, -.022), (.014, 0), (0, .022))])
        _loft(k, rings, '#dcb96b', 2)


def _leaves(k, rng, x, y, base, scale, sedge):
    """叶片用弯折的菱形截面，叶根收束、叶尖下垂。"""
    phase = rng.random() * _tau
    for i in range(7):
        a = phase + i * 2.4
        dx, dy = _cos(a), _sin(a)
        length = scale * rng.uniform(.72, 1.08)
        spread = length * (.25 + .068 * i if sedge else .49 + .11 * i)
        high = length * (1 - .07 * i)
        width = length * (.052 if sedge else .25)
        color = rng.choice(('#788842', '#586e34', '#939244') if sedge else
                           ('#507332', '#749345', '#62853e'))
        rings = []
        # 横截面随叶身外翻，避免在下垂的叶尖翻面。
        for u, v, w, tilt in ((.05, 0, .26, .28), (.29, .68, .94, .69),
                              (.67, 1, 1, 1.55), (1, .93 - .053 * i, .17, 2.27)):
            cx, cy = x + dx * spread * u, y + dy * spread * u
            rings.append([(cx - dy * b + dx * d * _cos(tilt),
                           cy + dx * b + dy * d * _cos(tilt), base + high * v - d * _sin(tilt))
                          for d, b in ((-.012, 0), (0, -width * w), (.012, 0), (0, width * w))])
        _loft(k, rings, color, 1 if i < 5 or sedge else 2)
    if sedge:
        h = scale * rng.uniform(1.12, 1.47)
        k.cyl(x, y, base + h / 2, .012, h, '#8b884a', n=6, tier=1)
        k.cyl(x, y, base + h - .055, .039, .24, '#75462f', n=8, top=.03, tier=1)
        k.cyl(x, y, base + h + .109, .009, .103, '#cbb478', n=6, tier=2)


def build(k):
    rng = _Random(81305)
    _track(k)
    _fence(k, 1210, 5, True)
    _fence(k, 1226.5, 7, True)
    _gate(k)
    _fence(k, 1410, 14, False)
    # 近端菜畦、割草地、北侧沿林缘逐渐收尖的菜畦。
    for first, count, pitch, crop in (
        (1211, 7, 1.55, True), (1228, 10, 1.55, True),
        (1250, 19, 3.75, False), (1327, 26, 1.56, True),
        (1373, 8, 3.75, False), (1406, 24, 1.56, True),
    ):
        for i in range(count):
            y = first + i * pitch
            x = _at(_TRACK, y) + rng.uniform(5.5, 6.5)
            _ridge(k, rng, y, x, _at(_LIMIT, y) - rng.uniform(0, 1.3), crop)
            if y < 1231:
                for j in range(6):
                    _leaves(k, rng, x + .33 + .555 * j, y, .285, rng.uniform(.32, .41), False)
    for x, y in ((-98, 1251.9), (-65, 1263.1), (-111, 1281.9), (-76, 1293.1),
                 (-51, 1300.6), (-102, 1315.6), (-121, 1374.9), (-93, 1382.4),
                 (-108, 1393.6), (-102, 1397.4)):
        _bale(k, x, y)
    # 西湾水线外成片香蒲。原始岸缘每隔约 7.3 m 已有一团灌木，避开其冠幅。
    for x, y in ((-126, 1218), (-127, 1228), (-136, 1236), (-138, 1245),
                 (-151, 1288), (-163, 1314), (-158, 1341), (-153, 1367),
                 (-145, 1385), (-134, 1411), (-129, 1426), (-126, 1438)):
        for i in range(6):
            _leaves(k, rng, x + rng.uniform(-.78, .78), y + (i - 2.5) * .86,
                    -.026, rng.uniform(.83, 1.53), True)
