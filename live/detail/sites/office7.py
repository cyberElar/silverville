"""O07 · 西北转角的装配雨棚及屋面机房西侧检修百叶。"""


# 对 plan.lots[328] 重放 facades._building，逆转 lot.a 后采样。
# seed 356155 → slab，正面 8 跨、侧面 7 跨。首层玻璃顶 3.82930，
# 实墙到 5.02000。中央旧棚右端为 _JOIN，顶面和外包边分别为
# 4.22053 和距墙 1.38750。这里仅从该端向 +X 延伸，再转向 +Y。
_X, _Y = 10.47205, -8.06095
_JOIN = 5.3407455
_FRONT, _RETURN = 1.368, .718
_TOP, _FALL, _SOFFIT = 4.22053, .038, 4.116
_ROOF = 58.88103099834956
_PLANT_X, _PLANT_Y = 4.86950325, .54


def _section(k, point, start, end, profile, mat, tier):
    """沿墙挤出。截面按 (出挑, 高度) 逆时针，首端外法线指向负里程。"""
    n = len(profile)
    vertices = [point(u, v, z) for u in (start, end) for v, z in profile]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2*n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i+n, j+n, j))
    k.mesh(vertices, faces, mat, tier=tier)


def _bracket(k, point, box, side, u, depth, stayed):
    # 下锚板承托工字挑梁，外端接连续封边梁。螺帽分列于翼缘外侧。
    def plate(z, h):
        box(u, .022, z, .244, .048, h, 'iron', 1)
        for du in (-.092, .092):
            for dz in (-1, 1):
                k.cyl(*point(u+du, .055, z+dz*(h/2-.04)), .018, .022,
                      'steel', n=6, axis='X' if side else 'Y', tier=2)

    plate(3.986, .256)
    span = depth - .124
    for z in (3.967, 4.105):
        box(u, .044+span/2, z, .124, span, .024, 'zinc', 1)
    box(u, .044+span/2, 4.036, .024, span, .114, 'iron', 1)
    if not stayed:
        return

    # 吊杆两端均用双耳销接，屋面端的鞍座下表面跟随排水坡。
    plate(4.752, .304)
    out = depth - .184
    seat = _TOP - _FALL*out/depth
    lo, hi = out-.082, out+.082
    _section(k, point, u-.099, u+.099,
             ((lo, _TOP-_FALL*lo/depth-.002), (hi, _TOP-_FALL*hi/depth-.002),
              (hi, seat+.032), (lo, seat+.032)), 'iron', 1)
    for du in (-.047, .047):
        box(u+du, .113, 4.752, .022, .138, .118, 'steel', 1)
        box(u+du, out, seat+.096, .022, .101, .132, 'steel', 1)
    for v, z in ((.13, 4.752), (out, seat+.116)):
        k.cyl(*point(u, v, z), .025, .145, 'brass', n=12,
              axis='Y' if side else 'X', tier=1)
    a, b = point(u, .13, 4.752), point(u, out, seat+.116)

    def at(t):
        return tuple(x+(y-x)*t for x, y in zip(a, b))

    k.beam(a, at(.4), .017, 'steel', tier=1)
    k.beam(at(.4), at(.6), .032, 'brass', n=6, tier=1)
    k.beam(at(.6), b, .017, 'steel', tier=1)


