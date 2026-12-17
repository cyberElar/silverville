"""E2 光伏。九座原支架共用 utility 局部坐标，单位为米。"""

import math as _math


_C, _S = _math.cos(.4), _math.sin(.4)
_AL = "#c8d5d9"
_BAYS = (-6.65, -3.99, -1.33, 1.33, 3.99, 6.65)
_PITCH = .204
_JOINT = "#688fa8"
_RIBBON = "#a4c4d2"


def _extrude(k, section, delta, mat, tier=1, caps=None):
    """截面法向朝挤出方向。工字形端盖拆成两个翼缘和腹板。"""
    count = len(section)
    vertices = section + [(x + delta[0], y + delta[1], z + delta[2])
                          for x, y, z in section]
    faces = []
    for cap in caps or (tuple(range(count)),):
        faces.extend((tuple(reversed(cap)), tuple(i + count for i in cap)))
    for i in range(count):
        j = (i + 1) % count
        faces.append((i, j, j + count, i + count))
    k.mesh(vertices, faces, mat, tier=tier)


def _strip(k, point, left, right, v0, v1, bottom, top, mat, tier=1):
    section = [point(left, v, n) for v, n in
               ((v0, bottom), (v1, bottom), (v1, top), (v0, top))]
    _extrude(k, section, (right - left, 0, 0), mat, tier)


def _rim(k, point):
    # 原底板半宽 8.20、半坡长 4.625，金属面 n=.275。
    # 玻璃到 7.97 / 4.375，横印线伸至 7.985，压框最高处低于玻璃面 .420。
    profile = ((0, .275), (.15, .275), (.15, .366),
               (.105, .411), (.018, .411), (0, .393))
    for side in (-1, 1):
        edge = [(side * (4.39 + t), n) for t, n in profile]
        if side < 0:
            edge.reverse()
        # 低檐每列中央留一个 90 mm 泄水口。
        cuts = [-8.0, 8.0]
        if side < 0:
            cuts[1:1] = [u + offset for u in _BAYS for offset in (-.045, .045)]
        for lo, hi in zip(cuts[::2], cuts[1::2]):
            _extrude(k, [point(lo, v, n) for v, n in edge], (hi - lo, 0, 0), _AL, 0)
        # 两侧沿下坡方向挤出，收口在端框内侧。
        flank = [point(side * (8 + t), 4.39, n) for t, n in profile]
        if side < 0:
            flank.reverse()
        _extrude(k, flank, (0, -8.78 * _C, -8.78 * _S), _AL, 0)
        for end in (-1, 1):
            u, v = end * 8.075, side * 4.465
            _strip(k, point, u - .075, u + .075, v - .075, v + .075,
                   .275, .416, "zinc", 0)
            k.beam(point(u, v, .416), point(u, v, .437), .025, "steel", n=6, tier=2)
        for i in range(-2, 3):
            u, v = 2.66 * i, side * 4.452
            k.beam(point(u, v, .411), point(u, v, .432), .025, "zinc", n=6, tier=2)

        # 只在原六列的空档补窄缝，保留五道 120 mm 印线与中央横线。
        v = side * 2.225
        for u in _BAYS:
            _strip(k, point, u - 1.26, u + 1.26, v - .012, v + .012,
                   .420, .436, "#172e43")


def _bus(k, point, u, v):
    # 十二串电池沿坡向串接。两条轮廓共用转角截面，直段宽 8 mm，
    # 折返处加宽到 18 mm，末端焊片展开；只封外周，不在转角叠面。
    left, right = [], []
    for i in range(12):
        x = u + (i - 5.5) * _PITCH
        up = 1 if i % 2 == 0 else -1
        for end in (-1, 1):
            terminal = (i == 0 and end == -1) or (i == 11 and end == 1)
            y = v + up * end * 1.038
            miter = 0 if terminal else .009
            for edge, side in ((left, -1), (right, 1)):
                corner = point(x + side * up * .004, y - side * miter, .420)
                if terminal:
                    tip = point(x + side * up * .023, v - 1.056, .420)
                    edge.extend((tip, corner) if end < 0 else (corner, tip))
                else:
                    edge.append(corner)
    outline = right + left[::-1]
    last = len(outline) - 1
    caps = [(i, i + 1, last - i - 1, last - i) for i in range(len(right) - 1)]
    _extrude(k, outline, (0, -.006 * _S, .006 * _C), _RIBBON, 2, caps)


def _cells(k, point):
    # 原蓝玻璃直接作为晶片底色。每个净格 12 × 10 片，边缘避让原竖框、
    # 中央印线和 ±2.225 处的分格缝。所有尺寸都按板面量取。
    half_w, half_h = 6 * _PITCH, 5 * _PITCH
    for u in _BAYS:
        for v in (-3.30, -1.15, 1.15, 3.30):
            _bus(k, point, u, v)
            for i in range(-5, 6):
                x = u + i * _PITCH
                _strip(k, point, x - .0045, x + .0045, v - half_h, v + half_h,
                       .420, .426, _JOINT, 2)
            # 横缝压在纵缝与汇流带上，交点共用接触高程，外露面相差 6 mm。
            for j in range(-4, 5):
                y = v + j * _PITCH
                _strip(k, point, u - half_w, u + half_w, y - .005, y + .005,
                       .426, .432, _JOINT, 2)


