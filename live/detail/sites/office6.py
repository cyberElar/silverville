"""O06 · Market Street 退台塔楼。沿用原雨棚与檐口，只增设拉结、饰带和灯具。"""

from math import hypot as _hypot


def _prism(k, ring, delta, material, tier):
    """首截面朝挤出方向绕行，保留折边的平面法线。"""
    n = len(ring)
    vertices = ring + [tuple(a + b for a, b in zip(p, delta)) for p in ring]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(vertices, faces, material, tier=tier)


def _clevis(k, x, y, z, wall):
    # 销中心距墙或檐顶 134 mm。两种底板共用一副耳板，绕销轴转 90°。
    if wall:
        k.box(x, y + .118, z, .228, .032, .316, 'iron', bevel=.005, tier=0)
    else:
        k.box(x, y, z - .118, .228, .316, .032, 'iron', bevel=.005, tier=0)

    # u 平行于底板，v 朝向销轴。加宽根部，销端切角留出拉杆摆角。
    outline = ((-.102, -.102), (.102, -.102), (.065, .022),
               (.036, .057), (-.036, .057), (-.065, .022))
    for side in (-1, 1):
        xx = x + side*.045 - .012
        ring = [(xx, y - v, z + u) if wall else (xx, y + u, z + v)
                for u, v in outline]
        _prism(k, ring, (.024, 0, 0), 'zinc', 0)
        for offset in (-.124, .124):
            yy, zz = (y + .092, z + offset) if wall else (y + offset, z - .092)
            k.cyl(x + side*.078, yy, zz, .017, .020, 'steel', n=6,
                  axis='Y' if wall else 'Z', tier=2)

    k.cyl(x, y, z, .059, .066, 'steel', n=16, axis='X', tier=0)
    # 仅建两侧外露的销头与锁母，销身穿过实心耳板的部分省略。
    k.cyl(x - .066, y, z, .032, .018, 'brass', n=12, axis='X', tier=2)
    k.cyl(x + .068, y, z, .030, .022, 'brass', n=6, axis='X', tier=2)


def _stay(k, x, front, top):
    # 上锚在首层石横梁，檐端底座离前缘 54 mm，避开原包边。
    y, z = front - .134, top + .542
    end_y, end_z = front - 1.158, top + .134
    _clevis(k, x, y, z, True)
    _clevis(k, x, end_y, end_z, False)
    run, rise = end_y - y, end_z - z
    length = _hypot(run, rise)

    def along(s):
        return x, y + run*s/length, z + rise*s/length

    # 六角张紧套筒偏向墙侧，前后留扳手位。按外露长度分段，杆头伸入圆眼。
    a, b = .305, .513
    k.beam(along(.054), along(a - .026), .018, 'steel', n=12, tier=0)
    k.beam(along(a - .026), along(a), .028, 'brass', n=6, tier=0)
    k.beam(along(a), along(b), .035, 'iron', n=6, tier=0)
    k.beam(along(b), along(b + .026), .028, 'brass', n=6, tier=0)
    k.beam(along(b + .026), along(length - .054), .018, 'steel', n=12, tier=0)


def _frieze(k, y, z, half, axes):
    # 原檐口暖灰色面板作底。分跨压条在拉杆轴线处断开，露出连接片。
    stops = [-half + .086, *axes, half - .086]
    for x in stops:
        k.box(x, y - .023, z, .100, .046, .208, 'iron', bevel=.007, tier=1)
        for sign in (-1, 1):
            k.cyl(x, y - .053, z + sign*.068, .016, .014,
                  'steel', n=6, axis='Y', tier=2)

    # 沿用门楣三斜纹的斜率。折棱向街面凸出，低角度侧光下产生明暗交替。
    height = .124
    shift = height*.304/(4.86*.112)
    profile = ((-.047, 0), (-.047, -.024), (-.010, -.071),
               (.012, -.071), (.047, -.030), (.047, 0))
    for left, right in zip(stops, stops[1:]):
        span = right - left
        mid = (left + right)/2
        for sign in (-1, 1):
            k.box(mid, y - .018, z + sign*.076, span - .108, .036, .028,
                  'brass', bevel=.004, tier=0)
        groups = 3 if span > 2 else 1
        for j in range(groups):
            center = left + span*(j + .5)/groups
            for i in (-1, 0, 1):
                x = center + i*.168 - shift/2
                ring = [(x + u, y + v, z - height/2) for u, v in profile]
                _prism(k, ring, (shift, 0, height), 'brass' if i == 0 else 'iron', 1)


def _light(k, x, y, soffit):
    # 明装双段线灯，向下拆卸。窄边遮光裙与横格低于扩散罩，限制沿街眩光。
    k.box(x, y, soffit - .017, 2.220, .182, .034, 'iron', bevel=.005, tier=0)
    for side in (-1, 1):
        k.box(x, y + side*.081, soffit - .060, 2.220, .020, .052,
              'zinc', bevel=.003, tier=1)
        cx = x + side*.548
        k.box(cx, y, soffit - .048, .994, .114, .028, 'light', bevel=.004, tier=0)
        for i in range(-2, 3):
            k.box(cx + i*.183, y, soffit - .075, .016, .142, .022, 'iron', tier=2)

    # 两端端盖与中间接线盖各自锁在底盘上，螺钉均从下方可达。
    for dx, width in ((-1.079, .062), (0, .096), (1.079, .062)):
        k.box(x + dx, y, soffit - .055, width, .142, .042,
              'brass' if dx == 0 else 'iron', bevel=.004, tier=1)
        for side in (-1, 1):
            k.cyl(x + dx, y + side*.044, soffit - .081, .010, .010,
                  'steel', n=6, tier=2)


def build(k):
    lot = k.lot
    if (k.code != 'O06' or len(k.plan['lots']) != 926 or lot != k.plan['lots'][324]
            or lot['seed'] != 363965 or lot['type'] != 'tower' or lot['lod'] != 0):
        return

    # 对该种子离线重放 facades._building：recede，首层正面 11 开间，
    # 门居中，标志 X 在 [-.96, .83]。原檐底 3.93379，玻璃顶 3.82930。
    width = lot['w'] - 1.58
    front = 1.74 - lot['d']/2
    lobby = 4.86
    soffit = .16 + lobby*(.806 - .059/2)
    top = .16 + lobby*(.806 + .059/2)
    axes = [(i - 2.5)*width/11 for i in range(6)]
    for x in axes:
        _stay(k, x, front, top)
    _frieze(k, front - 1.35 - .075/2, .16 + lobby*.807, width*.51/2, axes)
    for left, right in zip(axes, axes[1:]):
        _light(k, (left + right)/2, front - .736, soffit)
