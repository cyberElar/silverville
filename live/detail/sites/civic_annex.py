"""C3 外装。city 地块局部坐标，正立面朝 -Y，长度随地块统一缩放。"""


def _prism(k, axis, a, b, section, mat, tier=1):
    """沿 X 或 Y 拉伸凸截面。截面坐标为另一水平轴和高度，可左右镜像。"""
    area = sum(u * t - v * z for (u, z), (v, t) in
               zip(section, section[1:] + section[:1]))
    if (area > 0) != (axis == 'X'):
        section = section[::-1]
    n = len(section)
    verts = [(s, u, z) if axis == 'X' else (u, s, z)
             for s in (a, b) for u, z in section]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    k.mesh(verts, faces, mat, tier=tier)


def _window(k, x):
    # 原窗宽 1.55，玻璃与中梃均在 5.40 到 7.00 之间。石台压在窗下实墙上。
    _prism(k, 'X', x - .995, x + .995,
           [(2.04, 5.25), (2.5, 5.25), (2.5, 5.396),
            (2.075, 5.355), (2.04, 5.32)], 'stone', 0)
    k.box(x, 2.071, 5.228, 1.99, .062, .044, 'stone', tier=1)
    for side in (-1, 1):
        u = x + side * .67
        _prism(k, 'X', u - .072, u + .072,
               [(2.17, 5.19), (2.425, 4.98), (2.5, 4.98),
                (2.5, 5.25), (2.17, 5.25)], 'concrete')

    # 西偏北的窗面。每片向外下倾，悬臂端收窄，销轴避开玻璃。
    for i in range(5):
        y = 1.49 + i * .19
        _prism(k, 'X', x - .99, x + .99,
               [(y, 7.19), (y + .16, 7.267), (y + .16, 7.3),
                (y + .024, 7.252), (y, 7.226)], 'patina', 0)
    for side in (-1, 1):
        u = x + side * 1.02
        k.box(u, 2.472, 7.293, .176, .056, .49, 'zinc', tier=0)
        _prism(k, 'X', u - .03, u + .03,
               [(1.415, 7.18), (2.444, 7.077), (2.444, 7.505),
                (1.415, 7.312)], 'iron', 0)
        for z in (7.126, 7.46):
            # 两块底板外缘露出的六角锚栓。
            k.cyl(u + side * .059, 2.431, z, .021, .026, 'steel',
                  n=6, axis='Y', tier=2)
        for i in range(5):
            k.cyl(u + side * .04, 1.57 + i * .19, 7.25, .021, .02,
                  'brass', n=10, axis='X', tier=2)


def _louvre(k, axis, wall, sign, center):
    """侧、后实墙上的架空百叶饰板。深色衬板与斜叶之间留出排水间隙。"""
    def block(u, offset, z, width, depth, height, mat, tier):
        p = wall + sign * offset
        if axis == 'X':
            k.box(u, p, z, width, depth, height, mat, tier=tier)
        else:
            k.box(p, u, z, depth, width, height, mat, tier=tier)

    block(center, .02, 6.2, 2.16, .04, 1.48, 'iron', 0)
    for side in (-1, 1):
        u = center + side * 1.04
        block(u, .123, 6.2, .08, .166, 1.48, 'zinc', 0)
        for z in (5.56, 6.84):
            p = wall + sign * .216
            x, y = (u, p) if axis == 'X' else (p, u)
            k.cyl(x, y, z, .022, .02, 'steel', n=6,
                  axis='Y' if axis == 'X' else 'X', tier=2)
    for z in (5.42, 6.98):
        block(center, .135, z, 2.32, .27, .08, 'stone', 0)
        block(center, .244, z - .055, 2.32, .052, .03, 'zinc', 1)
    for i in range(10):
        z = 5.505 + i * .145
        _prism(k, axis, center - 1, center + 1,
               [(wall + sign * t, z + h) for t, h in
                ((.066, .089), (.227, 0), (.227, .037), (.066, .126))],
               'patina')


def _plinth(k, axis, wall, sign, start, end, bays):
    # 薄石贴面错缝，露出原墙作为灰缝。上层半块起排，压顶独立分段。
    pitch = (end - start) / bays
    for row in (0, 1, 2):
        cuts = [start] + [start + (i - .5 * (row == 1)) * pitch
                          for i in range(1, bays + (row == 1))] + [end]
        depth = .136 if row == 2 else .086
        p = wall + sign * depth / 2
        z, h = ((.57, .42), (1.01, .42), (1.28, .12))[row]
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            u, length = (a + b) / 2, b - a - .019
            mat = 'stone' if row == 2 else ('#aba99c', '#b6b3a6', '#b0afa4')[(i + row) % 3]
            x, y, w, d = (u, p, length, depth) if axis == 'X' else (p, u, depth, length)
            k.box(x, y, z, w, d, h, mat, bevel=.009, tier=1)


def _cornice(k, y, sign, left, right, top, bays):
    """檐板包边、下折滴水和跨缝盖片，主屋面与门廊共用断面。"""
    step = (right - left) / bays
    for i in range(bays):
        x = left + (i + .5) * step
        k.box(x, y - sign * .08, top + .03, step - .016, .32, .06, 'zinc', tier=0)
        k.box(x, y + sign * .032, top - .095, step - .016, .064, .19,
              'patina', tier=0)
        if i:
            u = left + i * step
            k.box(u, y - sign * .08, top + .073, .085, .32, .026, 'steel', tier=2)
            k.box(u, y + sign * .094, top - .052, .085, .028, .276, 'steel', tier=2)
    k.box((left + right) / 2, y + sign * .041, top - .214,
          right - left, .082, .048, 'zinc')


