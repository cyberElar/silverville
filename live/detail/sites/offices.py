"""B2 双塔。局部坐标已按 civic.js 的 (x, -z, 高度) 排列，河岸在 -Y。"""

import math as _math


_PODIUM = 9.64
_PITCH = 3.91
_STEP = _math.tau / 20


def _loft(k, rings, mat, tier):
    """沿截面推进，末端截面从外看为逆时针。"""
    n = len(rings[0])
    end = n * (len(rings) - 1)
    faces = [tuple(reversed(range(n))), tuple(range(end, end + n))]
    for start in range(0, end, n):
        for i in range(n):
            a, b = start + i, start + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    k.mesh([v for ring in rings for v in ring], faces, mat, tier=tier)


def _section(k, origin, angle, profile, half, mat, tier, mitre=0):
    # 截面坐标为出挑量和相对高度。圆塔处按二十边形的角平分线切端。
    x, y, z = origin
    c, s = _math.cos(angle), _math.sin(angle)
    rings = []
    for sign in (1, -1):
        ring = []
        for r, h in profile:
            t = sign * (half + mitre * r)
            ring.append((x + c*t + s*r, y + s*t - c*r, z + h))
        rings.append(ring)
    _loft(k, rings, mat, tier)


def _radius(i):
    if i < 6:
        return 13.8 + .31*i
    if i < 14:
        return 15.66 - .19*(i - 6)
    return 14.14 - .56*(i - 14)


