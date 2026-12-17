"""北桥上游、Q10 站前木码头及对岸。沿用 city 和 riparian 的世界米坐标。"""

from math import atan2 as _atan2, cos as _cos, hypot as _hypot, pi as _pi, sin as _sin


def _frame(x, y, angle):
    # u 沿岸，v 指向河心，u × v 向上。
    c, s = _cos(angle), _sin(angle)

    def at(u, v, z):
        return x + c*u - s*v, y + s*u + c*v, z

    return at, angle


def _east(rows, y):
    a, b = next((a, b) for a, b in zip(rows, rows[1:]) if a[1] <= y < b[1])
    slope = (b[2]-a[2]) / (b[1]-a[1])
    return _frame(a[2]+slope*(y-a[1]), y, _atan2(1, slope))


def _rings(k, rings, mat, tier):
    """从首截面到末截面，逆时针等点数凸截面。"""
    n = len(rings[0])
    end = (len(rings)-1)*n
    faces = [tuple(reversed(range(n))), tuple(range(end, end+n))]
    for start in range(0, end, n):
        for i in range(n):
            j, h = start+i, start+(i+1) % n
            faces.append((j, h, h+n, j+n))
    k.mesh([v for ring in rings for v in ring], faces, mat, tier=tier)


def _facing(k, rows, col, south, north):
    # 原玄武岩墙作灰缝底，五边形压顶中心 -0.12、半径 0.19。
    # 西岸让开上沿碎石及登岸口。东岸最低一皮深入水下 130 mm。
    west = col == 0
    levels = (-2.73, -2.21, -1.80, -1.37, -.94, -.68) if west else (
        -2.73, -2.21, -1.80, -1.37, -.94, -.57, -.324)
    dry = ('#b4a894', '#a89d89', '#aa9f8e', '#c1b39e', '#a59c8c')
    wet = ('#726e60', '#76776a', '#757366', '#706c60', '#818073')
    for a, b in zip(rows, rows[1:]):
        lo, hi = max(south, a[1]), min(north, b[1])
        if hi <= lo:
            continue
        slope = (b[col]-a[col]) / (b[1]-a[1])
        scale = _hypot(1, slope)
        length = (hi-lo)*scale
        angle = _atan2(1, slope) - (_pi if west else 0)
        at, _ = _frame(a[col]+(lo-a[1])*slope, lo, angle)
        # 在原折点处沿 X 截断，两段各退 9 mm，转角也保留竖缝。
        for row, (base, head) in enumerate(zip(levels, levels[1:])):
            count = max(1, round(length / (1.25 if row == 0 else .96)))
            width = length/count
            marks = [0.] + [(j+.5*(row % 2))*width for j in range(1, count)] + [length]
            for j, (u, v) in enumerate(zip(marks, marks[1:])):
                u, v = (-v, -u) if west else (u, v)
                seed = 17*int(lo)+row*13+j*7+col
                depth = .058 + .004*(seed % 5)
                rings = []
                for offset, inset in ((-.004, 0), (depth-.018, 0), (depth, .018)):
                    left, right = u+.009+inset, v-.009-inset
                    z0, z1 = base+.008+inset, head-.008-inset
                    rings.append([at(t-slope*offset, offset, z)
                                  for t, z in ((left,z0), (left,z1), (right,z1), (right,z0))])
                _rings(k, rings, (wet if row == 0 else dry)[seed % 5], 0)


def _anchor(k, x, y, z):
    k.cyl(x, y, z+.005, .030, .012, 'zinc', n=12, tier=2)
    k.cyl(x, y, z+.023, .020, .024, 'steel', n=6, tier=2)


def _stud(k, at, u, v, z):
    k.beam(at(u, v-.002, z), at(u, v+.009, z), .027, 'zinc', n=12, tier=2)
    k.beam(at(u, v+.008, z), at(u, v+.029, z), .017, 'steel', n=6, tier=2)


def _bitts(k, frame, z):
    # 双柱共座，外侧四锚穿过面板接边梁。喇叭口留出缆绳回弯空间。
    at, angle = frame
    k.box(*at(0, 0, z+.031), .86, .412, .066, 'iron', rz=angle, bevel=.012, tier=0)
    for sign in (-1, 1):
        x, y, _ = at(sign*.204, 0, z)
        profile = ((.062,.149), (.094,.149), (.158,.102), (.381,.088),
                   (.416,.102), (.448,.152), (.494,.152), (.515,.122))
        _rings(k, [[(x+r*_cos(j*_pi/8), y+r*_sin(j*_pi/8), z+h)
                    for j in range(16)] for h, r in profile], 'iron', 0)
        k.cyl(x, y, z+.522, .104, .018, 'brass', top=.088)
        for side in (-1, 1):
            _anchor(k, *at(sign*.364, side*.136, z+.064))
            # 根部加强肋，竖向三角断面沿 u 挤出。
            outline = [(0.078, .082), (.183, .062), (.088, .221)]
            if side < 0:
                outline.reverse()
            _rings(k, [[at(sign*.204+du, side*v, z+h) for v, h in outline]
                       for du in (-.017, .017)], 'iron', 1)


