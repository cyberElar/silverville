"""旧城区独栋。局部 -Y 临街，所有标高含 _Lot.pt 的 160 mm。"""

from math import ceil as _ceil, cos as _cos, floor as _floor, sin as _sin, tau as _tau
from random import Random as _Random


_BASE = .16


def _house(lot):
    # 与 _Lot.house(False, gardens=False) 到首层门位为止的抽样顺序相同。
    rng = _Random(lot['seed'])
    w, d = lot['w'], lot['d']
    phase = _floor(lot['x'] / 53 + lot['y'] / 73)
    garage = w >= 9.6 and rng.random() < .55
    style = rng.choice(('ridge', 'ridge', 'hip', 'cross', 'cross', 'flat'))
    floors = 1 if rng.random() < .18 else 2
    sh = rng.uniform(2.88, 3.16)
    bw = w - 3.54 if garage else w * rng.uniform(.68, .80)
    bd = min(9.8, d * rng.uniform(.57, .66))
    cx = -1.01 if garage else rng.uniform(-.25, .25)
    cy = d * rng.uniform(-.035, .052)

    rng.randrange(6)  # plaster
    slate = style == 'flat' or phase % 3 != 0 or rng.random() < .35
    rng.randrange(5)  # slate 和 tile 各有五色
    if rng.random() < .47:
        rng.randrange(6)
    if rng.random() < .33:
        rng.randrange(5)
    door = cx + (rng.randrange(2) - .5) * bw / 2
    return cx, cy, bw, bd, sh, floors, style, slate, door


# 檐沟截面 (向外, 向上)。外唇低于靠墙边，堵塞时向外溢水。
_PROFILE = ((0, 0), (0, -.130), (.134, -.130), (.164, -.016),
            (.147, -.016), (.122, -.114), (.016, -.114), (.016, 0))


def _join(faces, a, b, split=()):
    for j in range(len(a)):
        p, q, r, s = a[j-1], a[j], b[j], b[j-1]
        if j in split:
            faces.extend(((p, q, r), (p, r, s)))
        else:
            faces.append((p, q, r, s))


def _outlet(vertices, faces, at, u, wall, z, left, right):
    # 直接延伸沟底开口的内外两圈。方斗收至 90 mm，双折弯绕回墙边。
    def ring(v, h, size, slope=0):
        r = size / 2
        start = len(vertices)
        vertices.extend(at(u + x, v + y, h - slope*y) for x, y in
                        ((-r, -r), (-r, r), (r, r), (r, -r)))
        return tuple(range(start, start + 4))

    lip = (left[1], left[2], right[2], right[1])
    throat = (left[5], left[6], right[6], right[5])
    a, b, c, d = ring(.067, z - .260, .058)
    inside = (b, a, d, c)
    _join(faces, throat, inside)
    faces.append(inside)
    miter = 2**.5 - 1  # tan(22.5°)，斜管净截面保持不变
    for v, h, slope in ((.067, z - .215, 0), (.067, z - .290, miter),
                        (wall + .080, z - .290 - (.067 - wall - .080), miter),
                        (wall + .080, _BASE + .13, 0)):
        lower = ring(v, h, .090, slope)
        _join(faces, lip, lower)
        lip = lower
    faces.append(lip)


