"""C2 法院。采用 city 父组的局部坐标，正门朝 -Y。"""

from math import ceil as _ceil, cos as _cos, dist as _dist, pi as _pi, sin as _sin


_X = -29.0
_PLAZA = .36
_PORCH = 1.86
_TURN = 1.11


def _moulding(k, x, profile, bore, material, tier):
    """绕柱车制线脚。内圈止于原十棱柱内，保留整根原柱。"""
    n = 24
    rings = [(bore, profile[0][1]), *profile, (bore, profile[-1][1])]
    points = [(x + r * _cos(i * 2 * _pi / n), -1.65 + r * _sin(i * 2 * _pi / n), z)
              for r, z in rings for i in range(n)]
    faces = []
    for j in range(len(rings)):
        a, b = j * n, ((j + 1) % len(rings)) * n
        for i in range(n):
            t = (i + 1) % n
            faces.append((a+i, a+t, b+t, b+i))
    k.mesh(points, faces, material, tier=tier)


def _columns(k):
    # src/civic.js court(-29,-6,18,16,9,clay)；柱身 R .75 → .58。
    for i in range(6):
        x = _X + (i - 2.5) * 3.16
        # 最外沿 y=-2.48，止于第三层踏步前缘内侧。
        k.box(x, -1.65, 1.954, 1.575, 1.66, .20, 'stone', bevel=.024, tier=0)
        _moulding(k, x, [(.761, 2.048), (.787, 2.084), (.787, 2.129),
                        (.778, 2.16), (.767, 2.178), (.758, 2.225),
                        (.758, 2.278), (.784, 2.306), (.784, 2.344),
                        (.754, 2.388)], .685, 'porcelain', 1)
        _moulding(k, x, [(.752, 2.403), (.765, 2.416), (.765, 2.445),
                        (.752, 2.458)], .68, 'brass', 2)
        _moulding(k, x, [(.609, 10.052), (.647, 10.08), (.647, 10.132),
                        (.608, 10.156)], .54, 'brass', 1)
        _moulding(k, x, [(.612, 10.185), (.612, 10.295), (.658, 10.325),
                        (.658, 10.37), (.707, 10.406), (.771, 10.515),
                        (.794, 10.603), (.794, 10.641)], .53, 'stone', 0)
        k.box(x, -1.65, 10.747, 1.69, 1.69, .23, 'porcelain', bevel=.031, tier=0)


def _cornice(k):
    # 原檐枋 x=±9.65, y=-2.65..14.65, z=10.86..11.86。
    for side in (-1, 1):
        for z, projection, height, mat, tier in (
                (10.945, .103, .108, 'stone', 1),
                (11.094, .052, .042, 'brass', 2),
                (11.640, .173, .115, 'stone', 0),
                (11.764, .246, .136, 'porcelain', 0),
                (11.836, .265, .036, 'copper', 1)):
            # 正背面通长，侧面止于两端的回折。
            k.box(_X, 6 + side * (8.65 + projection/2 - .004), z,
                  19.3 + 2*projection, projection + .008, height, mat,
                  bevel=min(.008, height*.18), tier=tier)
            k.box(_X + side * (9.65 + projection/2 - .004), 6, z,
                  projection + .008, 17.3, height, mat,
                  bevel=min(.008, height*.18), tier=tier)
        for j in range(-16, 17):
            k.box(_X + j*.588, 6 + side*8.708, 11.467,
                  .231, .136, .238, 'stone', bevel=.016)
        for j in range(-14, 15):
            k.box(_X + side*9.708, 6 + j*.595, 11.467,
                  .136, .231, .238, 'stone', bevel=.016)

        # 两端山花的斜向压边，顺原三角屋顶 3.3 / 9.75 的坡度切脊。
        for end in (-1, 1):
            y = 6 + end * 8.75
            outline = [(_X, 15.16), (_X + side*9.75, 11.86),
                       (_X + side*9.13, 11.86), (_X, 15.16 - .62*3.3/9.75)]
            if side == 1:
                outline.reverse()
            _relief(k, y, end, outline, .142, 'stone', 0)


def _relief(k, y, side, outline, depth, mat, tier):
    """将 XZ 平面逆时针凸轮廓向檐外挤出。"""
    points = [(x, v, z) for v in (y-side*.009, y+side*depth) for x, z in outline]
    n = len(outline)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    if side > 0:
        faces = [f[::-1] for f in faces]
    k.mesh(points, faces, mat, tier=tier)


