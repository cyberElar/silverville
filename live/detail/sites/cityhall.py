"""旧城区 C1。局部 +Y 指向后墙，门廊朝 -Y，所有尺寸均在地块缩放前。"""

from math import atan as _atan, cos as _cos, sin as _sin, sqrt as _sqrt, tau as _tau


def _sweep(k, sections, mat, tier, *, closed=True):
    """逆时针扫掠，截面按（向外距离，高度）逆时针排列。"""
    m, n = len(sections), len(sections[0])
    faces = []
    for i in range(m if closed else m-1):
        a, b = i * n, (i + 1) % m * n
        for j in range(n):
            t = (j + 1) % n
            faces.append((a + j, b + j, b + t, a + t))
    if not closed:
        faces.extend([tuple(range(n)), tuple(reversed(range((m-1)*n, m*n)))])
    k.mesh([v for section in sections for v in section], faces, mat, tier=tier)


def _ring(k, point, profile, mat, n=48, tier=1):
    sections = []
    for i in range(n):
        a = _tau * i / n
        sections.append([point(r * _cos(a), r * _sin(a), h) for r, h in profile])
    _sweep(k, sections, mat, tier)


def _dial(k, ux, uy):
    # 对应 civic.js 的 pt(u, 22+v, r)。表面朝向 (uy,-ux,0)。
    def point(u, v, r):
        return ux*u + uy*r, 12 + uy*u - ux*r, 22 + v

    # 旧表框是外接半径 3.32 的二十边形，内切半径 3.279；白盘外缘 2.84。
    _ring(k, point, [(2.87, 5.205), (3.22, 5.205), (3.22, 5.253),
                     (3.16, 5.29), (2.92, 5.29), (2.87, 5.25)], 'copper', 72, 0)
    _ring(k, point, [(2.92, 5.288), (2.99, 5.288), (2.975, 5.334),
                     (2.94, 5.334)], 'brass', 72)

    # 原盘正面 r=5.34。珐琅盖过二十边形角点，卷边扣住盖板及外圈。
    # 内轨避开长针的扫掠包络，外轨与最长的整点刻度也留有间距。
    k.beam(point(0, 0, 5.334), point(0, 0, 5.36), 2.858, 'porcelain', n=96, tier=0)
    _ring(k, point, [(2.864, 5.352), (2.864, 5.28), (2.924, 5.28),
                     (2.924, 5.318), (2.88, 5.378), (2.831, 5.378),
                     (2.831, 5.352)], 'copper', 96, 0)
    for inner, outer, mat in ((2.272, 2.296, 'iron'), (2.754, 2.787, 'brass')):
        _ring(k, point, [(inner, 5.357), (outer, 5.357), (outer, 5.378),
                         (inner, 5.378)], mat, 96, 1)

    def mark(outline, back, front, mat, tier):
        # 刻度底面和顶面均为凸多边形，径向从十二点顺时针量起。
        vertices = [point(c*x + s*y, c*y - s*x, r)
                    for r in (back, front) for x, y in outline]
        n = len(outline)
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        for j in range(n):
            t = (j + 1) % n
            faces.append((j, t, n+t, n+j))
        k.mesh(vertices, faces, mat, tier=tier)

    for minute in range(60):
        a = minute * _tau / 60
        c, s = _cos(a), _sin(a)
        if minute % 5:
            mark([(-.019, 2.57), (.019, 2.57), (.026, 2.72), (-.026, 2.72)],
                 5.357, 5.394, 'iron', 1)
            continue
        # 原长针轴线末端半径 2.138，加上针身仍在 2.32 以内。
        w = .122 if minute % 15 == 0 else .084
        mark([(0, 2.36), (w, 2.48), (w, 2.72), (-w, 2.72), (-w, 2.48)],
             5.357, 5.41, 'iron', 0)
        mark([(0, 2.43), (.48*w, 2.54), (0, 2.68), (-.48*w, 2.54)],
             5.407, 5.43, 'brass', 2)
        k.beam(point(3.083*s, 3.083*c, 5.286), point(3.083*s, 3.083*c, 5.334),
               .048, 'brass', n=6, tier=2)

    # 两根旧指针共轴，压帽伸出针身最外面 5.66。
    k.beam(point(0, 0, 5.335), point(0, 0, 5.695), .266, 'brass', n=24, tier=0)
    k.beam(point(0, 0, 5.693), point(0, 0, 5.742), .168, 'iron', n=16)
    k.beam(point(0, 0, 5.74), point(0, 0, 5.79), .094, 'brass', n=6, tier=2)


