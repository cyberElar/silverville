"""旧城区 lot 4，S1 小学。坐标在 campus 父级内，入口朝局部 -Y。"""

from math import cos, pi, sin, sqrt


_X = -20
_Y = 14
_BAYS = tuple(-36 + i * 32 / 6 for i in range(1, 6))
_TEAL = '#187976'
_CORAL = '#d95840'
_GOLD = '#f5b632'
_BLUE = '#35749b'
_LEAF = '#83a945'
_COLOURS = (_TEAL, _CORAL, _GOLD, _BLUE, _LEAF)


def _section(k, left, right, yz, mat, tier=1):
    """沿 X 挤出，从 +X 看截面逆时针。"""
    n = len(yz)
    vertices = [(x, y, z) for x in (left, right) for y, z in yz]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j+n, i+n))
    k.mesh(vertices, faces, mat, tier=tier)


def _gable(k):
    # 原 gable 绕竖轴转 90°，两端 x=-37/-3，坡度 3.5:8。
    # 折脊的两翼共用脊线，接缝盖片只覆在金属面以上。
    for side in (-1, 1):
        for i in range(13):
            if i == 0:
                x, w, t, lift, h = _X, 34.08, .27, 0, .068
            else:
                x, w, t, lift, h = _X - 17 + i*34/13, .055, .27, .068, .022
            a, b = sorted((_Y, _Y + side*t))
            za, zb = (13.12 + lift - abs(y-_Y)*3.5/8 for y in (a, b))
            _section(k, x-w/2, x+w/2,
                     [(a, za), (b, zb), (b, zb+h), (a, za+h)],
                     'copper' if i else '#923a2c', 2 if i else 0)

        # 两山墙上的圆形通风百叶，外环留出独立的深色网面。
        end, z = _X + side*17, 11.04
        k.cyl(end+side*.025, _Y, z, .79, .05, 'porcelain', n=36, axis='X', tier=0)
        k.cyl(end+side*.064, _Y, z, .683, .028, 'iron', n=36, axis='X', tier=0)
        for j in range(-4, 5):
            dz = j*.14
            width = 2 * sqrt(.676**2 - (abs(dz)+.045)**2)
            k.box(end+side*.135, _Y, z+dz, .114, width, .054, 'oak', bevel=.008)
        for j in range(8):
            angle = (j+.5)*pi/4
            k.cyl(end+side*.059, _Y+.735*cos(angle), z+.735*sin(angle),
                  .023, .018, 'brass', n=8, axis='X', tier=2)


def _leader(k, x, side):
    # 折管用两道角平分面斜切，同一圈顶点连接直管和斜管，弯头外侧不露端盖。
    radius = .078
    tan_half = .70 / (sqrt(.70**2 + .80**2) + .80)
    profile = ((7.405, .98, 0), (7.405, 8.35, tan_half),
               (8.105, 9.15, tan_half), (8.105, 9.21, 0))
    vertices = []
    n = 12
    faces = [tuple(reversed(range(n))), tuple(range(3*n, 4*n))]
    for layer, (t, z, cut) in enumerate(profile):
        for j in range(n):
            angle = 2*pi*j/n
            dy = radius*sin(angle)
            vertices.append((x+radius*cos(angle), _Y+side*t+dy, z-side*cut*dy))
            if layer:
                a = (layer-1)*n+j
                b = (layer-1)*n+(j+1) % n
                faces.append((a, b, b+n, a+n))
    k.mesh(vertices, faces, 'zinc', tier=0)


def _eaves(k, side):
    # 屋檐在 |y-14|=8，墙顶压檐在 7.55。明沟从瓦边接水，托座回接压檐。
    def y(t):
        return _Y + side*t

    k.box(_X, y(8.105), 9.402, 34, .28, .028, 'zinc', tier=0)
    for t in (7.978, 8.232):
        k.box(_X, y(t), 9.518, 34, .026, .204, 'zinc', tier=0)
    for x in (-36.987, -3.013):
        k.box(x, y(8.105), 9.518, .026, .228, .204, 'zinc')
    for i in range(19):
        x = -36.465 + i*32.93/18
        k.box(x, y(7.903), 9.36, .072, .706, .056, 'iron')
        k.box(x, y(8.259), 9.479, .072, .028, .182, 'iron', tier=2)
        k.cyl(x, y(8.281), 9.52, .017, .016, 'steel', n=8, axis='Y', tier=2)

    # 四根落水管贴住角柱。斜接段在到达顶层压檐前已向外折出。
    for x in (-35.6, -4.4):
        k.cyl(x, y(8.105), 9.299, .103, .178, 'zinc', top=.131, tier=0)
        _leader(k, x, side)
        k.cyl(x, y(7.405), .67, .105, .62, 'iron', tier=0)
        k.cyl(x, y(7.405), 1.016, .116, .072, 'steel', tier=2)
        for z in (1.34, 3.78, 5.48, 8.12):
            wall = 7.26 if z in (1.34, 5.48) else 7.155
            k.box(x, y((wall+7.33)/2), z, .052, 7.33-wall, .058, 'iron')
            k.cyl(x, y(7.405), z, .094, .064, 'steel', tier=2)
            k.cyl(x, y(7.507), z, .018, .016, 'iron', n=6, axis='Y', tier=2)


