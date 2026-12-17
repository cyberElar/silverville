"""河心岛东缘，步桥以北的石隙草甸和四处浅水滩。世界坐标，米。"""

from math import cos as _cos, hypot as _hypot, sin as _sin, tau as _tau
from random import Random as _Random


_WATER = -2.6       # city.Running water / water.js LEVEL
_TURF = .155        # city.Island green

# 岛顶留白，按原有 banks 草丛、碎石和乔木根部之间的空隙选点。
# 各组为 (Y, 从东缘向西退距, 株高)，组间露出原有石脊。
_CREST = (
    (-38.6, .56, .53), (-38.2, .94, .72), (-38.0, .33, .94), (-37.6, .69, .58),
    (-36.4, .72, .46), (-35.0, .39, .70), (-34.5, .56, .85), (-33.9, .58, .54),
    (-32.7, .50, .66), (-32.4, 1.03, .84), (-32.1, .78, .53),
    (-30.5, .74, .63), (-30.1, .36, .80), (-29.8, 1.05, .71), (-29.6, .54, .47),
    (-28.2, .78, .56), (-27.9, .37, .78), (-27.6, .87, .48),
    (-25.9, .46, .54), (-25.5, .81, .39), (-24.7, .52, .47),
    (-23.7, .68, .75), (-23.4, .35, .91), (-23.2, .93, .67),
    (-22.1, .53, .52), (-21.6, .36, .65),
    (-19.9, .61, .61), (-19.5, .32, .79), (-19.3, .95, .97), (-18.9, .57, .77),
    (-18.6, 1.04, .51), (-17.4, .42, .45), (-17.0, .86, .57),
)

# 纵断面节点 (Y, 滩肩距东缘的水平 X 差, 距岸 3.25 m 处相对水位,
# 植株中心最小 X 差)。末列按 riparian.shore_detail 的抛石外包络留空。
# 南端稀疏低草，中段高香蒲，北段以贴水阔叶和小莎草收尾。
_SHOALS = (
    (.70, ((-39.9, 2.42, -.33, 3.33), (-39, 3.92, .06, 3.03),
           (-38, 4.12, .02, 2.88), (-37.45, 3.61, -.04, 3.22), (-37, 2.57, -.38, 3.51))),
    (1.48, ((-35.6, 2.70, -.34, 3.57), (-34, 4.32, .09, 3.03),
            (-33.1, 4.59, .14, 2.91), (-32, 4.22, .04, 3.20),
            (-31.4, 3.93, -.06, 3.26), (-30.8, 2.61, -.35, 3.62))),
    (1.16, ((-28.9, 2.67, -.34, 3.54), (-28, 4.01, .02, 3.34),
            (-26.8, 4.43, .08, 3.54), (-26, 4.29, .12, 3.38),
            (-25, 4.13, .04, 2.93), (-24, 3.85, -.02, 3.19), (-23.5, 2.40, -.38, 3.33))),
    (.84, ((-22.9, 2.47, -.32, 3.20), (-22, 3.91, .05, 3.08),
           (-21, 4.19, -.02, 3.12), (-20, 3.82, -.05, 3.06),
           (-19, 3.96, .07, 2.69), (-18, 4.21, .09, 2.98),
           (-17.3, 3.61, -.09, 2.94), (-16.5, 2.25, -.35, 3.12))),
)


