"""T1 银溪站。沿用 live/railway.py 的世界坐标和逐跨屋面标高。"""

from math import pi as _pi, sin as _sin


_TEAL = '#008b90'
_LIME = '#d4ed48'
_DECK = 17.64


def _profile(k, section, lo, hi, mat, tier, *, across_x=False, caps=None):
    """挤出 XZ 或 YZ 截面。凹截面的端盖沿折角分成凸面，内部不封面。"""
    pts = [(v, u, z) if across_x else (u, v, z)
           for v in (lo, hi) for u, z in section]
    n = len(section)
    if caps is None:
        caps = (tuple(range(n)),)
    faces = list(caps) + [tuple(n+i for i in reversed(c)) for c in caps]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, i+n, j+n, j))
    # 北、南站台的径向坐标方向相反。
    area = sum(u*next_z - next_u*z for (u, z), (next_u, next_z)
               in zip(section, section[1:]+section[:1]))
    if (area < 0) != across_x:
        faces = [f[::-1] for f in faces]
    k.mesh(pts, faces, mat, tier=tier)


def _roof(k, x, y, z, previous):
    # 80 mm 屋面缝和 130 mm 采光带缝。两腿分别坐在相邻板上，跨中也适用。
    if previous is not None:
        a = x-4
        for near, far, offset, rise, mat in (
                (3.505, 4.755, .018, .063, 'iron'),
                (4.755, 9.485, .115, .088, 'steel')):
            left, right = previous+offset, z+offset
            h = max(left, right)+rise
            _profile(k, [(a-.120, left), (a-.096, left), (a-.096, h-.024),
                         (a+.096, h-.024), (a+.096, right), (a+.120, right),
                         (a+.120, h), (a-.120, h)], *sorted((y(near), y(far))),
                     mat, 0, caps=((0, 1, 2, 7), (2, 3, 6, 7), (3, 4, 5, 6)))

    # 压条从玻璃顶面爬到金属屋面，折边跨过两者间的 20 mm 缝。
    _profile(k, [(y(d), z+h) for d, h in (
        (4.665, .018), (4.745, .018), (4.775, .115), (4.842, .115),
        (4.842, .141), (4.755, .141), (4.725, .044), (4.665, .044))],
        x-3.88, x+3.88, 'zinc', 1, across_x=True,
        caps=((0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5)))
    for dx in (-1.96, 0, 1.96):
        k.box(x+dx, y(4.085), z+.041, .062, 1.16, .046, 'steel', bevel=.006)

    # 檐板上口外翻滴水，原下照灯保持外露。内侧长灯有两处可拆吊座。
    _profile(k, [(y(d), z+h) for d, h in (
        (9.485, .095), (9.755, .095), (9.790, -.040),
        (9.823, -.040), (9.780, .133), (9.485, .133))],
        x-3.995, x+3.995, _TEAL, 0, across_x=True,
        caps=((0, 1, 4, 5), (1, 2, 3, 4)))
    for dx in (-2.78, 2.78):
        k.box(x+dx, y(6.38), z-.13125, .128, .174, .0325, 'iron')


def _end(k, x, y, z, sign):
    # 东西山墙收口。玻璃比主板短 25 mm，端面以独立胶垫找齐。
    k.box(x+sign*3.9475, y(4.13), z-.042, .025, 1.25, .12, 'rubber')
    _profile(k, [(y(d), z+h) for d, h in (
        (3.505, -.114), (4.775, -.133), (9.435, -.133), (9.435, .133),
        (4.775, .133), (4.595, .042), (3.505, .042))],
        *sorted((x+sign*3.96, x+sign*4)), 'zinc', 0, across_x=True,
        caps=((0, 1, 5, 6), (1, 4, 5), (1, 2, 3, 4)))
    for d in (3.69, 4.555, 5.14, 6.42, 7.70, 8.98):
        k.cyl(x+sign*4.010, y(d), z-.035, .024, .020, 'steel', n=6, axis='X', tier=2)


