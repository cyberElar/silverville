"""R001–R100 河湾联排。局部 -Y 临街，尺寸为米，基准同 neighborhood._Lot.pt。"""

from math import cos as _cos, floor as _floor, hypot as _hypot, sin as _sin
from random import Random as _Random


_BASE = .16
_STOREY = 3.04


def _door_side(lot, phase):
    # house(True) 先选墙色，再短路判断瓦色，最后选屋面色。两种屋面色表都长 5。
    rng = _Random(lot['seed'])
    rng.randrange(5 if phase % 3 else 6)
    if phase % 4 and not phase % 3:
        rng.random()
    rng.randrange(5)
    return 2 * rng.randrange(2) - 1


def _ends(k):
    # plan.py 按 step 放置，地块宽为 step - .035。编号按图幅排序，不代表相邻。
    lot = k.lot
    c, s = _cos(lot['a']), _sin(lot['a'])
    ends = {-1, 1}
    for other in k.plan['lots']:
        if other['type'] != 'row' or other['a'] != lot['a']:
            continue
        dx, dy = other['x'] - lot['x'], other['y'] - lot['y']
        along = dx * c + dy * s
        step = (lot['w'] + other['w']) / 2 + .035
        if abs(abs(along) - step) < .01 and abs(dy * c - dx * s) < .01:
            ends.discard(1 if along > 0 else -1)
    return sorted(ends)


def _join(faces, a, b, n=4):
    """按同一绕序连接两个环，a、b 为首顶点索引。"""
    for i in range(n):
        j = (i + 1) % n
        faces.append((a + i, a + j, b + j, b + i))


def _plate(k, x, y, code):
    # 蓝釉底板上的凸起瓷字。每笔有斜切端面，各笔留缝，整组字只提交一次。
    z = 1.57
    k.box(x, y - .018, z, .438, .036, .208, '#18384a', bevel=.006, tier=1)
    for sign in (-1, 1):
        k.cyl(x + sign * .191, y - .041, z, .011, .010, 'brass', n=6, axis='Y', tier=2)
    segments = {
        'a': (0, 2, 1, 2), 'b': (1, 2, 1, 1), 'c': (1, 1, 1, 0),
        'd': (1, 0, 0, 0), 'e': (0, 0, 0, 1), 'f': (0, 1, 0, 2),
        'g': (0, 1, 1, 1), 'r': (.22, .88, 1, 0),
    }
    glyphs = ('abcdef', 'bc', 'abdeg', 'abcdg', 'bcfg', 'acdfg', 'acdefg',
              'abc', 'abcdefg', 'abcdfg')
    vertices, faces = [], []
    for i, char in enumerate(code):
        for stroke in ('abefgr' if char == 'R' else glyphs[int(char)]):
            u, v, p, q = segments[stroke]
            dx, dz = (p - u) * .054, (q - v) * .068
            length = _hypot(dx, dz)
            dx, dz = dx / length, dz / length
            left, low = x + (i - 1.5) * .086 + (u - .5) * .054, z + (v - 1) * .068
            start = len(vertices)
            for depth in (.036, .046):
                for a, b in ((.003, 0), (.011, -.007), (length - .011, -.007),
                             (length - .003, 0), (length - .011, .007), (.011, .007)):
                    vertices.append((left + a * dx - b * dz, y - depth, low + a * dz + b * dx))
            faces.append(tuple(range(start + 5, start - 1, -1)))
            faces.append(tuple(range(start + 6, start + 12)))
            _join(faces, start, start + 6, 6)
    k.mesh(vertices, faces, 'porcelain', tier=2)
    k.box(x, y - .023, 1.285, .098, .046, .152, 'iron', bevel=.008, tier=1)
    k.cyl(x, y - .055, 1.285, .029, .018, 'brass', n=12, axis='Y', tier=2)


