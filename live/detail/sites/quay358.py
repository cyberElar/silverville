"""THE RIVER ROOM · 五跨店面，原点及朝向由 Frontage 的调用方提供。"""

import math as _m


_CLARET = '#572b2b'
_ENAMEL = '#19423f'
_TOP = .8475  # Frontage.interior 的木台面，0.8 + 0.095 / 2


def _shell(k, rings, mat, tier, split=False):
    """沿轴线放样。各截面从轴正端看逆时针，首尾封口。"""
    n = len(rings[0])
    verts = [p for ring in rings for p in ring]
    faces = [tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))]
    for i in range(0, len(verts) - n, n):
        for j in range(n):
            a, b = i + j, i + (j + 1) % n
            if split:
                faces.extend(((a, b, b+n), (a, b+n, a+n)))
            else:
                faces.append((a, b, b+n, a+n))
    k.mesh(verts, faces, mat, tier=tier)


def _turned(k, x, y, z, profile, mat, tier=1, n=20):
    circle = [(_m.cos(_m.tau*i/n), _m.sin(_m.tau*i/n)) for i in range(n)]
    _shell(k, [[(x+r*u, y+r*v, z+h) for u, v in circle] for h, r in profile],
           mat, tier)


def _pipe(k, points, r, mat, tier=1):
    for a, b in zip(points, points[1:]):
        k.beam(a, b, r, mat, n=10, tier=tier)


def _crest(k, x):
    # 在实心裙板上做两道水纹，避开上缘的黄铜滴水条和两端盆栽。
    z = .226
    k.cyl(x, -.135, z, .129, .026, 'brass', n=32, axis='Y', tier=0)
    k.cyl(x, -.154, z, .111, .016, _ENAMEL, n=32, axis='Y', tier=0)
    for side in (-1, 1):
        end = x + side*.761
        k.box(end, -.135, z, .042, .026, .183, 'walnut', bevel=.005)
        for h in (-.064, .064):
            k.cyl(end, -.153, z+h, .011, .012, 'brass', n=8, axis='Y', tier=2)
        for line in (-1, 1):
            rings = []
            for i in range(17):
                t = i/16
                u = x + side*(.121 + .621*t)
                v = z + line*.029 + .038*_m.sin(_m.tau*t)
                rings.append([(u, y, v+h) for y, h in
                              ((-.140, -.009), (-.123, -.009), (-.123, .009), (-.140, .009))])
            _shell(k, rings if side > 0 else rings[::-1], 'brass' if line > 0 else 'copper', 1)
    # 一颗斜置的浮雕咖啡豆。左右半粒各有隆起的弧面，中间保留 S 形凹槽。
    for side in (-1, 1):
        rings = []
        for i in range(15):
            a = (i/7-1)*1.33
            u = .09*_m.sin(a)
            edge = side*.061*_m.cos(a)
            seam = .009*_m.sin(2*a) + side*.004
            lo, hi = sorted((edge, seam))
            depth = .009 + .018*_m.cos(a)
            ring = []
            for t, h in ((0, 0), (0, .4), (.24, .89), (.51, 1), (.80, .84), (1, .34), (1, 0)):
                v = lo + t*(hi-lo)
                ring.append((x+.8*u-.6*v, -.161-h*depth, z+.6*u+.8*v))
            rings.append(ring[::-1])
        # 截面宽度、曲率同时变化，侧片逐一三角化。
        _shell(k, rings, 'brass', 1, split=True)


