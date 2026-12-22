"""旧城南桥。仅在折点以东的直跨加装构件，坐标和高程均为世界米。"""

import math as _m
from types import SimpleNamespace as _Namespace


def _span(plan):
    # 与 crossings._span 共用折线交点及两岸各 6 m 的桥台余量。
    road = next(r for r in plan['roads'] if r['name'] == 'south bridge')
    pts, river = road['points'], plan['river']
    chain, hits = [0.], []
    for (x, y), (u, v) in zip(pts, pts[1:]):
        dx, dy = u-x, v-y
        length = _m.hypot(dx, dy)
        if max(x, u) >= -260 and min(x, u) <= 260:
            for a, b in zip(river, river[1:]):
                if b[1] < min(y, v) or a[1] > max(y, v):
                    continue
                for j in (0, 2):
                    slope = (b[j]-a[j]) / (b[1]-a[1])
                    if abs(dx-dy*slope) < 1e-9:
                        continue
                    t = (a[j]-x+(y-a[1])*slope) / (dx-dy*slope)
                    if 0 <= t <= 1 and a[1]-1e-7 <= y+t*dy <= b[1]+1e-7:
                        hits.append(chain[-1]+t*length)
        chain.append(chain[-1]+length)
    start, end = min(hits)-6, max(hits)+6
    length = end-start
    pitch = length / _m.ceil(length/2.32)
    # 第 12 至 44 号栏柱在同一条直线上。若换了线形，不跨折点外推。
    i = next(i for i in range(len(pts)-1)
             if chain[i] <= start+12*pitch-.5 and chain[i+1] >= start+44*pitch+.5)
    x, y = pts[i]
    theta = _m.atan2(pts[i+1][1]-y, pts[i+1][0]-x)
    c, s = _m.cos(theta), _m.sin(theta)

    def world(station, offset, z):
        d = station+(start-chain[i])
        return x+c*d-s*offset, y+s*d+c*offset, z

    return world, theta, length, pitch, road['w']/2, road['sw']


def _frame(k, world, theta, station, side):
    """沿桥、向外、向上。南侧同时翻转两条平面轴，保持面绕序。"""
    angle = theta if side > 0 else theta+_m.pi

    def at(x, y, z):
        return world(station+side*x, side*y, z)

    def box(x, y, z, w, d, h, mat, tier=1, bevel=0):
        k.box(*at(x, y, z), w, d, h, mat, rz=angle, bevel=bevel, tier=tier)

    def bolt(x, y, z, r=.016):
        k.cyl(*at(x, y, z), r, .016, 'steel', n=6, tier=2)

    def section(x, width, profile, mat, tier=1):
        # 横向剖面按 (外偏距, 高程) 逆时针排列，沿桥向挤出。
        n = len(profile)
        verts = [at(u, y, z) for u in (x-width/2, x+width/2) for y, z in profile]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        for i in range(n):
            j = (i+1) % n
            faces.append((i, j, j+n, i+n))
        k.mesh(verts, faces, mat, tier=tier)

    return _Namespace(k=k, side=side, at=at, box=box, bolt=bolt, section=section)


def _floorbeam(f, edge):
    # 板底 -174 mm，舷侧 610 mm 斜收。螺头 -271 mm，未缩放的船舱顶 -311 mm。
    flat = edge-.61
    if f.side > 0:
        f.box(0, 0, -.183, .226, 2*flat, .018, 'zinc', 0)
        f.box(0, 0, -.2145, .022, 2*flat, .045, 'iron', 0)
        f.box(0, 0, -.246, .184, 2*flat, .018, '#345362', 0)
    # 翼缘端部沿板底折起，落在白色缘板内侧，下托座不穿越外侧灯条。
    heel = edge-.228
    high = -.174 + .096*(heel-flat)/.61
    f.section(0, .226, [(flat, -.192), (heel, high-.018),
                        (heel, high), (flat, -.174)], 'zinc')
    f.section(0, .022, [(flat, -.237), (heel, -.197),
                        (heel, high-.018), (flat, -.192)], 'iron')
    f.section(0, .184, [(flat, -.255), (heel, -.215),
                        (heel, -.197), (flat, -.237)], '#345362')
    f.box(0, heel+.011, (high-.215)/2, .226, .022, high+.215, 'zinc')
    f.box(0, edge-.098, -.164, .262, .216, .026, 'steel')
    f.section(0, .022, [(heel+.022, -.214), (edge-.006, -.177),
                        (heel+.022, -.177)], 'iron')
    for x in (-.066, .066):
        f.bolt(x, edge-.086, -.185)
        f.box(_m.copysign(.051, x), flat-.052, -.2145, .080, .021, .045, 'zinc', 2)
        f.bolt(x, flat-.137, -.263)