def _strap(k, section, point, mat):
    # 顺时针折板截面，前后两条折线按相反次序配对，封口均为凸四边形。
    n = len(section)
    verts = [point(x, y, sign) for sign in (-1, 1) for x, y in section]
    faces = []
    _join(faces, range(n, 2*n), range(n))
    for j in range(n // 2 - 1):
        quad = (j, j+1, n-2-j, n-1-j)
        faces.extend((quad, tuple(i + n for i in reversed(quad))))
    k.mesh(verts, faces, mat, tier=1)


def _hanger(k, at, u, seat, roof, flat):
    # 托钩挂在原檐板背面，平屋面则端接混凝土封边。
    back = 0 if flat else -.060
    # 内跟抵住沟底，外趾留 1 mm 装配间隙。钩的两缘随排水坡分别取高。
    section = ((back, -.130 - back / 135), (.135, -.131), (.163, -.027),
               (.179, -.031), (.147, -.147), (back if flat else -.076, -.146))
    if not flat:
        section = ((back, 0),) + section + ((-.076, 0),)

    def point(v, h, sign):
        t = u + .021 * sign
        return at(t, v, seat(t) + h if h else roof)

    _strap(k, section, point, 'iron')


def _leader_fittings(k, at, u, wall, z, cross):
    def box(v, h, w, d, height, mat, tier):
        w, d = (d, w) if cross else (w, d)
        k.box(*at(u, wall + v, h), w, d, height, mat, tier=tier)

    # 方形地漏承口，避免散排到车位或入户路面。
    box(.088, _BASE + .065, .176, .166, .130, 'iron', 0)
    collar = ((-.061, .035), (-.061, .141), (.061, .141), (.061, .035),
              (.045, .035), (.045, .125), (-.045, .125), (-.045, .035))
    clamps = [_BASE + .57, z - .88]
    if z - _BASE > 4:
        clamps.insert(1, sum(clamps) / 2)
    for h in clamps:
        box(.0175, h, .158, .035, .069, 'iron', 1)
        _strap(k, collar, lambda x, y, s: at(u + x, wall + y, h + .018*s), 'steel')


def _drainage(k, cx, cy, bw, bd, roof, style, metal):
    hip, flat = style == 'hip', style == 'flat'
    a, b = bw / 2 + .24, bd / 2 + (.21 if flat else .25)
    top = roof + (.24 if flat else -.016)
    directions = ((0, -1), (-1, 0), (0, 1), (1, 0))
    if not hip:
        directions = directions[1::2] if style == 'cross' else directions[::2]
    vertices, faces = [], []
    first = previous = None
    for nx, ny in directions:
        # u 为沿檐坐标，v 从檐口向外。四坡顶在角点以 45° 共用截面。
        cross = bool(nx)
        span, offset = (b, a) if cross else (a, b)
        wall = -.24 if cross else (-.21 if flat else -.25)

        def at(u, v, z):
            return (cx + ny*u + nx*(offset + v), cy - nx*u + ny*(offset + v), z)

        # 原 roof 仅封了平行屋脊的两道檐板。四坡顶补齐左右两段。
        if hip and cross:
            k.box(*at(0, -.014, roof - .0675), .028, 2*span, .135, 'walnut', tier=0)

        # 前左、后右距墙角 190 mm；四坡顶两侧从高角顺坡汇往低角。
        outlet = None if hip and cross else (-span + .44 if cross else span - .43)

        def level(u):
            if outlet is None:
                return top - (a - .43) * (1 - u / span) / 400
            return top + (abs(u - outlet) - (span + abs(outlet))) / 400

        def seat(u):
            if outlet is None:
                return level(u)
            side = 1 if u > outlet else -1
            lip = outlet + side * .067
            edge = side * span
            return level(outlet) + (level(edge) - level(outlet)) * (u - lip) / (edge - lip)

        def section(u, end=0, cut=0):
            indices = tuple(range(len(vertices), len(vertices) + 8))
            for i, (v, h) in enumerate(_PROFILE):
                # 封头外片与内片错开 16 mm；斗口内圈单独收进 14 mm。
                du = end * (v if hip else (-.016 if i >= 4 else 0))
                du += cut * (.053 if i >= 4 else .067)
                vertices.append(at(u + du, v, level(u) + h))
            return indices

        start = previous if hip and previous else section(-span, -1)
        if first is None:
            first = start
        end = first if hip and (nx, ny) == directions[-1] else section(span, 1)
        if not hip:
            for loop, sign in ((start, -1), (end, 1)):
                for part in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 3, 4), (0, 4, 7)):
                    faces.append(tuple(loop[i] for i in part[::sign]))
        if outlet is None:
            _join(faces, start, end, split=(0, 2, 3, 4, 5, 6))
        else:
            left, right = section(outlet, cut=-1), section(outlet, cut=1)
            # 斜切端面与坡度相交时，沿厚度变化的面需要拆成三角形。
            split = (0, 2, 3, 4, 5, 6) if hip else (0, 4)
            _join(faces, start, left, split)
            _join(faces, right, end, split)
            for i in (0, 1, 3, 4, 5, 7):
                faces.append((left[i-1], left[i], right[i], right[i-1]))
            _outlet(vertices, faces, at, outlet, wall, level(outlet), left, right)
            _leader_fittings(k, at, outlet, wall, level(outlet), cross)
        previous = end
        bays = _ceil((2 * span - .34) / 1.05)
        for j in range(bays + 1):
            u = (2 * j / bays - 1) * (span - .17)
            _hanger(k, at, u, seat, roof, flat)
    k.mesh(vertices, faces, metal, tier=0)


