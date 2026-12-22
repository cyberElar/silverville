"""E4 热电厂外装。industry 局部米制，南窗朝 -Y，检修廊沿 +X 端墙。"""

_BAYS = (9, 16.3, 23.6, 30.9)
_TEAL = "#246769"
_GOLD = "#e7a137"
_FLOOR = .53
_DECK = 5.63


def build(k):
    _envelope(k)
    for x in _BAYS:
        _shade(k, x)
    _entry(k)
    _gallery(k)
    _stairs(k)


def _section(k, lo, hi, profile, mat, tier=1, along_y=False):
    """将逆时针 YZ（纵向件为 XZ）凸截面沿轴挤出。"""
    n = len(profile)
    if along_y:
        vertices = [(x, y, z) for y in (lo, hi) for x, z in reversed(profile)]
    else:
        vertices = [(x, y, z) for x in (lo, hi) for y, z in profile]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, n+j, n+i))
    k.mesh(vertices, faces, mat, tier=tier)


def _envelope(k):
    # 原挑檐 32 × 13，底 10.27，顶 11.07。折边仅包外唇，保留白色檐带。
    for s in (-1, 1):
        y = 13.35 + s*6.53
        k.box(20, y, 11.025, 32.14, .08, .135, _TEAL, tier=0)
        k.box(20, y-s*.19, 11.09, 31.98, .30, .04, "zinc")
        k.box(20, y-s*.08, 10.223, 31.80, .075, .098, "iron")
        x = 20 + s*16.03
        k.box(x, 13.35, 11.025, .08, 12.98, .135, _TEAL, tier=0)
        k.box(x-s*.19, 13.35, 11.09, .30, 12.32, .04, "zinc")
        k.box(x-s*.08, 13.35, 10.223, .075, 12.80, .098, "iron")

    # 柱垛避开原窗和 x=6 的既有横向构件。背面两个圆形接头在 x=13、27。
    for side, piers in ((-1, (5.16, 12.65, 19.95, 27.25, 34.84)),
                        (1, (5.16, 9, 16.3, 23.6, 30.9, 34.84))):
        y = 13.35 + side*6
        for x in piers:
            k.box(x, y+side*.084, 5.655, .36, .18, 8.79, "red", tier=0)
            k.box(x, y+side*.118, 10.16, .53, .25, .22, "stone")
            k.box(x, y+side*.106, 1.178, .48, .225, .164, "stone")
            for dx in (-.135, .135):
                k.box(x+dx, y+side*.19, 5.655, .037, .036, 8.79, "copper")
        spans = ((4.5, 29.46), (32.34, 35.5)) if side < 0 else ((4.5, 35.5),)
        for left, right in spans:
            k.box((left+right)/2, y+side*.079, .813, right-left, .17, .566,
                  "concrete", tier=0)
    for x in (4.421, 35.579):
        k.box(x, 13.35, .813, .17, 12, .566, "concrete", tier=0)

    # 四个原屋面机罩正面加翻边和检修盖缝；上方圆盘、十字构件全部露出。
    for x in _BAYS:
        k.box(x, 10.152, 12.51, 5.24, .106, .106, _TEAL, tier=0)
        k.box(x, 10.165, 11.412, 5.18, .08, .15, "zinc")
        for dx in (-2.53, 0, 2.53):
            k.box(x+dx, 10.17, 11.972, .085, .07, .97, "steel")
            for z in (11.575, 12.37):
                k.cyl(x+dx, 10.125, z, .024, .024, "iron", n=6, axis="Y", tier=2)


