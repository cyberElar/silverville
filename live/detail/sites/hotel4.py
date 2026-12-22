"""H04 · Market Street，326 号地块的迎宾廊及临街窗间翼。"""

from math import dist as _dist


# 原 facades._building（a049a7e2）用 lot[326]、seed 657258 归零重放。
# fold，sign=+1。首层正面两端、顶圈、开间数均取自 side=0，非地块边界。
_LEFT, _RIGHT, _WALL = -9.53559071544954, 15.2522, -10.221
_BAY = (_RIGHT - _LEFT) / 8
_CENTRE = (_LEFT + _RIGHT) / 2
_FLOORS = 23
_BASE, _ROOF = 5.02, 83.44990842313062
_RISE = (_ROOF - _BASE) / _FLOORS
_TAPER = .27485315030049295
_GAP = .09809669426258498
_HALF = 15.557244 / 2
_SOFFIT, _DECK = 3.93379, 4.22053


def _prism(k, a, b, mat, tier):
    """两个凸端面，从 b 看向 a 时均逆时针。"""
    n = len(a)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    k.mesh(a + b, faces, mat, tier=tier)


def _ring(j, floor):
    # profile 只在整层计算。X 随正向偏心收分，Y 从 -D/2 向内收至 +.16D。
    inset = _TAPER * (floor / _FLOORS) ** 2
    return ((_LEFT + j * _BAY) * (1 - inset) + .35 * 30.5044 * inset,
            _WALL + .66 * 21.522 * inset, _BASE + floor * _RISE)


def _point(j, floor, t, dx, out):
    a, b = _ring(j, floor), _ring(j, floor + 1)
    x, y, z = (u + (v - u) * t for u, v in zip(a, b))
    return x + dx, y - out, z


def _guest_rooms(k):
    # 窗洞 t=.225… .824。最窄窗间半宽仍有 .220 m。分层断开，留出伸缩缝。
    # 外翼向 -X 偏，遮挡斜射晨光；背座随墙斜，不用竖直长条穿过退进的楼面。
    sections = (
        (.185, .856, ((-.135, -.005), (-.135, .046), (.135, .046), (.135, -.005)), "iron", 0),
        (.201, .842, ((-.078, .043), (-.116, .246), (-.034, .246), (.070, .043)), "patina", 0),
        (.213, .830, ((-.106, .243), (-.100, .268), (-.050, .268), (-.044, .243)), "brass", 1),
    )
    for floor in range(_FLOORS):
        for j in range(1, 8):
            for lo, hi, section, mat, tier in sections:
                a, b = ([_point(j, floor, t, dx, out) for dx, out in section]
                        for t in (lo, hi))
                _prism(k, a, b, mat, tier)
        for j in range(8):
            # 窗楣两端各过洞口 45 mm，向外落水。前后边分别在各自标高采样。
            left, right = j + _GAP, j + 1 - _GAP
            a, b = ([_point(left, floor, t, -.045, -.005),
                     _point(left, floor, t - .008, -.045, .235),
                     _point(right, floor, t - .008, .045, .235),
                     _point(right, floor, t, .045, -.005)] for t in (.883, .899))
            _prism(k, a, b, "stone", 1)


def _lobby(k):
    # 首层石墩宽 .32224 m。双门两侧加宽，中央门缝及玻璃完全保留。
    for j in range(1, 8):
        x = _LEFT + j * _BAY
        entry = j in (4, 5)
        w = .266 if entry else .208
        k.box(x, _WALL - .022, 2.19, w, .052, 3.40, "iron", tier=0)
        for side in (-1, 1):
            k.box(x + side * (w / 2 - .035), _WALL - .071, 2.19,
                  .044, .050, 3.286, "brass", bevel=.007, tier=1)
        k.box(x, _WALL - .066, 2.19, w - .134, .040, 3.286,
              "walnut" if entry else "patina", tier=1)
        for z in (.518, 3.862):
            k.box(x, _WALL - .076, z, w - .012, .060, .052, "brass", tier=1)
            for side in (-1, 1):
                k.cyl(x + side * (w / 2 - .035), _WALL - .110, z,
                      .011, .010, "iron", n=6, axis="Y", tier=2)