def _awning(k, x, span):
    # 原篷为单面布，前缘 Y=-1.58。横撑藏在垂边后，耳板接到原斜撑上。
    half = (span-.25)/2
    k.cyl(x, -1.528, 2.654, .028, 2*half-.060, 'iron', axis='X', tier=0)
    for side in (-1, 1):
        u = x+side*half
        k.cyl(u-side*.020, -1.528, 2.654, .034, .040, 'brass', axis='X', tier=0)
        k.box(u, -1.531, 2.641, .024, .061, .088, 'iron', bevel=.004)
        k.cyl(u+side*.017, -1.528, 2.654, .013, .013, 'steel', n=6, axis='X', tier=2)
        # 沿支撑杆末端装可拆的止退套，斜率来自 (−.14,2.22) → (−1.56,2.68)。
        def arm(y):
            return u, y, 2.22 - (y+.14)*.46/1.42
        k.beam(arm(-1.432), arm(-1.508), .027, 'iron', n=12)
        k.beam(arm(-1.426), arm(-1.443), .031, 'brass', n=12, tier=2)
        k.cyl(u+side*.018, -1.47, arm(-1.47)[2], .009, .032, 'steel',
              axis='X', n=6, tier=2)
    for i in (2, 6, 10):
        # 在帆布条的接缝处压住垂边，铆钉朝向街面。
        u = x + (i/12-.5)*2*half
        k.box(u, -1.556, 2.636, .031, .024, .081, 'walnut', bevel=.004)
        k.cyl(u, -1.582, 2.618, .010, .042, 'brass', axis='Y', n=10, tier=2)


def _cup_badge(k, x):
    # 两扇门左右的实柱，内侧线脚之间净宽 186 mm，避开灯具下垂部分。
    k.box(x, -.250, 1.552, .167, .026, .233, 'brass', bevel=.005)
    k.box(x, -.270, 1.552, .148, .017, .214, _ENAMEL, bevel=.003)
    for z in (1.458, 1.646):
        k.cyl(x, -.282, z, .007, .010, 'steel', axis='Y', n=8, tier=2)
    k.box(x, -.286, 1.488, .105, .017, .015, 'brass', bevel=.002)
    # 杯身为梯形凸浮雕，杯耳与三缕蒸汽高于珐琅面。
    _shell(k, [[(x+u, y, z) for u, z in
                ((-.052, 1.557), (.032, 1.557), (.020, 1.500), (-.040, 1.500))]
               for y in (-.297, -.277)], 'porcelain', 1)
    _pipe(k, [(x+u, -.287, z) for u, z in
              ((.027, 1.546), (.048, 1.546), (.055, 1.535), (.045, 1.519), (.023, 1.519))],
          .006, 'brass', 2)
    for dx in (-.027, 0, .027):
        _pipe(k, [(x+dx+u, -.282, 1.571+v) for u, v in
                  ((0, 0), (.005, .016), (-.004, .032), (0, .047))], .005, 'brass', 2)


def _welcome(k, x):
    # 背板夹在两条竖线脚之间。垫木将宽台板顶出线脚前缘（Y=-.285）。
    k.box(x, -.251, 1.055, .160, .029, .652, 'walnut', bevel=.005, tier=0)
    k.box(x, -.280, .985, .150, .036, .037, 'walnut', bevel=.004, tier=0)
    k.box(x, -.423, .985, .255, .256, .040, 'oak', bevel=.007, tier=0)
    k.box(x, -.551, .985, .231, .016, .020, 'brass', bevel=.003)
    for side in (-1, 1):
        u = x + side*.055
        k.box(u, -.275, .859, .034, .022, .205, 'iron', bevel=.003)
        k.box(u, -.393, .954, .034, .247, .023, 'iron', bevel=.003)
        k.bar((u, -.284, .798), (u, -.478, .946), .024, .024, 'brass')
        for h in (.770, .913, 1.186, 1.358):
            k.cyl(u, -.290 if h < 1 else -.270, h, .009, .012, 'brass', n=6,
                  axis='Y', tier=2)
        tx = x+side*.039
        k.cyl(tx, -.290, 1.312, .007, .053, 'brass', axis='Y', tier=2)
        k.cyl(tx, -.320, 1.312, .012, .011, 'brass', axis='Y', tier=2)
        k.box(tx, -.289, 1.271, .061, .016, .103, 'brass', bevel=.003, tier=2)
        k.cyl(tx, -.300, 1.265, .025, .010, _CLARET, axis='Y', tier=2)
        for dx in ((0,) if side < 0 else (-.007, .007)):
            k.box(tx+dx, -.308, 1.265, .007, .008, .029, 'porcelain', tier=2)
    y = -.423
    k.cyl(x, y, 1.014, .093, .019, 'rubber', n=24)
    _turned(k, x, y, 1.023, [(0, .091), (.012, .087), (.020, .065), (.027, .059)], 'iron')
    _turned(k, x, y, 1.049, [(0, .076), (.009, .078), (.016, .074), (.035, .069),
                              (.052, .057), (.064, .040), (.070, .019)], 'brass', n=24)
    k.cyl(x, y, 1.127, .009, .023, 'steel', tier=2)
    k.cyl(x, y, 1.144, .026, .015, 'walnut', top=.021, tier=2)