def _purlins(k, point):
    # 翼缘朝玻璃背板与下方斜梁，腹板根部加厚。中间两道正对新增分格。
    profile = ((-.11, -.435), (.11, -.435), (.11, -.411), (.014, -.398),
               (.014, -.312), (.11, -.299), (.11, -.275), (-.11, -.275),
               (-.11, -.299), (-.014, -.312), (-.014, -.398), (-.11, -.411))
    caps = ((0, 1, 2, 3, 10, 11), (3, 4, 9, 10), (4, 5, 6, 7, 8, 9))
    for v in (-4.21, -2.225, 2.225, 4.21):
        section = [point(-8.04, v + t, n) for t, n in profile]
        _extrude(k, section, (16.08, 0, 0), "steel", 0, caps)
        for post in (-5.4, 5.4):
            u = post + _math.copysign(.184, post)
            _strip(k, point, u - .044, u + .044, v - .085, v + .085,
                   -.505, -.435, "zinc")
            k.beam(point(u, v, -.505), point(u, v, -.53), .028, "iron", n=6, tier=2)


def _trestle(k, point, x, y, u):
    # 原钢柱 .52 × .77，基础顶 z=.66。斜梁端面按柱面 y=±.385 竖切。
    for side in (-1, 1):
        section = []
        for n in (-.675, -.435):
            near = (side * .385 + n * _S) / _C
            section.extend([point(u - .14, v, n) for v in sorted((near, side * 4.38))])
        section[2:] = reversed(section[2:])
        _extrude(k, section, (.28, 0, 0), "zinc", 0)

        # 柱脚外伸锚板和双锚栓，螺母下有独立承压垫圈。
        foot_y = y + side * .515
        k.box(x, foot_y, .692, .84, .26, .064, "zinc", bevel=.009)
        for dx in (-.31, .31):
            k.cyl(x + dx, foot_y, .734, .065, .02, "steel", n=12, tier=2)
            k.cyl(x + dx, foot_y, .774, .043, .06, "iron", n=6, tier=2)

        # 斜撑下端抵柱侧耳板，上端按斜梁底 n=-.675 斜切。
        h = 1.07
        k.box(x, y + side * .405, h, .42, .04, .42, "steel", tier=0)
        for dx in (-.149, .149):
            k.cyl(x + dx, y + side * .443, h, .034, .036, "iron", n=6, axis="Y", tier=2)
        target = side * 2.9
        _, by, bz = point(u, target, -.675)
        ay = y + side * .425
        slope = (bz - h) / (by - ay)
        half = .075 * _math.hypot(1, slope)
        brace = []
        for dz in (-half, half):
            v = target + dz / (_S - slope * _C)
            brace.extend([(x - .08, ay, h + dz), point(u - .08, v, -.675)])
        brace[2:] = reversed(brace[2:])
        if side < 0:
            brace.reverse()
        _extrude(k, brace, (.16, 0, 0), "steel", 0)


def _collection(k, point, cx, cy):
    # 六个背接盒通过短接头进同一条带盖线槽。盖朝下，槽身从板背悬挂。
    _strip(k, point, -6.94, 6.94, .465, .655, -.387, -.295, "zinc")
    _strip(k, point, -6.95, 6.95, .45, .67, -.415, -.387, _AL)
    for u in _BAYS:
        _strip(k, point, u - .175, u + .175, .765, 1.035, -.397, -.275, "iron")
        k.beam(point(u, .655, -.34), point(u, .765, -.34), .035, "rubber", tier=2)
        clip = u - _math.copysign(.63, u)
        _strip(k, point, clip - .05, clip + .05, .47, .65, -.295, -.275, "steel")

    # 从右柱内侧下引，顶口斜切到线槽盖，底部落在检修箱顶。
    x = cx + 4.86
    _, y, z = point(4.86, .56, -.415)
    section = [(x - .075, y - .06, 2.4), (x - .075, y + .06, 2.4),
               (x - .075, y + .06, z + .06 * _S / _C),
               (x - .075, y - .06, z - .06 * _S / _C)]
    _extrude(k, section, (.15, 0, 0), "steel")

    # 箱门向两柱之间开启，背板用两条撑脚固定在柱面 x=5.14。
    for h in (1.49, 2.23):
        k.box(x + .245, cy + .095, h, .07, .47, .085, "zinc")
    k.box(x, cy + .31, 1.86, .42, .96, 1.08, "steel", bevel=.032)
    k.box(x - .23, cy + .31, 1.86, .04, .89, 1.01, "porcelain", bevel=.007)
    for h in (1.54, 2.18):
        k.cyl(x - .23, cy + .773, h, .018, .115, "iron", n=12, tier=2)
    k.cyl(x - .27, cy + .02, 1.86, .081, .04, "iron", axis="X", tier=2)
    k.box(x - .315, cy + .02, 1.86, .05, .038, .136, "red", bevel=.006, tier=2)
    k.box(x - .258, cy + .33, 2.18, .016, .29, .084, "#efb734", tier=2)
    k.cyl(x, cy + .19, 1.28, .087, .08, "iron", n=10)
    k.cyl(x, cy + .19, .95, .061, .58, "zinc")


def _rack(k, cx, cy):
    def point(u, v, n):
        # src/energy.js pvRack 的 v=-dz 沿坡向上，n 为离板心的法向距离。
        return cx + u, cy + v * _C - n * _S, 3.35 + v * _S + n * _C

    _rim(k, point)
    _purlins(k, point)
    for u in (-5.4, 5.4):
        _trestle(k, point, cx + u, cy, u)
    _collection(k, point, cx, cy)
    _cells(k, point)


def build(k):
    for x in (-31, -12.4, 6.2):
        for y in (3, -9.7, -22.4):
            _rack(k, x, y)