def _ladder(k, frame, top, seat, reach, steps):
    """水侧检修梯。回弯扶手落在顶面，最低踏棍低于常水位。"""
    at, angle = frame
    for u in (-.292, .292):
        k.box(*at(u, seat, top+.018), .20, .21, .040, 'iron', rz=angle, bevel=.006, tier=0)
        for du in (-.065, .065):
            _anchor(k, *at(u+du, seat, top+.038))
        r = (reach-seat)/2
        # 顶弯与直段共享截面，消除短圆杆拼弯时外侧的开口。
        path = [(seat, top+.036, 0)]
        for j in range(11):
            t = _pi*j/10
            path.append((seat+r*(1-_cos(t)), top+.76+r*_sin(t), t))
        path.append((reach, top-.28*steps-.10, _pi))
        section = [(.032*_cos(j*_pi/5), .032*_sin(j*_pi/5)) for j in range(10)]
        _rings(k, [[at(u+du, v+dv*_cos(t), z-dv*_sin(t)) for du, dv in section]
                   for v, z, t in path], 'steel', 0)
        for h in ((-.74, -1.99) if top == 0 else (-.39,)):
            z = top+h
            k.box(*at(u, .072, z), .206, .045, .168, 'iron', rz=angle, bevel=.006)
            k.beam(at(u, .092, z), at(u, reach, z), .028, 'iron')
            for du in (-.068, .068):
                _stud(k, at, u+du, .0945, z)
    for i in range(1, steps+1):
        z = top-.28*i
        k.box(*at(0, reach, z), .562, .094, .042, 'zinc', rz=angle, bevel=.007, tier=0)
        for dv in (-.024, .024):
            k.box(*at(0, reach+dv, z+.024), .5, .018, .008, 'rubber', rz=angle, tier=2)


def _gauge(k, frame):
    # 水尺以 -2.60 为零，分米刻度、半米长划、整米红色，固定于岸壁。
    at, angle = frame
    k.box(*at(0, .089, -1.50), .29, .077, 2.33, 'iron', rz=angle, bevel=.009)
    k.box(*at(0, .137, -1.50), .245, .022, 2.286, 'porcelain', rz=angle)
    for i in range(23):
        w = .212 if i % 5 == 0 else .110 if i % 2 == 0 else .065
        k.box(*at(-.106+w/2, .155, -2.60+.10*i), w, .016, .032,
              'red' if i % 10 == 0 else 'iron', rz=angle, tier=2)
    for z in (-.55, -2.35):
        _stud(k, at, .067, .148, z)


def _buffer(k, frame, top, bottom, dock):
    # 两道铸铁耳板固定可更换的 D 形橡胶护舷，外弧遮护梯架。
    at, angle = frame
    height = top-bottom
    k.box(*at(0, .135, (top+bottom)/2), .386, .174, height, 'walnut',
          rz=angle, bevel=.015, tier=0)
    for z in ((-1.59, -1.92) if dock else (-.765, -2.38)):
        k.box(*at(0, .235, z), .56, .034, .12, 'iron', rz=angle, bevel=.006, tier=0)
        for u in (-.238, .238):
            k.box(*at(u, .134, z), .080, .174, .107, 'iron', rz=angle)
            _stud(k, at, u, .252, z)
    section = [(-.148,.25), (.148,.25)] + [
        (.148*_cos(i*_pi/10), .32+.16*_sin(i*_pi/10)) for i in range(11)]
    _rings(k, [[at(u,v,z) for u,v in section] for z in (bottom+.02, top-.02)], 'rubber', 0)