def _entry(k, x, front, metal):
    # 原石阶宽 1.45 m，前缘离墙 .335 m；碎石路宽 1.23 m，高 .022 m。
    # 跨路石的两脚落在路肩；即使没有庭院铺装也不悬空。
    verts, faces = [], []
    for y, h in ((-.335, .074), (-.650, .037)):
        section = ((-.725, 0), (-.615, 0), (-.615, .022), (.615, .022),
                   (.615, 0), (.725, 0), (.725, h), (-.725, h))
        verts.extend((x + dx, front + y, _BASE + z) for dx, z in section)
    for quad in ((0, 1, 2, 7), (2, 3, 6, 7), (3, 4, 5, 6)):
        faces.extend((quad[::-1], tuple(i + 8 for i in quad)))
    _join(faces, range(8), range(8, 16))
    k.mesh(verts, faces, 'stone', tier=0)
    for distance in (.41, .49):
        h = _BASE + .074 - (distance - .335) * .037 / .315
        verts = [(x + dx, front - distance + dy, h + dy * .037 / .315 + dz)
                 for dx in (-.545, .545)
                 for dy, dz in ((-.014, 0), (.014, 0), (.014, .006), (-.014, .006))]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
        _join(faces, range(4), range(4, 8))
        k.mesh(verts, faces, 'rubber', tier=2)

    # 门右已有壁灯，左侧设低位遮光踏步灯，配带压圈的门铃。
    x -= .85
    k.box(x, front - .016, _BASE + .45, .210, .032, .155, 'iron', tier=1)
    k.box(x, front - .051, _BASE + .442, .166, .038, .074, 'light', tier=1)
    k.box(x, front - .065, _BASE + .493, .206, .066, .028, metal, tier=1)
    k.box(x, front - .084, _BASE + .462, .206, .026, .034, metal, tier=1)
    k.box(x, front - .012, _BASE + 1.19, .090, .024, .176, 'iron', tier=1)
    for r, dist, depth, mat in ((.032, .032, .016, metal), (.020, .046, .012, 'porcelain')):
        k.cyl(x, front - dist, _BASE + 1.19, r, depth, mat, n=12, axis='Y', tier=2)
    for h in (1.13, 1.25):
        k.cyl(x, front - .028, _BASE + h, .007, .008, 'steel', n=6, axis='Y', tier=2)


# 窗漆、五金、花箱、花色、椰棕垫包边。独立选色，不改变原户型随机序列。
_FINISHES = (
    ('#e1d9bf', 'brass', '#8b4936', '#f6b64b', '#68412e'),
    ('#8cafa2', 'steel', '#405e63', '#fff1c7', '#305754'),
    ('#b4c4d0', 'copper', '#824937', '#ffc5a4', '#3c4d62'),
    ('#c5b394', 'steel', '#506548', '#e8846f', '#6a4435'),
    ('#eee3c8', 'brass', '#31645e', '#e96a44', '#893d30'),
)
_CORNERS = ((-1, -1), (1, -1), (1, 1), (-1, 1))


