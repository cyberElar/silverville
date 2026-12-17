"""A02 · Hillside 公寓，陶土滴水鼻、折叠晾架和山墙外排水。"""

from math import cos as _cos, pi as _pi, sin as _sin
from random import Random as _Random


# Gardens.sill 的砂岩底面高 .342、顶面 .436、出墙 .205。
# 陶件只咬住前缘和下口，外端斜面泄水，背面的凹口截断回流。
_NOSE = ((.202, .430), (.202, .344), (.145, .344), (.145, .321),
         (.235, .321), (.241, .305), (.264, .305), (.264, .407), (.254, .420))
_CAP = ((1, 2, 3, 4), (4, 5, 6, 7), (0, 1, 4, 7, 8))
_CLAY = ('#b96f49', '#bf794e', '#b7724c', '#c18055')


def _sill(k, x, y, z, nx, ny, width, course):
    # 顺窗方向、外法向、上向构成右手系。分段烧制，接缝露出砂岩。
    count = 3 if width > 3 else 2
    pitch = (width + .205) / count
    n = len(_NOSE)
    faces = [tuple(reversed(f)) for f in _CAP]
    faces.extend(tuple(i+n for i in f) for f in _CAP)
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    for part in range(count):
        left = (part-count/2)*pitch
        vertices = [(x + ny*u + nx*v, y - nx*u + ny*v, z+h)
                    for u in (left+.005, left+pitch-.005) for v, h in _NOSE]
        k.mesh(vertices, faces, _CLAY[(course+part) % len(_CLAY)], tier=0)


