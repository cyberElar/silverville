"""M01 · Arch 街木作铺。尺寸取自原城区 lots[327] 的首层。"""

from math import cos, sin, tau


# 将 seed 345458 的 x/y/a 置零，离线重放 facades._building。退台在楼上，
# 首层四跨，玻璃 z=.49575..3.14225，双扇门的金属中梃 x=1.50064448..1.61800552。
_WALL = -6.59575
_BAY = 3.11865
_DOOR = _BAY / 2
_SOFFIT = 3.227175
_TOP = 3.460225


def _apron(k, x):
    """橱窗下的嵌板与扇形拼花。石窗台向街面放坡，前缘留滴水条。"""
    y = _WALL
    k.box(x, y-.034, .184, 2.796, .068, .078, 'stone', tier=0)
    k.box(x, y-.019, .336, 2.808, .038, .226, 'walnut', tier=0)
    for z in (.239, .433):
        k.box(x, y-.053, z, 2.808, .030, .032, 'oak', bevel=.004)
    for i in range(5):
        k.box(x+(i-2)*.69, y-.053, .336, .048, .030, .162, 'oak', bevel=.004)
    for i in range(4):
        mid = x+(i-1.5)*.69
        # 拼条两端都留暗缝，避开扇心的共边尖角。
        for j in range(7):
            a, b = (j+.055)*tau/14, (j+.945)*tau/14
            corners = [(mid+.270*r*cos(t), .268+.133*r*sin(t))
                       for r, t in ((.18, a), (1, a), (1, b), (.18, b))]
            verts = [(u, y-v, z) for v in (.054, .038) for u, z in corners]
            k.mesh(verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
                           (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)],
                   'oak' if j%2 else '#a25932', tier=2)
    section = [(y-.112, .449), (y, .449), (y, .488), (y-.112, .476)]
    verts = [(u, v, z) for u in (x-1.404, x+1.404) for v, z in section]
    k.mesh(verts, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                   (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'stone', tier=0)
    k.box(x, y-.097, .441, 2.792, .016, .016, 'brass')


def _jamb(k, x, width):
    y = _WALL
    k.box(x, y-.074, .263, width, .148, .236, 'stone', bevel=.009, tier=0)
    k.box(x, y-.067, .403, width-.012, .134, .044, 'brass', bevel=.005, tier=0)
    k.box(x, y-.044, 1.711, width-.036, .088, 2.572, 'walnut', tier=0)
    for side in (-1, 1):
        u = x+side*(width/2-.039)
        k.box(u, y-.104, 1.711, .036, .032, 2.572, 'oak', bevel=.006)
        for z in (.49, 1.47, 2.93):
            k.cyl(u, y-.124, z, .009, .008, 'brass', n=8, axis='Y', tier=2)
    for z, w, d, h, mat in ((3.017, .026, .121, .04, 'brass'),
                            (3.071, .014, .152, .068, 'oak'),
                            (3.122, 0, .174, .034, 'walnut')):
        k.box(x, y-d/2, z, width-w, d, h, mat, bevel=.005)


def _lantern(k, x):
    """带铜绿顶帽的六杆笼罩壁灯，检修螺母从下方拆卸。"""
    y = _WALL
    v = y-.269
    k.box(x, y-.103, 2.39, .134, .030, .444, 'iron', bevel=.005, tier=0)
    for z in (2.198, 2.582):
        k.cyl(x, y-.124, z, .012, .012, 'brass', n=6, axis='Y', tier=2)
    for z in (2.244, 2.536):
        k.box(x, y-.149, z, .048, .062, .032, 'brass', tier=0)
        k.cyl(x, v, z, .094, .036, 'iron', n=12, tier=0)
    k.cyl(x, v, 2.39, .068, .256, 'light', n=12, tier=0)
    for j in range(6):
        a = j*tau/6
        k.cyl(x+.080*cos(a), v+.080*sin(a), 2.39, .008, .256, 'brass', n=8)
    k.cyl(x, v, 2.59, .118, .072, 'patina', n=12, top=.046, tier=0)
    k.cyl(x, v, 2.638, .036, .024, 'brass', n=12)
    k.cyl(x, v, 2.201, .038, .050, 'brass', n=12, top=.084)
    k.cyl(x, v, 2.165, .019, .022, 'iron', n=6, tier=2)


def _entry(k):
    y = _WALL
    x = _DOOR
    # 15 mm 高门槛与建筑起点齐平，双扇下部木裙板之间留缝。
    k.box(x, y-.060, .1525, 2.808, .120, .015, 'brass', bevel=.003)
    for sign in (-1, 1):
        u = x+sign*.700
        k.box(u, y-.016, .325, 1.391, .032, .320, 'oak', tier=0)
        k.box(u, y-.041, .233, 1.359, .018, .114, 'brass', bevel=.003)
        for dx in (-.644, -.225, .225, .644):
            for z in (.193, .273):
                k.cyl(u+dx, y-.054, z, .007, .008, 'iron', n=8, axis='Y', tier=2)
    # 主扇拉手和从扇锁芯只占用原金属条各自的一半。
    u = x-.029
    for z in (.986, 1.494):
        k.cyl(u, y-.010, z, .026, .020, 'brass', axis='Y')
        k.cyl(u, y-.052, z, .013, .064, 'iron', axis='Y')
        k.cyl(u, y-.100, z, .020, .042, 'brass')
    k.cyl(u, y-.100, 1.24, .017, .466, 'walnut')
    k.cyl(x+.029, y-.011, 1.14, .023, .022, 'brass', axis='Y')
    k.cyl(x+.029, y-.026, 1.14, .014, .008, 'zinc', axis='Y', tier=2)
    k.box(x+.029, y-.033, 1.14, .006, .006, .018, 'iron', tier=2)
    k.box(0, y-.100, 1.205, .102, .024, .18, 'brass', bevel=.004)
    k.cyl(0, y-.120, 1.205, .032, .016, 'iron', axis='Y')
    k.cyl(0, y-.1355, 1.205, .022, .015, 'porcelain', axis='Y')
    for z in (1.14, 1.27):
        k.cyl(0, y-.116, z, .007, .008, 'iron', n=8, axis='Y', tier=2)


def _turn(k, x, y, z, profile, mat):
    """截面从足底外缘沿外壁翻过口沿回到内底，两个底面分开封口。"""
    n = 20
    circle = [(cos(i*tau/n), sin(i*tau/n)) for i in range(n)]
    vertices = [(x+r*c, y+r*s, z+h) for r, h in profile for c, s in circle]
    last = len(vertices)-n
    faces = [tuple(reversed(range(n))), tuple(range(last, last+n))]
    for start in range(0, last, n):
        for i in range(n):
            a, b = start+i, start+(i+1)%n
            faces.append((a, b, b+n, a+n))
    k.mesh(vertices, faces, mat)


def _gallery(k):
    # 靠左花箱的实墙宽 .3243396 m。层板出挑 .282 m，花箱从 .30 m 开始。
    x, y = -_BAY, _WALL
    k.box(x, y-.025, 1.62, .288, .050, 1.44, 'walnut', tier=0)
    for side in (-1, 1):
        u = x+side*.115
        for lo, hi in ((.900, 1.070), (1.108, 1.466), (1.504, 1.862), (1.900, 2.340)):
            k.box(u, y-.060, (lo+hi)/2, .028, .020, hi-lo, 'oak')
        for z in (.936, 1.58, 2.297):
            k.cyl(u, y-.075, z, .009, .010, 'brass', n=6, axis='Y', tier=2)
    pieces = (
        ('oak', ((.047, 0), (.047, .019), (.069, .033), (.094, .071),
                 (.100, .112), (.084, .112), (.078, .078), (.058, .049), (.040, .038))),
        ('#a65c37', ((.047, 0), (.047, .018), (.077, .054), (.084, .099),
                     (.074, .148), (.039, .193), (.031, .220), (.035, .246),
                     (.019, .246), (.015, .218), (.024, .186), (.058, .140),
                     (.068, .099), (.061, .062), (.034, .031))),
        ('oak', ((.069, 0), (.069, .016), (.033, .028), (.019, .051),
                 (.019, .090), (.040, .109), (.078, .122), (.094, .169),
                 (.078, .169), (.064, .135), (.029, .124))),
    )
    for i, (mat, profile) in enumerate(pieces):
        z = 1.108+i*.396
        k.box(x, y-.166, z-.019, .284, .232, .038, 'oak', bevel=.005, tier=0)
        for side in (-1, 1):
            u = x+side*.073
            k.box(u, y-.062, z-.113, .036, .024, .150, 'iron')
            k.box(u, y-.161, z-.048, .036, .174, .020, 'iron')
            k.beam((u, y-.072, z-.150), (u, y-.222, z-.054), .009, 'brass')
            k.cyl(u, y-.079, z-.173, .009, .010, 'brass', n=6, axis='Y', tier=2)
        k.box(x, y-.286, z-.019, .088, .008, .024, 'brass', tier=2)
        _turn(k, x, y-.166, z, profile, mat)
    k.box(x, y-.148, 2.359, .310, .296, .038, 'oak', bevel=.005, tier=0)
    k.cyl(x, y-.174, 2.329, .048, .022, 'iron')
    k.cyl(x, y-.174, 2.310, .034, .016, 'light')


def _stay(k, x):
    """避开三枚原店标，斜拉杆用双耳板和横销锚接墙体及雨棚顶。"""
    y = _WALL
    a = (x, y-.095, 3.962)
    b = (x, y-1.155, _TOP+.093)
    k.box(x, y-.018, a[2], .162, .036, .208, 'iron', bevel=.004)
    k.box(x, b[1], _TOP+.017, .164, .224, .034, 'iron', bevel=.004)
    for side in (-1, 1):
        u = x+side*.037
        k.box(u, y-.084, a[2], .018, .096, .092, 'zinc')
        k.box(u, b[1], _TOP+.083, .018, .098, .098, 'zinc')
        for v in (-.078, .078):
            k.cyl(u, y-.043, a[2]+v, .012, .014, 'brass', n=6, axis='Y', tier=2)
            k.cyl(u, b[1]+v, _TOP+.041, .012, .014, 'brass', n=6, tier=2)
        for _, py, pz in (a, b):
            k.cyl(x+side*.058, py, pz, .020, .014, 'brass', n=6, axis='X', tier=2)
    for _, py, pz in (a, b):
        k.cyl(x, py, pz, .015, .102, 'steel', axis='X')
    k.beam(a, b, .019, 'iron', n=12)


def _canopy(k):
    y = _WALL
    for x in (-3.98, -_DOOR, _DOOR, 3.98):
        _stay(k, x)
    # 西北向橱窗保留天光。原棚底到窗头仅 84.925 mm，灯位单独留空。
    for v in (.189, 1.207):
        k.box(0, y-v, _SOFFIT-.011, 9.16, .074, .022, 'iron')
    for i in range(-24, 25):
        x = .188*i
        if i%6:
            k.box(x, y-.676, _SOFFIT-.039, .090, 1.276, .034, 'oak', bevel=.004)
            for v in (.189, 1.207):
                k.cyl(x, y-v, _SOFFIT-.060, .009, .008, 'brass', n=8, tier=2)
        else:
            k.cyl(x, y-.712, _SOFFIT-.016, .089, .032, 'iron', tier=0)
            k.cyl(x, y-.712, _SOFFIT-.041, .095, .018, 'brass')
            k.cyl(x, y-.712, _SOFFIT-.058, .069, .016, 'light')
    k.box(0, y-1.349, _SOFFIT-.017, 9.222, .042, .034, 'copper', bevel=.004)


def build(k):
    lot = k.lot
    if (lot['seed'], lot['type'], lot['lod'], lot['w'], lot['d'], lot['h']) != (
            345458, 'shop', 0, 14.0546, 16.6715, 15.8228):
        raise ValueError('M01 地块已变更，请重新采样 facades._building')
    for mid in (-3*_DOOR, -_DOOR, 3*_DOOR):
        _apron(k, mid)
    for x in (-6.156, 6.156):
        _jamb(k, x, .148)
    for x in (0, _BAY):
        _jamb(k, x, .296)
        _lantern(k, x)
    _entry(k)
    _gallery(k)
    _canopy(k)