def _stairs(k):
    # riparian 的上平台止于 x=34，前五踏在其下。只包露出的踏沿。
    for i in range(5, 10):
        x, z = 32.1+.4*i, .04-.155*i
        k.box(x+.150, 184.5, z+.008, .113, 3.58, .018, 'brass', bevel=.003)
        k.box(x+.214, 184.5, z-.026, .019, 3.58, .071, 'iron', bevel=.003)
        for dx in (.123, .164):
            k.box(x+dx, 184.5, z+.020, .022, 3.52, .008, 'rubber', tier=2)
        for y in (182.76, 183.62, 184.5, 185.38, 186.24):
            k.cyl(x+.191, y, z+.020, .009, .008, 'steel', n=8, tier=2)
    for side in (-1, 1):
        y = 184.5+side*1.9
        # 侧挂钢梯梁随踏步降坡，斜腹板在下平台处切平，并用角脚落栓。
        edge = 184.5+side*2
        cheek = ((33.92,-.997), (35.07,-1.442), (35.64,-1.442), (33.92,-.776))
        _rings(k, [[(x, cy, z) for x, z in cheek]
                   for cy in (edge+side*.038+.041, edge+side*.038-.041)], 'iron', 0)
        k.box(35.32, edge+side*.153, -1.42, .49, .16, .044, 'iron', bevel=.006)
        for x in (35.17, 35.46):
            _anchor(k, x, edge+side*.161, -1.398)
        for i in range(4):
            k.cyl(34.04+.4*i, edge+side*.089, -.855-.155*i, .024, .026,
                  'zinc', n=6, axis='Y', tier=2)
        # 原斜扶手从 (32,1.08) 至 (35.91,-.32)，逐根按实高下料。
        for x, base in ((32.15,.203), (33.33,.203), (34.1,-.735),
                        (34.9,-1.045), (35.7,-1.355)):
            head = 1.08-1.4*(x-32)/3.91
            k.box(x, y, base+.016, .17, .157, .036, 'iron', bevel=.005)
            k.cyl(x, y, (head+base+.032)/2, .039, head-base-.032, 'iron', n=10, tier=0)
            k.cyl(x, y, base+.071, .062, .076, 'brass', n=12, top=.045)
            for dx in (-.057, .057):
                k.cyl(x+dx, y+side*.051, base+.044, .013, .021, 'steel', n=6, tier=2)


def _beacon(k, x, y):
    # 既有桩径 360 mm，灯罩 400 mm；帽檐在发光面之上，四根护筋不封光。
    k.cyl(x, y, .145, .221, .046, 'iron', n=16, top=.214)
    k.cyl(x, y, .297, .235, .052, 'iron', n=16, top=.182)
    k.cyl(x, y, .344, .182, .044, 'patina', top=.043)
    k.cyl(x, y, .378, .037, .028, 'brass', n=8, tier=2)
    for dx, dy in ((0,1), (0,-1), (1,0), (-1,0)):
        k.cyl(x+.211*dx, y+.211*dy, .218, .010, .115, 'brass', n=8, tier=2)


def _jetty(k):
    # 74 块原木板南北端 y=171.29 / 196.722，桩列间距 4 m。
    # 边枋按桩分跨。端头反包至托梁，避开比梁端长出的木板。
    limits = (171.29, 174, 178, 182, 186, 190, 194, 196.722)
    for edge, side in ((44.4, 1), (33.6, -1)):
        spans = list(zip(limits, limits[1:]))
        if side < 0:
            spans[2:5] = [(178, 182.45), (186.55, 190)]
        for lo, hi in spans:
            k.box(edge+side*.037, (lo+hi)/2, -1.748, .078, hi-lo-.012, .59,
                  'walnut', bevel=.009, tier=0)
            for y in (lo+.18, hi-.18):
                if side > 0 and abs(y-186) < .5:
                    continue
                at, angle = _frame(edge, y, -side*_pi/2)
                k.box(*at(0, .09, -1.76), .115, .031, .45, 'iron', rz=angle, bevel=.004)
                for z in (-1.606, -1.91):
                    _stud(k, at, 0, .1055, z)
    for y, side in ((171.29,-1), (196.722,1)):
        k.box(39, y+side*.037, -1.748, 10.952, .078, .59, 'walnut', bevel=.009, tier=0)
        for x in (34, 36.5, 39, 41.5, 44):
            at, angle = _frame(x, y, _pi if side < 0 else 0)
            k.box(*at(0, .09, -1.76), .136, .031, .45, 'iron', rz=angle, bevel=.004)
            for z in (-1.606, -1.91):
                _stud(k, at, 0, .1055, z)
    for y in range(172, 200, 4):
        _buffer(k, _frame(44.4, y, -_pi/2), -1.455, -2.82, True)
        _beacon(k, 44, y)
        if y != 184:
            _beacon(k, 34, y)
    for y in (174, 182, 190, 194):
        # 座心对准一块整板，±364 mm 处的锚栓穿两侧邻板，绕开 24 mm 板缝。
        plank = 171.45 + round((y-171.45)/.344)*.344
        _bitts(k, _frame(43.98, plank, -_pi/2), -1.44)
    _ladder(k, _frame(44.4, 171.45+42*.344, -_pi/2), -1.44, -.21, .35, 6)
    _stairs(k)


def build(k):
    rows = k.plan['river']
    # shore_detail 中站前留白和对岸低抛石权重段，远离 T2、T3 和船线。
    _facing(k, rows, 0, 168, 181.5)
    _facing(k, rows, 0, 188, 209.5)
    _facing(k, rows, 2, 166.4, 176.4)
    for y in (167.3, 175.1):
        at, angle = _east(rows, y)
        x, cy, _ = at(0, -.53, 0)
        _bitts(k, _frame(x, cy, angle), 0)
    for y in (168.5, 173.9):
        _buffer(k, _east(rows, y), -.45, -2.79, False)
    _ladder(k, _east(rows, 170.6), 0, -.38, .35, 11)
    _gauge(k, _east(rows, 172.7))
    _jetty(k)
