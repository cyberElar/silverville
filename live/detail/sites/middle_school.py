"""S2 初中。坐标沿用 campus 父组，局部 Y 与 civic.js 的 z 反向。"""

from math import cos as _cos, pi as _pi, sin as _sin


_FLOOR = .36
_PITCH = 4.25
_MAIN_ROOF = _FLOOR + 4 * _PITCH + .86
_WING_ROOF = _FLOOR + 3 * _PITCH + .86
_TEAL = '#21766f'
_AMBER = '#dc9236'


def _prism(k, section, delta, mat, tier):
    """凸截面的正向拉伸。截面法向指向 delta。"""
    n = len(section)
    vertices = section + [(x + delta[0], y + delta[1], z + delta[2])
                          for x, y, z in section]
    faces = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(vertices, faces, mat, tier=tier)


def _span(k, left, right, yz, mat, tier):
    _prism(k, [(left, y, z) for y, z in yz], (right - left, 0, 0), mat, tier)


def _sunshades(k, grid, head, eave):
    # 地块已转 157.46°，Y+ 立面朝西南。分跨留缝，翼片向室外找坡。
    # 层间实墙凸 .26，顶层檐口凸 .55，挑臂外缘保持同一直线。
    wall = 26 + (.55 if eave else .26)
    root = wall + .05
    for x in grid:
        k.box(x, wall + .025, head + .285, .23, .05, .52, 'iron', tier=0)
        k.box(x, (root + 27.64) / 2, head + .10, .14, 27.64 - root, .11,
              _TEAL, tier=0)
        k.beam((x, root, head + .46), (x, 27.49, head + .15), .023, 'steel')
        for dx in (-.075, .075):
            k.cyl(x + dx, root + .014, head + .46, .024, .028,
                  'steel', n=6, axis='Y', tier=2)
        k.cyl(x, 27.55, head + .168, .023, .026, 'brass', n=6, tier=2)

    for a, b in zip(grid, grid[1:]):
        for i in range(3):
            # 檐口处缩短进深，三片的前缘均落在挑臂上。
            step = (27.62 - root) / 3
            y = root + i * step + .035
            tip = root + (i + 1) * step - .025
            _span(k, a + .035, b - .035, [
                (y, head + .216), (tip - .065, head + .155),
                (tip, head + .155), (tip, head + .188),
                (y, head + .296)], 'porcelain' if i < 2 else 'patina', 0)


def _west_fins(k, ymin, span, bays, floors):
    # 两栋的西偏北立面同在 X=36.5。端部收进角柱，缝内两面各自收头。
    wall = 36.5
    for i in range(bays + 1):
        y = ymin + min(span - .68, max(.68, i * span / bays))
        for level in range(floors):
            head = _FLOOR + (level + 1) * _PITCH
            low = head - .7 * _PITCH - .06
            high = head if level == floors - 1 else head + .09
            # 偏转翼片截挡下午低角度斜光，压边朝外，根部夹在两只托座间。
            section = [(wall + u, y + v, low) for u, v in (
                (.36, -.046), (1.075, -.375), (1.12, -.347),
                (1.095, -.31), (.36, .056))]
            _prism(k, section, (0, 0, high - low), _TEAL, 0)
            for side, end in ((-1, low), (1, high)):
                back = wall + (.55 if side == 1 and level == floors - 1 else .26)
                k.box((back + 37.24) / 2, y - .085, end + side * .055,
                      37.24 - back, .285, .11, 'zinc', tier=0)
                k.cyl(37.13, y - .12, end + side * .125, .039, .03,
                      'steel', n=6, tier=2)
            k.box(37.255, y - .095, low - .055, .03, .205, .07, _AMBER)


def _high_window(k, left, right, face, side, head):
    # facade() 的玻璃中心距墙 .033，半厚 .016。保留原玻璃和亮窗。
    # 下部中梃在横档处收头，高窗中央加强梃把推杆荷载传到第三只铰链。
    x = (left + right) / 2
    width = right - left
    y = face + side * .049
    sill = head - .7 * _PITCH + .012
    rail = head - .735
    k.box(x, y + side * .032, (sill + rail - .04) / 2,
          .057, .064, rail - .04 - sill, 'zinc')
    k.box(x, y + side * .043, rail, width, .086, .08, 'porcelain')
    k.box(x, y + side * .032, head - .049, width, .064, .074, 'zinc')
    k.box(x, y + side * .032, (head - .086 + rail + .04) / 2,
          .057, .064, head - .086 - rail - .04, 'zinc')
    for offset in (-.37, 0, .37):
        k.cyl(x + offset * width, y + side * .081, head - .049,
              .026, .195, 'steel', axis='X', n=10, tier=2)
    # 闭合状态的限位开窗器，壳体固定在横档，推杆接上扇下缘。
    k.box(x, y + side * .129, rail, .42, .086, .076, 'iron', bevel=.01, tier=2)
    k.box(x, y + side * .084, rail + .126, .12, .04, .058, 'zinc', tier=2)
    k.beam((x, y + side * .14, rail + .031),
           (x, y + side * .091, rail + .119), .016, 'steel', tier=2)


