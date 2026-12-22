"""Foundry Press · 旧城区 330，坐标沿用 Frontage.pt 的店面局部系。"""

import math as _m


_TABLE = .8 + .095 / 2
_ENAMEL = '#254455'
_OXBLOOD = '#803d33'
_PAPER = '#efdfbb'


def _rim(k, x, y, z, inner, outer, depth, mat, tier, half=False):
    """沿 Y 挤出的轮缘，半轮用于 P 的字腔。正面朝 -Y。"""
    n = 10 if half else 24
    vertices, faces = [], []
    for i in range(n + int(half)):
        a = (_m.pi * (i / n - .5) if half else _m.tau * i / n)
        for v, r in ((-1, inner), (-1, outer), (1, outer), (1, inner)):
            vertices.append((x+r*_m.cos(a), y+v*depth/2, z+r*_m.sin(a)))
    for i in range(n):
        a, b = 4*i, (4*i+4) % len(vertices)
        for j in range(4):
            t = (j+1) % 4
            faces.append((a+j, a+t, b+t, b+j))
    if half:
        faces.extend([(3, 2, 1, 0), (4*n, 4*n+1, 4*n+2, 4*n+3)])
    k.mesh(vertices, faces, mat, tier=tier)


def _frame_stands(k, x):
    # 原画框底边 .855，背面 .5775。薄垫填平 7.5 mm 缝，背撑不压画面。
    for u in (x-.188, x+.188):
        k.box(u, .55, .85125, .056, .052, .0075, 'rubber', tier=2)
        k.box(u, .704, _TABLE+.012, .047, .247, .024, 'walnut')
        k.box(u, .59, 1.048, .047, .025, .353, 'walnut')
        k.bar((u, .601, 1.19), (u, .80, _TABLE+.024), .029, .026, 'oak')
        for s in (-1, 1):
            k.cyl(u+s*.0275, .591, 1.19, .010, .008, 'brass', axis='X', tier=2)


def _type_case(k, x):
    """抽屉上方是立放的木活字盘。右两格展示 F 和 P 两枚凸版。"""
    z = _TABLE
    k.box(x, .565, z+.018, .810, .396, .036, 'walnut', bevel=.005, tier=0)
    k.box(x, .582, z+.110, .774, .320, .148, 'walnut', tier=0)
    for h in (.073, .147):
        k.box(x, .409, z+h, .748, .026, .065, 'oak', bevel=.004)
        for s in (-1, 1):
            u = x+s*.204
            for dx in (-.049, .049):
                k.box(u+dx, .385, z+h, .020, .022, .020, 'brass', bevel=.002)
            k.box(u, .364, z+h, .120, .020, .020, 'brass', bevel=.003)
        k.box(x, .391, z+h, .104, .01, .038, 'brass', tier=2)
        k.box(x, .382, z+h, .082, .008, .022, _PAPER, tier=2)

    k.box(x, .56, z+.201, .804, .382, .034, 'oak', bevel=.004, tier=0)
    k.box(x, .63, z+.406, .776, .040, .376, 'walnut', tier=0)
    for h in (.23, .352, .582):
        k.box(x, .533, z+h, .776, .154, .024, 'oak', tier=0)
    for dx in (-.378, -.018, .378):
        k.box(x+dx, .533, z+.291, .020, .154, .098, 'walnut')
    for dx in (-.378, -.198, -.018, .18, .378):
        k.box(x+dx, .533, z+.467, .020, .154, .206, 'walnut')
    for row, (start, count, base, limit) in enumerate((
            (-.364, 8, .242, .097), (-.004, 9, .242, .096),
            (-.364, 4, .364, .190), (-.184, 4, .364, .184))):
        for i in range(count):
            h = limit - .008*((3*i+row) % 4)
            u = x+start+.017+i*.039
            k.box(u, .549, z+base+h/2, .034, .122, h,
                  ('zinc', 'steel', 'brass', 'zinc')[(row+i) % 4], bevel=.002)
            k.box(u, .484, z+base+h-.024, .021, .008, .009, 'iron', tier=2)

    for dx, letter in ((.081, 'F'), (.279, 'P')):
        u, h = x+dx, z+.462
        k.box(u, .544, h, .164, .132, .196, _OXBLOOD, bevel=.005, tier=0)

        def stroke(left, right, low, high):
            k.box(u+(left+right)/2, .468, h+(low+high)/2,
                  right-left, .020, high-low, 'brass')

        stroke(-.043, -.016, -.058, .058)
        stroke(-.061, .005, -.076, -.058)
        if letter == 'F':
            stroke(-.061, .056, .058, .077)
            stroke(.036, .056, .031, .058)
            stroke(-.016, .024, -.008, .010)
            stroke(.024, .040, -.021, .023)
        else:
            stroke(-.061, .014, .058, .077)
            stroke(-.016, .014, -.009, .010)
            _rim(k, u+.014, .468, h+.034, .024, .043, .020, 'brass', 1, True)