def _slope(k, x, wall, z, width, depth, height, fall, mat, tier, *, level_soffit=False):
    """靠墙下缘为 z，向街道找坡，保持两端切口竖直。"""
    vertices = [(x + u, wall + v, z + h + v * pitch)
                for h, pitch in ((0, 0 if level_soffit else fall), (height, fall))
                for u, v in ((-width/2, -depth), (width/2, -depth),
                             (width/2, 0), (-width/2, 0))]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
    _join(faces, 0, 4)
    k.mesh(vertices, faces, mat, tier=tier)


def _porch(k, x, wall, side):
    # 旧版带庭院时雨棚宽 1.68、深 .86、顶标高 2.915。新披水跨在其上，
    # 靠两侧独立三角托架承重。右侧原门灯最高 2.227，托架下缘高 2.34。
    fall = .075
    _slope(k, x, wall, 3.00, 2.04, 1.08, .045, fall, 'patina', 0)
    k.box(x, wall - .016, 3.094, 2.04, .032, .106, 'copper', tier=1)
    k.box(x, wall - 1.092, 2.902, 2.04, .024, .108, 'copper', tier=1)
    for offset in (-.936, -.312, .312, .936):
        _slope(k, x + offset, wall - .032, 3.045 - .032 * fall,
               .019, 1.048, .024, fall, 'copper', 2)
    for sign in (-1, 1):
        u = x + sign * .922
        k.box(u, wall - .026, 2.664, .136, .052, .648, 'iron', tier=1)
        _slope(k, u, wall - .052, 2.866 - .052 * fall, .104, .96, .134, fall, 'oak', 0)
        k.bar((u, wall - .05, 2.47), (u, wall - .814, 2.79), .072, .076, 'oak', tier=1)
        for z in (2.39, 2.73):
            k.cyl(u, wall - .061, z, .019, .018, 'steel', n=6, axis='Y', tier=2)
    _plate(k, x - side * .995, wall, k.code)


def _windows(k, width, wall, levels, side, sun):
    # 原立面每层两跨，玻璃内退 .12，保留原分格和窗台。檐板只占洞口上方实墙。
    span = width * .5 * .68
    projection = .165 + .165 * max(0, sun)
    for level in range(levels):
        base = _BASE + level * _STOREY
        low, head = base + .826, base + _STOREY - .55
        for bay in (-1, 1):
            if level == 0 and bay == side:
                continue
            x = bay * width / 4
            for sign in (-1, 1):
                k.box(x + sign * (span / 2 + .039), wall - .039, (low + head) / 2,
                      .078, .078, head - low, 'walnut', tier=1)
            _slope(k, x, wall, head, span + .235, projection, .084, .06,
                   'stone', 0, level_soffit=True)


def _end_window(k, side, width, depth, sun):
    # 端户楼梯间高侧窗。原山墙为整面实墙，窗框向外挑，玻璃退在框内。
    edge, y = side * width / 2, -.152 * depth
    low, head = _BASE + _STOREY + .82, _BASE + 2 * _STOREY - .55
    split = head - .39
    for a, b, mat in ((low, split - .027, 'glass'), (split + .027, head, '#416571')):
        k.box(edge + side * .037, y, (a + b) / 2, .074, .474, b - a, mat, tier=1)
    k.box(edge + side * .064, y, split, .128, .474, .054, 'walnut', tier=1)
    for sign in (-1, 1):
        k.box(edge + side * .071, y + sign * .269, (head + low) / 2,
              .142, .064, head - low, 'oak', tier=1)
    k.box(edge + side * .112, y, low - .049, .224, .722, .098, 'stone', tier=0)
    hood = .21 + .145 * max(0, sun * side)
    k.box(edge + side * hood / 2, y, head + .046, hood, .722, .092, 'stone', tier=0)
    k.box(edge + side * (hood - .016), y, head - .015, .032, .722, .03, 'zinc', tier=2)


def _loop(x, y, a, b, z, sx=0, sy=0):
    return [(x + u, y + v, z + sx * u + sy * v)
            for u, v in ((-a, -b), (a, -b), (a, b), (-a, b))]