def _post(f, edge):
    # 原栏杆立柱半径 52 mm，深色边梁顶 425 mm，首根横杆轴高 458 mm。
    y = edge-.16
    f.k.cyl(*f.at(0, y, .526), .088, .084, '#345362', n=12, top=.065)
    for d in (-.067, .067):
        # 分体耳座之间留 68 mm 通槽，原有横杆连续通过。
        f.box(0, y+d, .4545, .272, .066, .059, 'steel', 1, .004)
        for x in (-.102, .102):
            f.bolt(x, y+d, .492, .014)


def _tray(f, edge, pitch, i):
    # 检修线槽位于银色边带外，支座底高于白带顶 68 mm。每两跨一块可拆斜盖。
    f.box(0, edge+.016, .156, .150, .034, .166, 'zinc', 0)
    f.box(0, edge+.118, .102, .150, .170, .028, 'steel', 0)
    f.box(0, edge+.19, .169, .070, .026, .106, 'zinc')
    f.k.beam(f.at(0, edge+.203, .198), f.at(0, edge+.22, .198),
             .017, 'steel', n=6, tier=2)
    if i % 2:
        return
    if i < 44:
        mid = f.side*pitch
        f.box(mid, edge+.106, .181, 2*pitch-.024, .136, .130, '#345362', 0)
        f.section(mid, 2*pitch-.014,
                  [(edge+.022, .245), (edge+.196, .245),
                   (edge+.196, .264), (edge+.022, .287)], 'patina', 0)
        f.box(mid, edge+.187, .234, 2*pitch-.014, .018, .022, 'patina')
        for u in (-1, 1):
            f.bolt(mid+u*(pitch-.108), edge+.123, .279, .013)
    # 留出伸缩缝，端头封板，中间接头用背衬套筒。
    f.box(0, edge+.106, .182, .024, .12, .111, 'rubber')


def _grate(f, lane):
    # 标线外沿距路缘 257 mm。格栅位于路缘以内，顶面不高于原标线。
    y = lane-.13
    f.box(0, y, .065, .82, .222, .016, 'rubber')
    for sign in (-1, 1):
        f.box(0, y+sign*.101, .074, .82, .020, .016, 'iron')
        f.box(sign*.384, y, .074, .052, .182, .016, 'iron')
        f.k.cyl(*f.at(sign*.384, y, .082), .013, .008, 'zinc', n=6, tier=2)
    for j in range(-7, 8):
        f.box(j*.046, y, .074, .021, .182, .016, 'zinc')


def _lamp(f, edge):
    # 跟随原杆由基脚至弯头向路面倾斜 240 mm 的轴线。
    y = edge-.63
    f.box(0, y, .145, .46, .46, .050, 'iron', 0, .008)
    f.k.cyl(*f.at(0, y-.009, .328), .15, .316, 'zinc', n=16, top=.101)
    f.k.cyl(*f.at(0, y-.018, .507), .099, .042, 'brass', n=16)
    for sign in (-1, 1):
        for t in (-1, 1):
            x, v = .176*sign, y+.176*t
            f.k.cyl(*f.at(x, v, .176), .033, .012, 'steel', n=12, tier=2)
            f.k.cyl(*f.at(x, v, .199), .023, .034, 'iron', n=6, tier=2)
        f.box(sign*.165, y, .21, .101, .032, .08, 'zinc')
    # 路侧检修口和压紧螺丝。
    f.box(0, y-.142, .314, .122, .066, .20, 'iron', 1, .01)
    f.box(0, y-.184, .314, .095, .018, .174, 'steel', 1, .003)
    for z in (.25, .378):
        f.k.beam(f.at(0, y-.193, z), f.at(0, y-.202, z), .009, 'iron', n=6, tier=2)
    # 原灯条和挑臂上方加散热脊与遮光侧翼，保留下照出光口。
    def top(u):
        return 5.246+(u-.24)*.224/1.43

    a, b = .565, 1.56
    f.section(0, .098, [(y-b, top(b)+.073), (y-a, top(a)+.073),
                        (y-a, top(a)+.09), (y-b, top(b)+.09)], 'iron')
    for x in (-.108, .108):
        f.section(x, .024, [(y-b, top(b)-.153), (y-a, top(a)-.153),
                            (y-a, top(a)+.09), (y-b, top(b)+.09)], '#345362')
    f.section(0, .255, [(y-b, top(b)+.09), (y-a, top(a)+.09),
                        (y-a, top(a)+.115), (y-b, top(b)+.115)], 'steel')
    for j in range(10):
        u = .63+j*.095
        f.box(0, y-u, top(u)+.135, .199, .023, .046, 'zinc', 2)