def _run(k, side, stops):
    depth = _RETURN if side else _FRONT

    def point(u, v, z):
        return (_X+v, _Y+u, z) if side else (_X+u, _Y-v, z)

    def box(u, v, z, w, d, h, mat, tier):
        k.box(*point(u, v, z), d if side else w, w if side else d, h, mat, tier=tier)

    # 侧边梁回伸到角部，正面梁封住侧梁端头。下缘露出黄铜滴水条。
    start, end = stops[0], stops[-1]
    a, b = (-_FRONT+.0825, end-.004) if side else (start+.004, _RETURN-.0025)
    mid = (a+b)/2
    box(mid, depth-.042, 4.03, b-a, .081, .175, 'iron', 0)
    for offset, z, d, h, mat, tier in (
            (.0085, 4.064, .022, .233, 'copper', 0),
            (-.008, 3.937, .048, .016, 'brass', 1)):
        x0 = -_FRONT-offset+d/2 if side else start
        x1 = end if side else _RETURN+offset+d/2
        box((x0+x1)/2, depth+offset, z, x1-x0, d, h, mat, tier)
    # 上翻泛水与压条只沿墙走，转角外挑处另做双坡板。
    box((start+end)/2, .014, 4.279, end-start, .028, .124, 'zinc', 1)
    box((start+end)/2, .035, 4.336, end-start-.012, .02, .025, 'steel', 1)
    axes = [start+.16, *stops[1:-1], end-.18]
    for i, u in enumerate(axes):
        stayed = not side or i % 2 == 0
        _bracket(k, point, box, side, u, depth, stayed)
        if 0 < i < len(axes)-1:
            # 立缝压盖在鞍座两侧断开，保留拆卸空间。
            runs = ((.029, depth-.265), (depth-.103, depth-.017)) if stayed else (
                (.029, depth-.017),)
            for v0, v1 in runs:
                z0, z1 = (_TOP-_FALL*v/depth for v in (v0, v1))
                _section(k, point, u-.018, u+.018,
                         ((v0, z0-.002), (v1, z1-.002), (v1, z1+.024),
                          (v0, z0+.024)), 'steel', 1)

    for i, (left, right) in enumerate(zip(stops, stops[1:])):
        lo = left + (.005 if i else 0)
        hi = right - (.005 if right < end else 0)
        _section(k, point, lo, hi,
                 ((0, _SOFFIT), (depth, _SOFFIT), (depth, _TOP-_FALL), (0, _TOP)),
                 'zinc', 0)
        # 木质吸声底板按梁间净宽分盒，中央一条可单独拆换的线灯。
        u = (axes[i]+axes[i+1])/2
        width = axes[i+1]-axes[i]-.144
        strips = 3 if side else 7
        pitch = (depth-.164)/strips
        for j in range(strips):
            v = .066 + (j+.5)*pitch
            if j == strips//2:
                box(u, v, 4.09, width, pitch-.016, .056, 'iron', 1)
                box(u, v, 4.054, width-.134, .066, .019, 'light', 1)
                for sign in (-1, 1):
                    k.cyl(*point(u+sign*(width/2-.034), v, 4.057), .011, .012,
                          'steel', n=8, tier=2)
            else:
                box(u, v, 4.095, width, pitch-.017, .046, 'oak', 1)

    if side:
        box(end-.023, (depth-.0825)/2, 4.029, .046, depth-.0825, .177, 'iron', 1)
    else:
        # 旧棚与新棚之间的 12 mm 伸缩缝，用柔性嵌条和单边搭盖收口。
        box(_JOIN-_X+.006, .656, 4.036, .016, 1.306, .164, 'rubber', 1)
        box(_JOIN-_X+.003, .696, _TOP+.009, .105, 1.327, .022, 'steel', 1)
        _section(k, point, _JOIN-_X+.011, _JOIN-_X+.054,
                 ((.126, _TOP-.003-_FALL*.126/_FRONT),
                  (1.356, _TOP-.003-_FALL*1.356/_FRONT),
                  (1.356, _TOP+.001), (.126, _TOP+.001)), 'rubber', 2)


