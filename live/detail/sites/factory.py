"""B3 双跨车间。坐标为 industry 组内的东、北、高，卷门朝局部 -Y。"""

_HALLS = (-27.7, -10.2)
_RUN = 8.75
_PITCH = 3.8 / _RUN
_VALLEY = -18.95
_CHANNEL_Z = 9.53 + .11*_PITCH  # 原墙顶 9.575，高于斜屋面与外墙面的交点
_FOLD = '#346663'
_AMBER = '#efa637'


def _prism(k, axis, start, end, profile, mat, tier=1):
    """沿 X 或 Y 挤出凸截面。截面分别用 YZ、XZ 描述。"""
    n = len(profile)
    area = sum(u * profile[(i + 1) % n][1] - v * profile[(i + 1) % n][0]
               for i, (u, v) in enumerate(profile))
    if (area > 0) != (axis == 'X'):
        profile = profile[::-1]
    points = [(t, u, v) if axis == 'X' else (u, t, v)
              for t in (start, end) for u, v in profile]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(points, faces, mat, tier=tier)


def _roof(k, x):
    # energy.js 的 gable 以檐高为底。原采光带底高 13.06，中央已嵌入屋脊。
    def slope(u):
        return 13.33 - abs(u) * _PITCH

    for side in (-1, 1):
        inner = (x - _VALLEY) * side < 0
        a, b = side * 1.35, side * 1.46
        _prism(k, 'Y', -21.35, -5.65,
               [(x+a, slope(a)), (x+b, slope(b)), (x+b, 13.66), (x+a, 13.66)],
               _FOLD, 0)
        k.box(x + side*1.395, -13.5, 13.69, .16, 15.8, .06, 'steel', tier=0)
        for y in (-21.35, -5.75):
            _prism(k, 'Y', y, y+.10,
                   [(x + side*.27/_PITCH, 13.06), (x+a, slope(a)), (x+a, 13.06)],
                   _FOLD)

        # 内坡止于共用谷沟的折边，外坡伸至明沟。山墙封边跨过屋脊端部。
        def fold(u, v, y, depth, low, high, mat, tier):
            p, q = x + side*u, x + side*v
            r, s = slope(u), slope(v)
            _prism(k, 'Y', y, y+depth,
                   [(p, r+low), (q, s+low), (q, s+high), (p, r+high)], mat, tier)

        if inner:
            fold(8.31, 8.64, -22.1, 17.2, 0, .025, 'zinc', 0)
        for y in (-22.17, -4.90):
            fold(0, 8.31 if inner else 8.58, y, .07, -.14, .045, _FOLD, 0)
        for i in range(11):
            y = -21.35 + 1.57*i
            fold(1.46, 8.31 if inner else 8.58, y-.021, .042, 0, .067, _FOLD, 1)
            k.cyl(x+1.393*side, y, 13.732, .027, .024, 'iron', n=6, tier=2)

    # 十格压条与坡面立缝对齐，两端包住原玻璃的边缘。
    for i in range(11):
        y = -21.35 + 1.57*i
        k.box(x, y, 13.69, 2.63, .09, .06, 'steel', tier=1 if 0 < i < 10 else 0)
        for dx in (-.94, .94):
            k.cyl(x+dx, y, 13.73, .019, .02, 'zinc', n=6, tier=2)


def _vent(k, x, y, side, base, width, rows):
    # 仅做外侧风口组件。叶片向外下倾，前沿接近下一片后缘高度。
    h = rows*.18
    z = base + h/2
    k.box(x, y+side*.028, z, width, .056, h, 'iron', tier=0)
    for s in (-1, 1):
        edge = x + s*(width/2+.045)
        k.box(edge, y+side*.16, z, .09, .32, h, 'steel', tier=0)
        for dz in (.105, h-.105):
            k.cyl(edge, y+side*.335, base+dz, .023, .03, 'iron', n=6, axis='Y', tier=2)
    k.box(x, y+side*.19, base+h+.04, width+.34, .38, .08, _FOLD, tier=0)
    k.box(x, y+side*.175, base-.04, width+.24, .35, .08, 'zinc', tier=0)
    for i in range(rows):
        top = base + .18*i + .174
        back, front = y + side*.061, y + side*.30
        _prism(k, 'X', x-width/2, x+width/2,
               [(back, top), (front, top-.149), (front, top-.174), (back, top-.025)],
               'steel')
    if width > 2:
        k.box(x, y+side*.32, z, .06, .04, h, _FOLD)