def _screw(k, x, y, z):
    """露在螺母上方的四圈梯形丝杠。两端收成圆颈，斜面显式三角化。"""
    n = 12
    vertices, faces = [], []
    for i in range(n):
        a = _m.tau*i/n
        profile = [(0, .019)]
        for j in range(4):
            t = .026*(j+i/n)
            profile.extend(((t+.002, .019), (t+.008, .026),
                            (t+.015, .026), (t+.021, .019)))
        profile.append((.13, .019))
        for h, r in profile:
            vertices.append((x+r*_m.cos(a), y+r*_m.sin(a), z+h))
    # 将最后一个角度的牙峰接入下一圈，首尾余下的圆颈补三角扇。
    stride = len(profile)
    for i in range(n):
        a, b = i*stride, (i+1) % n*stride
        for j in range(stride-1):
            p, q = a+j, a+j+1
            r = b+j if b else min(j+4, stride-1)
            s = b+j+1 if b else min(j+5, stride-1)
            faces.append((p, r, q))
            if r != s:
                faces.append((q, r, s))
        if not b:
            faces.extend((a, j, j+1) for j in range(4))
    faces.append(tuple(reversed(range(0, n*stride, stride))))
    faces.append(tuple(range(stride-1, n*stride, stride)))
    k.mesh(vertices, faces, 'steel', tier=1)


def _nipping_press(k, x):
    """双立柱压书机，压板下夹有上下垫板和书芯。"""
    z, y = _TABLE, .558
    k.box(x, y, z+.032, .585, .421, .064, _ENAMEL, bevel=.012, tier=0)
    k.box(x, y, z+.078, .346, .386, .028, 'steel', bevel=.004, tier=0)
    for h in (.104, .216):
        k.box(x, y, z+h, .341, .323, .024, 'oak', bevel=.004, tier=0)
    for i, mat in enumerate((_PAPER, 'porcelain', _PAPER, 'porcelain')):
        k.box(x, y, z+.127+i*.022, .303, .295, .022, mat, tier=0)
    k.box(x, y, z+.25, .376, .353, .044, _ENAMEL, bevel=.007, tier=0)
    k.cyl(x, y, z+.29, .084, .036, 'iron', top=.046, tier=0)
    k.cyl(x, y, z+.361, .027, .106, 'steel', tier=0)
    for sign in (-1, 1):
        u = x+sign*.234
        k.cyl(u, y, z+.09, .056, .052, _ENAMEL, top=.043, tier=0)
        k.cyl(u, y, z+.265, .028, .260, _ENAMEL, tier=0)
        for h in (.1255, .4045):
            k.cyl(u, y, z+h, .037, .019, 'brass', tier=0)
        k.cyl(u, y, z+.495, .035, .022, 'steel', n=6, tier=2)
        for side in (-1, 1):
            v = y+side*.148
            k.cyl(u, v, z+.068, .024, .008, 'zinc', tier=2)
            k.cyl(u, v, z+.080, .016, .016, 'brass', n=6, tier=2)
    k.box(x, y, z+.449, .578, .131, .070, _ENAMEL, bevel=.010, tier=0)
    # 梯形铸肋将丝母的轴向载荷分散到两侧立柱。
    verts = [(x+dx, y+dy, z+h) for dy in (-.063, .063)
             for dx, h in ((-.196, .484), (.196, .484), (.077, .514), (-.077, .514))]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    k.mesh(verts, faces, _ENAMEL)
    k.cyl(x, y, z+.535, .062, .042, 'brass', n=8, top=.052)
    _screw(k, x, y, z+.556)
    k.box(x, y, z+.715, .082, .072, .058, 'iron', bevel=.010)
    k.cyl(x, y, z+.752, .030, .016, 'brass', top=.019, tier=2)
    for sign in (-1, 1):
        k.cyl(x+sign*.141, y, z+.715, .013, .200, 'steel', axis='X')
        k.cyl(x+sign*.257, y, z+.715, .027, .032, 'brass', axis='X')


