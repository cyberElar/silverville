"""东岸半场。沿用 live/park.py 的场地轴，所有输出点均为世界米。"""

from math import cos as _cos, sin as _sin, tau as _tau, sqrt as _sqrt


_A = 1.74
_C, _S = _cos(_A), _sin(_A)
_TEAL, _GOLD, _CLAY = '#14606b', '#efab39', '#c44b28'


def _p(u, v, z):
    return 62 + u*_C - v*_S, -240 + u*_S + v*_C, z


def _box(k, u, v, z, w, d, h, mat, tier=1, bevel=0):
    k.box(*_p(u, v, z), w, d, h, mat, rz=_A, bevel=bevel, tier=tier)


def _rod(k, a, b, r, mat, tier=1, n=8):
    k.beam(_p(*a), _p(*b), r, mat, n=n, tier=tier)


def _pin(k, u, v, z, r=.009):
    k.cyl(*_p(u, v, z+.004), r, .008, 'steel', n=6, tier=2)


def _shell(k, u, width, section, mat, tier):
    """沿 u 挤出弯板。截面依次给外皮和内皮的 (v,z)，端盖逐段封闭。"""
    verts = [_p(x, y, z) for a, b, c, d in section
             for x, y, z in ((u-width/2, a, b), (u+width/2, a, b),
                             (u+width/2, c, d), (u-width/2, c, d))]
    faces = [(0, 1, 2, 3)]
    for i in range(0, len(verts)-4, 4):
        for j in range(4):
            a, b = i+j, i+(j+1)%4
            faces.append((a, a+4, b+4, b))
    end = len(verts)-1
    faces.append((end, end-1, end-2, end-3))
    k.mesh(verts, faces, mat, tier=tier)


def _net(k):
    # park.py 已有直径 50 mm 的十二边形篮圈和十二根收口纵绳。
    # 每个交点取原纵绳的线性插值，半格处略外鼓，底口保持通透。
    def point(i, t, swell=0):
        angle = i*_tau/12
        r = .235*(1-.32*t) + swell
        return 29.49+r*_cos(angle), 8+r*_sin(angle), 3.26-.38*t

    for i in range(12):
        for j in range(3):
            knot = point(i+.5, .235+.30*j, .004)
            for side in (i, i+1):
                for t in (.085+.30*j, .385+.30*j):
                    _rod(k, point(side, t), knot, .004, 'porcelain', 2, 6)
            k.cyl(*_p(*knot), .007, .015, 'fabric', n=6, tier=2)
        _rod(k, point(i, 1), point(i+1, 1), .008, 'porcelain')
        # 圈下锁扣，避开后方已有的水平连接杆。
        _rod(k, point(i, .045), point(i, .107), .014, _CLAY, 2)