def _east_windows(k):
    # 玻璃原外缘 X=-1.255，窗台 5.095，窗头 8.045。支座全部落在窗洞外。
    for y in (-8.1, -13.4, -18.7):
        for side in (-1, 1):
            k.box(-1.34, y+side*2.235, 6.57, .32, .11, 2.95, _FOLD, tier=0)
        k.box(-1.29, y, 5.03, .42, 4.64, .13, 'stone', tier=0)
        k.box(-1.33, y, 8.105, .34, 4.58, .12, _FOLD, tier=0)
        # 外挑遮阳板和折边，三副斜撑固定于窗楣上方。
        _prism(k, 'Y', y-2.36, y+2.36,
               [(-1.5, 8.41), (-.55, 8.29), (-.55, 8.35), (-1.5, 8.47)], 'zinc', 0)
        k.box(-.53, y, 8.29, .04, 4.72, .12, _FOLD)
        for dy in (-2.08, 0, 2.08):
            k.box(-1.455, y+dy, 8.28, .09, .105, .23, 'iron', tier=0)
            # 端头按板底坡度切平，托臂根部焊在锚板上。
            _prism(k, 'Y', y+dy-.035, y+dy+.035,
                   [(-1.41, 8.19), (-.68, 8.24), (-.68, 8.29+.13*.12/.95),
                    (-.83, 8.29+.28*.12/.95), (-1.41, 8.25)], 'steel')
            k.cyl(-1.397, y+dy, 8.355, .021, .026, 'steel', n=6, axis='X', tier=2)


def _eaves(k, x, side):
    wall = x + side*8.70
    gutter = wall + side*.22
    # 斜檐滴边越过沟的内唇，接入开口槽。
    start, end = wall-side*.12, wall+side*.145
    z0, z1 = 9.53+.17*_PITCH, _CHANNEL_Z
    _prism(k, 'Y', -22.1, -4.9,
           [(start, z0), (wall-side*.06, z1), (end, z1),
            (end, z1+.022), (start, z0+.025)], 'steel')
    k.box(end-side*.012, -13.5, z1-.033, .024, 17.2, .066, 'steel')
    # 1:200 找坡，朝装卸端落水。槽底、两侧、尾端封板分别建模，前端敞口。
    _prism(k, 'X', gutter-.17, gutter+.17,
           [(-22.1, 9.25), (-4.9, 9.336), (-4.9, 9.361), (-22.1, 9.275)], 'zinc', 0)
    for s in (-1, 1):
        u = gutter + s*.1575
        _prism(k, 'X', u-.0125, u+.0125,
               [(-22.1, 9.275), (-4.9, 9.361), (-4.9, 9.53), (-22.1, 9.53)], _FOLD, 0)
    k.box(gutter, -4.8875, 9.433, .34, .025, .194, _FOLD)
    k.cyl(gutter+side*.17, -13.5, 9.54, .028, 17.2, 'steel', axis='Y', n=10)

    # 立柱对准三扇窗之间的实墙。短托臂只在窗头以上，避开遮阳板。
    for y in (-5.62, -10.75, -16.05, -21.35):
        k.box(wall+side*.053, y, 4.83, .106, .212, 8.78, 'stone', tier=0)
        k.box(wall+side*.123, y, 4.83, .034, .14, 8.78, 'zinc')
    for i in range(11):
        y = -21.05 + i*1.51
        z = 9.25 + (y+22.1)*.005
        k.box(wall+side*.20, y, z-.03218, .40, .072, .064, 'iron')
        k.box(wall+side*.027, y, z-.204, .054, .10, .28, 'iron')
        k.beam((wall+side*.046, y, z-.30), (wall+side*.34, y, z-.055), .024, 'steel')
        k.cyl(wall+side*.069, y, z-.15, .021, .03, 'steel', axis='X', n=6, tier=2)