def _leader(k, wall, sign):
    # 同一矩形断面逐层过渡。斗口接檐沟底部缺口，管道在屋面挑出部分下方折回。
    y = 18.5
    rings = []
    for offset, width, depth, z in (
        (.165, .18, .18, .98), (.165, .18, .18, 7.68),
        (.665, .18, .18, 8.18), (.665, .18, .18, 8.60),
        (.665, .33, .34, 8.836), (.665, .33, .34, 8.94),
        (.665, .27, .24, 8.94), (.665, .27, .24, 8.846),
        (.665, .13, .13, 8.623),
    ):
        x = wall + sign * offset
        rings.extend((x + i * width / 2, y + j * depth / 2, z)
                     for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
    faces = [(3, 2, 1, 0)]
    for j in range(0, len(rings) - 4, 4):
        for i in range(4):
            a, b = j + i, j + (i + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.append(tuple(range(len(rings) - 4, len(rings))))
    k.mesh(rings, faces, 'zinc', tier=0)

    x = wall + sign * .165
    # 铸铁管脚和两道承口分段对接，远景也保留完整的落地轮廓。
    for lo, hi in ((.36, .415), (.485, .87), (.94, .98)):
        k.box(x, y, (lo + hi) / 2, .252, .285, hi - lo,
              'iron', bevel=.007, tier=0)
    for z in (.45, .905):
        k.box(x, y, z, .296, .325, .07, 'zinc', bevel=.01, tier=0)
    for z in (1.55, 3.49, 5.43, 7.37):
        # 可拆的 U 形管箍，两侧耳板固定到墙面。
        k.box(wall + sign * .274, y, z, .038, .24, .083, 'iron')
        for side in (-1, 1):
            k.box(wall + sign * .147, y + side * .105, z, .216, .03, .083, 'iron')
            k.box(wall + sign * .0195, y + side * .161, z, .039, .142, .134, 'zinc')
            k.cyl(wall + sign * .052, y + side * .177, z, .024, .026,
                  'steel', n=6, axis='X', tier=2)


def _gutter(k, wall, sign):
    edge = wall + sign * .5

    def strip(lo, hi, section, mat, tier):
        a, b = sorted((edge + sign * lo, edge + sign * hi))
        _prism(k, 'X', a, b, section, mat, tier)

    # 双向找坡，水平上沿，开口 0.27 × 0.24。背板上方的泛水伸入沟内。
    runs = ((2, 18.38, 9.045, 8.94), (18.38, 18.62, 8.94, 8.94),
            (18.62, 20, 8.94, 8.964))
    for i, (a, b, za, zb) in enumerate(runs):
        if i != 1:
            strip(.03, .30, [(a, za), (b, zb), (b, zb + .03), (a, za + .03)], 'zinc', 0)
        for lo, hi, top in ((0, .03, 9.26), (.30, .33, 9.21)):
            strip(lo, hi, [(a, za), (b, zb), (b, top), (a, top)], 'zinc', 0)
    k.box(edge - sign * .059, 11, 9.278, .25, 17.52, .036, 'zinc', tier=0)
    k.box(edge + sign * .315, 11, 9.23, .078, 18, .04, 'patina', tier=0)
    for y, z in ((1.982, 9.045), (20.018, 8.964)):
        k.box(edge + sign * .165, y, (9.25 + z) / 2, .33, .036, 9.25 - z, 'zinc', tier=0)

    for i in range(13):
        y = 2.57 + i * 1.4
        a, b, za, zb = runs[0] if y < runs[0][1] else runs[2]
        slope = (zb - za) / (b - a)
        z = za + (y - a) * slope
        # 托座上口贴合沟底坡度，下口水平，便于焊接斜撑。
        for lo, hi, half, drop in ((0, .036, .0525, .36), (.036, .344, .043, .044)):
            strip(lo, hi, [(y - half, z - drop), (y + half, z - drop),
                           (y + half, z + half * slope), (y - half, z - half * slope)],
                  'iron', 1)
        _prism(k, 'Y', y - .023, y + .023,
               [(edge + sign * t, z + h) for t, h in
                ((.036, -.293), (.308, -.044), (.23, -.044), (.036, -.221))],
               'zinc', 2)
        k.cyl(edge + sign * .048, y, z - .322, .022, .024,
              'steel', n=6, axis='X', tier=2)
    _leader(k, wall, sign)


def build(k):
    if k.code != 'C3':
        return
    # src/civic.js 133–139，墙 X=20..38、Y=2.5..19.5。原门廊顶为 4.71。
    for i in range(6):
        _window(k, 22 + 2.8 * i)
    _cornice(k, 2, -1, 19.5, 38.5, 9.26, 10)
    _cornice(k, 20, 1, 19.5, 38.5, 9.26, 10)
    _cornice(k, -1.74, -1, 25.85, 32.15, 4.71, 4)
    _plinth(k, 'X', 2.5, -1, 20, 26.91, 5)
    _plinth(k, 'X', 2.5, -1, 31.09, 38, 5)
    _plinth(k, 'X', 19.5, 1, 20, 38, 12)
    for x in (24, 34):
        _louvre(k, 'X', 19.5, 1, x)
    for wall, sign in ((20, -1), (38, 1)):
        _gutter(k, wall, sign)
        _plinth(k, 'Y', wall, sign, 2.5, 18.26, 11)
        _plinth(k, 'Y', wall, sign, 18.74, 19.5, 1)
        for y in (6.3, 14.1):
            _louvre(k, 'Y', wall, sign, y)