def _rescue(f, edge):
    # 跨中向人行道开口的救生圈托架。背杆在既有水平栏杆内侧，向上可直接提取。
    v, z = edge-.49, .972
    for side in (-1, 1):
        x = side*.145
        f.box(x, edge-.266, .441, .124, .128, .032, 'steel', 0)
        f.box(x, edge-.267, .762, .047, .052, .610, '#345362', 0)
        f.box(x, v+.047, .613, .065, .300, .036, 'zinc', 0)
        f.box(x, v-.092, .658, .065, .022, .054, 'brass')
        f.box(x, v+.145, z, .060, .104, .045, 'iron')
        for u in (-.043, .043):
            f.bolt(x+u, edge-.265, .465, .012)
    f.box(0, v+.079, z, .60, .028, .078, 'oak')

    # 扁圆截面救生圈，四条独立反光包带。纬线和经线连成平面四边形。
    def ring(first, count, profiles, mat, tier):
        vertices, faces = [], []
        for layer, (r1, r2) in enumerate(profiles):
            for i in range(count):
                a = _m.tau*(first+i)/48
                for j in range(10):
                    b = _m.tau*j/10
                    r = .286+r1*_m.cos(b)
                    vertices.append(f.at(r*_m.cos(a), v+r2*_m.sin(b), z+r*_m.sin(a)))
            for i in range(count if count == 48 else count-1):
                u = 10*(layer*count+i)
                w = 10*(layer*count+(i+1) % count)
                for j in range(10):
                    t = (j+1) % 10
                    face = (u+j, u+t, w+t, w+j)
                    faces.append(face[::-1] if layer else face)
        if count != 48:
            # 包带只在两端封边，内壁随圈身弯曲，不封死截面。
            n, end = 10*count, 10*(count-1)
            for j in range(10):
                t = (j+1) % 10
                faces.append((t, j, n+j, n+t))
                faces.append((end+j, end+t, end+n+t, end+n+j))
        f.k.mesh(vertices, faces, mat, tier=tier)

    ring(0, 48, [(.076, .067)], '#ed5929', 0)
    for j in range(4):
        ring(j*12+4, 5, [(.091, .082), (.075, .066)], 'porcelain', 1)


def build(k):
    world, angle, length, pitch, lane, walk = _span(k.plan)
    edge = lane+walk
    bridge = k.plan.get('riverfront', {}).get('bridges', {}).get('T5', {})
    rise = bridge.get('deckRise', 6.96)

    def upper(s, v, z):
        return world(s, v, z+rise)

    for side in (-1, 1):
        def frame(s):
            return _frame(k, upper, angle, s, side)

        def lower(s):
            return _frame(k, world, angle, s, side)

        for i in range(12, 45):
            f = frame(i*pitch)
            _post(f, edge)
            _tray(f, edge, pitch, i)
            if i % 2 == 0:
                _floorbeam(lower(i*pitch), edge)
        for i in (13, 20, 27, 34, 41):
            _grate(frame((i+.5)*pitch), 6.30)
        for i in (1, 2, 3):
            _lamp(frame((i+.52)*length/4), edge)
        _rescue(lower(length/2), edge)
