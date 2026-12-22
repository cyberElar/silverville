"""O13 · 折面办公塔的遮阳翼、入口石座与屋顶排风机。单位为米。"""

from math import hypot as _hypot


# plan.lots[353]，仅将 x、y、a 置零，重放 facades._building。
# seed 136513 → fold, sign -1。首层轮廓、收分和屋面来自同一次采样。
_W, _D = 31.911, 22.4537
_CY = .54
_FRONT = -10.68685
_LEFT = -4.952909327648152
_FOLD = -2.94504090032319
_BASE, _EAVE = 5.02, 54.971064509268544
_TAPER = .18108536870388925
_RISE = (_EAVE - _BASE) / 14
_BAY = (_W / 2 - _LEFT) / 5
_ENTRY = _LEFT + 2.5 * _BAY


def _solid(k, low, high, mat, tier, middle=None):
    """从推进方向的正端看，各截面顶点均按逆时针排列。"""
    n = len(low)
    vertices = low + (middle or []) + high
    last = len(vertices) - n
    faces = [tuple(reversed(range(n))), tuple(range(last, last+n))]
    for offset in range(0, last, n):
        for i in range(n):
            a, b = offset+i, offset+(i+1) % n
            faces.append((a, b, b+n, a+n))
    k.mesh(vertices, faces, mat, tier=tier)


def _node(x, y, floor):
    # 每一层的幕墙是直纹面，二次收分仅应用于整层节点。
    inset = _TAPER * (floor / 14) ** 2
    return (x - (x + .35*_W)*inset,
            y - (y - _CY - .16*_D)*inset,
            _BASE + floor*_RISE)


def _fins(k, start, end, bays, first, reach):
    dx, dy = end[0]-start[0], end[1]-start[1]
    length = _hypot(dx, dy)
    tx, ty = dx / length, dy / length

    def section(p, profile):
        # u 沿墙，v 向外。截面在 (u,v) 平面内取顺时针。
        x, y, z = p
        return [(x + tx*u + ty*v, y + ty*u - tx*v, z) for u, v in profile]

    # 翼根咬入实框 4 mm，外端缩颈，另扣一条折边金属护条。
    web = [(-.065, -.004), (-.032, reach-.044),
           (.032, reach-.044), (.065, -.004)]
    nose = [(-.046, reach-.047), (-.046, reach-.022), (-.024, reach),
            (.024, reach), (.046, reach-.022), (.046, reach-.047)]
    shoe = [(-.096, -.008), (-.096, .08), (-.067, reach-.07),
            (.067, reach-.07), (.096, .08), (.096, -.008)]
    for j in range(1, bays):
        x, y = start[0]+dx*j/bays, start[1]+dy*j/bays
        nodes = [_node(x, y, i) for i in range(first, 15)]
        for a, b in zip(nodes, nodes[1:]):
            v = [(q-p)*.079/_RISE for p, q in zip(a, b)]
            low = tuple(p+t for p, t in zip(a, v))
            high = tuple(q-t for q, t in zip(b, v))
            _solid(k, section(low, web), section(high, web), 'zinc', 0)
            _solid(k, section(low, nose), section(high, nose), 'brass', 1)

        # 两侧半座分别随上下幕墙倾斜，合成一个折线节点。首层横楣
        # 和屋檐封板处收直，西翼下端按第 4 层幕墙延伸。
        for i, p in enumerate(nodes):
            ends = []
            for s in (-1, 1):
                q = _node(x, y, min(14, max(0, first+i+s)))
                center = (p[0]+(q[0]-p[0])*.08/_RISE,
                          p[1]+(q[1]-p[1])*.08/_RISE, p[2]+s*.08)
                ends.append(section(center, shoe))
            _solid(k, ends[0], ends[1], 'iron', 0, middle=section(p, shoe))
            if i < 2:
                for u in (-.036, .036):
                    a, b = section(p, [(u, reach-.076), (u, reach-.052)])
                    k.beam(a, b, .013, 'steel', n=6, tier=2)