def _classrooms(k):
    # 31 / 5 四舍五入为 6 跨。遮阳托座在角柱中部，玻璃按实际净宽。
    axes = [5.5 + i * 31 / 6 for i in range(7)]
    supports = [6.02, *axes[1:-1], 35.98]
    for level in range(4):
        head = _FLOOR + (level + 1) * _PITCH
        _sunshades(k, supports, head, level == 3)
        for i, (a, b) in enumerate(zip(axes, axes[1:])):
            left = a + (1.195 if i == 0 else .2) + .012
            right = b - (1.195 if i == 5 else .2) - .012
            _high_window(k, left, right, 26, 1, head)
            # 入口朝院内，底层无窗，东侧四跨以外是侧翼间的窄缝。
            if level and i < 4:
                _high_window(k, left, right, 6, -1, head)
    _west_fins(k, 6, 20, 4, 4)
    _west_fins(k, -13, 18, 5, 3)


def _helix(k):
    # 门楣上的教学模型，横向 2.5 圈，十对碱基一圈。每半圈固定一次。
    last = None
    pairs = (('brass', 'porcelain'), ('patina', _AMBER),
             ('porcelain', 'brass'), (_AMBER, 'patina'))
    for i in range(26):
        x = 11 + i * .32
        angle = i * _pi / 5
        y, z = .22 * _cos(angle), .22 * _sin(angle)
        center = (x, 1.46, 4.36)
        ends = [(x, 1.46 + s * y, 4.36 + s * z) for s in (-1, 1)]
        if i % 5 == 0:
            k.cyl(x, 1.775, 4.36, .102, .05, 'iron', axis='Y')
            k.cyl(x, 1.738, 4.36, .036, .024, 'steel', axis='Y')
        for j, end in enumerate(ends):
            if last:
                k.beam(last[j], end, .031, 'porcelain' if j else 'brass', tier=1)
            k.cyl(*end, .053, .092, 'steel', axis='Y', n=10, tier=1)
            k.beam(end, center, .021, pairs[i % 4][j], tier=2)
        last = ends


def _entrance(k):
    # portal(15, -6, 11, 4)：门玻璃外表面 Y=5.6，中梃宽 .24，
    # 雨棚底 4.01，前沿 Y=1.8。门扇与侧亮分开，原柱之间不落新支撑。
    for s in (-1, 1):
        k.box(15 + s * 1.42, 5.54, 1.61, .085, .12, 2.5, 'steel')
        k.box(15 + s * 1.788, 5.54, 2.91, 3.336, .12, .10, 'iron')
        x = 15 + s * .36
        for z in (1.16, 1.93):
            k.cyl(x, 5.58, z, .066, .04, 'iron', axis='Y')
            k.cyl(x, 5.495, z, .029, .13, 'steel', axis='Y')
        k.cyl(x, 5.43, 1.545, .032, .90, 'brass')
        for u in (1.46, 3.72):
            k.box(15 + s * u, 3.66, 3.957, .17, 2.48, .106, 'iron', tier=1)
            k.box(15 + s * u, 3.66, 3.887, .105, 2.38, .034, 'light', tier=2)
    _helix(k)


def _monitor(k, y):
    # 侧翼屋面两组对向排风百叶。两侧山墙承托折板，检修面朝两端。
    z = _WING_ROOF
    k.box(31, y, z + .10, 2.82, 1.88, .20, 'concrete', bevel=.032, tier=0)
    k.box(31, y, z + .335, 2.58, 1.64, .27, 'zinc', tier=0)
    k.box(31, y, z + .50, 2.71, 1.79, .06, 'steel', tier=0)
    k.box(31, y, z + 1.05, 2.40, 1.06, 1.04, 'rubber', tier=0)
    for side in (-1, 1):
        x = 31 + side * 1.25
        k.box(x, y, z + 1.05, .10, 1.64, 1.04, _TEAL, tier=0)
        k.box(x + side * .067, y, z + 1.03, .034, 1.23, .76, 'steel', tier=1)
        for dy in (-.52, .52):
            for h in (.74, 1.32):
                k.cyl(x + side * .099, y + dy, z + h, .027, .03,
                      'iron', axis='X', n=6, tier=2)
        k.box(x + side * .108, y + .40, z + 1.03, .048, .058, .22, 'iron', tier=2)
        for row in range(6):
            h = z + .565 + row * .155
            inner, outer = y + side * .555, y + side * .844
            blade = [(inner, h + .123), (outer, h), (outer, h + .032),
                     (inner, h + .17)]
            _span(k, 29.8, 32.2, blade[::side], 'porcelain', 1)
    _span(k, 29.52, 32.48, [
        (y - 1.06, z + 1.57), (y + 1.06, z + 1.57),
        (y + 1.06, z + 1.64), (y, z + 1.88), (y - 1.06, z + 1.64)], 'zinc', 0)
    k.box(31, y, z + 1.89, 3.0, .115, .054, 'steel', bevel=.01)