def _goal(k):
    # 蓝面顶标高 .209。护垫留出原八角柱，背缝朝 +u，底座位于端线外。
    _box(k, 31.72, 8, .235, .44, .44, .052, 'iron', 0, .009)
    for s in (-1, 1):
        for t in (-1, 1):
            x, y = 31.72+.161*s, 8+.161*t
            k.cyl(*_p(x, y, .268), .028, .014, 'zinc', tier=2)
            _pin(k, x, y, .275, .019)
    # 周向分片，分段间留 2 mm 缝，防止相邻封口重面。
    for z0, z1, r, mat in (
            (.261, .317, .15, 'steel'), (.319, .378, .18, 'rubber'),
            (.38, 1.888, .177, _TEAL), (1.89, 1.935, .179, _GOLD),
            (1.937, 2.12, .177, _TEAL)):
        pts, faces = [], []
        for j in range(21):
            a = .04+(_tau-.08)*j/20
            pts.extend(_p(31.72+d*_cos(a), 8+d*_sin(a), z)
                       for d, z in ((r, z0), (r, z1), (.102, z1), (.102, z0)))
            if j:
                for m in range(4):
                    i, h = 4*j+m, 4*j+(m+1)%4
                    faces.append((i-4, i, h, h-4))
        faces.extend([(0, 1, 2, 3), (83, 82, 81, 80)])
        k.mesh(pts, faces, mat, tier=0)
    for z in (.55, 1.22, 1.78):
        _box(k, 31.9, 8, z, .018, .099, .048, 'rubber', 2)

    # 斜撑仅在篮板背面。上抱箍分担左右扭矩，下抱箍把弯矩传回立柱。
    for z in (2.61, 3.43):
        k.cyl(*_p(31.72, 8, z), .125, .135, 'zinc', n=16)
        _box(k, 31.872, 8, z, .061, .044, .112, 'iron')
        for dz in (-.032, .032):
            _rod(k, (31.866, 7.96, z+dz), (31.866, 8.04, z+dz), .012, 'steel', 2, 6)
    k.cyl(*_p(31.72, 8, 3.752), .114, .044, 'zinc', top=.092)
    for s in (-1, 1):
        v = 8+s*.64
        _box(k, 29.883, v, 3.72, .051, .073, .946, 'iron', 0)
        for z, root in ((3.42, 2.61), (4.015, 3.43)):
            _box(k, 29.928, v, z, .039, .15, .14, 'zinc', 0)
            _rod(k, (31.624, 8+s*.055, root), (29.938, v, z), .033, 'iron', 0, 10)
            for d in (-.053, .053):
                _rod(k, (29.947, v+d, z), (29.962, v+d, z), .011, 'steel', 2, 6)
        for z in (3.31, 4.13):
            _rod(k, (29.908, v, z), (29.924, v, z), .013, 'steel', 2, 6)
    for z in (3.34, 4.11):
        _box(k, 29.883, 8, z, .05, 1.207, .052, 'iron')
    # 原板前面 u=29.7825，板底 3.18。压条、投篮框线、下沿软包。
    for s in (-1, 1):
        _box(k, 29.82, 8+s*.93, 3.735, .102, .03, 1.05, 'iron')
        _box(k, 29.774, 8+s*.274, 3.485, .017, .042, .45, _CLAY)
        _box(k, 29.751, 8+s*.73, 3.265, .063, .37, .17, _TEAL, 1, .01)
    _box(k, 29.82, 8, 4.275, .102, 1.89, .03, 'iron')
    _box(k, 29.81, 8, 3.145, .158, 1.89, .07, _TEAL, 0, .013)
    for z in (3.281, 3.689):
        _box(k, 29.774, 8, z, .017, .506, .042, _CLAY)
    _box(k, 29.74575, 8, 3.246, .0405, .18, .128, _CLAY, 1, .006)
    _box(k, 29.77425, 8, 3.221, .0165, .18, .078, 'iron')
    for s in (-1, 1):
        _rod(k, (29.726, 8+s*.068, 3.213), (29.713, 8+s*.068, 3.213),
             .01, 'steel', 2, 6)
    _net(k)


def _bench(k, u, v, length, legs):
    # 草地 .169，座高 .45。两根纵梁托五条排水木板，螺头露在横担下。
    for x in legs:
        _box(k, x, v, .19, .185, .46, .042, 'concrete', 0, .006)
        _box(k, x, v, .222, .128, .392, .022, 'zinc', 0)
        for s in (-1, 1):
            _pin(k, x, v+s*.167, .233, .013)
            _box(k, x, v+s*.111, .3585, .064, .064, .251, 'iron', 0)
        _box(k, x, v, .502, .075, .412, .036, 'iron', 0)
        _box(k, x, v, .547, .075, .228, .054, 'iron', 0)
    for s in (-1, 1):
        _box(k, u, v+s*.14, .547, length-.076, .052, .054, 'iron', 0)
    for j in range(-2, 3):
        _box(k, u, v+.093*j, .5965, length, .085, .045,
             'walnut' if abs(j)==2 else 'oak', 0, .007)
    for x in legs:
        for j in (-1, 0, 1):
            _pin(k, x, v+j*.177, .476, .012)


