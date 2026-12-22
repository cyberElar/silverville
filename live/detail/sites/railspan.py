"""Q10 银溪高架直线段。坐标为旧城区世界米，横向尺寸从双线中轴向外量。"""

# 用 city.pierclear 和 railway.build_line 在 926 地块路网上复算的五个墩心。
# 后两跨有变高腹板，外缘距中轴 3.04 m，限位座只占盖梁两端外肩。
_WEST = -91.94553341231
_BAYS = ((32, 8), (32, 8), (47, 12), (113, 28))
_AXIS = 247.0


def _section(k, x, width, side, profile, mat, tier):
    """将向外、向上的逆时针凸截面沿 X 挤出，南侧镜像时反转绕序。"""
    ring = profile[::side]
    n = len(ring)
    verts = [(u, _AXIS + side*d, z)
             for u in (x-width/2, x+width/2) for d, z in ring]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    k.mesh(verts, faces, mat, tier=tier)


def _keeper(k, x, side):
    # 盖梁顶 13.76，原通长橡胶支座止于 2.925。限位胶块顺应箱梁斜腹板，
    # 与腹板留 12 mm 水平游隙，底板外侧留出换胶、拆螺母的位置。
    k.box(x, _AXIS+side*3.44, 13.792, .88, .74, .064, 'iron',
          bevel=.01, tier=0)

    def web(z):
        return 3.13 + (z-13.92)*(.54/1.6)

    def sloping_plate(lo, hi, gap, depth, width, mat, tier):
        a, b = web(lo)+gap, web(hi)+gap
        _section(k, x, width, side, ((a, lo), (a+depth, lo),
                                    (b+depth, hi), (b, hi)), mat, tier)

    sloping_plate(13.824, 14.43, .058, .068, .76, 'zinc', 0)
    sloping_plate(13.96, 14.39, .012, .046, .68, 'rubber', 1)
    for sign in (-1, 1):
        _section(k, x+sign*.19, .04, side,
                 ((web(13.824)+.126, 13.824), (3.712, 13.824),
                  (3.712, 13.9), (web(14.36)+.126, 14.36)), 'steel', 1)
        for d in (3.40, 3.69):
            u, y = x+sign*.325, _AXIS+side*d
            k.cyl(u, y, 13.834, .056, .020, 'steel', n=12, tier=2)
            k.cyl(u, y, 13.87, .039, .052, 'iron', n=6, tier=2)


def _soffit(d):
    # railway.py 的翼缘板底从 (3.67, 15.52) 升至 (4.68, 15.63)。
    return 15.52 + (d-3.67)*(.11/1.01)


def _hanger(k, x, side, expansion=False):
    # 楔形锚板找平，内侧加劲肋抵抗外挑弯矩，外挡唇不压住可拆盖板。
    _section(k, x, .36, side,
             ((4.03, 15.52), (4.55, 15.52), (4.55, _soffit(4.55)),
              (4.03, _soffit(4.03))), 'zinc', 1)
    k.box(x, _AXIS+side*4.405, 15.27, .152, .09, .50, 'iron', tier=1)
    _section(k, x, .042, side,
             ((4.36, 15.11), (4.36, 15.52), (4.08, 15.52)), 'zinc', 1)
    width = .36 if expansion else .172
    k.box(x, _AXIS+side*4.71, 14.985, width, .78, .07, 'iron', tier=1)
    k.box(x, _AXIS+side*4.79, 15.03, width-.006, .48, .02, 'rubber', tier=1)
    # 伸缩缝两端分别限位，避开外侧跨接端子。
    for dx in ((-.142, .142) if expansion else (0.,)):
        k.box(x+dx, _AXIS+side*5.066, 15.066, .07 if expansion else .14,
              .052, .092, 'steel', tier=1)
    for dx in (-.12, .12):
        k.cyl(x+dx, _AXIS+side*4.23, 15.503, .032, .034,
              'steel', n=6, tier=2)


