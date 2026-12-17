"""H06 · 车站方向的酒店前厅、切角窗和客房外遮阳。局部坐标，米。"""

from math import atan2 as _atan2, cos as _cos, hypot as _hypot, sin as _sin, tau as _tau


# 在 926 地块版上离线重放 facades._building，逆旋转采样石材带的端点。
# seed 774986，cut，cols=[1,4,4,1,4,4]。每行从左切角起点到前墙右端。
_LOW = ((-10.485950, -7.535543285), (-6.529144771, -12.429500), (10.485950, -12.429500))
_HIGH = ((-10.1713715, -6.312964956), (-6.610246794, -10.717526), (8.7033385, -10.717526))
_BASE, _ROOF = 5.02, 63.985461432633095
_GAP = .12468320081620413
_WALL = _LOW[1][1]
_SILL, _HEAD = .5731, 3.8293
_AWNING = (1.978402615, 10.695669, 3.93379, 4.22053)


def _openings(line, gap):
    """沿各立面展开，u 向右、v 向室外。切角只有一跨，正面第三跨为门。"""
    for a, b, count in ((line[0], line[1], 1), (line[1], line[2], 4)):
        dx, dy = b[0] - a[0], b[1] - a[1]
        pitch = _hypot(dx, dy) / count
        for j in range(count):
            t = (j + .5) / count
            yield (a[0] + t * dx, a[1] + t * dy, _atan2(dy, dx), pitch * (1 - 2 * gap))


def _point(bay, u, v, z):
    x, y, angle, _ = bay
    c, s = _cos(angle), _sin(angle)
    return x + u*c + v*s, y + u*s - v*c, z


def _drip(k, bay, width, depth, z, thickness, mat, tier):
    # 整段折坡出水，内沿嵌墙 3 mm。两端截面及四个侧面均为凸四边形。
    fall = depth * .09
    section = ((-.003, z-thickness), (depth, z-thickness-fall),
               (depth, z-fall), (-.003, z))
    verts = [_point(bay, u, v, h) for u in (-width/2, width/2) for v, h in section]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4)]
    faces.extend((i, i+4, (i+1) % 4 + 4, (i+1) % 4) for i in range(4))
    k.mesh(verts, faces, mat, tier=tier)


def _window(k, bay, bottom, top, lobby=False, door=False):
    _, _, angle, width = bay
    jamb = .076 if lobby else .095
    depth = .089 if lobby else .135
    # 原窗片保留净空。立梃下端接披水，正面朝东南，客房檐板向外挑。
    lower = .162 if door else bottom - .008
    upper = top + .008
    for side in (-1, 1):
        u = side * (width/2 + jamb/2 + .006)
        k.box(*_point(bay, u, depth/2-.002, (lower+upper)/2),
              jamb, depth, upper-lower, 'iron', rz=angle, tier=1)
        if lobby:
            k.box(*_point(bay, u, depth+.008, (lower+upper)/2),
                  .024, .021, upper-lower-.018, 'brass', rz=angle, tier=2)
    if not door:
        _drip(k, bay, width+.24, .161, lower, .049, 'zinc', 1)
    if lobby:
        k.box(*_point(bay, 0, .052, upper+.033), width+.19, .109, .066,
              'brass', rz=angle, tier=1)
    else:
        reach = .46 if angle else .385
        _drip(k, bay, width+.35, reach, upper+.134, .076, 'stone', 0)
        # 檐板下的深色滴水条，避开玻璃上沿。
        k.box(*_point(bay, 0, reach-.023, upper+.051-.09*(reach-.023)),
              width+.31, .032, .018, 'iron', rz=angle, tier=1)


def _bumper(k, bay):
    """窗下挂墙式行李车防撞栏。端头回墙，不在通行面立脚。"""
    extent = bay[3]/2 - .092
    z = .364
    def pt(u, v):
        return _point(bay, u, v, z)

    k.beam(pt(-extent, .207), pt(extent, .207), .043, 'steel', n=16, tier=1)
    for i in range(5):
        u = extent * (i/2 - 1)
        k.box(*pt(u, .012), .108, .028, .162, 'iron', rz=bay[2], tier=1)
        k.beam(pt(u, .026), pt(u, .207), .029, 'brass', n=12, tier=1)
        k.beam(pt(u-.028, .207), pt(u+.028, .207), .049, 'rubber', n=16, tier=2)
        for dz in (-.058, .058):
            k.beam(_point(bay, u, .026, z+dz), _point(bay, u, .04, z+dz),
                   .01, 'steel', n=6, tier=2)


