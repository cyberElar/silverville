"""Q8 北桥西口，四条既有斑马线的八处人行道接坡。"""

from math import cos as _cos, sin as _sin, tau as _tau


# 926 地块版。avenues.junction 的 3.25 m 白条中轴投到 ground.kerb
# 靠人行道的长边，按该边实测切线定向。局部 +v 朝人行道，-v 朝车道。
# 每对依次为道路里程右、左侧，角度为沿缘石的世界方位角（弧度）。
_LANDINGS = (
    # arch，里程 1427.4103、1458.5706
    (-40.048564, 92.030681, -3.021160502),
    (-41.632194, 104.167864, .120458487),
    (-9.122758, 95.773188, -3.021162245),
    (-10.688833, 107.912894, .120431333),
    # west bank，里程 1280.2591、1313.5692
    (-28.627353, 83.020139, -2.055109285),
    (-36.499694, 87.251729, 1.086725777),
    (-13.757199, 113.226457, -1.972768841),
    (-21.948518, 116.786121, 1.169355735),
)

# city.py 的人行道和缘石高程。接坡末端留 1.5 mm，避开原铺装共面。
_KERB = .135
_TOE = .120 + .0015
_CIRCLE = tuple((_cos(i * _tau / 10), _sin(i * _tau / 10)) for i in range(10))


def _studs(k, at, center):
    """每块板整体提交一组独立的平顶锥台，中心距 60 mm。"""
    verts, faces = [], []
    n = len(_CIRCLE)
    for row in range(10):
        v = .032 + row * .060
        for col in range(-2, 3):
            u = center + col * .060
            start = len(verts)
            # 根部埋入板内 1 mm，外露 6 mm，顶面直径 16 mm。
            for r, z in ((.0135, _KERB - .001), (.008, _KERB + .006)):
                verts.extend(at(u + r*x, v + r*y, z) for x, y in _CIRCLE)
            faces.append(tuple(reversed(range(start, start+n))))
            faces.append(tuple(range(start+n, start+2*n)))
            for i in range(n):
                a, b = start + i, start + (i+1) % n
                faces.append((a, b, b+n, a+n))
    k.mesh(verts, faces, '#ffcf52', tier=2)


def _course(k, at, outline, mat, *, arrow=False):
    """向下挤出坡面。V 形嵌件的两个面各自为凸四边形，共用折线。"""
    top = [at(*p) for p in outline]
    depth = .017 if arrow else .040
    bottom = [(x, y, z-depth) for x, y, z in top]
    n = len(top)
    caps = ((0, 1, 4, 5), (1, 2, 3, 4)) if arrow else ((0, 1, 2, 3),)
    faces = []
    for cap in caps:
        faces.append(tuple(reversed(cap)))
        faces.append(tuple(i+n for i in cap))
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    k.mesh(bottom + top, faces, mat, tier=1 if arrow else 0)


def _wing(k, at, side):
    # 侧翼和后排收口砖斜拼，外沿一并降至原人行道。两侧让出排水缝。
    inner, outer = 1.352 * side, 1.592 * side
    wing = [(inner, .004, _KERB), (outer, .004, _TOE),
            (outer, .840, _TOE), (inner, .600, _KERB)]
    _course(k, at, wing[::side], '#344854')

    # 浅色陶瓷嵌条随横坡，朝向过街方向。仅出面 2 mm，无立柱占道。
    for v in (.090, .270, .450):
        chevron = []
        for du, dv in ((-.084, .068), (0, 0), (.084, .068),
                       (.084, .115), (0, .047), (-.084, .115)):
            run = .120 + du * side
            z = _KERB + (_TOE - _KERB) * run / .240
            chevron.append((inner + side*run, v + dv, z + .002))
        _course(k, at, chevron, 'porcelain', arrow=True)


def _landing(k, x, y, yaw):
    c, s = _cos(yaw), _sin(yaw)

    def at(u, v, z):
        return x + c*u - s*v, y + s*u + c*v, z

    # 2.70 × 0.60 m 可更换警示面，板间净缝 4 mm，缘石退缝 4 mm。
    for i in range(-4, 5):
        u = i * .300
        k.box(*at(u, .302, _KERB - .020), .296, .596, .040,
              '#dda02e', rz=yaw, bevel=.003, tier=0)
        _studs(k, at, u)
        # 两条长边各三颗沉头锚栓，避开点阵，帽顶仅露 1.5 mm。
        for edge in (-.120, .120):
            for v in (.062, .302, .542):
                k.cyl(*at(u+edge, v, _KERB - .003), .009, .009,
                      'steel', n=10, tier=2)

        # 后排 240 mm 缓坡，左右末砖延伸成斜切角，与侧翼留缝。
        left, right = u - .148, u + .148
        _course(k, at, [(left, .604, _KERB), (right, .604, _KERB),
                        (right + (.240 if i == 4 else 0), .844, _TOE),
                        (left - (.240 if i == -4 else 0), .844, _TOE)], 'stone')
    for side in (-1, 1):
        _wing(k, at, side)


def build(k):
    for landing in _LANDINGS:
        _landing(k, *landing)
