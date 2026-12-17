"""O09 · 市场街办公塔，地块 332。局部 -Y 临街，单位为米。"""

# 用 plan.lots[332] 离线重放 facades._building，仅把 x、y、a 置零。
# seed 771632 → chisel，sign=-1，正面 9 跨、侧面 8 跨。首层以上是
# 18 段直线放样，二次收分只在楼板取样，不能在层间直接套用抛物线。
_W, _D = 22.3153, 20.3695
_FRONT = -9.64475
_BASE = 5.02
_RISE = (74.73248813574922 - _BASE) / 18
_TAPER = .15557107581155133
_BAY = _W / 9
_SOFFIT, _DECK = 3.93379, 4.22053
_FASCIA = _FRONT - 1.3875


def _prism(k, a, b, mat, tier):
    """平行截面的凸棱柱。镜像角按截面法向和拉伸方向确定绕序。"""
    x, y, z = a[0]
    u, v, w = (a[1][i] - a[0][i] for i in range(3))
    p, q, r = (a[2][i] - a[0][i] for i in range(3))
    dot = ((v*r - w*q) * (b[0][0] - x) + (w*p - u*r) * (b[0][1] - y)
           + (u*q - v*p) * (b[0][2] - z))
    if dot < 0:
        a, b = a[::-1], b[::-1]
    n = len(a)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j+n, i+n))
    k.mesh(a + b, faces, mat, tier=tier)


def _ring(side, floor):
    if floor < 0:
        return side * _W / 2, _FRONT, .16
    t = _TAPER * (floor / 18) ** 2
    return (_W * (side * .5 * (1 - t) - .35 * t),
            _FRONT + .66 * _D * t, _BASE + floor * _RISE)


def _corner(k, side, floor):
    x, y, z = _ring(side, floor)
    xx, yy, zz = _ring(side, floor + 1)
    h = zz - z

    def point(u, v, dz):
        return (x + (xx-x) * dz/h + side*u, y + (yy-y) * dz/h - v, z + dz)

    # 斜切角柱咬入不透明压框 52 mm。上部最窄一跨的半框仍有 65 mm。
    def upright(profile, lo, hi, mat, tier):
        _prism(k, [point(u, v, lo) for u, v in profile],
               [point(u, v, hi) for u, v in profile], mat, tier)

    upright([(-.052, 0), (0, -.052), (.108, -.052), (.108, .035),
             (.035, .108), (-.052, .108)], .006, h-.006, 'patina', 0)
    # 可卸压盖与底端短锁片，层间留伸缩缝。
    upright([(.044, .096), (.096, .044), (.115, .063), (.063, .115)],
            .103, h-.024, 'brass', 1)
    upright([(.037, .103), (.103, .037), (.126, .060), (.060, .126)],
            .017, .092, 'iron', 1)
    if floor < 6:
        k.beam(point(.091, .091, .054), point(.105, .105, .054),
               .016, 'steel', n=6, tier=2)

    if floor < 0 or floor % 3:
        return

    # 沿街面朝西偏南约 16°，出挑更深。遮阳板只占楼板上方 0.036–0.304 m，
    # 离玻璃下口 (0.12 * 层高) 留出检修空间。两翼在角柱处断开。
    scale = 1 - _TAPER * (floor / 18) ** 2
    for front, pitch, reach in ((True, _BAY, .56), (False, _D/8, .42)):
        def section(t, profile):
            return [point(-t, out, dz) if front else point(out, -t, dz)
                    for out, dz in profile]

        def extrude(lo, hi, profile, mat, tier):
            _prism(k, section(lo, profile), section(hi, profile), mat, tier)

        end = pitch * scale
        tip = .248 - reach * .10
        extrude(.145, end, [(-.003, .248), (reach, tip), (reach, tip+.032),
                            (reach-.058, tip+.058), (-.003, .304)], 'stone', 0)
        extrude(.158, end-.013, [(reach-.033, tip-.032), (reach-.011, tip-.032),
                                (reach-.011, tip+.003), (reach-.033, tip+.005)], 'brass', 1)
        for t in (.30, end-.135):
            arm = reach - .075
            extrude(t-.035, t+.035, [(-.004, .036), (arm, tip-.039),
                                     (arm, .25-.1*arm), (-.004, .25)], 'iron', 1)