def _at(line, y):
    for a, b in zip(line, line[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            return tuple(u + (v - u) * t for u, v in zip(a[1:], b[1:]))
    raise ValueError("河心岛东岸坐标超出旧版轮廓")


def _loft(k, rings, color, tier, tip=None):
    """沿生长方向逆时针排截面。弯曲处逐面三角化，封闭根部和末端。"""
    n = len(rings[0])
    verts = [v for ring in rings for v in ring]
    faces = [tuple(reversed(range(n)))]
    for start in range(0, len(verts) - n, n):
        for j in range(n):
            a, b = start + j, start + (j + 1) % n
            faces.extend(((a, b, b+n), (a, b+n, a+n)))
    end = len(verts) - n
    if tip is None:
        faces.append(tuple(range(end, end+n)))
    else:
        faces.extend((end+j, end+(j+1) % n, end+n) for j in range(n))
        verts.append(tip)
    k.mesh(verts, faces, color, tier=tier)


def _leaf(k, root, angle, height, reach, width, color, tier, broad=False):
    # 三棱叶脊随叶片俯仰旋转，外叶落尖；水际阔叶下半段收窄成叶柄。
    x, y, z = root
    u, v = _cos(angle), _sin(angle)
    droop = min(1.30, .38 + .95 * reach / height)
    rings = []
    profile = ((0, .18), (.40, .18), (.64, 1), (.83, .74)) if broad else (
        (0, .85), (.37, 1), (.72, .62))
    for t, scale in profile:
        r = reach * t*t
        h = height * t * (1.80 - droop*t)
        dx, dz = 2*reach*t, height*(1.80 - 2*droop*t)
        depth = min(.022, max(.015, width*scale*.46)) / _hypot(dx, dz)
        a, b, c = x+u*r, y+v*r, z+h
        w = width * scale * .5
        rings.append(((a+v*w, b-u*w, c), (a+u*dz*depth, b+v*dz*depth, c-dx*depth),
                      (a-v*w, b+u*w, c)))
    _loft(k, rings, color, tier, (x+u*reach, y+v*reach, z+height*(1.80-droop)))


def _spike(k, rng, root, h, rush):
    x, y, z = root
    # 风向朝北，花序轴略偏，侧穗分层着生在同一根茎上。
    dx, dy = rng.uniform(-.075, .095)*h, rng.uniform(.04, .16)*h

    def stem(t):
        return x+dx*t, y+dy*t, z+h*t

    k.beam(root, stem(.80 if rush else .92), .011 if rush else .008, '#8d9548', n=5, tier=1)
    if rush:
        k.beam(stem(.79), stem(.98), .033, '#784729', n=8, tier=1)
        k.beam(stem(.975), stem(1.065), .009, '#d9b776', n=5, tier=2)
    else:
        k.beam(stem(.91), stem(1.015), .019, '#af783c', n=6, tier=1)
        phase = rng.random()*_tau
        for j in range(3):
            a = phase + j*2.4
            p = stem(.74 + .058*j)
            r = .069 - .011*j
            q = (p[0]+r*_cos(a), p[1]+r*_sin(a), p[2]+.064)
            k.beam(p, q, .006, '#b79a50', n=5, tier=2)
            k.cyl(*q[:2], q[2]+.029, .015, .079, '#ddba6f', n=5, top=.006, tier=2)


def _clump(k, rng, x, y, z, h, wet=False, broad=False):
    palette = ('#416f4a', '#598448', '#86a651') if wet else ('#687c38', '#91a241', '#b8ab59')
    phase = rng.random()*_tau
    count = rng.randint(6, 9) if broad else rng.randint(11, 16)
    for j in range(count):
        a = phase + j*2.40 + rng.uniform(-.15, .15)
        spread = (j+.5)/count
        radius = .021 + spread*.078
        root = (x+radius*_cos(a), y+radius*_sin(a), z)
        length = h*rng.uniform(.75, 1.03)
        reach = length*(.13 + spread*.84)
        if wet:
            # 石壁在西北，背光侧叶直立，向东南开敞水面的外叶舒展。
            reach *= 1 - .82*max(0, .32*_sin(a) - .95*_cos(a))
        width = rng.uniform(.108, .158) if broad else rng.uniform(.030, .054)
        tier = 0 if j % 3 == 1 else (2 if j % 3 == 0 else 1)
        color = rng.choice(palette[:2] if spread < .66 else palette[1:])
        _leaf(k, root, a, length, reach, width, color, tier, broad)
    if not broad and rng.random() < (.84 if h > .65 else .31):
        _spike(k, rng, (x, y, z), h*rng.uniform(1.47, 1.79), wet and h > .84)


def _stone(k, rng, x, y, z, r):
    # 扁卵石的三道水平切片，长轴沿岸，顶面略偏心。石腹埋入沉积层。
    n = 7 if r > .13 else 5
    phase = 1.15 + rng.uniform(-.67, .67)
    u, v = _cos(phase), _sin(phase)
    ratio, h = rng.uniform(.58, .87), r*rng.uniform(.47, .85)
    rings = []
    for scale, dz, shift in ((.71, -.78, 0), (1, .07, .04), (.61, .85, .13)):
        ring = []
        for j in range(n):
            a = _tau*j/n + shift
            radius = r*scale*(1+.075*_cos(3*a+phase))
            s, t = radius*_cos(a)+r*shift, radius*ratio*_sin(a)
            ring.append((x+u*s-v*t, y+v*s+u*t, z+dz*h))
        rings.append(ring)
    color = rng.choice(('#686456', '#746c58', '#948570', '#aa9c82', '#52574b'))
    _loft(k, rings, color, 0 if r > .19 else (1 if r > .09 else 2))


def _shoal(k, rng, edge, height, stations):
    # 每段包含全部岛缘折点。上表面横坡 17%，种植与铺石共用同一高程。
    # 滩尾沉入水下，背坡接入已有抛石脚，底面收在 -4 m 驳岸范围内。
    rings = []
    for y, width, lift, _ in stations:
        x, = _at(edge, y)
        z = _WATER + lift
        rings.append(((x+1.32, y, -3.84), (x+1.52, y, z+.17*(3.25-1.52)),
                      (x+width, y, z-.17*(width-3.25)),
                      (x+width+.25, y, _WATER-.40), (x+width+.42, y, -3.84)))
    _loft(k, rings, '#61583e', 0)
    occupied = []
    start, end = stations[0][0], stations[-1][0]
    for kind, count in (('plant', 18), ('stone', 9), ('pebble', 37)):
        placed = 0
        for _ in range(20*count):
            y = rng.uniform(start, end)
            width, lift, limit = _at(stations, y)
            r = .158 if kind == 'plant' else rng.uniform(.15, .31) if kind == 'stone' else rng.uniform(.042, .119)
            low = limit if kind == 'plant' else limit-.32+r
            if width-r < low:
                continue
            d = rng.uniform(low, width-r)
            z = _WATER + lift - .17*(d-3.25)
            if z < _WATER - (.135 if kind == 'plant' else .33*r):
                continue
            x = _at(edge, y)[0]+d
            if any(_hypot(x-u, y-v) < r+s+.032 for u, v, s in occupied):
                continue
            occupied.append((x, y, r))
            if kind == 'plant':
                broad = z < _WATER-.034
                h = (.42 if broad else height)*rng.uniform(.65, 1.01)
                _clump(k, rng, x, y, z-.055, h, True, broad)
            else:
                _stone(k, rng, x, y, z, r)
            placed += 1
            if placed == count:
                break


def build(k):
    edge = [(y, east) for _, y, east in k.plan['island']]
    rng = _Random(9274)
    for y, inset, h in _CREST:
        _clump(k, rng, _at(edge, y)[0]-inset, y, _TURF-.046, h)
    for i, (height, stations) in enumerate(_SHOALS):
        _shoal(k, _Random(1873+i), edge, height, stations)