def _corner(k):
    # 矩形角板用内高外低的两块三角坡面汇水至外角，底面保持水平。
    xy = ((_X, _Y), (_X, _Y-_FRONT), (_X+_RETURN, _Y-_FRONT), (_X+_RETURN, _Y))
    verts = [(x, y, _SOFFIT) for x, y in xy]
    verts.extend((x, y, _TOP-(0 if i == 0 else _FALL)) for i, (x, y) in enumerate(xy))
    k.mesh(verts, [(3, 2, 1, 0), (4, 5, 6), (4, 6, 7), (0, 1, 5, 4),
                   (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'zinc', tier=0)
    k.bar((_X+.032, _Y-.061, _TOP+.007), (_X+_RETURN-.012, _Y-_FRONT+.023, _TOP-_FALL+.009),
          .052, .024, 'steel', tier=1)
    # 抱角座两翼分别锚在窗顶实墙上，斜梁端部藏入封边梁内。
    k.box(_X+.021, _Y-.049, 4.013, .104, .098, .209, 'iron', tier=0)
    k.box(_X+.049, _Y+.014, 4.013, .102, .028, .209, 'iron', tier=0)
    k.bar((_X+.041, _Y-.066, 4.044), (_X+_RETURN-.073, _Y-_FRONT+.073, 4.044),
          .102, .147, 'iron', tier=0)


def _plant(k):
    # _building 的机房宽 9.7390065、深 7.4656246。正面已有横片，
    # 另取 +X 整面中部，三扇均可向外开，下面留 320 mm 反坎净高。
    def point(u, v, z):
        return _PLANT_X+v, _PLANT_Y+u, _ROOF+z

    def box(u, v, z, w, d, h, mat, tier):
        k.box(*point(u, v, z), d, w, h, mat, tier=tier)

    for z in (.402, 2.638):
        box(0, .063, z, 5.94, .13, .164, 'iron', 0)
    # 共用边柱及压顶，外缘下折，雨水滴落在叶片前方。
    for i in range(4):
        u = (i-1.5)*1.92
        box(u, .08, 1.52, .113, .164, 2.072, 'zinc', 0)
        for z in (.4, 2.64):
            k.cyl(*point(u, .141, z), .023, .03, 'steel', axis='X', n=6, tier=2)
    _section(k, point, -2.97, 2.97, ((0, 2.718), (.148, 2.718), (.148, 2.761),
                                   (0, 2.779)), 'iron', 0)
    _section(k, point, -3, 3, ((0, 2.777), (.53, 2.712), (.53, 2.76),
                              (0, 2.825)), 'zinc', 0)
    box(0, .516, 2.691, 6, .032, .051, 'copper', 1)
    for u in (-1.92, 0, 1.92):
        for sign in (-1, 1):
            box(u+sign*.844, .26, 1.52, .088, .218, 2.264, 'iron', 0)
            box(u, .26, 1.52+sign*1.09, 1.6, .218, .084, 'steel', 0)
        for j in range(12):
            z = .513+j*.17
            _section(k, point, u-.802, u+.802,
                     ((.167, z+.107), (.354, z), (.354, z+.029), (.167, z+.136)),
                     'steel', 1)
            box(u, .347, z-.013, 1.604, .018, .038, 'zinc', 2)
        # 左边双合页跨过框柱间缝，右边为拉手与四分之一转锁。
        for z in (.77, 2.27):
            box(u-.955, .264, z, .076, .208, .122, 'zinc', 0)
            box(u-.902, .382, z, .169, .03, .109, 'steel', 0)
            k.cyl(*point(u-.902, .407, z), .028, .165, 'brass', n=12, tier=2)
        for z in (.98, 2.06):
            box(u+.916, .224, z, .061, .132, .066, 'iron', 2)
            k.cyl(*point(u+.844, .383, z), .029, .033, 'brass', axis='X', tier=2)
        for z in (1.338, 1.702):
            k.cyl(*point(u+.844, .424, z), .019, .113, 'steel', axis='X', tier=1)
        k.cyl(*point(u+.844, .48, 1.52), .019, .401, 'walnut', tier=1)


def build(k):
    lot = k.lot
    if k.code != 'O07' or lot != k.plan['lots'][328]:
        return
    if (lot['seed'], lot['type'], lot['lod'], lot['w'], lot['d'], lot['h']) != (
            356155, 'office', 0, 22.5241, 19.6019, 63.0078):
        return
    # 每扇首层窗分两格，首格截断在既有檐端。
    _run(k, False, [_JOIN+.012-_X, -3*_X/8, -2*_X/8, -_X/8, 0])
    _run(k, True, [i*17.2019/14 for i in range(7)])
    _corner(k)
    _plant(k)