def _espresso(k, x):
    """橱窗里的单头拉杆机，手柄收起，冲煮头下方留出接杯高度。"""
    z, y = _TOP, .787
    k.box(x, .715, z+.025, .314, .354, .050, 'iron', bevel=.010, tier=0)
    k.box(x, .715, z+.057, .300, .340, .016, 'steel', bevel=.003)
    k.box(x, .606, z+.069, .234, .111, .016, 'rubber', bevel=.003, tier=2)
    for j in range(-5, 6):
        k.box(x+j*.021, .606, z+.080, .012, .103, .010, 'steel', bevel=.002, tier=2)
    # 立式锅炉，铜壳带可卸上盖和周向法兰。
    _turned(k, x, y, z, [(.049, .105), (.089, .110), (.115, .098), (.448, .098),
                          (.466, .108), (.480, .108), (.503, .095), (.527, .061),
                          (.539, .028)], 'copper', 0, n=28)
    for h in (.119, .452):
        k.cyl(x, y, z+h, .104, .017, 'brass', n=28)
    k.cyl(x, y, z+.546, .021, .022, 'brass')
    k.cyl(x, y, z+.570, .029, .031, 'walnut', top=.019)
    for j in range(8):
        a = _m.tau*j/8
        k.cyl(x+.093*_m.cos(a), y+.093*_m.sin(a), z+.494, .008, .021, 'steel', n=6, tier=2)
    # 表盘装在锅炉的左上肩，避开中间的长拉杆。
    gx, gz = x-.071, z+.408
    k.cyl(gx, .710, gz, .020, .089, 'iron', axis='Y')
    k.cyl(gx, .662, gz, .049, .035, 'brass', axis='Y', n=24)
    k.cyl(gx, .643, gz, .041, .016, 'porcelain', axis='Y', n=24)
    for j in range(-4, 5):
        a = j*.53
        k.cyl(gx+.032*_m.sin(a), .633, gz+.032*_m.cos(a), .0035, .008,
              'red' if j >= 3 else 'iron', axis='Y', n=8, tier=2)
    k.beam((gx, .631, gz), (gx+.018, .631, gz+.016), .0035, 'iron', tier=2)
    k.cyl(gx, .629, gz, .007, .010, 'copper', axis='Y', tier=2)
    # 冲煮组、锁紧圈、分流嘴与联动手柄。
    k.cyl(x, .670, z+.302, .036, .130, 'brass', axis='Y')
    _turned(k, x, .607, z, [(.218, .031), (.232, .050), (.255, .055), (.267, .045),
                             (.348, .045), (.362, .037)], 'steel')
    k.cyl(x, .607, z+.250, .058, .019, 'brass')
    for s in (-1, 1):
        _pipe(k, [(x, .607, z+.222), (x+s*.022, .607, z+.208),
                  (x+s*.022, .607, z+.193)], .008, 'steel', 2)
        k.box(x+s*.025, .607, z+.375, .016, .042, .050, 'iron', bevel=.003)
    k.cyl(x, .607, z+.384, .013, .086, 'brass', axis='X')
    k.beam((x, .607, z+.384), (x, .465, z+.547), .013, 'steel')
    k.beam((x, .469, z+.542), (x, .397, z+.625), .022, 'walnut', n=14)
    k.beam((x+.044, .600, z+.247), (x+.084, .583, z+.247), .010, 'steel')
    k.beam((x+.080, .585, z+.247), (x+.166, .548, z+.247), .018, 'walnut', n=12)
    # 蒸汽支管向侧面让开接水盘，手轮和隔热握套可独立更换。
    k.cyl(x+.105, y, z+.370, .018, .056, 'brass', axis='X')
    k.cyl(x+.140, y, z+.370, .035, .024, _CLARET, axis='X', n=12)
    _pipe(k, [(x+.122, y, z+.370), (x+.122, .680, z+.340),
              (x+.133, .638, z+.171), (x+.133, .638, z+.127)], .009, 'steel')
    k.beam((x+.124, .671, z+.304), (x+.128, .656, z+.244), .015, 'rubber', tier=2)
    k.cyl(x+.133, .638, z+.129, .012, .021, 'brass', tier=2)