def _cornice(k, y, x_half, y_half, bottom, nx, ny):
    # 四角斜接。檐板原高 1，齿饰顶住托线，下部留出阴影缝。
    def course(profile, mat, tier):
        _sweep(k, [[(sx*(x_half+r), y+sy*(y_half+r), bottom+z) for r, z in profile]
                   for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))], mat, tier)

    course([(-.006, .65), (.17, .65), (.28, .76), (.28, .88), (-.006, .88)],
           'stone', 0)
    course([(-.006, .88), (.32, .88), (.32, .94), (.10, .985), (-.006, .985)],
           'patina', 0)
    course([(-.006, .094), (.087, .094), (.125, .132), (.125, .189),
            (-.006, .189)], 'copper', 1)
    for side in (-1, 1):
        for i in range(nx):
            x = x_half*((2*i+1)/nx - 1)
            k.box(x, y+side*(y_half+.09), bottom+.49, .36, .19, .32,
                  'porcelain', bevel=.023, tier=1)
        for i in range(ny):
            v = y_half*((2*i+1)/ny - 1)
            k.box(side*(x_half+.09), y+v, bottom+.49, .19, .36, .32,
                  'porcelain', bevel=.023, tier=1)


def _crown(k):
    # blocks.js 使用零细分二十面体。顶脊为东西向直线，不能贴球面布肋。
    phi = (1 + _sqrt(5)) / 2
    a = 1 / _sqrt(1 + phi*phi)
    b = phi*a
    peak, hip = 27+5.7*b, 27+5.7*a
    lip = 27.10
    for sx in (-1, 1):
        ridge = sx*5.25*a, 12, peak
        k.beam((sx*.69, 12, peak), ridge, .079, 'copper', n=10, tier=0)
        for sy in (-1, 1):
            shoulder = 0, 12+sy*5.25*b, hip
            eave = sx*5.25*b, 12+sy*5.25*a, 27
            k.beam(ridge, shoulder, .061, 'copper', tier=0)
            for start in (ridge, shoulder):
                t = (start[2]-lip)/(start[2]-27)
                end = tuple(p + (q-p)*t for p, q in zip(start, eave))
                k.beam(start, end, .059, 'copper', tier=0)
        k.beam((0, 12+sx*5.25*b, lip), (0, 12+sx*5.25*b, hip),
               .059, 'copper', tier=0)

    # 折面鞍座补上旧旗杆底端 z=32 到顶脊之间的空隙。底面沿脊分两半。
    slope = (peak-hip)/(5.25*b)
    vertices = []
    for top in (False, True):
        for i in range(8):
            x, y = .74*_cos(i*_tau/8), .74*_sin(i*_tau/8)
            vertices.append((x, 12+y, 31.98 if top else peak-slope*abs(y)-.008))
    faces = [(4, 3, 2, 1, 0), (0, 7, 6, 5, 4), tuple(range(8, 16))]
    faces.extend((i, (i+1)%8, 8+(i+1)%8, 8+i) for i in range(8))
    k.mesh(vertices, faces, 'patina', tier=0)
    k.cyl(0, 12, 32.14, .52, .32, 'copper', n=16, top=.302, tier=0)
    k.cyl(0, 12, 32.35, .326, .105, 'brass', n=16)
    for i in range(8):
        angle = i*_tau/8
        k.cyl(.62*_cos(angle), 12+.62*_sin(angle), 32, .038, .043,
              'brass', n=6, tier=2)
    k.cyl(0, 12, 38.54, .265, .09, 'copper', n=16)
    k.cyl(0, 12, 38.69, .19, .21, 'brass', n=16, top=.044)