def _nodes(k, i):
    # 两族斜撑端点 u = 2j ± i/2，中心比玻璃多出 .32。
    # 铸件背部咬合两根杆，分两次收边，留出上下两个检修螺栓位。
    radius = _radius(i)
    z = _PODIUM + i*_PITCH
    outline = ((.35, 0), (.115, .445), (-.115, .445),
               (-.35, 0), (-.115, -.445), (.115, -.445))
    for j in range((i//2) % 2, 20, 2):
        a = j*_STEP
        c, s = _math.cos(a), _math.sin(a)

        def point(t, h, offset):
            return (-17 + (radius + offset)*s + t*c,
                    10 - (radius + offset)*c + t*s, z + h)

        rings = [[point(t*q, h*q, d) for t, h in outline]
                 for d, q in ((.41, .65), (.644, 1), (.742, .84))]
        _loft(k, rings, 'brass' if i in (6, 14) else 'zinc', 0)
        for h in (-.185, .185):
            k.beam(point(0, h, .737), point(0, h, .793), .059, 'steel', n=6, tier=2)


def _shelves(k, origin, angle, root, arms, blades, mitre=0):
    """同一条排水坡线承托翼板。支臂从框架端部出挑，根部加深。"""
    c, s = _math.cos(angle), _math.sin(angle)
    x, y, z = origin

    def seat(r):
        return .376 - .12*(r - root)

    tip = blades[-1][1] - .068
    for index, (t, start) in enumerate(arms):
        web = ((start, seat(start) - .235), (tip, seat(tip) - .068),
               (tip, seat(tip) + .004), (start, seat(start) + .004))
        tier = 0 if index in (0, len(arms) - 1) else 1
        _section(k, (x + c*t, y + s*t, z), angle, web, .055, 'iron', tier)
    for inner, outer, span, mat in blades:
        low, high = seat(outer), seat(inner)
        profile = ((inner, high), (outer - .042, low + .005), (outer, low + .032),
                   (outer, low + .067), (inner + .052, high + .127), (inner, high + .104))
        _section(k, origin, angle, profile, span, mat, 0, mitre)


def _belts(k, i):
    # 在两道 .85 高的腰带上落座，避开顶端金色压条和两侧斜撑节点。
    z = _PODIUM + i*_PITCH
    root = (_radius(i) + .56)*_math.cos(_STEP/2)
    blades = ((root + .31, root + .72, -.018, 'zinc'),
              (root + .82, root + 1.33, -.018, 'brass'))
    for j in range(20):
        a = (j + .5)*_STEP
        s, c = _math.sin(a), _math.cos(a)
        _shelves(k, (-17, 10, z), a, root, [(0, root + .052)], blades, _math.tan(_STEP/2))
        k.box(-17 + s*(root + .027), 10 - c*(root + .027), z + .305,
              .42, .07, .45, 'steel', rz=a, tier=0)
        for t in (-.14, .14):
            x, y = -17 + s*root + c*t, 10 - c*root + s*t
            k.beam((x + .058*s, y - .058*c, z + .42),
                   (x + .096*s, y - .096*c, z + .42), .034, 'iron', n=6, tier=2)


def _terraces(k):
    base = _PODIUM
    for x, y, w, d, floors in ((18, 4, 24, 24, 6), (16.8, 5.4, 21, 20, 5),
                               (15.6, 7, 17, 16, 4)):
        # -Y 临河，+X 受侧向日照。首层让开前一级退台花池和灌木。
        for fx, fy, a, span in ((x, y - d/2, 0, w), (x + w/2, y, _math.pi/2, d)):
            count = round(span / 2.28)
            spacing = span / count
            # 原 curtain 的标准竖梃外缘 .63*(.44+.5)，加强梃 .69+.22。
            arms = [((j - count/2)*spacing, .902 if j in (1, count - 1) else .585)
                    for j in range(1, count)]
            blades = ((.952, 1.61, span/2 - spacing + .19, 'steel'),)
            for level in range(1, floors):
                _shelves(k, (fx, fy, base + level*3.88), a, .585, arms, blades)
        base += floors*3.88 + .48 + .16
    return base


def _rim(k, x, y, z, radius, width, height, mat, tier):
    # 下外缘、上外缘、上内缘、下内缘，始终保留通风口。
    n = 24
    circle = [(_math.cos(i*_math.tau/n), _math.sin(i*_math.tau/n)) for i in range(n)]
    vertices = [(x + r*c, y + r*s, z + h) for r, h in (
        (radius, 0), (radius, height), (radius - width, height), (radius - width, 0))
        for c, s in circle]
    faces = []
    for i in range(4):
        a, b = i*n, ((i + 1) % 4)*n
        for j in range(n):
            u = (j + 1) % n
            faces.append((a + j, a + u, b + u, b + j))
    k.mesh(vertices, faces, mat, tier=tier)


def _fan(k, x, y, b):
    # mech 已有十边形底盘和八边形轮毂，顶高分别为 b+2.46 和 b+2.54。
    _rim(k, x, y, b + 2.31, 1.125, .047, .35, 'zinc', 0)
    for i in range(5):
        a = _math.tau*i/5
        c, s = _math.cos(a), _math.sin(a)
        # 掠形叶片绕弦向倾斜，叶根插入轮毂，叶梢与风筒留缝。
        blade = ((.262, -.066), (.883, -.017), (.976, .094),
                 (.913, .319), (.654, .281), (.262, .106))
        rings = [[(x + c*r - s*t, y + s*r + c*t, b + h + .235*t)
                  for r, t in blade] for h in (2.49, 2.517)]
        _loft(k, rings, 'steel', 1)
    # 护网独立落在外筒上，跨过转子。最内圈不接触旋转的轮毂。
    for sign in (-1, 1):
        k.beam((x + sign*.20, y, b + 2.677), (x + sign*1.11, y, b + 2.677),
               .023, 'iron', tier=1)
        k.beam((x, y + sign*.20, b + 2.677), (x, y + sign*1.11, b + 2.677),
               .023, 'iron', tier=1)
    for r in (.22, .385, .55, .715, .88, 1.045):
        _rim(k, x, y, b + 2.696, r, .023, .022, 'steel', 2)


def _plant(k, x, y, b, count):
    for i in range(count):
        dx = x + (i - (count - 1)/2)*3.35
        for offset in (-1.25, 1.25):
            _fan(k, dx, y + offset, b)

    # 进气百叶只设在机组两端，长边留作检修面。
    for side in (-1, 1):
        edge = x + side*count*3.35/2
        for t in (-2.4, 0, 2.4):
            k.box(edge + side*.109, y + t, b + 1.06, .23, .095, 1.86, 'zinc')
        for t in (-1.2, 1.2):
            for row in range(10):
                origin = (edge, y + t, b + .23 + .18*row)
                _section(k, origin, side*_math.pi/2,
                         ((.03, .055), (.19, -.057), (.19, -.015), (.03, .097)),
                         1.158, 'steel', 1)


def _column(k, x, y):
    # 雨棚既有方柱 .33 × .33。底板的锚栓露在套脚以外。
    k.box(x, y, .421, .63, .63, .13, 'stone', bevel=.018, tier=0)
    k.box(x, y, .513, .565, .565, .06, 'iron', bevel=.009)
    k.box(x, y, .755, .394, .394, .436, 'zinc', bevel=.018)
    k.box(x, y, .974, .425, .425, .068, 'brass', bevel=.009)
    for u in (-.228, .228):
        for v in (-.228, .228):
            k.cyl(x + u, y + v, .554, .033, .032, 'steel', n=6, tier=2)
    # 细长壁灯面向前场。
    k.box(x, y - .194, 2.73, .256, .07, 1.18, 'iron', bevel=.011, tier=0)
    k.box(x, y - .259, 2.73, .178, .072, 1.02, 'light', bevel=.012)
    for h in (2.19, 3.27):
        k.box(x, y - .27, h, .235, .113, .066, 'brass', bevel=.009)


def _entrance(k, x, front, width):
    # shop 的中间一间。右塔门半宽受 w/6 限制，并非统一的 1.5。
    face = front - .83
    jamb = min(1.5, (width/3 - .7)/6)
    clear = jamb - .083
    # 坡道向前场放宽，跨过铺地分缝接到门扇下缘。
    bottom = [(x - clear, face, .35), (x - clear - .37, face - 1.75, .35),
              (x + clear + .37, face - 1.75, .35), (x + clear, face, .35)]
    top = [(u, v, .503 if v == face else .368) for u, v, _ in bottom]
    _loft(k, (bottom, top), 'stone', 0)
    k.box(x, face - .066, 2.065, .025, .031, 3.11, 'rubber', tier=2)
    k.box(x, face - .217, 3.71, .54, .115, .142, 'iron', bevel=.022)
    k.box(x, face - .289, 3.71, .345, .044, .074, 'glass', bevel=.008, tier=2)
    k.box(x + jamb, face - .174, 1.69, .125, .061, .29, 'iron', bevel=.011)
    k.box(x + jamb, face - .211, 1.742, .083, .022, .028, 'light', tier=2)
    for sign in (-1, 1):
        k.box(x + sign*clear/2, face - .107, .502, clear - .034, .095, .018,
              'steel', tier=2)

    # 吊顶固定在原檐底 4.395 以下，避开门楣、外沿灯带及两列承重柱。
    post = (width/2 - .25)/3
    for sign in (-1, 1):
        _column(k, x + sign*post, front - 2.61)
    half = post - .38
    for d in (1.29, 2.79):
        k.box(x, front - d, 4.354, 2*half, .099, .096, 'walnut')
    count = int(2*half/.245)
    for j in range(count):
        t = half*((2*j + 1)/count - 1)
        k.box(x + t, front - 2.04, 4.253, .106, 1.84, .115, 'oak', tier=1)
    for sign in (-1, 1):
        for d in (1.55, 2.49):
            t = x + sign*half*.53
            k.box(t, front - d, 4.164, half*.76, .124, .073, 'iron')
            k.box(t, front - d, 4.115, half*.74, .077, .039, 'light', tier=2)


def build(k):
    if k.code != 'B2' or k.lot != k.plan['lots'][0]:
        return
    _entrance(k, -17, -7, 34)
    _entrance(k, 18, -10, 28)
    for i in range(2, 22, 2):
        _nodes(k, i)
        if i in (6, 14):
            _belts(k, i)
    roof = _terraces(k)
    _plant(k, 15.6, 7, roof, 3)
    _plant(k, -17, 10, _PODIUM + 22*_PITCH + 3.13, 2)