def _stand(k):
    # 前排兼长凳，后排脚踏板比草地高 250 mm，两端各设一级踏步。
    u, v = 26.45, 18.72
    legs = [u+i*1.12 for i in range(-2, 3)]
    _bench(k, u, 17.84, 4.8, legs)
    for x in legs:
        for y in (18.21, 18.87):
            _box(k, x, y, .196, .192, .192, .054, 'concrete', 0)
            _box(k, x, y, .267, .086, .086, .088, 'iron', 0)
        _box(k, x, 18.54, .3435, .076, .88, .065, 'iron', 0)
        _box(k, x, v, .429, .158, .196, .02, 'zinc', 0)
        _box(k, x, v, .584, .075, .076, .29, 'iron', 0)
        _box(k, x, v, .7465, .075, .36, .035, 'iron', 0)
        for s in (-1, 1):
            _rod(k, (x, v+s*.032, .556), (x, v+s*.14, .738), .021, 'zinc')
            for t in (-1, 1):
                _pin(k, x+s*.054, v+t*.069, .439, .011)
    for i in range(7):
        y = 18.162+i*.126
        _box(k, u, y, .3975, 4.8, .118, .043, 'zinc', 0, .004)
        for x in legs:
            if i not in (4, 5):
                _pin(k, x, y, .419)
    for s in (-1, 1):
        x = u+s*2.565
        _box(k, x, 18.35, .2315, .33, .5, .125, 'concrete', 0, .012)
        _box(k, x+s*.121, 18.35, .302, .056, .472, .016, _GOLD)
        _box(k, u, v+s*.14, .794, 4.76, .069, .06, 'iron', 0)
    # 每张壳椅前缘下卷，后端弯起成靠背。紧固件从座下检修。
    profile = [(18.507, .78, 18.48, .786), (18.533, .824, 18.515, .855),
               (18.888, .824, 18.87, .855), (18.947, .885, 18.916, .90),
               (18.999, 1.166, 18.968, 1.172), (19.016, 1.213, 18.986, 1.224)]
    for j in range(9):
        x = u+(j-4)*.528
        _shell(k, x, .49, profile, _GOLD if j in (0, 4, 8) else _TEAL, 0)
        for s in (-1, 1):
            for t in (-1, 1):
                _pin(k, x+s*.19, v+t*.14, .756)


def _bottle(k, x, y, base, color):
    for z, r, h, top, mat in ((.009, .041, .018, .041, 'rubber'),
                              (.088, .041, .14, .041, color),
                              (.168, .041, .02, .026, color),
                              (.189, .029, .022, .029, 'iron'),
                              (.21, .012, .02, .009, 'porcelain')):
        k.cyl(*_p(x, y, base+z), r, h, mat, n=16, top=top, tier=1)
    for i in range(10):
        a = i*_tau/10
        k.cyl(*_p(x+.029*_cos(a), y+.029*_sin(a), base+.189),
              .003, .016, 'zinc', n=6, tier=2)