def _shade(k, x):
    # 玻璃 x±2.85，z 4.26..8.94；原中梃前缘 y=6.955，上下各再伸 10 mm。
    for s in (-1, 1):
        k.box(x+s*2.91, 7.20, 6.6, .12, .31, 4.72, "porcelain", tier=0)
        k.box(x+s*2.88, 7.022, 6.6, .06, .05, 4.72, "iron")
    _section(k, x-3.01, x+3.01, [(6.91, 4.11), (7.36, 4.11),
                                  (7.36, 4.25), (6.91, 4.20)], "stone", 0)
    k.box(x, 6.948, 4.088, 5.94, .045, .045, "zinc")
    k.box(x, 7.213, 9.034, 6.02, .284, .148, "iron", tier=0)
    # 东南向遮阳翼。三只挑臂上承斜叶片，外沿由两端拉杆悬吊。
    for dx in (-2.88, 0, 2.88):
        u = x+dx
        k.box(u, 6.51, 9.036, .102, 1.125, .115, "steel")
        if dx:
            k.box(u, 7.31, 9.711, .21, .092, .794, "iron")
            k.beam((u, 7.26, 9.918), (u, 5.945, 9.115), .032, "steel")
            for z in (9.415, 10.007):
                k.cyl(u, 7.25, z, .036, .034, "brass", n=6, axis="Y", tier=2)
            k.cyl(u, 5.995, 9.051, .049, .144, "zinc", n=10, axis="X", tier=2)
    for j in range(5):
        y = 6.04 + .215*j
        _section(k, x-3.045, x+3.045, [(y, 9.093), (y+.178, 9.159),
                                        (y+.178, 9.193), (y, 9.127)], _TEAL, 0)
    k.box(x, 5.908, 9.058, 6.10, .086, .153, _TEAL, tier=0)
    k.box(x, 5.852, 9.091, 6.05, .028, .046, _GOLD)


def _entry(k):
    # 最右窗下的实墙；门槛与东侧楼梯同落在原混凝土地坪上。
    x = _BAYS[-1]
    for s in (-1, 1):
        k.box(x+s*1.365, 7.252, 1.966, .15, .21, 2.872, "stone", tier=0)
        u = x+s*.648
        k.box(u, 7.27, 1.972, 1.28, .172, 2.828, _TEAL, tier=0)
        k.box(u, 7.156, .786, 1.242, .057, .423, "zinc")
        k.box(u, 7.154, 2.543, .738, .065, .91, "iron")
        k.box(u, 7.113, 2.543, .647, .021, .82, "glass")
        for z in (1.36, 1.83):
            k.cyl(x+s*.161, 7.124, z, .026, .127, "steel", axis="Y", tier=2)
        k.cyl(x+s*.161, 7.064, 1.595, .023, .56, "steel", tier=2)
        for z in (.89, 1.95, 3.05):
            k.cyl(x+s*1.29, 7.14, z, .034, .166, "iron", n=10, tier=2)
        k.bar((x+s*1.372, 7.19, 3.05), (x+s*1.372, 6.26, 3.567),
              .064, .076, "iron")
    k.box(x, 7.241, 3.48, 2.88, .23, .158, "stone")
    k.box(x, 6.693, 3.627, 3.38, 1.33, .144, _TEAL, tier=0)
    k.box(x, 6.009, 3.63, 3.38, .04, .093, _GOLD)
    k.box(x, 6.607, 3.518, 1.105, .194, .08, "iron")
    k.box(x, 6.607, 3.459, 1.014, .131, .041, "light")
    # 独立金属字，朝 -Y 阅读。
    k.box(28.46, 7.308, 2.605, 1.33, .106, 1.104, "iron", bevel=.016)
    k.box(27.991, 7.23, 2.605, .079, .053, .754, "porcelain")
    for z in (2.268, 2.605, 2.942):
        k.box(28.218, 7.23, z, .375, .053, .08, "porcelain")
    k.box(28.855, 7.23, 2.605, .08, .053, .754, _GOLD)
    k.box(28.648, 7.23, 2.555, .334, .053, .08, _GOLD)
    k.box(28.521, 7.23, 2.789, .08, .053, .388, _GOLD)
    k.box(28.951, 7.23, 2.555, .112, .053, .08, _GOLD)