def _rail(k, x):
    """仅在门洞两侧的实墙投影内设置短扶栏，扶手端部向下回弯。"""
    y = _WALL
    for v in (.32, 1.15):
        k.cyl(x, y-v, .162, .087, .038, 'iron', tier=0)
        for dx in (-.045, .045):
            for dy in (-.045, .045):
                k.cyl(x+dx, y-v+dy, .187, .01, .012, 'steel', n=6, tier=2)
        k.cyl(x, y-v, .553, .033, .744, 'iron', tier=0)
        for h in (.205, .901):
            k.cyl(x, y-v, h, .042, .046, 'brass', tier=1)
        sign = 1 if v < .5 else -1
        k.beam((x, y-v, .925), (x, y-v-sign*.127, 1.052), .033, 'brass', n=16, tier=0)
        for offset, z in ((0, .925), (sign*.127, 1.052)):
            k.cyl(x, y-v-offset, z, .038, .083, 'brass', axis='X', tier=1)
    k.cyl(x, y-.735, 1.052, .033, .576, 'brass', axis='Y', tier=0)
    for z in (.361, .704):
        k.cyl(x, y-.735, z, .021, .83, 'steel', axis='Y', tier=1)


def _portal(k, bay):
    x, y, _, width = bay
    # 原门扇的中央 4.2% 是金属收口。双拉手的底座全部落在这条实带上。
    half = width * .021
    k.box(x, y-.092, .153, width+.012, .19, .018, 'steel', tier=1)
    for sign in (-1, 1):
        u = x + sign*half/2
        k.box(u, y-.024, (_HEAD+.162)/2, half-.008, .052, _HEAD-.162,
              'iron', tier=1)
        k.box(x+sign*(width/4+half/2), y-.014, .361, width/2-half-.012,
              .032, .382, 'zinc', tier=1)
        k.cyl(u, y-.158, 1.287, .019, .836, 'brass', tier=1)
        for z in (.935, 1.639):
            k.cyl(u, y-.061, z, .031, .022, 'steel', axis='Y', tier=1)
            k.cyl(u, y-.115, z, .014, .086, 'brass', axis='Y', tier=1)
        for z in (.881, 1.693):
            k.cyl(u, y-.158, z, .022, .034, 'walnut', tier=2)
        # 每根扶栏与相邻的两道窗梃等距。
        pier = x + sign*width/(2*(1-2*.052))
        _rail(k, pier)
        for z in (.709, 2.016, 3.475):
            hinge = x+sign*(width/2+.042)
            k.cyl(hinge, y-.114, z, .023, .161, 'steel', tier=2)
            k.cyl(hinge, y-.114, z, .027, .026, 'brass', tier=2)
    # 右侧呼叫器位于扶手上方，带独立遮雨唇、状态灯和扬声器格栅。
    call = x + width/(2*(1-2*.052))
    k.box(call, y-.038, 1.361, .157, .08, .42, 'iron', bevel=.011, tier=1)
    k.box(call, y-.063, 1.583, .19, .13, .024, 'brass', tier=1)
    k.box(call, y-.087, 1.422, .111, .019, .091, 'glass', tier=2)
    k.box(call, y-.087, 1.347, .077, .019, .015, 'light', tier=2)
    for i in range(3):
        k.box(call, y-.086, 1.488+i*.022, .092, .016, .009, 'zinc', tier=2)
    k.cyl(call, y-.089, 1.25, .052, .022, 'brass', axis='Y', tier=1)
    k.cyl(call, y-.107, 1.25, .037, .015, 'porcelain', axis='Y', tier=2)