def _towel(k, x, y, z, side, width, drop, color):
    # 毛巾双面绕过直径 24 mm 的横杆。绕杆段绷紧，向下逐渐放松成褶。
    # 每列为一个封闭截面，从靠墙侧下摆越过杆顶，再沿内表面返回。
    vertices, faces = [], []
    steps = 10
    for i in range(steps+1):
        t = i/steps
        u = (t-.5)*width
        wave = _sin(5*_pi*t+.4) + .34*_sin(9*_pi*t)
        length = drop + .024*(t-.5) + .012*_sin(3*_pi*t)

        def skin(r):
            def hem(sign, f):
                return (sign*(r + .014*f) + .018*wave*f,
                        -f*(length if sign > 0 else length*.72))

            return ([hem(-1, 1), hem(-1, .36)] +
                    [(-r*_cos(j*_pi/6), r*_sin(j*_pi/6)) for j in range(7)] +
                    [hem(1, .36), hem(1, 1)])

        profile = skin(.0285) + skin(.0125)[::-1]
        vertices.extend((x + side*u, y + side*v, z+h) for v, h in profile)

    # 截面按顺时针排列，褶面逐三角形封闭，端部仅用凸四边形。
    n = len(profile)
    for a in range(0, steps*n, n):
        for j in range(n):
            b, c = a+j, a+(j+1) % n
            faces.extend(((b, b+n, c+n), (b, c+n, c)))
    for j in range(n//2-1):
        cap = (j, j+1, n-2-j, n-1-j)
        faces.extend((cap, tuple(steps*n+i for i in reversed(cap))))
    k.mesh(vertices, faces, color, tier=1)


def _rack(k, x, y, z, side, towels):
    # 锚板落在 1.122 m 实墙内。折臂下方的撑杆将荷载传到下铰点。
    def at(u, out, dz=0):
        return x+u, y+side*out, z+dz

    for hand in (-1, 1):
        u = hand*.388
        k.box(*at(u, .011, -.187), .092, .026, .548, 'iron', bevel=.004)
        for dz in (.047, -.421):
            k.cyl(*at(u, .031, dz), .014, .016, 'steel', n=6, axis='Y', tier=2)
        k.box(*at(u, .308), .038, .572, .038, 'zinc', bevel=.005)
        k.box(*at(u, .592), .041, .026, .041, 'rubber', bevel=.004, tier=2)
        k.beam(at(u, .052, -.356), at(u, .472, -.018), .015, 'steel', n=10)
        for out, dz in ((.052, 0), (.052, -.356), (.472, -.018)):
            if out < .1:
                k.box(*at(u, .046, dz), .048, .05, .055, 'zinc', bevel=.006)
            k.cyl(*at(u, out, dz), .012, .064, 'brass', n=10, axis='X', tier=2)

    for out in (.115, .26, .405, .55):
        k.cyl(*at(0, out), .012, .748, 'steel', n=12, axis='X')
    for out, offset, width, drop, color in towels:
        _towel(k, *at(offset, out), side, width, drop, color)
        # 两枚木夹跨过毛巾和横杆，铜轴穿过夹背。
        for hand in (-1, 1):
            u = offset + hand*(width/2-.04)
            for jaw in (-1, 1):
                k.beam(at(u, out+jaw*.034, -.023),
                       at(u, out+jaw*.022, .079), .009, 'oak', tier=2)
            k.cyl(*at(u, out, .045), .009, .069, 'brass', n=10, axis='Y', tier=2)


# 层号从零起算。正面朝西，背面朝东。在不同住户间交替留空、单晒和双晒。
_DRYING = (
    (1, -1, ((.55, -.115, .39, .64, '#d99a63'), (.26, .11, .43, .49, 'fabric'))),
    (2, 1, ((.405, .035, .53, .69, '#779c9a'),)),
    (3, -1, ()),
    (4, 1, ((.55, -.18, .27, .41, 'fabric'), (.55, .145, .29, .51, '#b86551'))),
    (5, -1, ((.26, -.06, .49, .56, '#789390'), (.55, .13, .32, .46, 'fabric'))),
    (6, 1, ()),
    (7, -1, ((.405, .015, .54, .72, '#dfb375'),)),
    (8, 1, ((.55, -.04, .48, .59, 'fabric'),)),
    (9, -1, ((.26, .14, .34, .43, '#bb6f59'),)),
)


def _pipe(k, wall, side, y, ledge, roof):
    # 同一管径连续斜切，退台板外挑 .23，屋面板外挑 .24。
    # 斜段长宽比 1:1，交接截面的斜率为 tan(22.5°)。
    m = 2**.5 - 1
    path = ((.16, .81, 0),
            (.16, ledge-.54, m), (.36, ledge-.34, m),
            (.36, ledge+.19, -m), (.16, ledge+.39, -m),
            (.16, roof-.74, m), (.44, roof-.46, m), (.44, roof-.075, 0))
    n = 16
    vertices, faces = [], []
    for out, z, slope in path:
        for j in range(n):
            angle = j*2*_pi/n
            dx = .072*_cos(angle)
            vertices.append((wall+side*out+dx, y+.072*_sin(angle), z-side*dx*slope))
    for i in range(len(path)-1):
        for j in range(n):
            a, b = i*n+j, i*n+(j+1) % n
            faces.append((a, b, b+n, a+n))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(vertices)-n, len(vertices)))))
    k.mesh(vertices, faces, 'copper', tier=0)


def _hopper(k, wall, side, y, roof):
    # 锌板外缘距墙内侧 .10。导水槽底与屋面齐平，末端悬在可拆滤栅上方。
    x = wall+side*.44
    k.box(wall+side*.155, y, roof+.286, .51, .216, .018, 'zinc', tier=0)
    for hand in (-1, 1):
        k.box(wall+side*.155, y+hand*.096, roof+.324, .502, .016, .062, 'zinc')
    k.cyl(x, y, roof+.068, .077, .302, 'copper', n=20, top=.178, tier=0)
    k.cyl(x, y, roof+.221, .186, .034, 'patina', n=20, tier=0)
    k.cyl(x, y, roof+.239, .161, .016, 'iron', n=20)
    for j in range(-3, 4):
        v = j*.043
        length = 2*(.166**2-v*v)**.5
        k.box(x, y+v, roof+.253, length, .016, .016, 'zinc', bevel=.003, tier=2)
    # 两块耳板从斗身回接屋檐，减轻下方偏置弯头的受力。
    for hand in (-1, 1):
        k.box(wall+side*.306, y+hand*.085, roof+.15,
              .148, .024, .107, 'iron', bevel=.004)
        k.cyl(wall+side*.294, y+hand*.085, roof+.15,
              .015, .043, 'steel', n=6, axis='Y', tier=2)