def _justice(k):
    # 山花上以铜绿衬底托起黄铜天平，避开檐口及其投影线。
    k.cyl(_X, -2.79, 13.25, 1.217, .10, 'brass', n=48, axis='Y', tier=0)
    k.cyl(_X, -2.855, 13.25, 1.133, .044, '#244f50', n=48, axis='Y', tier=0)
    k.box(_X, -2.92, 13.265, .092, .10, 1.52, 'brass', bevel=.016, tier=0)
    k.box(_X, -2.93, 12.53, .57, .119, .091, 'brass', bevel=.017)
    k.box(_X, -2.925, 13.67, 1.58, .107, .084, 'brass', bevel=.014, tier=0)
    k.cyl(_X, -3.002, 13.67, .115, .071, 'brass', axis='Y')
    for s in (-1, 1):
        x = _X + s*.655
        k.cyl(x, -2.987, 13.67, .063, .055, 'brass', axis='Y', tier=2)
        for dx in (-.28, .28):
            k.beam((x, -2.979, 13.66), (x+dx, -2.979, 13.045), .018, 'brass', tier=0)
        _relief(k, -2.87, -1, [(x-.31, 13.061), (x-.17, 12.897),
                               (x, 12.862), (x+.17, 12.897), (x+.31, 13.061)],
                .128, 'brass', 0)


def _stairs(k):
    # 每个原 .5 高、1 深的台地补一块半级踏步，六道防滑前缘等距。
    for i in range(3):
        y = -4.5 + i
        z = _PLAZA + i*.5
        k.box(_X, y-.25, z+.121, 3.90, .501, .258, 'stone', bevel=.012, tier=0)
        for edge, level in ((y-.5, z+.25), (y, z+.5)):
            width = 1.53 if edge == -2.5 else 3.84
            k.box(_X, edge+.033, level-.024, width, .095, .058, 'iron', bevel=.009)
            k.box(_X, edge+.016, level+.005, width-.03, .029, .009, 'brass', tier=2)
    for side in (-1, 1):
        x = _X + side*1.806
        # 上端收于立柱，避开柱础前沿；下端延长至平地。
        for y, z in ((-5.29, .36), (-4.21, .86), (-2.65, 1.61)):
            k.cyl(x, y, z+.019, .103, .048, 'iron')
            top = 1.77 + max(0, y+5)*.5
            k.cyl(x, y, (z+top)/2, .044, top-z, 'iron', tier=0)
            k.cyl(x, y, z+.096, .063, .112, 'brass', tier=2)
            for off in (-.078, .078):
                k.cyl(x, y+off, z+.052, .015, .021, 'steel', n=6, tier=2)
        for h in (1.77, 1.48):
            tier = 0 if h == 1.77 else 1
            k.beam((x, -5.29, h), (x, -5, h), .032, 'brass', n=12, tier=tier)
            k.beam((x, -5, h), (x, -2.65, h+1.175), .032, 'brass', n=12, tier=tier)


def _flights(k, start, turn):
    # 两坡共用一个实体。中间仅保留露出的三角侧壁，低端埋入铺地。
    vertices = [
        (start, -9.15, .332), (turn, -9.15, .332), (turn, -4.50, .332),
        (start, -4.50, .332), (start, -6.85, .332),
        (start, -9.15, _PLAZA), (turn, -9.15, _TURN), (turn, -6.85, _TURN),
        (start, -6.85, _PLAZA), (start, -6.85, _PORCH),
        (turn, -4.50, _TURN), (start, -4.50, _PORCH),
    ]
    faces = [
        (0, 4, 1), (4, 3, 2, 1), (5, 6, 7, 8), (9, 7, 10, 11), (8, 7, 9),
        (0, 1, 6, 5), (1, 2, 7), (1, 7, 6), (7, 2, 10), (2, 3, 11, 10),
        (3, 4, 8), (3, 8, 9, 11), (4, 0, 5, 8),
    ]
    k.mesh(vertices, faces, 'stone', tier=0)


def _sweep(k, path, miters, section, mat, tier):
    """沿正交折线连续扫掠，转角共用斜切截面。坡面接斜切时拆三角面。"""
    vertices = [(x+u*nx, y+u*ny, z+h)
                for (x, y, z), (nx, ny) in zip(path, miters) for u, h in section]
    n = len(section)
    faces = [tuple(reversed(range(n))), tuple(range(len(vertices)-n, len(vertices)))]
    for j in range(len(path)-1):
        for i in range(n):
            a, b = j*n+i, j*n+(i+1) % n
            faces.extend(((a, b, b+n), (a, b+n, a+n)))
    k.mesh(vertices, faces, mat, tier=tier)