def _roller_press(k, x):
    """沿街方向送纸的铜版机。下辊顶 .218，走板厚 .026，毡垫厚 .008。"""
    z, u = _TABLE, x+.132
    k.box(x, .600, z+.030, .762, .444, .060, 'walnut', bevel=.009, tier=0)
    k.box(x, .600, z+.231, .773, .262, .026, 'steel', bevel=.003, tier=0)
    k.box(x, .600, z+.248, .752, .250, .008, _PAPER, tier=2)
    for h, r, mat in ((.142, .076, 'iron'), (.332, .080, 'steel')):
        k.cyl(u, .600, z+h, r, .278, mat, n=24, axis='Y', tier=0)
        for s in (-1, 1):
            k.cyl(u, .60+s*.147, z+h, .028, .016, 'zinc', axis='Y', tier=0)
    for s in (-1, 1):
        v = .600+s*.177
        k.box(u, v, z+.084, .362, .058, .048, _ENAMEL, bevel=.006, tier=0)
        for sign in (-1, 1):
            a = u+sign*.114
            k.box(a, v, z+.272, .046, .044, .328, _ENAMEL, bevel=.004, tier=0)
            k.cyl(u+sign*.159, v, z+.118, .015, .020, 'steel', n=6, tier=2)
        k.box(u, v, z+.457, .299, .071, .042, _ENAMEL, bevel=.005, tier=0)
        for h in (.142, .332):
            k.box(u, v, z+h, .182, .044, .068, 'zinc', bevel=.005, tier=0)
            k.cyl(u, v+s*.033, z+h, .033, .022, 'brass', axis='Y', tier=0)
            for sign in (-1, 1):
                k.cyl(u+sign*.065, v+s*.028, z+h, .012, .012,
                      'iron', n=6, axis='Y', tier=2)
        k.cyl(u, v, z+.401, .020, .070, 'steel')
        k.cyl(u, v, z+.49, .030, .024, 'brass', n=6)
        k.cyl(u, v, z+.516, .015, .028, 'steel')
        k.cyl(u, v, z+.541, .039, .022, 'walnut', n=10)
        for h in (.142, .332):
            if s == 1 or h == .142:
                k.cyl(u, v+s*.051, z+h, .020, .014, 'iron', n=6, axis='Y', tier=2)
    # 走板伸出较长的一端另设托辊。
    k.cyl(x-.282, .60, z+.188, .030, .292, 'zinc', axis='Y')
    for s in (-1, 1):
        k.box(x-.282, .60+s*.164, z+.134, .064, .036, .148, _ENAMEL)
        k.cyl(x-.282, .60+s*.189, z+.188, .014, .014, 'brass', axis='Y', tier=2)

    v, h = .321, z+.332
    k.cyl(u, .368, h, .022, .022, 'steel', axis='Y', tier=0)
    k.cyl(u, v, h, .041, .072, 'iron', axis='Y', tier=0)
    k.cyl(u, .274, h, .023, .022, 'brass', axis='Y', n=6, tier=2)
    _rim(k, u, v, h, .137, .160, .034, _OXBLOOD, 0)
    for j in range(5):
        a = .49 + j*_m.tau/5
        dx, dz = _m.cos(a), _m.sin(a)
        k.beam((u+.038*dx, v, h+.038*dz), (u+.138*dx, v, h+.138*dz),
               .011, _OXBLOOD, n=10, tier=0)
    a, b = u+.148*_m.cos(.49), h+.148*_m.sin(.49)
    k.cyl(a, .29, b, .012, .028, 'brass', axis='Y')
    k.cyl(a, .235, b, .019, .082, 'walnut', top=.015, axis='Y')
    k.cyl(a, .189, b, .012, .010, 'brass', axis='Y', tier=2)