def _lobby(k):
    # 原雨棚顶、底和外沿分别为 4.22053、3.93379、-12.05685。
    # 门洞占中间整格。两边踢脚石分块，压顶留出排水滴边。
    for j in (0, 1, 3, 4):
        x = _LEFT + (j+.5)*_BAY
        for side in (-1, 1):
            cx = x + side*_BAY/4
            k.box(cx, _FRONT-.052, .33, _BAY/2-.016, .112, .34,
                  'stone', bevel=.012, tier=0)
            k.box(cx, _FRONT-.071, .529, _BAY/2-.016, .15, .058,
                  'zinc', bevel=.008, tier=1)
            k.box(cx, _FRONT-.13, .486, _BAY/2-.04, .02, .028, 'iron', tier=2)

    for j in range(1, 5):
        x = _LEFT + j*_BAY
        k.box(x, _FRONT-.055, 2.245, .31, .12, 3.35, 'stone', bevel=.016, tier=0)
        for u in (-.094, 0, .094):
            k.box(x+u, _FRONT-.134, 2.228, .038, .048, 3.20,
                  'brass', bevel=.006, tier=1)
        k.box(x, _FRONT-.091, 3.88, .355, .19, .114, 'iron', bevel=.01)
        k.box(x, _FRONT-.088, .593, .35, .185, .076, 'iron', bevel=.01)

        # 斜拉杆从楼板下缘锚板接到原雨棚的外梁，横销贯穿双耳。
        k.box(x, _FRONT-.025, 4.718, .268, .058, .39, 'iron', bevel=.01)
        k.box(x, _FRONT-1.19, 4.244, .25, .24, .05, 'iron', bevel=.008)
        a, b = (x, _FRONT-.144, 4.718), (x, _FRONT-1.19, 4.357)
        k.beam(a, b, .032, 'steel', n=10)
        for s in (-1, 1):
            k.box(x+s*.057, _FRONT-.124, a[2], .038, .156, .127, 'zinc', bevel=.007)
            k.box(x+s*.057, b[1], 4.34, .038, .13, .155, 'zinc', bevel=.007)
            for dz in (-.139, .139):
                k.cyl(x+s*.088, _FRONT-.063, a[2]+dz, .018, .021,
                      'steel', axis='Y', n=6, tier=2)
        for _, y, z in (a, b):
            k.cyl(x, y, z, .024, .192, 'brass', axis='X', n=10, tier=1)

    k.box(_ENTRY, _FRONT-1.385, 3.979, 16.27461, .038, .125,
          'iron', bevel=.006, tier=0)
    k.box(_ENTRY, _FRONT-1.411, 3.948, 16.25, .019, .03, 'brass', tier=1)
    for j in range(-2, 3):
        x = _ENTRY + j*3.12
        k.box(x, _FRONT-.849, 3.905, 2.78, .144, .06, 'iron', bevel=.01)
        k.box(x, _FRONT-.849, 3.866, 2.64, .079, .022, 'light', tier=2)


def _exhaust(k, y):
    # 屋面六边形东缘两点被 max(..., .12*roof_depth) 抬高，非共面。
    # 贯屋面风井下沿按未抬高的下界裁切，水平法兰在所有剖分之上。
    x = -9.7
    z = 58.08
    left, right = -15.088707719893527, 11.043677079396662
    slope = (58.401-_EAVE)/(right-left)
    corners = [(x+u, y+v) for u, v in ((-.86,-.68), (.86,-.68), (.86,.68), (-.86,.68))]
    low = [(u, v, 58.401-(u-left)*slope-.035) for u, v in corners]
    _solid(k, low, [(u, v, z) for u, v in corners], 'iron', 0)
    k.box(x, y, z+.035, 1.84, 1.48, .07, 'zinc', bevel=.012, tier=0)
    k.box(x, y, z+.116, 1.55, 1.16, .092, 'rubber', tier=0)
    k.box(x, y, z+.525, 1.68, 1.25, .726, 'iron', tier=0)

    # 前后防雨百叶嵌在两侧立柱内，叶片外低内高。双坡帽盖向两侧泄水。
    for s in (-1, 1):
        k.box(x+s*.807, y, z+.525, .079, 1.53, .726, 'steel', tier=1)
        for i in range(6):
            h = z+.245+.108*i
            profile = [(y+s*.622, h), (y+s*.759, h-.057),
                       (y+s*.759, h-.032), (y+s*.622, h+.025)]
            if s < 0:
                profile.reverse()
            _solid(k, [(x-.77, v, w) for v, w in profile],
                   [(x+.77, v, w) for v, w in profile], 'zinc', 1)
        for u in (-.735, .735):
            k.cyl(x+u, y+s*.675, z+.083, .022, .026, 'steel', n=6, tier=2)
    cover = [(y-.83, z+.887), (y+.83, z+.887), (y+.83, z+.932),
             (y, z+1.04), (y-.83, z+.932)]
    _solid(k, [(x-.924, v, w) for v, w in cover],
           [(x+.924, v, w) for v, w in cover], 'steel', 0)

    # 东侧留空作检修面，带铰链、压紧锁与本地隔离开关。
    k.box(x+.865, y, z+.521, .044, .98, .578, 'zinc', bevel=.007)
    for s in (-1, 1):
        k.cyl(x+.891, y-.468, z+.52+s*.181, .022, .111, 'steel', n=10, tier=2)
        k.cyl(x+.896, y+.411, z+.52+s*.181, .024, .022, 'iron', n=6, axis='X', tier=2)
    k.box(x+.951, y+.165, z+.545, .134, .215, .261, 'porcelain', bevel=.012)
    k.cyl(x+1.036, y+.165, z+.545, .06, .038, 'red', axis='X', tier=2)
    k.box(x+1.064, y+.165, z+.545, .021, .028, .093, 'iron', tier=2)


def build(k):
    if k.code != 'O13' or k.lot != k.plan['lots'][353]:
        return
    if tuple(k.lot[a] for a in ('seed', 'type', 'lod', 'w', 'd', 'h')) != (
            136513, 'tower', 1, 33.491, 24.8537, 58.401):
        raise ValueError('O13 地块包络改变，需重新采样 facades._building')
    _fins(k, (_LEFT, _FRONT), (_W/2, _FRONT), 5, 0, .30)
    _fins(k, (-_W/2, _FOLD), (_LEFT, _FRONT), 3, 0, .43)
    # 西向低角度日晒加深挑翼。第 4 层亮窗分割改变了西面第二条实框，
    # 整对西翼在其上方楼板起步，避开该处玻璃。
    _fins(k, (-_W/2, _CY+_D/2), (-_W/2, _FOLD), 3, 4, .51)
    _lobby(k)
    for y in (1.2, 4.8):
        _exhaust(k, y)