def _foot(k, x, y):
    # 244 × 350 mm 原柱穿过底板。四圈依次为内下、外下、外上和内上缘。
    pts = [(x+i*w, y(8.32+j*d), _DECK+h)
           for w, d, h in ((.122, .175, 0), (.230, .278, 0),
                           (.224, .272, .052), (.122, .175, .052))
           for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    faces = []
    for a in range(0, 16, 4):
        b = (a+4) % 16
        for i in range(4):
            j = (i+1) % 4
            faces.append((a+i, a+j, b+j, b+i))
    if y(1) < y(0):
        faces = [f[::-1] for f in faces]
    k.mesh(pts, faces, 'zinc', tier=1)
    for dx in (-.175, .175):
        for dd in (-.222, .222):
            k.cyl(x+dx, y(8.32+dd), _DECK+.072, .033, .040, 'steel', n=6, tier=2)


def _fork(k, x, y, z):
    # 纵向白色 Y 撑的背板。背板贴柱外皮，销套补足圆撑与板间的间隙。
    slope = (z-.17-20.51)/3.42
    arm = .68*slope
    _profile(k, [(x+dx, 20.51+h) for dx, h in (
        (0, -.190), (.18, -.150), (.68, arm-.130), (.68, arm+.130),
        (0, .130), (-.68, arm+.130), (-.68, arm-.130), (-.18, -.150))],
        *sorted((y(8.495), y(8.527))), 'zinc', 1,
        caps=((0, 1, 2, 3, 4), (4, 5, 6, 7, 0)))
    for sign in (-1, 1):
        px, pz = x+sign*.495, 20.51+.495*slope
        # 销套端头分别在六棱撑内切圆内约 5 mm，保证在任意棱向都咬合。
        k.cyl(px, y(8.465), pz, .052, .060, 'iron', n=10, axis='Y')
        k.cyl(px, y(8.543), pz, .044, .032, 'steel', n=6, axis='Y', tier=2)
        k.cyl(x, y(8.543), 20.48+sign*.082, .036, .032, 'steel', n=6, axis='Y', tier=2)

    # 木撑从柱心挑向采光带。夹板下端绕开两根纵撑，上端随每跨倾角变化。
    slope = (z-.17-20.52)/4.41
    cheek = [(y(8.32-t), 20.52+h) for t, h in (
        (.010, -.365), (.245, -.365), (.80, .80*slope-.12),
        (.80, .80*slope+.12), (.20, .20*slope+.12), (.20, -.205), (.010, -.205))]
    for sign in (-1, 1):
        _profile(k, cheek, *sorted((x+sign*.122, x+sign*.148)), 'steel', 1,
                 across_x=True, caps=((0, 1, 5, 6), (1, 2, 3, 4, 5)))
        pz = 20.52+.64*slope
        k.cyl(x+sign*.1085, y(7.68), pz, .045, .027, 'iron', n=10, axis='X')
        for d, h in ((8.23, 20.235), (7.68, pz)):
            k.cyl(x+sign*.162, y(d), h, .038, .028, 'brass', n=6, axis='X', tier=2)


def _diagram(k, x, y, z):
    # 原线路图朝街一面左端的空白区；北面观察者的画面右侧是西。
    right = 1 if y(1) < y(0) else -1
    for dx in (-2.68, 2.68):
        k.box(x+dx, y(8.94), z-.135, .250, .210, .040, 'zinc', tier=0)
        top = z-.155
        k.box(x+dx, y(8.94), (top+21.665)/2, .085, .100, top-21.665, 'iron', tier=0)
        k.box(x+dx, y(9.075), 21.548, .130, .060, .124, 'steel', tier=2)
        k.cyl(x+dx, y(9.117), 21.537, .026, .024, 'iron', n=6, axis='Y', tier=2)
    k.box(x, y(9.115), 21.6375, 6.62, .570, .055, 'zinc', tier=0)
    k.box(x, y(9.381), 21.553, 6.62, .038, .114, _TEAL)
    cx = x-2.775
    k.box(cx, y(9.064), 20.93, .842, .038, .832, _TEAL, bevel=.007)
    depth = sorted((y(9.083), y(9.103)))
    _profile(k, [(cx+right*u, 20.93+h) for u, h in (
        (-.205, -.261), (-.111, -.261), (-.111, .169), (.002, .169),
        (.002, .261), (-.318, .261), (-.318, .169), (-.205, .169))],
        *depth, 'light', 1, caps=((0, 1, 2, 7), (2, 3, 4), (2, 4, 5, 7), (5, 6, 7)))
    _profile(k, [(cx+right*u, 20.93+h) for u, h in (
        (.032, -.261), (.316, -.261), (.316, -.169), (.220, -.169), (.220, .261),
        (.128, .261), (.020, .182), (.064, .111), (.128, .156), (.128, -.169),
        (.032, -.169))], *depth, 'light', 1,
        caps=((0, 1, 3, 9), (1, 2, 3), (9, 3, 4, 8), (4, 5, 8), (5, 6, 7, 8), (9, 10, 0)))


def _lift_sign(k, x, y, z, direction):
    # 位于电梯两侧的相邻跨，面向来车。吊杆错开木撑和灯带。
    for dx in (-.825, .825):
        k.box(x+dx, y(5.57), z-.14, .24, .208, .050, 'zinc', tier=0)
        top = z-.165
        k.cyl(x+dx, y(5.57), (top+21.52)/2, .032, top-21.52, 'steel', n=10, tier=0)
        k.cyl(x+dx, y(5.57), 21.48, .058, .080, 'brass', n=10, tier=0)
    k.box(x, y(5.57), 21.00, 2.16, .156, .88, 'iron', bevel=.028, tier=0)
    k.box(x, y(5.481), 21., 2.03, .022, .765, _TEAL)
    # 电梯轿厢、乘客和上下行标记。箭头实际指向 X=-175 的中厅。
    cx = x-direction*.49
    for s in (-1, 1):
        k.box(cx+s*.268, y(5.460), 20.923, .040, .020, .409, 'porcelain')
        k.box(cx, y(5.460), 20.923+s*.2245, .576, .020, .040, 'porcelain')
        k.cyl(cx+s*.109, y(5.460), 21.030, .052, .020, 'light', n=12, axis='Y')
        k.box(cx+s*.109, y(5.460), 20.854, .104, .020, .206, 'light', bevel=.004)
        u = cx+s*.128
        _profile(k, [(u-.078, 21.253-s*.048), (u+.078, 21.253-s*.048),
                     (u, 21.253+s*.070)], *sorted((y(5.45), y(5.47))), 'porcelain', 1)
    _profile(k, [(x+direction*u, 21.+h) for u, h in (
        (.055, -.065), (.550, -.065), (.550, -.242), (.892, 0),
        (.550, .242), (.550, .065), (.055, .065))],
        *sorted((y(5.45), y(5.47))), _LIME, 1,
        caps=((0, 1, 5, 6), (1, 2, 3), (1, 3, 5), (3, 4, 5)))


def _chinese(draw):
    """银溪站。20 格字面，横竖在笔画边缘相接，斜收笔保留切角。"""
    def rect(x, y, w, h):
        draw((x, y), (x+w, y), (x+w, y+h), (x, y+h))

    # 银
    draw((2.6, 0), (4.7, .5), (1.6, 6.7), (0, 5.6))
    draw((3.95, 2), (8.2, 2), (8.2, 4), (3, 4))
    rect(2, 6, 5.8, 2)
    rect(.4, 10, 7.9, 2)
    rect(3.5, 8, 2, 2)
    draw((3.5, 12), (5.5, 12), (5.5, 16), (3.5, 19.5))
    draw((3.5, 19.5), (5.5, 16), (7.7, 14.5), (8.3, 16.6))
    rect(9.2, .8, 2, 18.7)
    for v in (.8, 4.55, 8.3):
        rect(11.2, v, 5.7, 1.9)
    rect(16.9, .8, 2, 9.4)
    draw((11.2, 16.35), (14, 15.4), (14.4, 17.35), (11.2, 18.65))
    draw((12, 10.2), (14.2, 10.2), (16.2, 14.8), (14.6, 16))
    draw((14.6, 16), (16.2, 14.8), (20, 17.9), (18.6, 19.6))
    draw((15.4, 12.9), (18.5, 10.6), (19.9, 12.1), (16.4, 14.3))

    # 溪
    draw((23.4, 2), (24.7, .3), (28, 2.7), (26.7, 4.4))
    draw((23, 7.3), (24.2, 5.6), (27.5, 7.7), (26.3, 9.5))
    draw((23.3, 18.2), (26.2, 11.3), (28, 12.2), (25.2, 19.5))
    draw((28.5, 1.5), (41.1, 0), (42, 1.7), (29, 3.2))
    for u in (28.9, 33.5):
        draw((u, 4), (u+1.8, 3.3), (u+3, 5.65), (u+1.3, 6.4))
    draw((38.2, 5.8), (40.75, 2.6), (42.65, 3.5), (40, 6.6))
    draw((29.5, 8), (33.5, 5.7), (34.95, 6.8), (32.6, 8))
    draw((29.5, 8), (35.5, 8), (32.5, 9.5), (29.5, 9.5))
    draw((29.7, 10.9), (38.3, 6.6), (39.65, 7.8), (33.6, 10.9))
    draw((29.7, 10.9), (39.8, 10.9), (40.8, 12.4), (29.7, 12.4))
    draw((38.9, 9.55), (40.6, 8.85), (43, 12.1), (41.2, 13))
    rect(28.1, 13.6, 14.8, 1.85)
    rect(34, 12.4, 2.3, 1.2)
    draw((34, 15.45), (36.3, 15.45), (33.55, 18.25), (29, 20), (27.9, 18.1))
    draw((36.3, 15.45), (38.7, 15.45), (43, 18.15), (41.9, 20), (38.3, 18.1))

    # 站
    draw((48.6, .6), (50.8, 0), (52, 3.2), (49.7, 3.2))
    rect(46.2, 3.2, 8.7, 2)
    draw((46.8, 6.85), (48.7, 6.4), (50, 13.8), (48, 14.3))
    draw((50.55, 14.8), (52.2, 6.25), (54.35, 6.65), (52.7, 14.45))
    draw((46, 15.95), (54.95, 14.3), (54.95, 16.45), (46.45, 18.2))
    rect(58.5, .2, 2.3, 9.1)
    rect(60.8, 3.65, 5.2, 2.1)
    for u in (55.7, 63.35):
        rect(u, 9.3, 2.1, 10.4)
    for v in (9.3, 16.75):
        rect(57.8, v, 5.55, 2)


def _english(emit):
    """SILVER CREEK，七格高的小字与中文共用挤出方向。"""
    def draw(*path):
        emit(*((u+a, b) for a, b in path))

    def rect(a, b, w, h):
        draw((a, b), (a+w, b), (a+w, b+h), (a, b+h))

    u = 0
    for letter in 'SILVER CREEK':
        if letter in 'CELIRK':
            rect(0, 0, 1, 7)
        if letter in 'CER':
            rect(1, 0, 4 if letter != 'R' else 3, 1)
        if letter in 'CEL':
            rect(1, 6, 4, 1)
        if letter in 'ER':
            rect(1, 3, 3, 1)
        if letter == 'R':
            draw((4, 0), (5, 1), (5, 3), (4, 4))
            draw((2, 4), (3.3, 4), (5.2, 7), (3.9, 7))
        if letter == 'S':
            for v in (0, 3, 6):
                rect(0, v, 5, 1)
            rect(0, 1, 1, 2)
            rect(4, 4, 1, 2)
        if letter == 'V':
            draw((0, 0), (1.1, 0), (2.5, 5.4), (2.5, 7), (1.9, 7))
            draw((2.5, 7), (2.5, 5.4), (3.9, 0), (5, 0), (3.1, 7))
        if letter == 'K':
            draw((1, 3.5), (3.8, 0), (5.1, 0), (1, 5.1))
            draw((2.025, 3.825), (2.64, 3.06), (5.25, 7), (4, 7))
        u += 2.6 if letter == 'I' else 4 if letter == ' ' else 6.6


def _nameboard(k, y, side, west):
    # U05 沿 +X 看向电梯西壁。西壁读字向 -Y，站台背墙则从车窗向外读。
    # 电梯西壁只用靠站台的 1.8 m，避免纵向看去被前一跨挡风板截断。
    scale = .75 if west else 1.30
    centre = y(9.99) if west else -157.10
    z = 19.60 if west else 19.34

    def point(u, depth):
        return (centre-u, -178.14-depth) if west else (centre+side*u, y(8.825-depth))

    def panel(u, v, d, w, h, t, mat, tier=0):
        along, normal = point(u*scale, d+t/2)
        xyz = (normal, along, z+v*scale) if west else (along, normal, z+v*scale)
        k.box(*xyz, *((t, w*scale) if west else (w*scale, t)), h*scale, mat,
              bevel=min(.008, t*.18), tier=tier)

    for v in (-.42, .42):
        panel(0, v, 0, 2.16, .084, .040, 'zinc')
    panel(0, 0, .040, 2.34, 1.34, .086, 'iron')
    panel(0, 0, .126, 2.29, 1.29, .024, '#103344')
    panel(0, .564, .150, 2.29, .162, .022, _TEAL)
    panel(-.83, .564, .172, .43, .044, .016, _LIME, 1)
    panel(0, -.602, .150, 2.29, .052, .022, _TEAL)
    for u in (-1.095, 1.095):
        for v in (-.510, .403):
            a, b = point(u*scale, .158)
            k.cyl(*((b, a) if west else (a, b)), z+v*scale, .016, .016, 'steel',
                  n=6, axis='X' if west else 'Y', tier=2)

    def text(run, pitch, mid, baseline):
        def draw(*path):
            section = [(point((u-mid)*pitch*scale, 0)[0], z+(baseline-v*pitch)*scale)
                       for u, v in path]
            _profile(k, section, *sorted(point(0, d)[1] for d in (.150, .172)),
                     'light', 1, across_x=west)
        run(draw)

    text(_chinese, .030, 33, .405)
    text(_english, .028, 35.5, -.312)


def _waiting_seat(k, y):
    # 靠外侧的三人座，保留电梯前方横向通路。两道铸脚承托木条，靠背向外倾斜。
    x = -181.85
    for dx in (-.76, .76):
        px = x+dx
        k.box(px, y(8.13), 17.664, .174, .494, .048, 'zinc', bevel=.008, tier=0)
        for dd in (7.94, 8.32):
            k.cyl(px, y(dd), 17.701, .023, .026, 'steel', n=6, tier=2)
        _profile(k, [(y(d), h) for d, h in (
            (8.045, 17.688), (8.215, 17.688), (8.337, 17.968), (7.923, 17.968))],
            px-.048, px+.048, 'iron', 0, across_x=True)
        k.box(px, y(8.15), 18.005, .096, .55, .074, 'iron', tier=0)
        _profile(k, [(y(d), h) for d, h in (
            (8.368, 18.042), (8.425, 18.042), (8.515, 18.582), (8.458, 18.582))],
            px-.048, px+.048, 'iron', 0, across_x=True)
    for i in range(5):
        k.box(x, y(7.93+.096*i), 18.072, 2.04, .084, .06, 'oak', bevel=.01, tier=0)
    for i in range(3):
        h = 18.208+.128*i
        d = 8.368+(h-18.042)/6
        _profile(k, [(y(d+u), h+v) for u, v in (
            (-.044, 0), (0, 0), (.018, .108), (-.026, .108))],
            x-1.02, x+1.02, 'oak', 0, across_x=True)
    for dx in (-.96, .96):
        for dd in (8.026, 8.218):
            k.cyl(x+dx, y(dd), 18.193, .022, .182, 'steel', n=10)
        k.box(x+dx, y(8.122), 18.308, .077, .355, .048, _TEAL, bevel=.009)


def _perch(k, y):
    # 第七跨挡风板内侧，靠坐荷载由落地钢架承担，玻璃不受力。
    x = -185.12
    for dx in (-.98, .98):
        u = x+dx
        k.box(u, y(8.57), 17.662, .166, .31, .044, 'zinc', bevel=.007, tier=0)
        for d in (8.46, 8.68):
            k.cyl(u, y(d), 17.697, .021, .026, 'steel', n=6, tier=2)
        _profile(k, [(y(d), h) for d, h in (
            (8.519, 17.684), (8.621, 17.684), (8.546, 18.398), (8.474, 18.398))],
            u-.036, u+.036, 'iron', 0, across_x=True)
        k.box(u, y(8.51), 18.420, .135, .210, .044, 'steel', bevel=.006, tier=0)
    k.box(x, y(8.51), 18.499, 2.56, .246, .114, 'oak', bevel=.022, tier=0)
    for s in (-1, 1):
        k.box(x+s*1.300, y(8.51), 18.499, .040, .216, .100, _TEAL, bevel=.008)
    # 玻璃前脸的视线高度防撞条，避开柱、背面既有金属横档及站名牌。
    for centre in (-185.0, -164.98):
        k.box(centre, y(8.816), 19.125, 3.54, .018, .103, _TEAL)
        for s in (-1, 1):
            k.box(centre+s*1.42, y(8.799), 19.125, .50, .016, .038, 'porcelain')


def build(k):
    for side in (-1, 1):
        def y(d):
            return 247+side*d

        _nameboard(k, y, side, west=True)
        _nameboard(k, y, side, west=False)
        _waiting_seat(k, y)
        _perch(k, y)
        previous = None
        for j in range(16):
            x = -235+8*j
            z = 22.89+1.13*_sin(_pi*(j+.5)/16)
            _roof(k, x, y, z, previous)
            if j in (0, 15):
                _end(k, x, y, z, -1 if j == 0 else 1)
            _foot(k, x, y)
            _fork(k, x, y, z)
            if j in (0, 5, 10, 15):
                _diagram(k, x, y, z)
            if j in (7, 8):
                direction = 1 if x < -175 else -1
                _lift_sign(k, x-2*direction, y, z, direction)
            previous = z
