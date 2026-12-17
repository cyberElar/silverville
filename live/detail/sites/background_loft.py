"""旧城区阁楼商铺。局部 -Y 临街，所有尺寸为米。"""

from random import Random as _Random


def _envelope(lot):
    # facades._building 的 loft 分支短路 old 判断。调色板顺序和长度
    # 决定后面的退台、檐高和偏移方向，包括没有用到的颜色抽样。
    rng = _Random(lot['seed'])
    for size in (6, 8, 7, 4, 6, 4):
        rng.randrange(size)
    mode = rng.choice(('slab', 'recede', 'court'))
    rng.randrange(7)
    lod, height = lot['lod'], lot['h']
    front = .55 if lod == 2 else 1.74
    w = lot['w'] - (.54 if lod == 2 else 1.58)
    d = lot['d'] - front - .66
    cy = (front - .66) * .5
    roof = height - min((height - .16) * .12, rng.uniform(.83, 2.4))
    lobby = min(roof - .16, 3.95)
    n = max(0, round((roof - .16 - lobby) / rng.uniform(3.4, 4.02)))
    if not n:
        lobby = roof - .16
    floors = min(n, (50, 26, 3)[lod])
    rng.uniform(.085, .208)
    rng.uniform(.07, .22)
    rng.uniform(.092, .175)
    sign = rng.choice((-1, 1))

    # 这批 loft 的初始分格均在面数预算内。末层退台不改变首层店面。
    inset = .145 + .165 if floors and mode == 'recede' else 0.
    rw, rd = w * (1 - inset), d * (1 - inset)
    tx, ty = inset * w * .35 * sign, cy + inset * d * .16
    edge = ty - rd * .5
    if mode == 'court':
        # 仅机房缩深前移，临街檐线仍沿完整外墙。
        ty -= rd * .113
        rd *= .75
    return w, cy - d * .5, lobby, roof, rw, rd, tx, ty, edge


def _profile(k, x, width, yz, mat, tier=1):
    """沿 X 拉伸凸截面，截面从 +X 看为逆时针。"""
    n = len(yz)
    vertices = [(u, y, z) for u in (x - width / 2, x + width / 2) for y, z in yz]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(vertices, faces, mat, tier=tier)


def _vent(k, x, y, z, rw, rd, finish):
    # 在原机房顶面留出检修边带。双面排风，端板承托四坡防雨罩。
    a, b = min(1.72, rw * .108), min(.76, rd * .061)
    rows = 4 if b < .65 else 5
    sill = z + .23
    head = sill + rows * .137 + .065
    k.box(x, y, z + .035, 2*a + .24, 2*b + .24, .07, 'zinc', tier=0)
    k.box(x, y, z + .15, 2*a, 2*b, .16, 'iron', tier=0)
    k.box(x, y, (sill + head)/2, 2*a - .14, 2*b - .27, head - sill, 'rubber', tier=0)
    for side in (-1, 1):
        k.box(x + side*(a - .035), y, (sill + head)/2,
              .07, 2*b, head - sill, finish, tier=0)
        for j in range(rows):
            low = sill + .035 + j*.137
            inner, outer = y + side*(b - .135), y + side*(b - .012)
            blade = [(outer, low), (inner, low + .094),
                     (inner, low + .118), (outer, low + .024)]
            _profile(k, x, 2*a - .14, blade if side < 0 else blade[::-1], 'steel')
        for end in (-1, 1):
            k.cyl(x + side*(a + .057), y + end*(b + .057), z + .085,
                  .028, .03, 'steel', n=6, tier=2)

    k.box(x, y, head + .032, 2*a + .32, 2*b + .32, .064, 'iron', tier=0)
    vertices = [(x + i*u, y + j*v, h)
                for u, v, h in ((a + .16, b + .16, head + .064),
                                (a - .41, .088, head + .064 + .43*b))
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    k.mesh(vertices, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                      (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], finish, tier=0)


def _cornice(k, x, y, z, w, rw, finish):
    # 最矮顶层的窗楣实墙仍有 0.506 m，最深托石只下探 0.43 m。
    k.box(x, y - .16, z - .073, rw + .08, .32, .146, 'stone', tier=0)
    _profile(k, x, rw + .14, [(y - .39, z), (y + .08, z),
                              (y + .08, z + .085), (y - .39, z + .043)], finish, 0)
    k.box(x, y - .375, z - .032, rw + .14, .03, .064, finish)
    lod = k.lot['lod']
    bays = round(rw / 2.55) if lod == 2 else round(w / (3.12, 4.28)[lod])
    for j in range(bays + 1):
        u = x + (j / bays - .5) * (rw - .42)
        _profile(k, u, .245, [(y - .104, z - .43), (y, z - .43),
                              (y, z - .146), (y - .283, z - .146),
                              (y - .283, z - .265)], 'stone')
        k.cyl(u, y - .302, z - .207, .042, .038, 'brass', n=8, axis='Y', tier=2)


def _shop(k, w, y, lobby):
    if k.lot['lod'] == 2:
        # 简化店铺只有通长玻璃。铆接过梁全部放在 .755 以上的砖带。
        z = .16 + lobby * .868
        k.box(0, y - .041, z, w - .28, .082, .23, 'iron', tier=0)
        for side in (-1, 1):
            k.box(0, y - .085, z + side*.141, w - .18, .17, .052, 'zinc')
        bays = round(w / 2.4)
        for j in range(bays + 1):
            x = (j / bays - .5) * (w - .6)
            k.cyl(x, y - .098, z, .047, .032, 'steel', n=8, axis='Y', tier=2)
        return

    # 已有雨棚从墙面伸出 1.37 m。拉杆避开中央店标，脚座压在棚顶。
    span = w * .74
    base, head = .16 + lobby*.8355, .16 + lobby*.944
    bays = 3 if span < 13.5 else 5
    for j in range(bays + 1):
        x = (j / bays - .5) * (span - .48)
        k.box(x, y - .03, head, .15, .06, .21, 'iron')
        k.box(x, y - 1.18, base + .035, .15, .22, .07, 'iron')
        k.beam((x, y - .05, head), (x, y - 1.18, base + .052), .028, 'steel')
        for dz in (-.072, .072):
            k.cyl(x, y - .073, head + dz, .018, .026, 'brass', n=6, axis='Y', tier=2)


def build(k):
    lot = k.lot
    if lot['type'] != 'loft' or k.code == 'X330':
        return
    w, street, lobby, roof, rw, rd, tx, ty, edge = _envelope(lot)
    finish = ('patina', 'copper', 'zinc')[lot['seed'] % 3]
    _vent(k, tx, ty, lot['h'], rw, rd, finish)
    _cornice(k, tx, edge, roof, w, rw, finish)
    _shop(k, w, street, lobby)