def _sunshades(k):
    # lot.a=2.7482，+Y 面朝西南。下层挑臂锚在层间墙带，上层借用原屋檐。
    supports = (-35.02, *_BAYS, -4.98)
    for face, z, count in ((21.26, 4.84, 3), (21.55, 9.03, 2)):
        reach = count*.335 + .10
        for x in supports:
            k.box(x, face+.024, z+.05, .204, .048, .49, 'iron', tier=0)
            k.box(x, face+.048+reach/2, z, .09, reach, .14, _TEAL, tier=0)
            k.beam((x, face+.04, z+.23), (x, face+reach*.71, z+.06),
                   .026, 'steel')
            for dz in (-.133, .231):
                for dx in (-.064, .064):
                    k.cyl(x+dx, face+.06, z+dz, .018, .024, 'steel',
                          n=6, axis='Y', tier=2)
            k.box(x, face+.06+reach, z, .09, .024, .14, _GOLD, tier=2)
        for a, b in zip(supports, supports[1:]):
            for j in range(count):
                y = face+.103+j*.335
                # 前缘向室外降低，叶片两端止于支臂侧面。
                _section(k, a+.045, b-.045, [
                    (y, z+.01), (y+.288, z-.068), (y+.288, z-.03), (y, z+.066)
                ], 'porcelain', 0)

    # 正面二楼彩色翼板仅占用 0.4 宽窗柱，底端高于 5.82 的窗台。
    for x, colour in zip(_BAYS, _COLOURS):
        k.box(x, 6.45, 7.29, .078, .51, 2.72, colour, bevel=.012, tier=0)
        k.box(x, 6.18, 7.29, .078, .03, 2.72, 'oak')
        for z in (6.11, 8.47):
            k.box(x, 6.786, z, .252, .048, .24, 'steel', tier=0)
            k.box(x, 6.7335, z, .094, .057, .14, 'iron', tier=0)
            for dx in (-.09, .09):
                k.cyl(x+dx, 6.75, z, .018, .024, 'brass', n=6, axis='Y', tier=2)


