"""A01 河湾公寓。沿街窗楣遮阳、阳台侧屏与窗间香草箱，单位为米。"""

from math import cos as _cos, sin as _sin, tau as _tau
from random import Random as _Random


def _extrude(k, x, width, profile, mat, tier):
    """沿 X 拉伸在 YZ 平面逆时针排列的凸截面。"""
    n = len(profile)
    vertices = [(u, y, z) for u in (x - width / 2, x + width / 2)
                for y, z in profile]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(vertices, faces, mat, tier=tier)


def _shade(k, x, wall, slab):
    # 窗头在上层基准下 550 mm。背板下缘留 100 mm 实墙，肋板托住挑臂。
    z = slab - .29
    for u in (x - 2.12, x, x + 2.12):
        k.box(u, wall - .012, z, .154, .024, .32, 'zinc', tier=0)
        k.box(u, wall - .455, z, .056, .862, .076, 'iron', tier=0)
        _extrude(k, u, .018, [(wall - .34, z - .055),
                              (wall - .024, z - .141),
                              (wall - .024, z - .038),
                              (wall - .34, z - .038)], 'zinc', 1)
        for dx in (-.051, .051):
            for dz in (-.116, .116):
                k.cyl(u + dx, wall - .031, z + dz, .013, .014,
                      'steel', n=6, axis='Y', tier=2)

    # 外低内高的折边翼片，下缘平座落在三道挑臂上，片间留排水缝。
    seat = z + .038
    for i in range(5):
        y = wall - .137 - .168 * i
        _extrude(k, x, 4.54, [(y - .073, seat), (y + .018, seat),
                              (y + .073, seat + .025), (y + .073, seat + .06),
                              (y + .049, seat + .06), (y - .073, seat + .02)],
                 'patina' if i == 4 else 'porcelain', 0)


def _screen(k, x, wall, deck, face, side):
    # 全高侧屏独立落脚，靠墙端另设抗侧拉结。原侧扶手在 |X|=12.70。
    for offset in (.11, 1.13):
        y = wall + face * offset
        k.box(x, y, deck + .012, .18, .176, .024, 'zinc', tier=0)
        k.box(x, y, deck + 1.062, .082, .06, 2.076, 'iron', tier=0)
        for sign in (-1, 1):
            k.cyl(x + .063 * sign, y + .054 * sign, deck + .032,
                  .014, .016, 'steel', n=6, tier=2)
        for height in (.172, 2.072):
            k.cyl(x + side * .047, y, deck + height, .016, .012,
                  'brass', n=8, axis='X', tier=2)

    k.box(x, wall + face * .012, deck + 2, .174, .024, .18, 'zinc')
    k.box(x, wall + face * .052, deck + 2, .064, .056, .072, 'iron')
    for sign in (-1, 1):
        k.cyl(x + sign * .062, wall + face * .031, deck + 2,
              .012, .014, 'steel', n=6, axis='Y', tier=2)
    for height in (.172, 2.072):
        k.box(x, wall + face * .62, deck + height, .12, .96, .056, 'iron', tier=0)
    for i in range(8):
        k.box(x, wall + face * (.20 + .12 * i), deck + 1.122,
              .032, .116, 1.844, 'oak', rz=side * face * .64, tier=0)


def _herbs(k, x, y, soil, phase):
    # 叶片用带脊的封闭菱形截面，外圈平展，内芯上扬。
    for i, slot in enumerate((0, 1, 2, 3, 4, .5, 2.5, 3.5)):
        a = phase + slot * _tau / 5
        dx, dy = _cos(a), _sin(a)
        root, reach, rise, width = ((.018, .116, .10, .028) if i < 5
                                    else (.006, .061, .184, .017))
        rise += .027 * _sin(phase + i * 2.4)

        def point(r, t, h):
            return (x + dx * r - dy * t, y + dy * r + dx * t, soil + h)

        vertices = [point(root, 0, -.004)]
        for t, h in ((width, 0), (0, .024), (-width, 0), (0, -.012)):
            vertices.append(point(root + (reach - root) * .58, t, rise * .58 + h))
        vertices.append(point(reach, 0, rise))
        faces = []
        for j in range(1, 5):
            nxt = j % 4 + 1
            faces.extend(((0, nxt, j), (5, j, nxt)))
        k.mesh(vertices, faces, ('#496132', '#617337', '#395940')[i % 3], tier=1)


def _trough(k, x, wall, deck, face, phase):
    # 820 mm 箱体收在两片石窗台之间。双底脚架空，留出冲洗和排水空间。
    y = wall + face * .21
    for sign in (-1, 1):
        k.box(x + sign * .27, y, deck + .036, .07, .285, .072, 'iron', tier=0)
    k.box(x, y, deck + .204, .78, .30, .264, 'patina', tier=0)
    for sign in (-1, 1):
        k.box(x, y + sign * .15, deck + .36, .82, .04, .048, 'zinc')
        k.box(x + sign * .39, y, deck + .36, .04, .26, .048, 'zinc')
    k.box(x, y, deck + .347, .74, .26, .022, '#382d23')
    for height in (.145, .261):
        k.box(x, y + face * .162, deck + height, .746, .024, .092, 'oak')
        for sign in (-1, 1):
            k.cyl(x + sign * .328, y + face * .179, deck + height,
                  .011, .01, 'brass', n=8, axis='Y', tier=2)
    for j in (-1, 0, 1):
        _herbs(k, x + j * .248, y, deck + .358, phase + j * 1.8)


def build(k):
    lot = k.lot
    if k.code != 'A01' or lot['seed'] != 140007:
        return

    # neighborhood._Lot.pt 的 +.16 只计一次。A01 的退台在第 9 层（从 0 起）。
    rng = _Random(lot['seed'])
    height = rng.uniform(3.06, 3.45)
    setback = rng.randrange(6, 10)
    pitch = min(lot['w'] - 4, 25.5) / 5
    front, rear = -lot['d'] / 2 + 3.25, min(lot['d'] / 2 - 2.1, 8.6)

    # 用上一层阳台的出挑遮阳，只补其另一侧两个开间。退台通长板下不再加。
    for level in range(1, setback):
        side = 1 if level % 6 < 3 else -1
        for bay in (1, 2):
            _shade(k, side * pitch * bay, front, .16 + level * height)

    # 逐层核过种子 140007 的原木花池。只在无花池的外端装屏，保留栏玻璃和扶手。
    for face, wall, levels in ((-1, front, (1, 3, 4, 5, 8)), (1, rear, (1, 2, 3, 4, 5))):
        for level in levels:
            side = face if level % 6 < 3 else -face
            _screen(k, side * (2.5 * pitch - .27), wall,
                    .32 + level * height, face, side)

    # 阳台板顶为 .16 + .055 + .21/2。顶层靠退进后的窗间墙，远离原花池。
    for level, face, side in ((1, -1, -1), (2, 1, 1), (3, 1, -1), (4, -1, 1),
                              (5, -1, 1), (8, -1, -1), (9, -1, 1), (9, 1, -1)):
        wall = front if face < 0 else rear
        if level == setback:
            wall -= face * 1.32
        _trough(k, side * pitch * 1.5, wall, .32 + level * height, face, level + face)