def _tower(k):
    for ux, uy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        _dial(k, ux, uy)
    _cornice(k, 12, 5.5, 5.5, 26.1, 12, 12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = 4.8*sx, 12+4.8*sy
            k.box(x, y, 21.28, .66, .66, 8.78, 'stone', bevel=.048, tier=0)
            k.box(x, y, 25.715, .81, .81, .095, 'copper', bevel=.016)
            k.box(x, y, 25.93, .99, .99, .34, 'porcelain', bevel=.05, tier=0)
    _crown(k)


def _rose(k):
    # 前山墙的八芒罗盘。长短铜片的中脊向外折起，留出釉色底板。
    def point(x, z, depth):
        return x, 2.75-depth, 16.38+z

    k.cyl(0, 2.702, 16.38, 1.08, .104, 'patina', n=48, axis='Y', tier=0)
    _ring(k, point, [(.91, .097), (1.076, .097), (1.05, .169),
                     (.976, .192), (.91, .15)], 'brass', tier=0)
    for i in range(8):
        a = _tau*i/8
        c, s = _cos(a), _sin(a)
        r = .84 if i % 2 == 0 else .593
        outline = [(0, .11), (.115, .303), (0, r), (-.115, .303)]
        vertices = [point(c*x+s*z, c*z-s*x, d) for d in (.097, .143) for x, z in outline]
        vertices.append(point(.303*s, .303*c, .245))
        faces = [(3, 2, 1, 0)]
        for j in range(4):
            t = (j+1) % 4
            faces.extend([(j, t, t+4, j+4), (j+4, t+4, 8)])
        k.mesh(vertices, faces, 'brass' if i % 2 == 0 else 'porcelain', tier=1)
    k.cyl(0, 2.562, 16.38, .167, .18, 'copper', n=24, axis='Y')
    k.cyl(0, 2.45, 16.38, .104, .05, 'brass', n=12, axis='Y', tier=2)


def _roof(k):
    _cornice(k, 13, 13.65, 10.15, 13.86, 30, 22)
    # gable 底部 14.86，半跨 13.75，坡高 3.30；塔身占 x=±5、y=7..17。
    def roof(x):
        return 18.16 - .24*abs(x)

    for start, end in ((2.75, 7), (17, 23.25)):
        k.beam((0, start, 18.16), (0, end, 18.16), .123, 'copper', n=12, tier=0)
    for side in (-1, 1):
        for y in (2.75, 23.25):
            k.beam((0, y, 18.16), (13.75*side, y, 14.86), .09, 'copper', tier=0)
        # 泛水在转角壁柱处收头，咬口沿落水方向，不穿过塔楼。
        for y in (7, 17):
            k.bar((0, y, 18.22), (4.49*side, y, roof(4.49)+.06),
                  .16, .19, 'copper')
        k.box(5.094*side, 12, 17.018, .206, 8.96, .184, 'copper', bevel=.016)
        for i in range(20):
            y = 3.5+i
            x = 5.19 if 7 < y < 17 else .104
            k.bar((side*x, y, roof(x)+.025), (13.714*side, y, roof(13.714)+.025),
                  .046, .08, 'patina')
            k.box(side*13.75, y, 14.828, .094, .082, .132, 'copper',
                  bevel=.01, tier=2)
    _rose(k)


def _column(k, x):
    # 原十棱柱下粗上细，半径 .75 → .58；各条线脚只套在柱端。
    def point(u, v, z):
        return x+u, 3.85+v, z

    k.box(x, 3.85, 1.995, 1.86, 1.86, .27, 'stone', bevel=.047, tier=0)
    _ring(k, point, [(.694, 2.127), (.858, 2.127), (.89, 2.194), (.89, 2.27),
                     (.81, 2.36), (.79, 2.458), (.694, 2.458)], 'porcelain', 30, 0)
    _ring(k, point, [(.69, 2.455), (.81, 2.455), (.805, 2.512),
                     (.69, 2.512)], 'brass', 30, 1)
    _ring(k, point, [(.535, 13.052), (.664, 13.052), (.68, 13.136),
                     (.535, 13.136)], 'copper', 30, 1)
    _ring(k, point, [(.531, 13.134), (.645, 13.134), (.674, 13.296),
                     (.794, 13.428), (.861, 13.51), (.861, 13.592),
                     (.531, 13.592)], 'stone', 30, 0)
    k.box(x, 3.85, 13.725, 1.85, 1.85, .27, 'porcelain', bevel=.046, tier=0)


def _lantern(k, x):
    # 壁灯背板固定在实墙，向下的灯罩位于挑臂下方。
    k.box(x, 6.945, 5.09, .38, .116, .85, 'iron', bevel=.022, tier=0)
    for dx in (-.125, .125):
        for dz in (-.333, .333):
            k.cyl(x+dx, 6.873, 5.09+dz, .025, .034, 'brass', n=6, axis='Y', tier=2)
    y = 6.196
    k.box(x, 6.54, 5.34, .1, .71, .102, 'brass', bevel=.012, tier=0)
    k.beam((x, 6.9, 4.866), (x, 6.38, 5.323), .039, 'iron')
    k.cyl(x, y, 5.223, .06, .242, 'iron', n=12, tier=0)
    k.cyl(x, y, 5.003, .36, .205, 'copper', n=8, top=.096, tier=0)
    k.cyl(x, y, 4.873, .378, .06, 'brass', n=8, tier=0)
    k.cyl(x, y, 4.459, .203, .772, 'light', n=8, top=.272, tier=0)
    k.cyl(x, y, 4.036, .243, .08, 'brass', n=8)
    k.cyl(x, y, 3.928, .072, .14, 'copper', n=8, top=.223)
    k.cyl(x, y, 3.826, .047, .074, 'brass', n=8, top=.087, tier=2)
    k.cyl(x, y, 5.127, .099, .05, 'brass', n=8, tier=2)
    for i in range(8):
        c, s = _cos(i*_tau/8), _sin(i*_tau/8)
        k.beam((x+.21*c, y+.21*s, 4.067), (x+.28*c, y+.28*s, 4.849),
               .019, 'iron', tier=2)


def _bead(k, x, z, w, h, y, width, mat, tier=1):
    """正立面四角斜接的压条，w、h 为外尺寸，y 是安装面。"""
    profile = [(-width, .003), (0, .003), (0, -.021),
               (-width*.35, -.044), (-width, -.023)]
    _sweep(k, [[(x+sx*(w/2+r), y+d, z+sz*(h/2+r)) for r, d in profile]
               for sx, sz in ((1, -1), (1, 1), (-1, 1), (-1, -1))], mat, tier)


def _pull(k, x):
    # 深色护板衬出黄铜握杆。两只穿栓底座将杆心挑出门面约 142 mm。
    k.box(x, 6.55, 3.2, .196, .044, 1.27, 'iron', bevel=.008)
    _bead(k, x, 3.2, .18, 1.242, 6.528, .018, 'brass', 2)
    for sign in (-1, 1):
        z = 3.28+sign*.345
        k.cyl(x, 6.503, z, .071, .056, 'brass', n=16, axis='Y')
        k.cyl(x, 6.429, z, .042, .101, 'brass', n=12, axis='Y')
        k.cyl(x, 6.383, z, .058, .127, 'brass', n=16)
        k.cyl(x, 6.383, z+sign*.089, .049, .053, 'copper', n=12, tier=2)
        k.cyl(x, 6.383, z-sign*.082, .046, .042, 'brass', n=16, tier=2)
        for dx in (-.046, .046):
            k.cyl(x+dx, 6.519, 3.2+sign*.55, .014, .02, 'brass', n=8, axis='Y', tier=2)
    k.cyl(x, 6.383, 3.28, .033, .573, 'brass', n=16)
    # 只在主动扇设锁芯，钥匙从握杆下方插入。
    if x > 0:
        k.cyl(x, 6.51, 2.726, .048, .04, 'brass', n=16, axis='Y', tier=2)
        k.box(x, 6.485, 2.726, .015, .013, .051, 'iron', tier=2)


def _leaf(k, side):
    # 门扇各宽 1.46，合缝与门底均留 18 mm 左右的局部间隙。
    # 门芯向内收，玻璃分格后仍可见原深蓝玻璃；两侧梃贯通上下。
    x = .739*side
    for u, w in ((.144, .27), (1.359, .22)):
        k.box(side*u, 6.66, 3.784, w, .18, 3.812, 'walnut', bevel=.023, tier=0)
    mid = .764*side
    for z, h in ((2.098, .44), (3.087, .206), (5.58, .22)):
        k.box(mid, 6.66, z, .97, .18, h, 'walnut', bevel=.019, tier=0)

    # 踢板与下绦环板分开收边，螺钉落在横档和边梃上。
    k.box(x, 6.551, 2.095, 1.372, .043, .338, 'brass', bevel=.008, tier=0)
    for dx in (-.628, 0, .628):
        for dz in (-.115, .115):
            k.cyl(x+dx, 6.524, 2.095+dz, .014, .014, 'copper', n=8, axis='Y', tier=2)
    k.box(mid, 6.684, 2.651, .97, .131, .666, 'oak', bevel=.022, tier=0)
    _bead(k, mid, 2.651, .97, .666, 6.62, .082, 'walnut')
    k.box(mid, 6.579, 2.651, .771, .084, .468, 'walnut', bevel=.016)
    _bead(k, mid, 2.651, .71, .406, 6.537, .024, 'brass', 2)

    # 上部通视窗，细铜压条内分成两列，下部大格，上部小格。
    _bead(k, mid, 4.33, .97, 2.28, 6.647, .059, 'brass')
    k.box(mid, 6.686, 4.33, .053, .132, 2.17, 'oak', bevel=.009)
    for dx in (-.226, .226):
        k.box(mid+dx, 6.686, 4.932, .402, .132, .064, 'oak', bevel=.011)
    k.box(.043*side, 6.556, 3.984, .03, .032, 3.34, 'brass', bevel=.006)
    for z in (2.495, 3.746, 5.193):
        for j in (-1, 0, 1):
            k.cyl(1.482*side, 6.556, z+j*.107, .047, .103,
                  'copper' if j == 0 else 'brass', n=12, tier=2)
        k.box(1.399*side, 6.556, z, .134, .033, .132, 'copper', bevel=.006, tier=2)
    _pull(k, .161*side)


def _fanlight(k):
    # 起拱线与过梁上沿齐平，整扇拱顶托住下一道横档。
    spring = 5.92

    def arch(profile, mat, tier, n=48):
        sections = []
        for i in range(n+1):
            a = i*_tau/(2*n)
            sections.append([(r*_cos(a), y, spring+r*_sin(a)) for r, y in profile])
        _sweep(k, sections, mat, tier, closed=False)

    arch([(1.384, 6.75), (1.5, 6.75), (1.5, 6.565),
          (1.442, 6.52), (1.384, 6.565)], 'walnut', 0)
    arch([(1.392, 6.562), (1.428, 6.562), (1.428, 6.522), (1.392, 6.522)], 'brass', 1)
    arch([(.845, 6.749), (.921, 6.749), (.921, 6.588), (.845, 6.588)], 'copper', 1)
    arch([(.236, 6.75), (.344, 6.75), (.344, 6.547),
          (.29, 6.498), (.236, 6.547)], 'brass', 0, 24)

    def spoke(a, start, end, w, mat):
        # 同一角度处内外两段各自榫入弧框，截面横向沿 Y。
        def point(r):
            return r*_cos(a), 6.666, spring+r*_sin(a)

        if abs(_cos(a)) < 1e-8:
            # 正竖杆的水平截面沿 X、Y，独立指定窗棂正宽和进深。
            k.box(0, 6.666, spring+(start+end)/2, w, .14, end-start, mat)
        else:
            k.bar(point(start), point(end), .14, w, mat)

    for i in range(1, 16):
        a = i*_tau/32
        if i % 2 == 0:
            spoke(a, .339, .849, .059, 'brass')
            spoke(a, .917, 1.389, .059, 'brass')
            k.cyl(.883*_cos(a), 6.574, spring+.883*_sin(a), .035, .034,
                  'brass', n=8, axis='Y', tier=2)
        else:
            spoke(a, .917, 1.389, .036, 'oak')
    for side in (-1, 1):
        k.bar((side*1.057, 6.68, spring+1.057), (side*1.498, 6.68, spring+1.498),
              .129, .065, 'walnut')


def _entrance(k):
    # 利用原 7.28 × 10.08 的玻璃板作退进的窗面，框料止于旧门套内沿。
    # 两扇门外开半径约 1.46，门前到扶手回头仍有 2.7 以上的纵深。
    for side in (-1, 1):
        _leaf(k, side)
        for x, w in ((1.6, .21), (3.554, .172)):
            k.box(side*x, 6.632, 6.9, w, .24, 10.08, 'walnut', bevel=.023, tier=0)
            k.box(side*x, 6.493, 6.9, .049, .042, 10.008, 'brass', bevel=.007)
        # 固定侧窗落在实木裙板上，分格和活动门对应。
        x = side*2.5865
        k.box(x, 6.68, 2.525, 1.763, .143, 1.33, 'walnut', bevel=.019, tier=0)
        _bead(k, x, 2.525, 1.52, 1.061, 6.608, .082, 'oak')
        _bead(k, x, 2.525, 1.271, .812, 6.608, .032, 'brass', 2)
        for z, h in ((4.441, 2.502), (6.668, 1.504), (8.643, 2.086), (10.716, 1.908)):
            k.box(x, 6.693, z, .07, .119, h, 'oak', bevel=.01)
        for dx in (-.457, .457):
            k.box(x+dx, 6.693, 4.932, .847, .119, .064, 'oak', bevel=.01)

    # 贯通三跨的横梁分段止于通高立梃，中央上亮子保留大块采光面。
    for z, h, depth in ((5.806, .228, .334), (7.51, .18, .246),
                        (9.724, .076, .168), (11.805, .27, .238)):
        for x, w in ((-2.5865, 1.763), (0, 2.99), (2.5865, 1.763)):
            k.box(x, 6.75-depth/2, z, w, depth, h, 'walnut', bevel=.014, tier=0)
            if h > .1:
                k.box(x, 6.735-depth, z, w-.048, .036, .046, 'brass', bevel=.006)
    for x in (-.746, 0, .746):
        for z, h in ((8.643, 2.086), (10.716, 1.908)):
            k.box(x, 6.676, z, .104 if x == 0 else .068, .15, h, 'oak', bevel=.01)
    _fanlight(k)


def _handrail(k, x, y0, low):
    # 连续弯管，沿踏步 1:2 坡度，两端半圆折回端柱。坡段与水平段圆弧相切。
    y1, high = y0+8/3, low+8/6
    angle = _atan(.5)
    bend = .24
    offset = bend*_sin(angle)/(1+_cos(angle))
    path = [(y0, low-.26, _tau/2)]
    for i in range(11):
        a = _tau*(10-i)/20
        path.append((.35-.13*_sin(a), low-.13+.13*_cos(a), a))
    for i in range(4):
        a = angle*i/3
        path.append((y0-offset+bend*_sin(a), low+bend*(1-_cos(a)), a))
    for i in range(4):
        a = angle*(3-i)/3
        path.append((y1+offset-bend*_sin(a), high-bend*(1-_cos(a)), a))
    for i in range(11):
        a = -_tau*i/20
        path.append((3.65-.13*_sin(a), high-.13+.13*_cos(a), a))
    path.append((3.53, high-.26, -_tau/2))

    n = 12
    vertices = []
    faces = [tuple(reversed(range(n)))]
    for y, z, a in path:
        start = len(vertices)
        for i in range(n):
            r = .041*_sin(i*_tau/n)
            vertices.append((x+.041*_cos(i*_tau/n), y+r*_sin(a), z-r*_cos(a)))
            if start:
                j, t = start+i, start+(i+1)%n
                faces.append((j-n, t-n, t, j))
    faces.append(tuple(range(len(vertices)-n, len(vertices))))
    k.mesh(vertices, faces, 'brass', tier=1)


def _stairs(k):
    # 原台基前缘 y=1,2,3，每级升 .50。在中央净跨内各嵌两小级。
    # 缩放后每步进深 253 mm、升高 127 mm；最上一级保持原平台标高。
    for i in range(9):
        y = (i+1)/3
        top = .36 + (i+1)/6
        if i % 3 != 2:
            h = (i%3+1)/6
            k.box(0, y+1/6, top-h/2, 2.84, 1/3, h, 'stone', tier=0)
        # 明暗对比条埋在踢面上沿，踏面不设凸起螺帽。
        k.box(0, y-.009, top-.061, 2.32, .021, .084, 'brass', bevel=.004, tier=1)
        for side in (-1, 1):
            k.cyl(1.104*side, y-.023, top-.061, .016, .009, 'iron', n=8, axis='Y', tier=2)
    for side in (-1, 1):
        x = 1.292*side
        height = 1.2185
        _handrail(k, x, 1/3+.152, .36+1/6+height)
        for i in (0, 4, 8, 9):
            y = (i+1)/3 + .152 if i < 9 else 3.53
            base = .36 + (min(i, 8)+1)/6
            top = base + height
            k.cyl(x, y, base+.033, .126, .07, 'iron', n=12)
            k.cyl(x, y, (base+.067+top)/2, .048, top-base-.067, 'iron', n=12)
            k.cyl(x, y, base+.096, .073, .064, 'brass', n=12, tier=2)
            for dx in (-.09, .09):
                k.cyl(x+dx, y, base+.083, .016, .031, 'steel', n=6, tier=2)


def _portico(k):
    for i in range(6):
        x = (i/5-.5)*23.8
        _column(k, x)
        if i in (2, 3):
            continue
        # 原四扇高窗宽 1.5，底 5.10、顶 11.58。挑檐遮西晒，窗洞保持通透。
        k.box(x, 6.773, 11.705, 1.874, .48, .205, 'stone', bevel=.036, tier=0)
        k.box(x, 6.75, 11.83, 1.93, .532, .055, 'patina', bevel=.009)
        k.box(x, 6.828, 4.984, 1.816, .37, .198, 'stone', bevel=.029)
        for dx in (-.485, .485):
            k.box(x+dx, 6.89, 4.734, .224, .237, .312, 'stone', bevel=.034)
    for side in (-1, 1):
        _lantern(k, side*4.513)
        # 旧深色入口平面 x=±3.64，y=6.75，顶部 z=11.94。
        k.box(3.833*side, 6.838, 6.93, .342, .34, 10.14, 'stone',
              bevel=.031, tier=0)
        k.box(3.73*side, 6.646, 6.93, .066, .054, 10.14, 'brass')
    k.box(0, 6.771, 12.164, 8.296, .472, .328, 'stone', bevel=.054, tier=0)
    k.box(0, 6.708, 12.369, 8.45, .603, .088, 'patina', bevel=.015)
    _entrance(k)
    _stairs(k)


def build(k):
    if k.code == 'C1' and k.lot['type'] == 'city':
        _tower(k)
        _roof(k)
        _portico(k)