def _ball(k, x, y, roll, color):
    # 球心高度由两根托管的外切位置确定。经纬网共用两极，橡胶接缝嵌入表皮。
    r = .119
    z = .502 + _sqrt((r+.016)**2-.084**2)
    c, s = _cos(roll), _sin(roll)

    def surface(a, b, h):
        return x+r*(a*c-h*s), y+r*b, z+r*(a*s+h*c)

    n = 32
    verts = [_p(x, y, z-r)]
    faces = []
    for j in range(1, n//2):
        lat = _tau*(j/n-.25)
        for i in range(n):
            a = i*_tau/n
            verts.append(_p(x+r*_cos(lat)*_cos(a), y+r*_cos(lat)*_sin(a), z+r*_sin(lat)))
            m = 1+(j-1)*n
            p, q = m+i, m+(i+1)%n
            if j == 1:
                faces.append((0, q, p))
            else:
                faces.append((p-n, q-n, q, p))
            if j == n//2-1:
                faces.append((p, q, m+n))
    verts.append(_p(x, y, z+r))
    k.mesh(verts, faces, color, tier=1)
    # 两条大圆缝和两条弧形侧缝。两只球滚转角不同。
    loops = [[], [], [], []]
    for i in range(n):
        a = i*_tau/n
        u, v = _cos(a), _sin(a)
        loops[0].append(surface(u, v, 0))
        loops[1].append(surface(0, u, v))
        w = .32+.42*v*v
        d = _sqrt(1-w*w)
        for j, sign in enumerate((-1, 1), 2):
            loops[j].append(surface(sign*w, d*u, d*v))
    for loop in loops:
        for a, b in zip(loop, loop[1:]+loop[:1]):
            _rod(k, a, b, .0035, 'rubber', 2, 6)


def _rack(k):
    # 长凳端头的双球架。两边各有止挡，球不会滚到边线。
    x, y = 18.18, 17.94
    for sign in (-1, 1):
        u = x+sign*.316
        _box(k, u, y, .19, .132, .45, .042, 'concrete', 1, .008)
        _box(k, u, y, .222, .081, .381, .022, 'iron')
        for side in (-1, 1):
            _pin(k, u, y+side*.16, .233, .012)
            v = y+side*.119
            _rod(k, (u, v, .233), (u, v, .62), .019, _TEAL, 1, 12)
            k.cyl(*_p(u, v, .629), .02, .018, 'rubber', n=12, tier=2)
        for z in (.502, .609):
            _rod(k, (u, y-.119, z), (u, y+.119, z), .016, _TEAL, 1, 12)
        v = y+sign*.084
        _rod(k, (x-.316, v, .502), (x+.316, v, .502), .016, 'steel', 1, 12)
    _rod(k, (x, y-.084, .502), (x, y+.084, .502), .016, 'iron')
    _rod(k, (x, y, .502), (x, y, .61), .016, 'iron')
    k.cyl(*_p(x, y, .615), .02, .022, 'rubber', n=12)
    _ball(k, x-.157, y, .31, '#df6b2d')
    _ball(k, x+.157, y, -.92, '#b84e26')


def _kit(k):
    # 林带前的队员席，包、毛巾和水壶集中在两端，中间可坐两人。
    v = 17.94
    _bench(k, 20.45, v, 3.12, (19.09, 20.45, 21.81))
    x = 19.33
    _box(k, x, v, .667, .59, .315, .096, 'rubber', 1, .019)
    _box(k, x, v, .808, .59, .315, .186, _TEAL, 1, .036)
    _box(k, x, v-.181, .756, .255, .047, .14, 'walnut', 1, .009)
    _box(k, x, v-.21, .796, .222, .012, .012, 'brass', 2)
    _box(k, x, v, .909, .514, .017, .016, 'iron', 2)
    for s in (-1, 1):
        y = v+s*.163
        for t in (-1, 1):
            a = x+t*.178
            _box(k, a, y, .757, .042, .018, .248, _GOLD, 1, .003)
            _rod(k, (a, y, .875), (x+t*.085, v+s*.036, 1.01), .013, _GOLD)
        _rod(k, (x-.085, v+s*.036, 1.01), (x+.085, v+s*.036, 1.01), .018, 'rubber')
    # 毛巾越过前沿，两道织带顺着折痕弯折。
    towel = [(17.705, .453, 17.686, .455), (17.71, .602, 17.69, .605),
             (17.726, .619, 17.708, .638), (18.11, .619, 18.11, .638)]
    _shell(k, 21.35, .37, towel, 'fabric', 1)
    trim = [(17.688, .46, 17.681, .461), (17.692, .604, 17.685, .606),
            (17.709, .636, 17.705, .643), (18.106, .636, 18.106, .643)]
    for dx in (-.12, .12):
        _shell(k, 21.35+dx, .03, trim, _CLAY, 2)
    _bottle(k, 21.72, 17.9, .619, _GOLD)
    _bottle(k, 21.88, 18.016, .619, 'steel')


def build(k):
    _goal(k)
    _stand(k)
    _kit(k)
    _rack(k)