def _badge(k):
    # 原蜂蜜色雨棚前缘 y=2.8。在圆章上浮雕日出和翻开的书。
    k.cyl(_X, 2.77, 4.36, .565, .06, _TEAL, n=40, axis='Y', tier=0)
    k.cyl(_X, 2.714, 4.55, .117, .052, _GOLD, n=24, axis='Y')
    for j in range(7):
        angle = j*pi/6
        a, b = [(_X+r*cos(angle), 2.726, 4.55+r*sin(angle)) for r in (.17, .269)]
        k.beam(a, b, .016, _GOLD, tier=2)
    for side in (-1, 1):
        page = [(.018, 4.09), (.394, 4.197), (.394, 4.516), (.018, 4.39)]
        if side < 0:
            page.reverse()
        vertices = [(_X+side*x, y, z) for y in (2.68, 2.74) for x, z in page]
        k.mesh(vertices, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
                          (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'porcelain')
        k.beam((_X+side*.01, 2.72, 4.031), (_X+side*.417, 2.72, 4.147),
               .023, 'brass', tier=2)


def _entrance(k):
    # portal 已含 12×4.6 顶板及两根方柱。新梁端与柱内侧 x=-20±5.225 齐平。
    k.box(_X, 3.5, 3.90, 10.45, .24, .22, 'walnut', tier=0)
    for side in (-1, 1):
        def x(t):
            return _X + side*t

        k.box(x(5.197), 3.5, 3.345, .056, .25, .36, 'iron')
        k.box(x(4.525), 3.5, 3.765, .33, .22, .05, 'iron')
        k.beam((x(5.188), 3.5, 3.34), (x(4.525), 3.5, 3.76), .068, 'oak', n=12)
        for z in (3.22, 3.47):
            k.cyl(x(5.155), 3.5, z, .026, .028, 'steel', axis='X', n=6, tier=2)
        # 檐边滴水条避开圆章。柱脚外包防撞护面，柱前留出通道。
        k.box(x(3.32), 2.775, 4.036, 5.36, .05, .052, 'copper')
        for dx, dy, w, d in ((0, -.30, .65, .05), (0, .30, .65, .05),
                             (-.30, 0, .05, .55), (.30, 0, .05, .55)):
            k.box(x(5.5)+dx, 3.5+dy, .812, w, d, .904, _TEAL, bevel=.009)
            k.box(x(5.5)+dx, 3.5+dy, 1.305, w, d, .082, _GOLD, bevel=.009)

        # 门面 y=6.6，原中央竖梃占 x=-20±.12。拉手提供两种握持高度。
        for z in (1.175, 1.644):
            k.cyl(x(.36), 6.578, z, .053, .044, 'iron', axis='Y')
            k.cyl(x(.36), 6.509, z, .024, .094, 'steel', axis='Y')
        k.cyl(x(.36), 6.462, 1.4095, .026, .525, 'brass')

    for x in (-23.5, -20, -16.5):
        k.box(x, 5.06, 3.961, 1.67, .226, .098, 'iron', bevel=.016)
        k.box(x, 5.06, 3.893, 1.55, .151, .038, 'light', bevel=.007)
        for dx in (-.795, .795):
            k.cyl(x+dx, 5.06, 3.905, .016, .014, 'steel', n=6, tier=2)
    _badge(k)


def _bead(k, x, rod_z, colour):
    # 车制圆肩珠。内孔上缘落在滑杆上，侧面留出滑动间隙。
    section = ((-.067, .022), (-.067, .047), (-.032, .077),
               (.032, .077), (.067, .047), (.067, .022))
    n = 12
    z = rod_z + .019 - .022*cos(pi/n)
    vertices, faces = [], []
    for i, (dx, radius) in enumerate(section):
        for j in range(n):
            angle = (2*j+1)*pi/n
            vertices.append((x+dx, 6.51+radius*cos(angle), z+radius*sin(angle)))
            a, b = i*n, (i+1) % len(section)*n
            nxt = (j+1) % n
            faces.append((a+j, a+nxt, b+nxt, b+j))
    k.mesh(vertices, faces, colour)


def _play_panels(k):
    # 两块可拆教具挂在首层 0.36..1.62 的实墙上，止于雨棚两侧窗间格。
    for x in (-28, -12):
        k.box(x, 6.69, 1, 2.24, .10, 1.12, '#244e55', bevel=.018, tier=0)
        for side in (-1, 1):
            k.box(x+side*1.068, 6.512, 1, .104, .256, 1.12, 'oak', bevel=.018)
            k.box(x, 6.512, 1+side*.514, 2.032, .256, .092, 'oak', bevel=.016)
            for z in (.542, 1.458):
                k.cyl(x+side*1.068, 6.376, z, .021, .016, 'brass', axis='Y', tier=2)

    # 算盘每行十珠，分出 1 至 5，留出实际可滑动的空段。
    for row, colour in enumerate(_COLOURS):
        z = 1.36 - row*.18
        k.cyl(-28, 6.51, z, .019, 2.032, 'steel', axis='X')
        for j in range(10):
            dx = -.925+j*.146 if j <= row else .925-(9-j)*.146
            _bead(k, -28+dx, z, colour if j <= row else 'stone')

    # 八音板逐级缩短，橡胶隔振垫和螺钉沿两端振动节点布置。
    notes = (_CORAL, '#e68a39', _GOLD, _LEAF, _TEAL, _BLUE, '#595799', '#a65272')
    for i, colour in enumerate(notes):
        x, h = -12+(i-3.5)*.244, .85*2**(-i/14)
        k.box(x, 6.498, 1, .184, .068, h, colour, bevel=.013)
        for side in (-1, 1):
            z = 1+side*.276*h
            k.cyl(x, 6.586, z, .048, .108, 'rubber', axis='Y')
            k.cyl(x, 6.453, z, .026, .022, 'brass', n=10, axis='Y', tier=2)


def build(k):
    if k.code != 'S1':
        return
    _gable(k)
    for side in (-1, 1):
        _eaves(k, side)
    _sunshades(k)
    _entrance(k)
    _play_panels(k)