def _mill(k, x):
    """手摇磨豆机。飞轮在竖直平面转动，曲柄在抽屉上方。"""
    z, y = _TOP, .748
    k.box(x, y, z+.062, .228, .233, .124, 'walnut', bevel=.009, tier=0)
    k.box(x, y, z+.130, .244, .249, .021, 'brass', bevel=.004)
    k.box(x, .624, z+.063, .170, .019, .079, 'oak', bevel=.003)
    k.cyl(x, .599, z+.063, .017, .034, 'brass', axis='Y')
    for u in (-.066, .066):
        k.cyl(x+u, .612, z+.063, .006, .009, 'iron', axis='Y', n=8, tier=2)
    _turned(k, x, y, z, [(.122, .084), (.161, .081), (.195, .050),
                          (.226, .078), (.308, .078), (.337, .045)], _ENAMEL, 0)
    _turned(k, x, y, z, [(.334, .034), (.366, .034), (.444, .112),
                          (.461, .112), (.470, .103)], 'copper', 0)
    k.cyl(x, y, z+.464, .115, .015, 'brass', n=24)
    k.cyl(x, y, z+.481, .105, .024, 'walnut', top=.071)
    k.cyl(x, y, z+.504, .021, .028, 'brass', top=.016)
    cy, cz = .577, z+.272
    k.cyl(x, .638, cz, .020, .150, 'steel', axis='Y')
    k.cyl(x, cy, cz, .034, .052, 'brass', axis='Y')
    k.cyl(x, .547, cz, .015, .014, 'steel', n=6, axis='Y', tier=2)
    # 空心铸铁轮，截面绕 Y 轴闭合。
    verts, faces = [], []
    for j in range(32):
        a = _m.tau*j/32
        for r, v in ((.123, -.013), (.140, -.013), (.140, .013), (.123, .013)):
            verts.append((x+r*_m.cos(a), cy+v, cz+r*_m.sin(a)))
        for i in range(4):
            p, q = 4*j+i, 4*j+(i+1)%4
            faces.append((p, q, (q+4)%128, (p+4)%128))
    k.mesh(verts, faces, 'iron', tier=1)
    for i in range(6):
        a = i*_m.tau/6
        k.beam((x+.029*_m.cos(a), cy, cz+.029*_m.sin(a)),
               (x+.130*_m.cos(a), cy, cz+.130*_m.sin(a)), .009, _ENAMEL)
    k.cyl(x+.131, cy, cz, .016, .045, 'brass', axis='Y')
    k.cyl(x+.131, .517, cz, .018, .080, 'walnut', axis='Y', top=.013)


