"""旧城区 block 的机房排风帽和入口遮阳构件，地块局部坐标，单位米。"""

from math import ceil as _ceil, cos as _cos
from random import Random as _Random


def _envelope(lot):
    # 同步 facades._building 的 block 分支。choice 按色板长度取样，
    # 即便不使用颜色，也不能用 random() 跳过这几步。
    rng = _Random(lot['seed'])
    old = rng.random() < .47
    for size in (6 if old else 7, 8, 7, 4, 6, 4):
        rng.choice(range(size))
    mode = rng.choice(('slab', 'recede', 'court'))
    rng.choice(range(7))  # trim
    far = lot['lod'] == 2
    front = .55 if far else 1.74
    w = lot['w'] - (.54 if far else 1.58)
    d = lot['d'] - front - .66
    cy = (front - .66) * .5
    h = lot['h']
    roof_z = h - min((h - .16) * .12, rng.uniform(.83, 2.4))
    lobby = min(roof_z - .16, 3.95)
    n = max(0, round((roof_z - .16 - lobby) / rng.uniform(3.4, 4.02)))
    if not n:
        lobby = roof_z - .16
    rng.uniform(.085, .208)
    rng.uniform(.07, .22)
    rng.uniform(.092, .175)
    sign = rng.choice((-1, 1))

    # 这批 block 的面数预算均可保留至少一层上部楼层（若 n > 0）。
    # profile(1) 只作用于屋面；court 即使在 lod 2 也要缩短机房。
    inset = .145 + .165 if mode == 'recede' and n else 0.
    tx = inset * w * .35 * sign
    ty = cy + inset * d * .16
    rw, rd = w * (1 - inset), d * (1 - inset)
    if mode == 'court':
        ty -= rd * .113
        rd *= .75
    return w, cy - d * .5, lobby, (tx, ty, rw * .465, rd * .434), old


def _prism(k, x, width, section, mat, tier):
    """沿街挤出，截面在 YZ 平面逆时针排列。"""
    vertices = [(u, y, z) for u in (x - width / 2, x + width / 2) for y, z in section]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
    for i in range(4):
        j = (i + 1) % 4
        faces.append((i, j, j + 4, i + 4))
    k.mesh(vertices, faces, mat, tier=tier)


def _shade(k, w, wall, lobby, finish):
    # lod 2 首层只有一跨。短悬挑从门上实墙出挑，留在 550 mm 退距内。
    # 当地 -Y 朝南时加深挑檐；底面同坡的三角肋把荷载传回通长背板。
    span = w * .28
    reach = .38 + .11 * max(0., _cos(k.lot['a']))
    z = .16 + lobby * .844
    back, nose = wall - .04, wall - reach
    tip = z - (back - nose) / 12
    k.box(0, wall - .02, z - .06, span, .04, .31, 'iron', tier=0)
    _prism(k, 0, span, [(nose, tip), (back, z), (back, z + .055),
                         (nose, tip + .055)], finish, 0)
    k.box(0, nose - .012, tip - .005, span, .024, .11, finish, tier=1)
    count = _ceil((span - .4) / 2) + 1
    for i in range(count):
        x = (i / (count - 1) - .5) * (span - .4)
        end = nose + .045
        low = tip + .045 / 12
        _prism(k, x, .045, [(end, low - .035), (back, z - .166),
                            (back, z), (end, low)], 'iron', 1)
        for side in (-1, 1):
            k.cyl(x + side * .065, back - .009, z - .112, .018, .018,
                  'steel', n=6, axis='Y', tier=2)


def _stays(k, w, wall, lobby, finish):
    # 原雨棚上表面为 .806 + .059/2，偶数根斜拉杆让开中央三折标记。
    span = .74 * w
    z = .16 + lobby * .8355
    count = 4 if span < 14 else 6
    for i in range(count):
        x = span * ((i + .5) / count - .5)
        y = wall - 1.18
        k.box(x, y, z + .05, .105, .15, .1, 'iron', tier=1)
        k.box(x, wall - .04, z + .4, .145, .08, .232, finish, tier=1)
        k.beam((x, y, z + .065), (x, wall - .055, z + .4), .023, 'steel', tier=1)
        for dz in (.33, .47):
            k.cyl(x, wall - .09, z + dz, .019, .02, 'steel', n=6, axis='Y', tier=2)


def _vent(k, room, old, rng):
    # H 是顶层机房的盖板标高，周围较低屋面已有机组、百叶和绿篱。
    # 偏置底座，另一侧保留检修面。所有高度自同一块泛水基座上沿起算。
    cx, cy, width, depth = room
    x = cx + width * rng.choice((-.19, -.105, .105, .19))
    y = cy + depth * rng.uniform(-.11, .11)
    s = min(width * .21, depth * .32, 1.55)
    z = k.lot['h'] + .13
    cap = rng.choice(('copper', 'patina', 'zinc') if old else ('steel', 'zinc', 'iron'))
    k.box(x, y, z - .065, 1.25*s, s, .13, 'zinc', tier=0)
    if rng.random() < (.68 if old else .32):
        # 圆形蘑菇风帽，扩口挡雨圈与锥顶之间留暗色防虫网和四根立柱。
        k.cyl(x, y, z + .17*s, .346*s, .34*s, 'iron', top=.29*s, tier=0)
        k.cyl(x, y, z + .37*s, .39*s, .06*s, cap, tier=0)
        k.cyl(x, y, z + .52*s, .275*s, .24*s, 'rubber', tier=0)
        k.cyl(x, y, z + .73*s, .49*s, .18*s, cap, top=.115*s, tier=0)
        k.cyl(x, y, z + .82*s + .017, .08*s, .034, 'steel', n=8, tier=2)
        for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k.box(x + .335*s*u, y + .335*s*v, z + .52*s, .034, .034, .24*s, 'steel', tier=1)
    else:
        # 方形风帽两侧出风，折边百叶向外落水，盖板由中间脊线分坡。
        k.box(x, y, z + .31*s, 1.04*s, .62*s, .62*s, 'iron', tier=0)
        for side in (-1, 1):
            a, b = y + side*.31*s, y + side*.41*s
            for i in range(3):
                h = z + (.2 + .15*i)*s
                edge = [(b, h - .046), (a, h), (a, h + .027), (b, h - .019)]
                _prism(k, x, .94*s, edge if side < 0 else edge[::-1], cap, 1)
            a, b = y, y + side*.48*s
            h = z + .62*s
            edge = [(b, h), (a, h), (a, h + .14*s), (b, h + .045*s)]
            _prism(k, x, 1.19*s, edge if side < 0 else edge[::-1], cap, 0)
    for u in (-.56, .56):
        for v in (-.43, .43):
            k.cyl(x + u*s, y + v*s, z + .012, .023, .024, 'steel', n=6, tier=2)


def build(k):
    w, wall, lobby, room, old = _envelope(k.lot)
    rng = _Random(k.lot['seed'] ^ 0xB10C)
    finish = rng.choice(('copper', 'patina', 'walnut') if old else ('zinc', 'steel', 'iron'))
    if k.lot['lod'] == 2:
        _shade(k, w, wall, lobby, finish)
    else:
        _stays(k, w, wall, lobby, finish)
    _vent(k, room, old, rng)