def _hopper(k, x, offset):
    # 两条明沟和一条谷沟分别汇入开口方斗，变截面内外壁一起放样。
    y = -22.35
    rings = ((.143, .143, 8.86), (.34, .25, 9.24), (.31, .22, 9.24), (.113, .113, 8.86))
    vertices = [(x+s*w, y+t*d, z) for w, d, z in rings
                for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    faces = []
    for i in range(4):
        for j in range(4):
            a, b = i*4+j, i*4+(j+1)%4
            faces.append((a, b, (b+4) % 16, (a+4) % 16))
    k.mesh(vertices, faces, 'zinc', tier=0)
    for s in (-1, 1):
        k.box(x+s*.325, y, 9.425, .03, .50, .37, _FOLD, tier=0)
    k.box(x, y-.235, 9.425, .62, .03, .37, _FOLD, tier=0)
    back = .035 if offset else .29
    k.box(x, y+.235, 9.24+back/2, .62, .03, back, 'zinc', tier=0)
    k.box(x, y-.263, 9.59, .72, .026, .055, 'steel')
    # 方斗托座从檐下伸出。边跨仅向墙内一侧锚固，中跨分跨锚固。
    for s in (-1, 1):
        if s*offset < 0:
            continue
        anchor = x + s*.285
        k.box(anchor, -21.55, 9.01, .12, .10, .50, 'iron')
        k.box(anchor, -21.85, 9.205, .085, .50, .11, 'steel')
        k.beam((anchor, -21.60, 8.83), (anchor, -22.055, 9.15), .032, 'zinc')
        k.cyl(anchor, -21.616, 9.025, .024, .032, 'steel', n=6, axis='Y', tier=2)
    k.box(x, y, 8.82, .286, .286, .08, 'iron', tier=0)
    k.cyl(x, y, 8.74, .119, .08, 'zinc', tier=0)
    k.cyl(x, y, 8.72, .14, .10, 'steel')

    # 外沟向内错开以便抱箍能锚在正墙；中央管跨过两跨间 100 mm 接缝。
    u, v = x + offset, -21.73
    k.beam((x, y, 8.72), (u, v, 8.12), .119, 'zinc', n=16, tier=0)
    k.cyl(u, v, 4.28, .119, 7.68, 'zinc', tier=0)
    k.cyl(u, v, 8.12, .14, .16, 'steel')
    k.cyl(u, v, .79, .155, .70, 'iron', tier=0)
    k.cyl(u, v, 1.19, .17, .10, 'steel')
    for z in (1.55, 3.55, 5.55, 7.65):
        k.box(u, -21.527, z, .43, .054, .16, 'iron')
        k.box(u, -21.577, z, .08, .046, .068, 'steel')
        k.cyl(u, v, z, .14, .08, 'iron', n=16)
        for s in (-1, 1):
            k.cyl(u+s*.17, -21.568, z, .024, .028, 'steel', n=6, axis='Y', tier=2)


def _dock(k, x):
    # 原门宽 8.4，门楣 7.96，原雨棚底 8.08，既有月台顶 1.27。
    for s in (-1, 1):
        guide = x+s*4.30
        k.box(guide, -21.68, 4.675, .20, .36, 6.81, 'iron', tier=0)
        k.box(guide, -21.892, 4.675, .156, .064, 6.81, 'steel')
        k.box(guide, -21.946, 1.96, .156, .044, 1.38, _AMBER)
        for z in (2.80, 4.41, 6.02, 7.63):
            k.cyl(guide, -21.939, z, .029, .03, 'iron', n=6, axis='Y', tier=2)

        # 雨棚角撑及销接耳板，全部位于门洞两侧。
        post = x+s*4.84
        k.box(post, -21.56, 7.34, .26, .12, 1.48, 'iron', tier=0)
        k.box(post, -22.465, 8.00, .20, 1.69, .16, 'iron', tier=0)
        k.bar((post, -21.62, 6.89), (post, -23.08, 7.92), .12, .12, 'steel', tier=0)
        for dy, z in ((-21.70, 6.94), (-23.0, 7.865)):
            for hand in (-1, 1):
                k.box(post+hand*.075, dy, z, .03, .18, .19, 'zinc')
            k.cyl(post, dy, z, .043, .23, 'iron', axis='X', n=10, tier=2)
        for z in (6.70, 7.43, 7.86):
            for dx in (-.085, .085):
                k.cyl(post+dx, -21.635, z, .025, .03, 'steel', n=6, axis='Y', tier=2)

        # 嵌在雨棚下的线性工作灯；下缘仍高于原门片。
        lamp = x+s*2.42
        k.box(lamp, -22.89, 8.05, 1.69, .26, .06, 'iron')
        k.box(lamp, -22.89, 8.00, 1.53, .19, .04, 'light')
        for dx in (-.792, .792):
            k.cyl(lamp+dx, -22.89, 8.009, .022, .022, 'steel', n=6, tier=2)

        # 码头防撞胶靠在原月台前脸，远离车道两条标线。
        pad = x+s*3.74
        k.box(pad, -23.216, .89, .88, .072, .67, _AMBER, tier=0)
        k.box(pad, -23.344, .89, .58, .184, .62, 'rubber', bevel=.03, tier=0)
        for dx in (-.18, 0, .18):
            k.box(pad+dx, -23.457, .89, .081, .042, .538, 'iron', bevel=.008)
        for dx in (-.36, .36):
            for z in (.66, 1.12):
                k.cyl(pad+dx, -23.276, z, .034, .048, 'steel', n=6, axis='Y', tier=2)
    k.box(x, -23.48, 8.255, 10.6, .05, .45, 'zinc', tier=0)
    k.box(x, -23.525, 8.045, 10.64, .04, .05, 'iron')

    # 月台内侧控制盒与刚性上引线，按钮在站立高度。
    u = x+4.63
    k.box(u, -21.615, 2.50, .33, .23, .58, _AMBER)
    k.box(u, -21.75, 2.50, .265, .04, .49, 'iron')
    for z, mat in ((2.36, 'green'), (2.64, 'red')):
        k.cyl(u, -21.79, z, .087, .04, 'steel', axis='Y', tier=2)
        k.cyl(u, -21.84, z, .062, .06, mat, axis='Y', tier=2)
    k.cyl(u, -21.556, 5.435, .027, 5.29, 'zinc', n=10)
    for z in (3.04, 4.59, 6.14, 7.69):
        k.box(u, -21.515, z, .115, .03, .077, 'iron', tier=2)
        k.cyl(u, -21.556, z, .042, .051, 'steel', n=10, tier=2)


def build(k):
    for x in _HALLS:
        _roof(k, x)
        _dock(k, x)
        for side in (-1, 1):
            _vent(k, x, -13.5+side*8.6, side, 10.29, 3.28, 9)
            _vent(k, x+side*5.18, -5.5, 1, 2.43, 1.68, 7)
        outer = -1 if x < _VALLEY else 1
        _eaves(k, x, outer)
        _hopper(k, x + outer*8.92, -outer*.53)
    k.box(_VALLEY, -13.5, _CHANNEL_Z+.0125, .22, 17.2, .025, 'zinc', tier=0)
    _hopper(k, _VALLEY, 0)
    _east_windows(k)