def _sewing_frame(k, x):
    """书背朝街，四条装订带上接可调横档，下端夹在台板前缘。"""
    z = _TABLE
    k.box(x, .584, z+.033, .784, .436, .066, 'walnut', bevel=.008, tier=0)
    k.box(x, .593, z+.080, .747, .403, .028, 'oak', bevel=.004, tier=0)
    for sign in (-1, 1):
        u = x+sign*.306
        k.cyl(u, .49, z+.12, .046, .052, 'walnut', top=.031, tier=0)
        k.cyl(u, .49, z+.33, .019, .368, 'oak', tier=0)
        k.cyl(u, .49, z+.53, .041, .032, 'brass', n=8, tier=0)
        k.cyl(u, .49, z+.618, .018, .044, 'oak')
        k.cyl(u, .49, z+.652, .029, .024, 'walnut', top=.018)
    k.box(x, .49, z+.571, .716, .061, .050, 'walnut', bevel=.006, tier=0)
    for i in range(5):
        h = z+.106+i*.024
        k.box(x, .623, h, .463, .310, .024, _PAPER if i%2 else 'porcelain',
              bevel=.004)
    for dx in (-.185, -.088, .088, .185):
        u = x+dx
        k.box(u, .460, z+.320, .027, .016, .452, 'fabric')
        k.box(u, .42175, z+.098, .039, .0605, .008, 'brass', tier=2)
        k.box(u, .3835, z+.089, .039, .016, .026, 'brass', tier=2)
        k.box(u, .4495, z+.571, .042, .020, .050, 'brass')
        k.cyl(u, .4345, z+.571, .009, .010, 'steel', axis='Y', tier=2)
        # 缝线两端入纸帖，外侧斜跨织带。
        for i in range(5):
            h = z+.106+i*.024 if i else z+.113
            slope = .005 if i%2 else -.003
            k.beam((u-.014, .449, h-slope), (u+.014, .449, h+slope),
                   .0035, _OXBLOOD, tier=2)
            for s in (-1, 1):
                k.beam((u+s*.014, .449, h+s*slope), (u+s*.022, .469, h+s*slope),
                       .0035, _OXBLOOD, tier=2)
    for sign, mat in ((-1, _OXBLOOD), (1, 'fabric')):
        u = x+sign*.304
        for h in (.103, .227):
            k.cyl(u, .684, z+h, .052, .018, 'walnut')
        k.cyl(u, .684, z+.165, .043, .106, mat)
        k.cyl(u, .684, z+.246, .012, .020, 'oak', tier=2)


def _kickplate(k, x, ink):
    """窗下检修面板。滴水叶片向外下斜，中间以四色套准标区分各跨。"""
    z = .215
    k.box(x, -.134, z, 1.190, .020, .258, 'iron', bevel=.003, tier=0)
    for sign in (-1, 1):
        k.box(x, -.169, z+sign*.119, 1.170, .050, .020, _ENAMEL, bevel=.003)
        for dx in (.135, .540):
            k.box(x+sign*dx, -.168, z, .022, .048, .218, _ENAMEL)
        for h in (-.081, .081):
            k.cyl(x+sign*.571, -.150, z+h, .012, .012, 'steel', axis='Y', n=6, tier=2)
        u = x+sign*.3375
        for h in (-.075, -.025, .025, .075):
            section = ((-.144, .002), (-.144, .019), (-.190, -.002), (-.190, -.019))
            verts = [(u+dx, v, z+h+dz) for dx in (-.1915, .1915) for v, dz in section]
            faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
            faces.extend((i, (i+1)%4, 4+(i+1)%4, 4+i) for i in range(4))
            k.mesh(verts, faces, 'zinc')
    _rim(k, x, -.156, z, .061, .078, .024, 'brass', 1)
    k.cyl(x, -.157, z, .046, .026, ink, n=20, axis='Y', tier=0)
    for sign in (-1, 1):
        k.box(x+sign*.096, -.157, z, .036, .026, .016, 'brass')
        k.box(x, -.157, z+sign*.093, .016, .026, .030, 'brass')
    k.cyl(x, -.175, z, .011, .010, 'steel', axis='Y', n=6, tier=2)


def build(k):
    # Frontage.build 的五跨立面。每张桌子左边缘在跨中以左 1.189 m，
    # 画框始于 -0.29 m。避开 x = -gap/4 的竖梃安排字样、丝杠和手轮。
    gap = (k.lot['w'] - .85) / 5
    for bay, station, offset, ink in (
        (-2, _type_case, -.747, '#148fa8'),
        (-1, _nipping_press, -.634, '#ad365c'),
        (1, _roller_press, -.740, '#e9ac29'),
        (2, _sewing_frame, -.722, 'rubber'),
    ):
        x = bay*gap
        station(k, x+offset)
        _frame_stands(k, x)
        _kickplate(k, x, ink)