def _trough(k, a, b, side):
    # 每节独立开盖，浅色盖向外排水，外侧悬挑 40 mm，双扣位于滴水边下。
    x, length = (a+b)/2, b-a
    k.box(x, _AXIS+side*4.79, 15.175, length, .48, .27, 'iron', tier=0)
    _section(k, x, length, side,
             ((4.52, 15.31), (5.07, 15.31), (5.07, 15.341),
              (4.52, 15.382)), 'steel', 0)
    for u in (a+.54, b-.54):
        k.box(u, _AXIS+side*5.044, 15.258, .088, .028, .104,
              'zinc', bevel=.005, tier=1)
        k.cyl(u, _AXIS+side*5.067, 15.243, .022, .018,
              'brass', n=6, axis='Y', tier=2)


def _joint(k, x, side, gap, expansion):
    # 接缝下方由同一托臂承托两节槽体。跨端改用伸缩套和软铜跨接线。
    k.box(x, _AXIS+side*4.79, 15.19, gap, .452, .28,
          'rubber' if expansion else 'zinc', tier=0)
    if not expansion:
        return
    # 随一端盖板滑搭的防雨罩，两边各搭 70 mm，沿用盖板坡度。
    _section(k, x, gap+.14, side,
             ((4.52, 15.382), (5.07, 15.341), (5.07, 15.367),
              (4.52, 15.408)), 'zinc', 1)
    ends = []
    for sign in (-1, 1):
        u = x+sign*.168
        k.box(u, _AXIS+side*5.049, 15.215, .138, .038, .19,
              'steel', bevel=.006, tier=1)
        k.cyl(u, _AXIS+side*5.084, 15.212, .037, .032,
              'copper', n=12, axis='Y', tier=1)
        k.cyl(u, _AXIS+side*5.111, 15.212, .023, .022,
              'brass', n=6, axis='Y', tier=2)
        end = (x+sign*.074, _AXIS+side*5.145, 15.144)
        k.beam((u, _AXIS+side*5.084, 15.212), end, .013, 'copper', tier=1)
        ends.append(end)
    k.beam(*ends, .013, 'copper', tier=1)


def _pull_box(k, x, side):
    # 两端在翼板底转接，检修盖朝外，箱顶避开原有护墙色带。
    _section(k, x, .42, side,
             ((4.12, 15.42), (4.48, 15.42), (4.48, _soffit(4.48)),
              (4.12, _soffit(4.12))), 'iron', 0)
    k.box(x, _AXIS+side*4.565, 15.215, .60, 1.09, .41,
          'zinc', bevel=.022, tier=0)
    k.box(x, _AXIS+side*5.125, 15.215, .53, .03, .344,
          'iron', bevel=.005, tier=1)
    k.box(x, _AXIS+side*5.154, 15.215, .50, .028, .314,
          'steel', bevel=.005, tier=1)
    for dx in (-.20, .20):
        for z in (15.103, 15.327):
            k.cyl(x+dx, _AXIS+side*5.178, z, .018, .02,
                  'iron', n=6, axis='Y', tier=2)
    k.box(x, _AXIS+side*5.176, 15.215, .196, .016, .078,
          '#008b90', tier=2)


def build(k):
    for side in (-1, 1):
        start = _WEST
        _pull_box(k, start-.30, side)
        _hanger(k, start+.25, side)
        cursor = start
        for bay, (span, count) in enumerate(_BAYS):
            for dx in (-.88, .88):
                _keeper(k, start+dx, side)
            for i in range(1, count+1):
                x = start+span*i/count
                last = i == count and bay == len(_BAYS)-1
                gap = 0 if last else .18 if i == count else .026
                _trough(k, cursor, x-gap/2, side)
                if not last:
                    _joint(k, x, side, gap, i == count)
                    _hanger(k, x, side, expansion=i == count)
                cursor = x+gap/2
            start += span
        for dx in (-.88, .88):
            _keeper(k, start+dx, side)
        _hanger(k, start-.25, side)
        _pull_box(k, start+.30, side)