def _stays(k):
    # 墙座避开原三折标志 (x=-.96…+.83)。拉杆两端销轴均沿 X。
    for sign in (-1, 1):
        for offset in (_BAY/2, 1.88*_BAY):
            x = sign * offset
            wall = (x, _FRONT-.099, 4.842)
            foot = (x, _FRONT-1.16, _DECK+.092)
            k.box(x, _FRONT-.015, 4.842, .234, .034, .226, 'iron', tier=0)
            k.box(x, _FRONT-.084, 4.842, .078, .108, .105, 'zinc', tier=0)
            k.box(x, foot[1], _DECK+.015, .226, .208, .034, 'iron', tier=0)
            k.box(x, foot[1], _DECK+.082, .078, .098, .104, 'zinc', tier=0)
            k.beam(wall, foot, .024, 'steel', n=12, tier=0)
            for a, b, c in (wall, foot):
                k.cyl(a, b, c, .031, .117, 'brass', n=12, axis='X', tier=1)
            for dx in (-.081, .081):
                for dz in (-.071, .071):
                    k.cyl(x+dx, _FRONT-.039, wall[2]+dz, .014, .016,
                          'steel', n=6, axis='Y', tier=2)
                k.cyl(x+dx, foot[1], _DECK+.039, .016, .016, 'steel', n=6, tier=2)


def _ceiling(k):
    # 原棚宽 11.380803，前包边内侧距墙 1.3125。灯具可从下方独立拆出。
    # 墙边留 204 mm 检修槽，让开门楣及传感器。
    y = _FRONT-.745
    for j in range(6):
        k.box((j-2.5)*2.24, y, _SOFFIT-.036, .058, 1.082, .076,
              'iron', tier=0)
    for j in range(-2, 3):
        x = j * 2.24
        for i in range(-5, 6):
            u = x + i*.198
            if abs(i) == 4:
                k.box(u, y, _SOFFIT-.025, .142, 1.082, .054,
                      'zinc', tier=0)
                k.box(u, y, _SOFFIT-.061, .086, .932, .021,
                      'light', tier=1)
            else:
                k.box(u, y, _SOFFIT-.029, .166, 1.082, .062,
                      'oak', bevel=.006, tier=1)
    # 前缘滴水条下挂后仍比首层玻璃顶高 44 mm。
    k.box(0, _FRONT-1.337, _SOFFIT-.029, 11.33, .024, .062, 'brass', tier=0)


def _address(k):
    """包边正中嵌 O09。三个八边形空心字均有独立内壁。"""
    def loop(x, z, w, h, cut, y):
        return [(x+u, y, z+v) for u, v in
                ((-w+cut, -h), (w-cut, -h), (w, -h+cut), (w, h-cut),
                 (w-cut, h), (-w+cut, h), (-w, h-cut), (-w, -h+cut))]

    for digit, (x, z, w, h) in enumerate(((-.206, 4.08202, .093, .099),
                                          (.021, 4.08202, .067, .099),
                                          (.189, 4.11902, .067, .062))):
        verts, faces = [], []
        for y in (_FASCIA-.024, _FASCIA+.002):
            verts.extend(loop(x, z, w, h, .032, y))
            verts.extend(loop(x, z, w-.024, h-.024, .018, y))
        for i in range(8):
            j = (i+1) % 8
            faces.extend(((i, j, j+8, i+8), (i+16, i+24, j+24, j+16),
                          (i+8, j+8, j+24, i+24)))
            if digit != 2 or i != 1:
                faces.append((i, i+16, j+16, j))
        if digit == 2:
            # 从右下斜边延长下钩，共用边线，不在字面叠第二层。
            for y in (_FASCIA-.024, _FASCIA+.002):
                verts.extend([(u, y, v) for u, v in
                              ((.232, 4.034), (.178, 3.995), (.192, 3.976), (.256, 4.022))])
            faces.extend(((2, 1, 32, 35), (32, 33, 34, 35),
                          (18, 39, 36, 17), (36, 39, 38, 37)))
            edge = (1, 32, 33, 34, 35, 2)
            back = (17, 36, 37, 38, 39, 18)
            for i in range(5):
                faces.append((edge[i], back[i], back[i+1], edge[i+1]))
        k.mesh(verts, faces, 'light', tier=1)