def _closed_rings(k, rings, mat, tier):
    faces = []
    for i in range(len(rings)):
        _join(faces, i * 4, (i + 1) % len(rings) * 4)
    k.mesh([v for ring in rings for v in ring], faces, mat, tier=tier)


def _drain(k, width, wall, face, side, eave, flat, levels):
    # 槽体沿 X 向落水口找坡，槽底留 70 mm 方孔。端封、底板和折边共用顶点。
    half = width / 2 - .026
    overhang = .21 if flat else .25
    y = wall + face * (overhang + .088)
    x = -side * (width / 2 - .215)
    slope = side * .0035
    top = eave - .008 - half * abs(slope)
    outlet = top - .14 + slope * x
    rings = [
        _loop(0, y, half, .088, top - .14, slope),
        _loop(0, y, half, .088, top, slope),
        _loop(0, y, half - .016, .072, top, slope),
        _loop(0, y, half - .016, .072, top - .124, slope),
        _loop(x, y, .035, .035, outlet + .016, slope),
        _loop(x, y, .035, .035, outlet, slope),
    ]
    _closed_rings(k, rings, 'zinc', 0)
    if flat:
        # 平屋顶原铺面从墙内 .08 起，跨过挑出 .21 的檐板，前后均不碰光伏板。
        k.box(0, wall + face * .09, eave + .012, 2 * half, .31, .024, 'steel', tier=1)
    anchor = overhang if flat else 0
    reach = overhang + .176 - anchor
    for i in range(7):
        u = (i - 3) * (half - .39) / 3
        k.box(u, wall + face * (anchor + reach / 2), top + slope * u - .159,
              .044, reach, .04, 'iron', tier=2)

    # 连续空心折管，两道 45° 弯头在角平分面拼接。下段接入地面铸铁套筒。
    near = wall + face * .096
    bevel = -face * .41421356237
    elbow = outlet - .12
    joints = [(near, .635, 0, 0), (near, elbow - abs(y - near), 0, bevel),
              (y, elbow, 0, bevel), (y, outlet, slope, 0)]
    pipe = [_loop(x, cy, r, r, z, sx, sy)
            for r, path in ((.05, joints), (.035, reversed(joints)))
            for cy, z, sx, sy in path]
    _closed_rings(k, pipe, 'zinc', 0)
    k.box(x, near, .39, .142, .142, .50, 'iron', bevel=.014, tier=1)
    # 偏心方管箍：加厚的后背直接锚在墙面，内口不穿管。
    for i in range(levels + 1):
        z = .91 + i * (eave - 1.82) / levels
        seat = wall + face * .081
        _closed_rings(k, [
            _loop(x, seat, .066, .081, z - .025),
            _loop(x, seat, .066, .081, z + .025),
            _loop(x, near, .05, .05, z + .025),
            _loop(x, near, .05, .05, z - .025),
        ], 'iron', 2)


def build(k):
    lot = k.lot
    phase = _floor(lot['x'] / 53 + lot['y'] / 73)
    levels = 3 if phase % 5 == 0 else 2
    flat = phase % 4 == 0
    width, depth = lot['w'] - .012, lot['d'] * .65
    side = _door_side(lot, phase)
    # live/city.py 的午后阳光来自 (402, 751, 332)，按水平入射方向加深向阳面窗楣。
    c, s = _cos(lot['a']), _sin(lot['a'])
    length = _hypot(402, 751)
    _porch(k, side * width / 4, -depth / 2, side)
    _windows(k, width, -depth / 2, levels, side, (402 * s - 751 * c) / length)
    for end in _ends(k):
        _end_window(k, end, width, depth, (402 * c + 751 * s) / length)
    eave = _BASE + levels * _STOREY + (.24 if flat else 0)
    for face in (-1, 1):
        _drain(k, width, face * depth / 2, face, side, eave, flat, levels)