def _stay(k, x):
    # 两块底板、一对双耳座。拉杆轴线通过销心，调节套筒两端有锁母。
    y, z = _WALL - 1.157, 4.786
    k.box(x, _WALL - .014, z, .258, .036, .342, "iron", bevel=.005)
    k.box(x, y, _DECK + .014, .258, .282, .036, "iron", bevel=.005)
    for side in (-1, 1):
        for end in (-1, 1):
            bx = x + side * .091
            k.cyl(bx, _WALL - .041, z + end * .130, .019, .022,
                  "steel", n=6, axis="Y", tier=2)
            k.cyl(bx, y + end * .102, _DECK + .041, .019, .022,
                  "steel", n=6, tier=2)

    upper = (x, _WALL - .138, z)
    lower = (x, y, _DECK + .127)
    wall_ear = ((.030, -.096), (.030, .096), (.166, .061),
                (.202, .031), (.202, -.031), (.166, -.061))
    deck_ear = ((-.096, .030), (-.061, .155), (-.031, .191),
                (.031, .191), (.061, .155), (.096, .030))
    for pivot, base_y, base_z, shape in (
            (upper, _WALL, z, wall_ear), (lower, y, _DECK, deck_ear)):
        _, py, pz = pivot
        k.cyl(x, py, pz, .056, .066, "zinc", axis="X")
        for side in (-1, 1):
            a, b = ([(cx, base_y - out, base_z + up) for out, up in shape]
                    for cx in (x + side * .044 - .012, x + side * .044 + .012))
            _prism(k, a, b, "patina", 1)
            k.cyl(x + side * .061, py, pz, .042, .012, "brass", axis="X", tier=2)
            k.cyl(x + side * .075, py, pz, .027, .018, "steel", n=6, axis="X", tier=2)

    length = _dist(upper, lower)

    def along(s):
        return tuple(a + (b - a) * s / length for a, b in zip(upper, lower))

    mid = length / 2
    for side in (-1, 1):
        k.beam(along(mid + side * (mid - .050)), along(mid + side * .094),
               .018, "steel", n=12)
        k.beam(along(mid + side * .103), along(mid + side * .128),
               .029, "brass", n=6, tier=2)
    k.beam(along(mid - .098), along(mid + .098), .033, "iron", n=8)


def _downlight(k, x, main):
    # 可拆式压圈、平口漫射罩、三个面拧螺钉。最低点仍高于首层玻璃。
    y, z = _WALL - .677, _SOFFIT - .025
    r = .172 if main else .137
    k.cyl(x, y, z - .011, r, .026, "iron", n=24, tier=0)
    k.cyl(x, y, z - .032, r - .009, .020, "brass", n=24, top=r - .003, tier=0)
    k.cyl(x, y, z - .049, r - .048, .018, "light", n=24, top=r - .039, tier=0)
    for dx, dy in ((0, 1), (.8660254, -.5), (-.8660254, -.5)):
        k.cyl(x + dx * (r - .024), y + dy * (r - .024), z - .045,
              .007, .008, "iron", n=8, tier=2)


def _porch(k):
    # 原板外挑 1.370，石檐口最外缘 1.3875。只在下缘加折边滴水，不包覆原面。
    x, z = _CENTRE, _SOFFIT
    k.box(x, _WALL - 1.377, z - .008, 2 * _HALF - .016, .068, .049, "patina", tier=0)
    k.box(x, _WALL - 1.398, z - .044, 2 * _HALF - .032, .024, .027, "brass", tier=1)
    # 四处拉结避开三片原标志。中墩仅接底部分隔肋，灯带按实际门轴偏右半跨。
    for j in (-2, -1, 1, 2):
        _stay(k, x + j * _BAY)
    edges = [-_HALF + .036, *[j * _BAY for j in range(-2, 3)], _HALF - .036]
    for u in edges:
        k.box(x + u, _WALL - .680, z - .021, .060, 1.292, .048, "patina", tier=1)
    for i, (u, v) in enumerate(zip(edges, edges[1:])):
        cx = x + (u + v) / 2
        span = v - u - .074
        k.box(cx, _WALL - .677, z - .011, span, .410, .028, "iron", tier=0)
        for out in (.114, .250, .386, .968, 1.104, 1.240):
            k.box(cx, _WALL - out, z - .014, span, .124, .034, "oak", bevel=.004)
        if i == 3:
            for shift in (-.78, 0, .78):
                _downlight(k, cx + shift, True)
        else:
            _downlight(k, cx, False)


def build(k):
    lot = k.lot
    if k.code != "H04" or (lot["type"], lot["seed"], lot["lod"], lot["w"],
                           lot["d"], lot["h"]) != ("hotel", 657258, 0, 32.0844, 23.922, 85.943):
        return
    _porch(k)
    _lobby(k)
    _guest_rooms(k)