def _pour_over(k, x):
    z, y = _TOP, .695
    k.box(x, y+.027, z+.016, .307, .320, .032, 'oak', bevel=.006, tier=0)
    k.cyl(x, y, z+.040, .093, .018, 'iron', n=24)
    _turned(k, x, y, z, [(.047, .071), (.059, .082), (.085, .084),
                          (.168, .048), (.199, .048), (.217, .059)], 'glass', 1)
    k.cyl(x, y, z+.178, .055, .032, 'walnut')
    k.cyl(x, y, z+.217, .061, .016, 'steel', n=20)
    k.cyl(x, y, z+.225, .051, .008, '#47261c', n=20, tier=2)
    _pipe(k, [(x-.045, y, z+.181), (x-.099, y, z+.181), (x-.114, y, z+.159),
              (x-.114, y, z+.103), (x-.080, y, z+.079)], .010, 'walnut')
    # 悬挑滤架夹在后立柱上，旋松后可上下调节；出液口与壶口留有间隙。
    post = y+.149
    k.cyl(x, post, z+.044, .033, .029, 'iron')
    k.cyl(x, post, z+.242, .013, .389, 'brass')
    k.cyl(x, post, z+.435, .019, .017, 'walnut')
    k.cyl(x, post, z+.308, .025, .045, 'iron')
    k.cyl(x+.032, post, z+.308, .010, .030, 'steel', axis='X', tier=2)
    k.cyl(x+.052, post, z+.308, .018, .018, 'walnut', axis='X', tier=2)
    k.box(x, y+.090, z+.308, .031, .096, .024, 'iron', bevel=.004)
    k.cyl(x, y, z+.308, .061, .019, 'brass', n=24)
    _turned(k, x, y, z, [(.265, .016), (.281, .016), (.298, .034),
                          (.317, .036), (.429, .112), (.441, .112)], 'porcelain', 1, 24)
    for i in range(12):
        a = i*_m.tau/12
        k.beam((x+.038*_m.cos(a), y+.038*_m.sin(a), z+.320),
               (x+.111*_m.cos(a), y+.111*_m.sin(a), z+.429),
               .006, 'copper', n=8, tier=2)
    k.cyl(x, y, z+.442, .099, .009, '#492f23', n=24, tier=2)


def _kettle(k, x):
    z, y = _TOP, .706
    k.cyl(x, y, z+.010, .120, .020, 'walnut', n=24, tier=0)
    _turned(k, x, y, z, [(.019, .090), (.031, .106), (.083, .106),
                          (.159, .077), (.174, .071), (.181, .071)], 'copper', 0, 24)
    k.cyl(x, y, z+.190, .077, .020, 'brass', n=24, top=.056)
    k.cyl(x, y, z+.211, .021, .025, 'walnut', top=.017)
    # 木柄的两道铜耳，壶嘴朝向手冲架。
    for h, u in ((.149, .075), (.060, .101)):
        k.beam((x-u, y, z+h), (x-.141, y, z+h), .011, 'brass')
        k.cyl(x-.135, y, z+h, .009, .042, 'steel', n=8, axis='Y', tier=2)
    _pipe(k, [(x+u, y, z+h) for u, h in
              ((-.134, .149), (-.159, .149), (-.169, .133), (-.169, .079),
               (-.158, .060), (-.134, .060))], .015, 'walnut')
    # 鹅颈壶嘴，沿弯管的局部法线收口。
    path = [(.097, .054, .020), (.122, .059, .018), (.146, .075, .016),
            (.159, .105, .014), (.165, .153, .012), (.176, .182, .011),
            (.192, .197, .010), (.213, .199, .009), (.229, .194, .009)]
    rings = []
    for i, (u, h, r) in enumerate(path):
        ax, az, _ = path[max(0, i-1)]
        bx, bz, _ = path[min(len(path)-1, i+1)]
        a = _m.atan2(bz-az, bx-ax)
        ring = []
        for j in range(12):
            t = j*_m.tau/12
            v = r*_m.sin(t)
            ring.append((x+u-v*_m.sin(a), y+r*_m.cos(t), z+h+v*_m.cos(a)))
        rings.append(ring)
    _shell(k, rings, 'copper', 1, split=True)
    k.beam((x+.228, y, z+.194), (x+.234, y, z+.192), .006, 'iron', tier=2)


def build(k):
    span = (k.lot['w']-.85)/5
    for i in (-2, -1, 1, 2):
        _crest(k, i*span)
        _awning(k, i*span, span)
    for side in (-1, 1):
        _cup_badge(k, side*span/2)
    _welcome(k, -span/2)
    # 两个内跨各取台面左后角。前排拿铁止于 Y=.503，早餐盘左缘 X=-.317。
    _mill(k, -span-.948)
    _espresso(k, -span-.513)
    _kettle(k, span-.945)
    _pour_over(k, span-.514)
