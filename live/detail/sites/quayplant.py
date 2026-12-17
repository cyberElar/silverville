"""Q5 印刷店至 Q2 露台的东岸行道树。Lawn east 顶面 Z=0，保留透水草地。"""

from math import acos as _acos, atan2 as _atan2, cos as _cos, hypot as _hypot
from math import sin as _sin, tau as _tau
from random import Random as _Random


# city.py 写出的 plants.json 零基行号、世界 X/Y、树高。对应 ground.py
# 道路外侧那一批枫树。唯一压在人行铺装的 3774 在南桥桥头，不设树池。
# 末列是小树第一段树干的 (dx/dz, dy/dz, 首分枝相对高度)，含实例缩放、
# 旋转和 trees.py 中首段的 .004 偏心。其余大树已成形，不再绑扎。
_TREES = (
    (630, -4.7655, -162.3491, 5.4391, (-.0317, .0173, .3025)),
    (631, -3.2290, -151.2598, 6.7823, (-.0409, .0131, .2304)),
    (632, -1.7421, -140.3361, 9.7292, None),
    (633,  2.8005, -129.6998, 8.3147, None),
    (634, 23.9579, -126.6857, 7.4849, (.0444, -.0021, .2304)),
    (635,  5.5486, -118.4865, 7.3426, (.0057, .0333, .3025)),
    (636, 21.7200,  -89.3358, 9.6666, None),
    (637, 45.3064,  -93.1439, 7.0681, (.0010, .0443, .2304)),
    (638, 28.8929,  -81.0503, 6.7076, (-.0227, -.0385, .2304)),
)


def _frame(x, y, a):
    c, s = _cos(a), _sin(a)

    def at(u, v, z):
        return x + u*c - v*s, y + u*s + v*c, z

    return at


def _sweep(k, rings, material, tier):
    """截面沿行进方向看为顺时针。扭转的侧壁分三角形，首尾封口。"""
    end = 4*(len(rings)-1)
    faces = [(3, 2, 1, 0), (end, end+1, end+2, end+3)]
    for i in range(0, end, 4):
        for j in range(4):
            a, b = i+j, i+(j+1) % 4
            faces.extend(((a, b, b+4), (a, b+4, a+4)))
    k.mesh([v for ring in rings for v in ring], faces, material, tier=tier)


def _sling(k, at, radius, z):
    # 两端夹在同一木桩两侧。直段切入远侧圆弧，内衬仅包住受力弧段。
    # 顺逆两端分开收口，换带时能从草地侧拆卸。
    start = _atan2(.058, .62) + _acos(radius/_hypot(.62, .058))
    angles = [start + (_tau-2*start)*i/20 for i in range(21)]

    def section(u, v, c, s, half):
        return [at(u+r*c, v+r*s, z+h) for r, h in
                ((.008, -half), (-.008, -half), (-.008, half), (.008, half))]

    def arc(r, a, half):
        c, s = _cos(a), _sin(a)
        return section(r*c, r*s, c, s, half)

    strap = [section(.71, .058, 0, 1, .031), section(.62, .058, 0, 1, .031)]
    strap.extend(arc(radius, a, .031) for a in angles)
    strap.extend((section(.62, -.058, 0, -1, .031), section(.71, -.058, 0, -1, .031)))
    _sweep(k, strap, '#465745', 0)
    _sweep(k, [arc(radius-.015, a, .039) for a in angles[2:-2]], 'rubber', 1)


def _support(k, x, y, height, lean, angle):
    # 三道限摆带上下错层，最低分叉在 1.54 m 以上。取倾斜的 Blender 树干
    # 和网页直干之间的中轴，按两者外包络另留垫厚、弦高与生长余量。
    dx, dy, fork = lean
    for i in range(3):
        a = angle + i*_tau/3
        z = .66 + height*.034 + i*.104
        at = _frame(x+dx*z*.5, y+dy*z*.5, a)
        bark = max(.028*height-.01025*(z-.05)/fork,
                   .025*height-.017*(z-.055)/.78)
        _sling(k, at, bark + .5*_hypot(dx, dy)*(z+.08) + .034, z)

        # 100 mm 方桩，沥青护脚入土，桩端斜收并加防雨帽。
        top = z+.122
        k.box(*at(.67, 0, (top+.142)/2), .10, .10, top-.142,
              'oak', rz=a, bevel=.004, tier=0)
        k.box(*at(.67, 0, .052), .104, .104, .18, 'walnut', rz=a, tier=0)
        k.box(*at(.67, 0, .144), .109, .109, .026, 'iron', rz=a, bevel=.003)
        k.box(*at(.67, 0, top+.007), .114, .114, .030, 'zinc', rz=a, bevel=.004)
        cap = [[at(.67+u*r, v*r, h) for u, v in
                ((-1, -1), (1, -1), (1, 1), (-1, 1))]
               for r, h in ((.056, top+.022), (.021, top+.044))]
        _sweep(k, cap, 'steel', 1)
        for side in (-1, 1):
            k.box(*at(.665, side*.074, z), .078, .016, .068, 'iron',
                  rz=a, bevel=.003)
            for u in (.644, .686):
                k.beam(at(u, side*.082, z), at(u, side*.090, z),
                       .013, 'steel', n=12, tier=2)
                k.beam(at(u, side*.090, z), at(u, side*.102, z),
                       .009, 'brass', n=6, tier=2)