def _door_trim(k, x, front, sh, finish):
    paint, hardware, _, _, binding = finish
    head = sh - .55
    # Gardens.door 已有两条 87 mm 门梃和拉手，外侧压线避开 ±.61 的雨棚托木。
    for sign in (-1, 1):
        k.box(x + sign*.666, front - .088, _BASE + (head + .09)/2,
              .039, .026, head - .11, paint, tier=1)
    k.box(x, front - .107, _BASE + head + .050, 1.387, .028, .047, paint, tier=1)

    # 上门芯板表面在 +.093 - .043/2。金属翻盖下露一道黑色毛刷。
    z = _BASE + 1.10
    k.box(x, front + .0605, z, .366, .022, .126, hardware, tier=1)
    k.box(x, front + .0445, z, .316, .010, .078, 'rubber', tier=2)
    k.box(x, front + .0315, z + .014, .298, .016, .046, hardware, tier=2)

    # 碎石路面比庭院高 22 mm，踏垫与过渡石之间留 65 mm 排水缝。
    y = front - .955
    k.box(x, y, _BASE + .031, .924, .48, .018, binding, tier=1)
    k.box(x, y, _BASE + .044, .842, .394, .008, 'oak', tier=2)
    for sign in (-1, 1):
        k.box(x + sign*.351, y, _BASE + .051, .026, .394, .006, binding, tier=2)


def _window(k, x, y, tangent, base, sh, width, bay, paint, street, fanlight):
    # 局部 u 沿 facade 的 start → end，v 从外墙向室内。原玻璃和偏心竖梃
    # 分别退进 120 / 67 mm；新窗套止于 58 mm，底边落在已有石台顶面。
    tx, ty = tangent
    low, high = base + .826, base + sh - .55
    mid = (high + low) / 2
    half, height = width / 2, (high - low) / 2
    rail = .070 if street else .054
    nose = -.043 if street else -.014

    def pt(u, v, z):
        return x + tx*u - ty*v, y + ty*u + tx*v, z

    def bar(u, v, z, w, d, h, mat, tier):
        k.box(*pt(u, v, z), *((w, d) if tx else (d, w)), h, mat, tier=tier)

    # 闭合斜接窗套；临街面另削出一道迎光斜边。
    profile = [(.058, 0), (nose, 0)]
    if street:
        profile.append((nose, rail - .018))
    profile.extend(((nose + (.018 if street else 0), rail), (.058, rail)))
    verts, faces = [], []
    for v, inset in profile:
        verts.extend(pt(s*(half-inset), v, mid + t*(height-inset)) for s, t in _CORNERS)
    for i in range(0, len(verts), 4):
        j = (i + 4) % len(verts)
        _join(faces, range(i, i+4), range(j, j+4))
    k.mesh(verts, faces, paint, tier=0 if street else 1)

    # 上亮窗横档跨过旧竖梃；两根细格条分别平分原有大小扇。
    transom = high - fanlight
    bar(0, .022, transom, width - 2*rail, .052, .052, paint, 1)
    if street:
        split = (.07 if bay else -.07) * width
        h = fanlight - rail - .026
        for sign in (-1, 1):
            u = (split + sign*(half - rail + .032)) / 2
            bar(u, .029, high - rail - h/2, .032, .038, h, paint, 2)
        # 原石台前缘突出 205 mm，铜锌滴水条压在立面，不加第二块石台。
        bar(0, -.215, base + .761, width + .158, .020, .041, 'zinc', 1)


