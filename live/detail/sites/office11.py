"""O11 · 343 号切角办公楼，双层竖梃盖板和逐跨折边腰线。"""

from math import hypot as _hypot


# 用种子 323934 离线重放 facades._building，去掉 pt 的刚体变换。
# 下圈取首个办公层的六块窗台，上圈取退台环内沿，顺序从入口左端开始。
_LOWER = (
    (-5.692068023696859, -10.2915), (12.25385, -10.2915),
    (12.25385, 5.571368492243052), (5.692068023696859, 11.3715),
    (-12.25385, 11.3715), (-12.25385, -4.491368492243052),
)
_UPPER = (
    (-4.265091721327173, -8.861742), (11.8862345, -8.861742),
    (11.8862345, 5.414839643018747), (5.980630721327173, 10.634958),
    (-10.1706955, 10.634958), (-10.1706955, -3.6416236430187476),
)
_BASE = 5.02
_RISE = (74.27239426977253 - _BASE) / 20
_BAYS = (7, 6, 3, 7, 6, 3)
# 入口近朝北。东西两侧增深竖翼，南面增深水平披水板。
_FINS = (.145, .305, .245, .165, .275, .225)
_SILLS = (.176, .212, .260, .295, .212, .190)


def _extrude(k, start, end, caps, mat, tier):
    """两端截面沿挤出方向看为逆时针，凹截面的封口预先拆为凸面。"""
    n = len(start)
    faces = list(caps)
    faces.extend(tuple(n + i for i in reversed(f)) for f in caps)
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i + n, j + n, j))
    k.mesh(start + end, faces, mat, tier=tier)


def _vertical(k, outline, caps, first, stop, mat, tier):
    # 每两层独立一支，留 18 mm 热伸缩缝，退台上下分别收口。
    for level in range(first, stop, 2):
        lo = _BASE + level * _RISE + .009
        hi = _BASE + (level + 2) * _RISE - .009
        _extrude(k, [(x, y, lo) for x, y in outline],
                 [(x, y, hi) for x, y in outline], caps, mat, tier)


def _corner(k, origin, prev, tangent, first, stop):
    # 两边各压住 76 mm 的不透明角框。沿实际夹角拼接，在外棱切出平鼻。
    u, v = prev
    x, y = tangent
    m = 1 + u*x + v*y

    def joint(depth):
        return origin[0] + (v+y)*depth/m, origin[1] - (u+x)*depth/m

    def flank(t, along, depth):
        return (origin[0] + along*t[0] + depth*t[1],
                origin[1] + along*t[1] - depth*t[0])

    a, b = joint(.124)
    outline = (flank(prev, -.076, -.005), joint(-.005), flank(tangent, .076, -.005),
               flank(tangent, .076, .124), (a + .024*x, b + .024*y),
               (a - .024*u, b - .024*v), flank(prev, -.076, .124))
    caps = ((0, 1, 5, 6), (1, 2, 3, 4), (1, 4, 5))
    _vertical(k, outline, caps, first, stop, 'iron', 0)


def _mullion(k, point, at, side, first, stop):
    # 最窄的上段窗间带为 195 mm。压板两肩外露，中央翼缘向外收窄。
    d = _FINS[side]
    profile = ((-.082, -.005), (.082, -.005), (.082, .054), (.034, .054),
               (.022, d - .018), (.010, d), (-.010, d), (-.022, d - .018),
               (-.034, .054), (-.082, .054))
    outline = [point(at + s, r) for s, r in profile]
    caps = ((0, 1, 3, 8), (1, 2, 3), (8, 9, 0), (3, 4, 5, 6, 7, 8))
    bevelled = side in (2, 5)
    _vertical(k, outline, caps, first, stop, 'brass' if bevelled else 'zinc',
              0 if bevelled or side in (1, 4) else 1)
    if first == 0:
        # 基座检修螺栓落在压板肩部，避开翼缘和腰线端头。
        z = _BASE + .19
        for s in (-.058, .058):
            k.beam((*point(at + s, .050), z), (*point(at + s, .071), z),
                   .015, 'steel', n=6, tier=2)


def _belt(k, point, pitch, side, level, crown):
    # 只占窗台或窗楣。顶面向外找坡，挑端下折形成滴水，根部嵌入原横框。
    z = _BASE + level * _RISE + (-.156 if crown else .19)
    d = _SILLS[side]
    profile = ((-.005, -.086), (d - .032, -.043), (d - .032, -.068),
               (d, -.068), (d, .045), (d - .024, .065), (-.005, .085))
    caps = ((0, 1, 5, 6), (1, 2, 3, 4, 5))

    def section(s):
        return [(*point(s, r), z + h) for r, h in profile]

    mat = 'brass' if crown else ('iron' if level == 8 else 'steel')
    for bay in range(_BAYS[side]):
        _extrude(k, section(bay * pitch + .098), section((bay + 1) * pitch - .098),
                 caps, mat, 1 if level in (4, 12) else 0)


def _tier(k, ring, first, stop):
    edges = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(ring, ring[1:] + ring[:1])]
    lengths = [_hypot(*e) for e in edges]
    tangents = [(x / length, y / length) for (x, y), length in zip(edges, lengths)]
    for side, (x, y) in enumerate(ring):
        u, v = tangents[side]
        pitch = lengths[side] / _BAYS[side]

        def point(s, r):
            return x + s*u + r*v, y + s*v - r*u

        _corner(k, (x, y), tangents[side - 1], tangents[side], first, stop)
        for bay in range(1, _BAYS[side]):
            _mullion(k, point, bay * pitch, side, first, stop)
        for level in range(first, stop, 4):
            _belt(k, point, pitch, side, level, False)
        _belt(k, point, pitch, side, stop, True)


def build(k):
    if k.code != 'O11' or k.lot['seed'] != 323934:
        return
    _tier(k, _LOWER, 0, 16)
    _tier(k, _UPPER, 16, 20)