def _flare(k, x, y, h, angle, rng):
    # 大树根颈向草面逐渐没入，内截面埋在七棱树干的内切圆内。
    at = _frame(x, y, angle)
    r = .028*h
    drift = rng.uniform(-.070, .070)
    length = rng.uniform(.54, .69)
    rings = []
    for u, v, width, z in ((.50*r, 0, .36*r, .32), (r, 0, .40*r, .145),
                           (r+.105, drift*.25, .061, .078),
                           (length, drift, .025, -.004)):
        mid = min(.008, z-.020)
        rings.append([at(u, v+width, mid), at(u, v, z),
                      at(u, v-width, mid), at(u, v, -.049)])
    _sweep(k, rings, '#614536', 1)


def _rosette(k, x, y, rng, bloom):
    # 林下阔叶。外圈向下翻，心叶直立，菱形横截面的上脊连成主叶脉。
    turn = rng.uniform(0, _tau)
    for j in range(10):
        angle = turn + j*2.399963 + rng.uniform(-.13, .13)
        at = _frame(x, y, angle)
        spread = (.208-.013*j)*rng.uniform(.87, 1.10)
        rise = (.118+.019*j)*rng.uniform(.87, 1.11)
        arch = .098-.006*j
        width = rng.uniform(.033, .052)
        twist = rng.uniform(-.040, .040)
        rings = []
        for t, w in ((0, .010), (.30, .65*width), (.60, width),
                     (.84, .64*width), (1., .008)):
            u = .040-.003*j + spread*t
            v = twist*t*t
            z = -.016 + rise*t + 4*arch*t*(1-t)
            slope = (rise+4*arch*(1-2*t))/spread
            dz = .009/_hypot(1., slope)
            du = -slope*dz
            rings.append([at(u, v+w, z), at(u+du, v, z+dz),
                          at(u, v-w, z), at(u-du, v, z-dz)])
        color = rng.choice(('#486835', '#658342', '#58783e') if j < 6 else
                           ('#809748', '#74934f', '#96aa59'))
        _sweep(k, rings, color, 0 if j < 4 else 1 if j < 8 else 2)

    if bloom:
        at = _frame(x, y, turn+.8)
        height = rng.uniform(.385, .49)
        k.beam(at(0, 0, -.012), at(.044, 0, height), .008, '#799344', tier=1)
        for j in range(7):
            z = height-.018*j
            a = j*2.399963
            u = .044*(z+.012)/(height+.012)
            end = at(u+.025*_cos(a), .025*_sin(a), z+.017)
            k.beam(at(u, 0, z), end, .006, '#899459', n=6, tier=2)
            k.cyl(*end, .012, .031, '#d5c3e5' if j > 1 else '#a292bd',
                  n=6, top=.008, tier=2)


def build(k):
    for index, x, y, height, lean in _TREES:
        rng = _Random(index)
        angle = rng.uniform(0, _tau)
        if lean:
            _support(k, x, y, height, lean, angle)
        else:
            for i in range(5):
                _flare(k, x, y, height, angle+i*_tau/5+rng.uniform(-.17, .17), rng)
        # 桩间成对栽植，留出检修口。南向明亮处抽花序，树干周边不封土。
        for group in range(3):
            a = angle + (group+.5)*_tau/3
            for side in (-1, 1):
                b = a + side*rng.uniform(.36, .47)
                r = rng.uniform(.72, .81) if lean else rng.uniform(.89, 1.01)
                _rosette(k, x+r*_cos(b), y+r*_sin(b), rng, _sin(b) < -.24)