def _gallery(k):
    # 东端山墙 x=35.50；三组外遮雨百叶，离平台边保留 1.10 m 以上。
    for y in (10.15, 13.35, 16.55):
        k.box(35.54, y, 7.94, .092, 2.76, 3.20, "iron", tier=0)
        for s in (-1, 1):
            u = y+s*1.412
            k.box(35.681, u, 7.94, .374, .08, 3.2, _TEAL, tier=0)
            for z in (6.53, 7.94, 9.35):
                k.cyl(35.88, u, z, .025, .026, "steel", n=6, axis="X", tier=2)
        for z in (6.29, 9.59):
            k.box(35.702, y, z, .42, 2.94, .1, "steel", tier=0)
        for j in range(13):
            z = 6.40 + j*.242
            _section(k, y-1.372, y+1.372, [(35.59, z+.127), (35.854, z),
                                             (35.854, z+.045), (35.59, z+.172)],
                     "zinc", along_y=True)
        k.box(35.606, y, 7.94, .042, .052, 3.2, "steel")

    # 悬挑梁下设三角斜撑，最后两跨与楼梯顶平台共用横梁。
    supports = (8.12, 10.32, 12.52, 14.72, 16.96, 18.58)
    for y in supports:
        end = 38.59 if y >= 16.96 else 37.06
        k.box((35.58+end)/2, y, 5.46, end-35.58, .14, .18, "iron", tier=0)
        k.box(35.537, y, 4.826, .086, .286, 1.45, "zinc")
        k.bar((35.566, y, 4.282), (36.868, y, 5.402), .102, .117, "iron", tier=0)
        for z in (4.21, 5.44):
            for dy in (-.108, .108):
                k.cyl(35.594, y+dy, z, .023, .034, "steel", n=6, axis="X", tier=2)
    for i in range(6):
        k.box(35.67+.25*i, 13.35, 5.59, .242, 10.62, .08, "zinc", tier=0)
    k.box(37.82, 17.765, 5.59, 1.54, 1.79, .08, "zinc", tier=0)
    k.box(37.041, 12.425, 5.71, .03, 8.77, .16, _TEAL)
    for y in supports[:4] + (16.80,):
        _post(k, 36.99, y, _DECK)
    for x in (35.65, 37.07, 38.54):
        _post(k, x, 18.58, _DECK)
    _post(k, 35.65, 8.12, _DECK)
    for a, b in (((35.65, 8.12), (36.99, 8.12)), ((36.99, 8.12), (36.99, 16.80)),
                 ((36.99, 16.80), (37.24, 16.87)), ((38.54, 16.87), (38.54, 18.58)),
                 ((38.54, 18.58), (35.65, 18.58))):
        _rails(k, (*a, _DECK), (*b, _DECK))


def _post(k, x, y, z):
    k.cyl(x, y, z+.542, .032, 1.084, "iron", n=10)
    k.cyl(x, y, z+.026, .062, .055, "steel", n=10, tier=2)


def _rails(k, a, b):
    for h, r, mat in ((.55, .022, "steel"), (1.08, .033, _GOLD)):
        k.beam((*a[:2], a[2]+h), (*b[:2], b[2]+h), r, mat, n=10)


def _stairs(k):
    # 两跑各 15 级，踢面 170 mm，踏面 270 mm，平台代替每跑末级。
    mid = _FLOOR+15*.17
    k.box(37.89, 12.415, mid-.04, 1.4, 1.35, .08, "zinc", tier=0)
    for x in (37.24, 38.54):
        k.box(x, 12.415, mid-.18, .10, 1.35, .20, "iron")
        _rails(k, (x, 11.74, mid), (x, 13.09, mid+.17))
    for y, top in ((12.415, mid-.28), (16.96, _DECK-.26), (18.58, _DECK-.26)):
        # 上层靠墙侧由原悬挑梁托住，外沿单独落柱。
        for x in ((37.24, 38.54) if y == 12.415 else (38.49,)):
            k.box(x, y, (_FLOOR+top)/2, .147, .147, top-_FLOOR, "iron", tier=0)
            k.box(x, y, .568, .326, .326, .076, "zinc")
            for dx in (-.117, .117):
                for dy in (-.117, .117):
                    k.cyl(x+dx, y+dy, .619, .021, .032, "steel", n=6, tier=2)
            if y == 12.415:
                for sign in (-1, 1):
                    k.bar((x, y, top-.62), (x, y+sign*.54, top),
                          .086, .086, "steel")
            else:
                k.bar((x, y, top-.81), (x-.79, y, top), .088, .088, "steel")
    for start, base in ((7.96, _FLOOR), (13.09, mid)):
        end = start+14*.27
        for x in (37.24, 38.54):
            k.box(x, start-.055, base+.069, .10, .11, .138, "zinc")
            k.cyl(x, start-.075, base+.151, .022, .028, "steel", n=6, tier=2)
            _section(k, x-.05, x+.05, [(start, base), (start+.162, base), (end, base+2.278),
                                        (end, base+2.55), (start, base+.17)], "iron", 0)
            for i in (0, 5, 10, 14):
                _post(k, x, start+i*.27, base+(i+1)*.17)
            _rails(k, (x, start, base+.17), (x, end, base+2.55))
        for i in range(14):
            y, z = start+i*.27, base+(i+1)*.17
            k.box(37.89, y+.139, z-.035, 1.20, .252, .07, "steel", tier=0)
            k.box(37.89, y+.035, z+.009, 1.18, .046, .018, _GOLD, tier=2)