def _drain(k, wall, side, y, level_h, setback):
    roof = .16+10*level_h
    x = wall+side*.16
    _pipe(k, wall, side, y, .16+setback*level_h, roof)
    _hopper(k, wall, side, y, roof)
    for level in range(10):
        z = .16+level*level_h+1.48
        # 每层一个双耳抱箍，下方留出拆卸套筒的行程。
        k.box(wall+side*.012, y, z, .028, .092, .204, 'iron', bevel=.005)
        k.cyl(wall+side*.055, y, z, .021, .068, 'steel', n=10, axis='X')
        k.cyl(x, y, z, .086, .05, 'zinc')
        for hand in (-1, 1):
            k.cyl(wall+side*.033, y, z+hand*.071, .013, .016, 'steel',
                  n=6, axis='X', tier=2)
            k.box(x, y+hand*.098, z, .026, .04, .042, 'zinc', tier=2)
            k.cyl(x, y+hand*.102, z, .009, .046, 'brass', n=6, axis='X', tier=2)
        if level:
            k.cyl(x, y, z-.47, .079, .092, 'copper')
            k.cyl(x, y, z-.429, .083, .019, 'patina', tier=2)

    # 地面为 yard +.155。加厚铸铁护脚和朝外的清扫口，接埋地管。
    k.cyl(x, y, .49, .087, .68, 'iron', tier=0)
    k.cyl(x, y, .828, .101, .072, 'patina')
    k.cyl(x, y, .18, .132, .056, 'iron')
    for j in range(4):
        a = (j+.5)*_pi/2
        k.cyl(x+.109*_cos(a), y+.109*_sin(a), .214, .011, .016, 'steel', n=6, tier=2)
    k.cyl(x+side*.09, y, .512, .059, .091, 'iron', axis='X')
    k.cyl(x+side*.142, y, .512, .075, .024, 'zinc', axis='X')
    k.cyl(x+side*.165, y, .512, .028, .029, 'brass', n=6, axis='X', tier=2)


def build(k):
    lot = k.lot
    if k.code != 'A02' or lot['seed'] != 642724:
        return
    # _Lot.apartment 的前两次抽样决定层高和退台，lot.h 是规划值。
    rng = _Random(lot['seed'])
    level_h, setback = rng.uniform(3.06, 3.45), rng.randrange(6, 10)
    span = min(lot['w']-4, 25.5)
    front, rear = -lot['d']/2+3.25, min(lot['d']/2-2.1, 8.6)
    center = (front+rear)/2
    for level in range(10):
        z = .16+level*level_h  # _Lot.pt 的基准面
        retreat = 1.32 if level >= setback else 0
        depth = rear-front-2*retreat
        for side in (-1, 1):
            y = center+side*depth/2
            for j in range(-2, 3):
                if not level and side < 0 and not j:
                    continue  # 入口
                _sill(k, j*span/5, y, z, 0, side, span/5*.78, level+j)
            for j in (-1, 0, 1):
                _sill(k, side*span/2, center+j*depth/3, z, side, 0,
                      depth/3*.49, level-j)
    for level, face, towels in _DRYING:
        # 随阳台每三层换端，取内侧窗间墙，远离端头花槽。
        x = face*(1 if level % 6 < 3 else -1)*span/10
        y = (front if face < 0 else rear) - face*(1.32 if level >= setback else 0)
        _rack(k, x, y, .16+level*level_h+1.82, face, towels)
    for side in (-1, 1):
        _drain(k, side*span/2, side, center+side*2.46, level_h, setback)