def _cup(k, x, y, z, angle):
    # 杯口沿圆周切线，外壳和内腔共用卷边，极点收为单顶点。
    c, s = _cos(angle), _sin(angle)
    x, y = x + .42 * c, y + .42 * s

    def point(u, v, t):
        return x + c * u - s * t, y + s * u + c * t, z - v

    k.beam(point(-.36, 0, -.04), point(-.105, 0, -.04), .015, 'steel')
    n = 12
    vertices = [point(0, 0, -.12)]
    faces = []
    for radius, stops in ((.12, (1, 2, 3, 4)), (.102, (4, 3, 2, 1))):
        for stop in stops:
            r = radius * _sin(stop * _pi / 8)
            t = -radius * _cos(stop * _pi / 8)
            start = len(vertices)
            for i in range(n):
                a = i * 2 * _pi / n
                vertices.append(point(r * _cos(a), r * _sin(a), t))
                p, q = start + i, start + (i + 1) % n
                faces.append((0, q, p) if start == 1 else (p - n, q - n, q, p))
    pole = len(vertices)
    vertices.append(point(0, 0, -.102))
    for i in range(n):
        faces.append((start + i, start + (i + 1) % n, pole))
    k.mesh(vertices, faces, _AMBER, tier=1)


def _weather_station(k):
    # 光伏阵列的 X 范围是 10..32，仪器位于其东侧的无板区。
    x, y, z = 7.75, 17, _MAIN_ROOF
    k.box(x, y, z + .125, 1.14, 1.14, .25, 'concrete', bevel=.035, tier=0)
    k.box(x, y, z + .295, .84, .84, .09, 'iron', tier=0)
    for dx in (-.32, .32):
        for dy in (-.32, .32):
            k.cyl(x + dx, y + dy, z + .378, .044, .076, 'steel', n=6, tier=2)
            k.beam((x + dx * .8, y + dy * .8, z + .34),
                   (x, y, z + .97), .032, 'zinc')
    k.cyl(x, y, z + 1.95, .081, 3.22, 'steel', top=.045, tier=0)
    # 通风式辐射罩，盘片与顶盖间均留 .026 的通风缝。
    k.cyl(x, y, z + 1.43, .105, .15, 'iron')
    k.cyl(x, y + .48, z + 1.43, .034, .87, 'zinc', axis='Y')
    k.cyl(x, y + .88, z + 1.7405, .068, .621, 'steel')
    for i in range(7):
        k.cyl(x, y + .88, z + 1.596 + .068 * i, .205, .042,
              'porcelain', top=.16, tier=1)
    k.cyl(x, y + .88, z + 2.088, .23, .074, 'porcelain', top=.122)
    # 风向标指向来风。只把正南向量反转到地块坐标，不转换建筑坐标。
    h = z + 2.63
    u, v = -_sin(k.lot['a']), -_cos(k.lot['a'])
    k.cyl(x, y, h, .096, .30, 'iron', tier=0)
    k.beam((x - .835 * u, y - .835 * v, h),
           (x + .835 * u, y + .835 * v, h), .026, 'steel', tier=0)
    for mat, profile in (
        (_AMBER, [(.74, -.13), (1.07, 0), (.74, .13)]),
        (_TEAL, [(-1.01, -.24), (-.47, -.07), (-.47, .07), (-1.01, .24)]),
    ):
        section = [(x + t * u - .022 * v, y + t * v + .022 * u, h + dz)
                   for t, dz in profile]
        _prism(k, section, (.044 * v, -.044 * u, 0), mat, 0)
    k.cyl(x, y, z + 3.63, .103, .19, 'iron', top=.085, tier=0)
    for i in range(3):
        _cup(k, x, y, z + 3.63, i * 2 * _pi / 3)


def build(k):
    if k.code != 'S2':
        return
    _classrooms(k)
    _entrance(k)
    for y in (-7.6, .1):
        _monitor(k, y)
    _weather_station(k)