def _canopy(k):
    x, span, base, top = _AWNING
    y = _WALL
    # 原雨棚伸出 1.37 m。四根斜拉杆分别连接墙上双耳座和顶面支座。
    for i in range(4):
        u = x + (i-1.5)*(span-1.12)/3
        k.box(u, y-.018, 4.798, .203, .04, .306, 'iron', tier=0)
        k.box(u, y-1.131, top+.017, .193, .253, .038, 'iron', tier=0)
        a, b = (u, y-.129, 4.798), (u, y-1.131, top+.122)
        k.beam(a, b, .025, 'steel', n=12, tier=0)
        sleeve = [tuple(aa+t*(bb-aa) for aa, bb in zip(a, b)) for t in (.36, .61)]
        k.beam(*sleeve, .039, 'brass', n=8, tier=1)
        for dx in (-.049, .049):
            k.box(u+dx, y-.104, 4.798, .022, .132, .114, 'steel', tier=0)
            k.box(u+dx, y-1.131, top+.099, .022, .114, .126, 'steel', tier=0)
        for _, v, z in (a, b):
            k.cyl(u, v, z, .024, .15, 'iron', axis='X', tier=0)
            for sign in (-1, 1):
                k.cyl(u+sign*.074, v, z, .033, .022, 'brass', n=6, axis='X', tier=2)
        for dx in (-.062, .062):
            for dz in (-.109, .109):
                k.cyl(u+dx, y-.046, 4.798+dz, .015, .016, 'steel', n=6, axis='Y', tier=2)

    # 可拆木底板分段留缝，灯槽和边缘滴水线均在玻璃上方。
    k.box(x, y-1.391, top-.019, span+.046, .046, .077, 'patina', tier=0)
    k.box(x, y-1.387, base+.015, span+.022, .038, .065, 'brass', tier=0)
    module = (span-.16)/6
    for i in range(6):
        u = x + (i-2.5)*module
        for j in range(7):
            k.box(u, y-.201-j*.151, base-.017, module-.016, .13, .036, 'oak', tier=1)
        k.box(u, y-1.242, base-.017, module-.023, .121, .036, 'iron', tier=1)
        k.box(u, y-1.242, base-.044, module-.127, .055, .02, 'light', tier=1)
        for side in (-1, 1):
            k.cyl(u+side*(module/2-.038), y-1.242, base-.04, .011, .01, 'zinc', n=6, tier=2)


def _address(k, left, right):
    """上楣两端的站钟和 H06 立体字，避开偏心雨棚。"""
    y, z = _WALL, (_HEAD+_BASE)/2
    for radius, v, depth, mat in ((.511, .052, .108, 'iron'), (.485, .122, .032, 'brass'),
                                  (.446, .148, .021, 'porcelain')):
        k.cyl(left, y-v, z, radius, depth, mat, n=48, axis='Y', tier=0)
    for i in range(12):
        t = i*_tau/12
        a = .315 if i%3 == 0 else .356
        k.beam((left+a*_sin(t), y-.165, z+a*_cos(t)),
               (left+.411*_sin(t), y-.165, z+.411*_cos(t)), .014, 'iron', tier=1)
    k.cyl(left, y-.192, z, .037, .075, 'brass', axis='Y', tier=1)
    for angle, reach, v, radius in ((-55, .232, .176, .019), (60, .347, .21, .012)):
        t = angle*_tau/360
        k.beam((left, y-v, z), (left+reach*_sin(t), y-v, z+reach*_cos(t)),
               radius, 'iron', n=12, tier=1)

    k.box(right, y-.027, z, 1.92, .059, .905, 'iron', bevel=.01, tier=0)
    for dx in (-.894, .894):
        for dz in (-.385, .385):
            k.cyl(right+dx, y-.063, z+dz, .019, .016, 'brass', n=6, axis='Y', tier=2)
    for i, letter in enumerate('H06'):
        u = right + (i-1)*.619
        for side in (-1, 1):
            short = letter == '6' and side == 1
            k.box(u+side*.186, y-.081, z-(.137 if short else 0),
                  .068, .052, .342 if short else .616, 'brass', tier=0)
        for dz in {'H': (0,), '0': (-.274, .274), '6': (-.274, 0, .274)}[letter]:
            k.box(u, y-.081, z+dz, .304, .052, .068, 'brass', tier=0)


def build(k):
    lot = k.lot
    if k.code != 'H06' or lot.get('seed') != 774986 or lot.get('type') != 'hotel':
        return
    if (lot['w'], lot['d'], lot['h'], lot['lod']) != (22.5519, 28.339, 66.5647, 1):
        return
    lobby = list(_openings(_LOW, .052))
    for i, bay in enumerate(lobby):
        _window(k, bay, _SILL, _HEAD, lobby=True, door=i == 3)
        if i == 3:
            _portal(k, bay)
        else:
            _bumper(k, bay)
    _canopy(k)
    _address(k, lobby[1][0], lobby[4][0])

    # 原 cut 模式在第 14 层底板直接退台，不在这一层斜插值。
    rise = (_ROOF-_BASE)/17
    for floor in range(17):
        line = _HIGH if floor >= 13 else _LOW
        for bay in _openings(line, _GAP):
            _window(k, bay, _BASE+(floor+.225)*rise, _BASE+(floor+.824)*rise)