def _guard(k, path, inside):
    """连续挡轮坎、竖向栏片及两道内挑扶手。路径由平台入口沿坡通往地面。"""
    normals = []
    for a, b in zip(path, path[1:]):
        length = _dist(a[:2], b[:2])
        normals.append(((a[1]-b[1])/length, (b[0]-a[0])/length))
    miters = []
    for i in range(len(path)):
        nx, ny = normals[max(0, i-1)]
        if 0 < i < len(normals) and normals[i] != (nx, ny):
            nx, ny = nx + normals[i][0], ny + normals[i][1]
        miters.append((nx, ny))
    for r, lo, hi, mat in ((.072, -.012, .163, 'stone'), (.033, 1.333, 1.406, 'iron')):
        _sweep(k, path, miters, [(-r, lo), (r, lo), (r, hi), (-r, hi)], mat, 0)
    for h in (.887, 1.158):
        section = [(.119*inside+.029*_cos(i*_pi/5), h+.029*_sin(i*_pi/5))
                   for i in range(10)]
        _sweep(k, path, miters, section, 'brass', 1)

    for segment, (a, b) in enumerate(zip(path, path[1:])):
        length = _dist(a[:2], b[:2])
        bays = _ceil(length / 1.64)
        divisions = _ceil(length / (bays*.159))
        count = bays * divisions
        for i in range(count + int(segment == len(normals)-1)):
            x, y, z = (u + (v-u)*i/count for u, v in zip(a, b))
            if i % divisions:
                k.box(x, y, z+.748, .032, .032, 1.18, 'iron', tier=2)
                continue
            if i == 0 and segment and _dist(path[segment-1], a) < .14:
                continue
            k.box(x, y, z+.756, .068, .068, 1.193, 'iron', tier=0)
            k.box(x, y, z+.181, .128, .128, .048, 'zinc', bevel=.007, tier=2)
            for offset in (-.044, .044):
                k.cyl(x+offset, y+offset, z+.212, .012, .017, 'steel', n=6, tier=2)
            nx, ny = miters[segment] if i == 0 else normals[segment]
            for h in (.887, 1.158):
                k.beam((x, y, z+h), (x+.119*inside*nx, y+.119*inside*ny, z+h),
                       .018, 'iron')


def _ramp(k):
    # 横折两跑，各落 .75；末端转身平台净深 > 2.1，远离 y=-13 的草坪。
    # 仅在 +3.16 的柱间接入。入口板底分层贴合原有台基。
    left, start, turn, end = (_X+u for u in (2.02, 4.34, 13.54, 16.06))
    for y0, y1, bottom in ((-3.5, -2.5, 1.36), (-4.5, -3.5, .86),
                           (-6.85, -4.5, _PLAZA)):
        k.box((left+start)/2, (y0+y1)/2, (bottom+_PORCH)/2,
              start-left, y1-y0, _PORCH-bottom, 'stone', tier=0)
    _flights(k, start, turn)
    k.box((turn+end)/2, -6.825, (_TURN+_PLAZA)/2,
          end-turn, 4.65, _TURN-_PLAZA, 'stone', tier=0)

    # 内侧、外侧各一条连续防护线。坡脚在平地上延长 .42。
    _guard(k, [
        (start-.10, -2.61, _PORCH), (start-.10, -4.65, _PORCH),
        (start, -4.65, _PORCH), (turn, -4.65, _TURN), (end-.10, -4.65, _TURN),
        (end-.10, -9.05, _TURN), (turn, -9.05, _TURN),
        (start, -9.05, _PLAZA), (start-.42, -9.05, _PLAZA),
    ], -1)
    _guard(k, [
        (left+.10, -2.61, _PORCH), (left+.10, -6.75, _PORCH),
        (start, -6.75, _PORCH), (turn, -6.75, _TURN),
        (turn, -6.95, _TURN), (start, -6.95, _PLAZA), (start-.42, -6.95, _PLAZA),
    ], 1)


def build(k):
    if k.code != 'C2' or k.lot.get('type') != 'city':
        return
    _columns(k)
    _cornice(k)
    _justice(k)
    _stairs(k)
    _ramp(k)