def _jambs(k):
    # 原门洞 x=±1.110806，石竖框宽 .257866。中竖框和两扇玻璃全部外露。
    for s in (-1, 1):
        x = s * _BAY/2
        k.box(x, _FRONT-.036, 2.038, .192, .076, 3.596, 'iron', tier=0)
        k.box(x, _FRONT-.048, .205, .224, .100, .094, 'zinc', tier=1)
        for dx in (-.073, .073):
            k.box(x+dx, _FRONT-.085, 2.043, .024, .026, 3.56, 'brass', tier=1)
        for z in (.326, 3.74):
            k.cyl(x, _FRONT-.082, z, .014, .019, 'steel', n=6, axis='Y', tier=2)
    k.box(0, _FRONT-.048, 3.873, _BAY+.192, .1, .078, 'iron', tier=0)
    k.box(0, _FRONT-.115, 3.873, .258, .038, .055, 'rubber', bevel=.006, tier=1)
    k.box(0, _FRONT-.141, 3.873, .162, .018, .027, 'glass', tier=2)
    # 靠右门禁读卡器，嵌在两条黄铜护边之间。
    x = _BAY/2
    k.box(x, _FRONT-.103, 1.15, .11, .062, .264, 'zinc', bevel=.009, tier=1)
    k.box(x, _FRONT-.142, 1.162, .09, .020, .189, 'rubber', tier=1)
    k.box(x, _FRONT-.160, 1.222, .061, .018, .016, 'light', tier=2)
    k.cyl(x, _FRONT-.160, 1.132, .027, .019, 'glass', axis='Y', tier=2)


def _landing(k):
    # city.py 的 plaza 顶为 .145。铺装在原地坪内埋根，完成面齐平楼脚 .160。
    # 两侧花箱内缘 |x|=4.100606，四周留出清扫缝。
    def tile(left, right, start, stop, mat, tier=0, top=.16, bottom=.124):
        k.box((left+right)/2, _FRONT-(start+stop)/2, (top+bottom)/2,
              right-left, stop-start, top-bottom, mat, tier=tier)

    for s in (-1, 1):
        tile(s*1.22-.017, s*1.22+.017, .003, 1.527, 'brass')
        for row in range(4):
            start = row * .3825
            # 半砖错缝，端头用半块，贴边不切出窄条。
            joints = [1.24, 1.85, 2.46, 3.07, 3.68]
            if row % 2:
                joints = [1.24, 1.545, 2.155, 2.765, 3.375, 3.68]
            for i, (left, right) in enumerate(zip(joints, joints[1:])):
                a, b = sorted((s*left, s*right))
                tile(a+.003, b-.003, start+.003, start+.3795,
                     'stone' if (i+row) % 3 else '#a39987')

    for i in range(4):
        x = (i-1.5) * .60
        tile(x-.297, x+.297, .003, .247, 'zinc')
        tile(x-.297, x+.297, 1.193, 1.387, 'stone')

    # 刮泥垫的黑色承垫与横向金属刮条，入门方向无突起。
    tile(-1.197, 1.197, .25, 1.19, 'rubber', top=.153)
    for j in range(20):
        t = .274 + j*.047
        tile(-1.187, 1.187, t-.009, t+.009, 'zinc', 1, bottom=.144)
    # 滴水条外侧接水，三段可起出的格栅之间留分缝。
    tile(-1.197, 1.197, 1.39, 1.527, 'iron', top=.15)
    for x in (-.8, 0, .8):
        for j in range(4):
            t = 1.405 + j*.035
            tile(x-.394, x+.394, t-.008, t+.008, 'steel', 1, bottom=.144)
        for dx in (-.349, .349):
            for t in (1.4225, 1.4575, 1.4925):
                tile(x+dx-.012, x+dx+.012, t-.009, t+.009, 'zinc', 2, .158, .148)

    # 外圈三块斜边石，端部 45° 拼角，落到原广场面。
    def ramp(inner, outer):
        def ring(edge, high):
            a, b = [(x, _FRONT-y) for x, y in edge]
            return [(*a, .122), (*b, .122), (*b, high), (*a, high)]
        _prism(k, ring(inner, .16), ring(outer, .145), 'concrete', 0)

    ramp([(-3.677, 1.53), (3.677, 1.53)], [(-3.827, 1.68), (3.827, 1.68)])
    for s in (-1, 1):
        ramp([(s*3.68, 0), (s*3.68, 1.527)], [(s*3.83, 0), (s*3.83, 1.677)])


def build(k):
    lot = k.lot
    if (k.code != 'O09' or lot['seed'] != 771632 or lot['type'] != 'tower'
            or (lot['w'], lot['d'], lot['h'], lot['lod']) != (23.8953, 22.7695, 78.5556, 0)):
        raise ValueError('O09 地块或包络已变更，请重新采样 facades._building')
    for side in (-1, 1):
        for floor in range(-1, 18):
            _corner(k, side, floor)
    _stays(k)
    _ceiling(k)
    _address(k)
    _jambs(k)
    _landing(k)