def _rosette(k, x, y, z, radius, angle, flower, leaf):
    # 叶丛沿周边交替抬高叶尖，背面收至土面，花冠从叶心长出。
    def whorl(n, r, bottom, center, valley, peak, mat, tier):
        verts = [(x, y, bottom), (x, y, center)]
        faces = []
        for i in range(n):
            a = angle + _tau*i/n
            reach = r if i % 2 else r * .62
            verts.append((x + reach*_cos(a), y + reach*_sin(a), peak if i % 2 else valley))
            j, following = i + 2, 2 + (i+1) % n
            faces.extend(((0, following, j), (1, j, following)))
        k.mesh(verts, faces, mat, tier=tier)

    whorl(10, radius, z, z+.098, z+.046, z+.093, leaf, 1)
    if flower:
        whorl(8, .064, z+.098, z+.145, z+.134, z+.164, flower, 2)


def _planter(k, x, front, width, finish, seed):
    # 托架锚在窗台下的实墙上；盆口低于石台底 .732，叶丛和花冠靠外种。
    length = width * (.66 + .04 * (seed % 4))
    y, z = front - .243, _BASE + .424
    for sign in (-1, 1):
        u = x + sign * length * .33
        k.box(u, front - .184, z - .022, .064, .368, .044, 'iron', tier=1)
        # 斜撑两端分别切成贴墙的竖面和抵住托臂的水平面。
        brace = ((0, -.282), (0, -.236), (-.249, -.044), (-.306, -.044))
        verts = [(u + dx, front + dy, z + dz) for dx in (-.018, .018) for dy, dz in brace]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
        _join(faces, range(4), range(4, 8))
        k.mesh(verts, faces, 'iron', tier=2)

    # 收底花箱、外翻口沿和内凹种植面。箱底由两个悬臂承托。
    verts, faces = [], []
    for h, inset in ((0, .048), (.182, .018), (.182, 0), (.221, 0),
                     (.221, .032), (.202, .032)):
        verts.extend((x + a*(length/2-inset), y + b*(.183-inset), z+h)
                     for a, b in _CORNERS)
    for i in range(0, 20, 4):
        _join(faces, range(i, i+4), range(i+4, i+8))
    faces.extend(((3, 2, 1, 0), (20, 21, 22, 23)))
    k.mesh(verts, faces, finish[2], tier=1)
    k.box(x, y, z+.211, length-.064, .302, .018, '#4d3729', tier=1)
    count = 6 + seed % 2
    spacing = (length - .086) / count
    for i in range(count):
        u = x + (i - (count-1)/2)*spacing
        shade = ('#507343', '#73964b', '#406844')[(i+seed) % 3]
        flower = finish[3] if (seed + i) % 3 else None
        _rosette(k, u, y - .089 - .012*(i % 2), z+.220, min(.108, spacing*.47),
                 (seed % 17 + i)*1.35, flower, shade)


def build(k):
    cx, cy, bw, bd, sh, floors, style, slate, door = _house(k.lot)
    roof = _BASE + floors * sh
    metal = 'zinc' if slate else 'copper'
    _drainage(k, cx, cy, bw, bd, roof, style, metal)
    front = cy - bd / 2
    _entry(k, door, front, metal)
    seed = k.lot['seed']
    finish = _FINISHES[seed % len(_FINISHES)]
    _door_trim(k, door, front, sh, finish)
    fanlight = (.385, .455, .525)[seed % 3]
    entry_bay = int(door > cx)
    for floor in range(floors):
        base = _BASE + floor * sh
        for bay in (0, 1):
            dx = (bay - .5) * bw/2
            if floor or bay != entry_bay:
                _window(k, cx+dx, front, (1, 0), base, sh, bw*.34, bay, finish[0], True, fanlight)
                if not floor:
                    _planter(k, cx+dx, front, bw*.34, finish, seed)
            _window(k, cx-dx, cy+bd/2, (-1, 0), base, sh, bw*.295, bay, finish[0], False, fanlight)
            if not floor and k.lot.get('lod', 1):
                for side in (-1, 1):
                    _window(k, cx + side*bw/2, cy + side*(bay-.5)*bd/2, (0, side),
                            base, sh, bd*.21, bay, finish[0], False, fanlight)
