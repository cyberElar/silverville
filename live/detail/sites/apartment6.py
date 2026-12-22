"""A06，旧城区地块 11。所有标高均已计入 _Lot.pt 的 160 mm 抬高。"""

from math import cos as _cos, sin as _sin, tau as _tau
from random import Random as _Random


_FRONT = -8.25
_REAR = 8.60
_BASE = .16
_BRICK = ('#985844', '#ad6951', '#b77858', '#9f604c', '#b78266')
_BRONZE = '#584b40'


def _relief(k, points, cells, y, depth, mat, tier):
    """沿 -Y 挤出 XZ 平面内逆时针凸片，只给轮廓及孔边封侧面。"""
    n = len(points)
    vertices = [(x, v, z) for v in (y - depth, y) for x, z in points]
    faces, edges = [], {}
    for cell in cells:
        faces.extend((cell, tuple(i + n for i in reversed(cell))))
        for a, b in zip(cell, cell[1:] + cell[:1]):
            if (b, a) in edges:
                del edges[b, a]
            else:
                edges[a, b] = None
    faces.extend((a, a+n, b+n, b) for a, b in edges)
    k.mesh(vertices, faces, mat, tier=tier)


def _masonry(k, head):
    # 首层窗宽 5.10 × .78。平拱的灰缝向下收分，端部压在窗间墙上。
    for bay in (-2, -1, 1, 2):
        cx = bay * 5.10
        for j in range(-16, 17):
            key = j == 0
            z0, z1 = head + (.018 if key else .046), head + (.398 if key else .364)
            bottom, top = 4.09 / 33, 4.39 / 33
            points = [(cx + (j+s)*pitch - s*.011, z)
                      for pitch, z, s in ((bottom,z0,-.5), (bottom,z0,.5),
                                          (top,z1,.5), (top,z1,-.5))]
            mat = 'stone' if key else _BRICK[(j*j + bay + 2*j) % len(_BRICK)]
            _relief(k, points, [(0,1,2,3)], _FRONT, .096 if key else .061, mat, 1)

    # 门廊两侧的错缝砖垛，底座避开 3.8 m 步道，石顶托至原雨棚下表面。
    for side in (-1, 1):
        x = side * 2.524
        k.box(x, _FRONT-.087, .254, .834, .174, .188, 'stone', bevel=.014)
        k.box(x, _FRONT-.072, .377, .784, .144, .058, 'stone', bevel=.006)
        for row in range(24):
            edges = (0, .124, .372, .620, .744) if row % 2 else (0, .248, .496, .744)
            for j, (a, b) in enumerate(zip(edges, edges[1:])):
                depth = .109 if row % 6 == 5 else .082
                color = _BRICK[(row*3 + j*2 + row//5 + side) % len(_BRICK)]
                k.box(x+side*((a+b)/2-.372), _FRONT-depth/2, .452+row*.092,
                      b-a-.010, depth, .082, color, bevel=.004)
        k.box(x, _FRONT-.068, 2.650, .784, .136, .072, 'stone', bevel=.007)
        k.box(x, _FRONT-.098, 2.7505, .850, .196, .129, 'stone', bevel=.012)


def _address(k):
    # 黄铜字直接安装在雨棚前缘。用毫米绘制字形，保留 A、0、6 的内孔。
    def letter(x, points, cells):
        _relief(k, [(x+u*.001, 2.850+v*.001) for u, v in points],
                cells, -10.110, .021, 'brass', 1)

    letter(-.242, [(0,0),(26,0),(40,43),(102,43),(116,0),(142,0),
                   (85,180),(57,180),(47,66),(95,66),(71,145)],
           [(0,1,2,8,7), (2,3,9,8), (3,4,5,6,9), (8,10,7), (10,9,6), (7,10,6)])
    ring = [(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)]
    letter(-.062, [(0,25),(25,0),(99,0),(124,25),(124,155),(99,180),(25,180),(0,155),
                   (24,35),(35,24),(89,24),(100,35),(100,145),(89,156),(35,156),(24,145)],
           ring)
    letter(.104, [(0,24),(24,0),(96,0),(120,24),(120,83),(96,107),(24,107),(0,107),
                  (24,34),(34,24),(86,24),(96,34),(96,73),(86,83),(34,83),(24,73),
                  (24,145),(35,156),(109,156),(109,180),(25,180),(0,155)],
           ring + [(7,6,16,21),(21,16,17,20),(20,17,18,19)])


def _porch(k):
    # 现有雨棚 4.42 × 1.86，前缘 Y=-10.11。顶板离开门楣及灯罩。
    _address(k)
    for side in (-1, 1):
        k.box(side*1.275, -10.122, 2.94, 1.716, .024, .028, 'brass', tier=1)
        x = side * 1.994
        k.box(x, -8.282, 2.435, .184, .064, .760, 'iron', bevel=.009, tier=0)
        k.box(x, -9.166, 2.765, .144, 1.704, .100, 'iron', tier=0)
        # 双耳板固定斜撑。只做销轴外露的两个端头，避免内部相交。
        ends = ((x, -8.394, 2.200), (x, -9.661, 2.635))
        k.beam(*ends, .042, 'patina', n=12, tier=0)
        for i, (_, y, z) in enumerate(ends):
            for s in (-1, 1):
                k.box(x+s*.054, y+(.016 if i == 0 else 0), z+(.016 if i else 0),
                      .024, .128, .128, _BRONZE, bevel=.004, tier=0)
                k.cyl(x+s*.072, y, z, .026, .012, 'brass', n=12, axis='X', tier=2)
        for dx in (-.056, .056):
            for z in (2.102, 2.628):
                k.cyl(x+dx, -8.323, z, .015, .018, 'steel', n=6, axis='Y', tier=2)
    for j in range(-10, 11):
        k.box(j*.18, -9.214, 2.803, .171, 1.598, .024,
              'oak' if j%4 else '#a57852', bevel=.003)
    for x in (-1.51, 1.51):
        k.box(x, -9.49, 2.778, .650, .082, .026, 'iron', bevel=.004)
        k.box(x, -9.49, 2.756, .594, .042, .018, 'light', tier=1)


def _intercom(k):
    # 门框外缘 |X|=1.2845，右边已有壁灯。左边设置带防雨帽的门禁。
    x = -1.576
    k.box(x, -8.289, 1.470, .342, .078, .676, 'iron', bevel=.012)
    k.box(x, -8.340, 1.470, .302, .024, .640, 'brass', bevel=.004)
    k.box(x, -8.342, 1.821, .386, .184, .026, 'patina', bevel=.004)
    k.box(x, -8.361, 1.637, .228, .018, .104, 'glass')
    k.box(x, -8.360, 1.245, .144, .016, .076, 'rubber', bevel=.003)
    k.box(x, -8.373, 1.257, .064, .010, .008, 'light', tier=2)
    for i in range(-4, 5):
        k.box(x+i*.022, -8.356, 1.735, .009, .008, .039, 'iron', tier=2)
    for col in (-1, 0, 1):
        for row in range(4):
            k.cyl(x+col*.064, -8.361, 1.535-row*.060, .021, .018,
                  'steel' if row < 3 or not col else 'iron', n=12, axis='Y', tier=2)
    for dx in (-.128, .128):
        for z in (1.177, 1.763):
            k.cyl(x+dx, -8.356, z, .007, .008, 'steel', n=8, axis='Y', tier=2)


def _drip(k, x, edge, z, width, side, close):
    # 折边只接触挑板外端，向外放坡，滴水鼻不跨越玻璃下缘。
    section = [(0,.090), (.038,.067), (.063,.067), (.063,.129), (0,.151)]
    vertices = [(x+s*side*(width/2-.012), edge+side*v, z+h)
                for s in (-1, 1) for v, h in section]
    faces = [(4,3,2,1,0), (5,6,7,8,9)]
    for i in range(5):
        j = (i+1) % 5
        faces.append((i, j, j+5, i+5))
    k.mesh(vertices, faces, 'patina', tier=0)
    if close:
        for i in range(13):
            k.cyl(x+(i-6)*(width-.28)/12, edge+side*.068, z+.100,
                  .011, .010, 'brass', n=8, axis='Y', tier=2)


def _collar(k, x, y, z, w, d, h, mat):
    # 围绕 42 × 36 mm 端柱的通孔。
    vertices = [(x+u*dx, y+v*dy, z+t) for t in (0,h)
                for dx,dy in ((w/2,d/2), (.021,.018))
                for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
    faces = []
    for i in range(4):
        j = (i+1) % 4
        faces.extend(((i,j,j+8,i+8), (i+4,i+12,j+12,j+4),
                      (i,i+4,j+4,j), (i+8,j+8,j+12,i+12)))
    k.mesh(vertices, faces, mat, tier=2)


def _balcony(k, level, z, side, setback):
    wide = level == setback
    retreat = 1.32 if level >= setback else 0
    wall = (_FRONT if side < 0 else _REAR) - side*retreat
    width = 25.5 if wide else 25.5*.58
    depth = 2.84 if wide else 1.52
    x = 0 if wide else side * 25.5*.21 * (1 if level % 6 < 3 else -1)
    edge = wall + side*depth
    _drip(k, x, edge, z, width, side, level <= 2)
    # 现有玻璃到 +1.100，扶手下口 +1.135。只在实墙投影处设弹性垫块。
    for px in (-12.42, -7.65, -2.55, 2.55, 7.65, 12.42):
        if abs(px-x) < width/2-.20:
            k.box(px, edge-side*.08, z+1.1175, .228, .052, .035, 'rubber')

    # 两道侧扶手下补扁钢。标准板端净长 1.40，退台层为 2.72。
    # 内侧扶手轴线 |X|=1.99，竖杆向实墙侧偏 20 mm 让出玻璃投影。
    # 前两根落在原有 205 mm 出挑窗台上。
    count = 24 if wide else 12
    for sign in (-1, 1):
        ex = x+sign*(width/2-.05)
        inner = abs(ex) < 2
        if inner:
            ex += sign*.020
        for i in range(count):
            u = .070 + (depth-.26)*i/(count-1)
            base = .436 if inner and u < .205 else .160
            y = wall + side*u
            post = i in (0, count-1)
            k.box(ex, y, z+(base+1.135)/2, (.040 if inner else .042) if post else .028,
                  .036 if post else .024, 1.135-base, _BRONZE if post else 'iron',
                  tier=0 if post else 1)
            if post and not inner and level <= 3:
                _collar(k, ex, y, z+base, .076, .074, .042, 'brass')
                _collar(k, ex, y, z+1.077, .056, .050, .036, 'patina')


def _leaf(k, x, y, z, angle, reach, height, color):
    # 具有中央折脊的厚叶片，叶根与叶肩截面相似，侧面保持共面。
    c, s = _cos(angle), _sin(angle)
    vertices = []
    for r, w, h in ((.055, .012, 0), (.055+reach*.40, .046, height*.64)):
        for u, v in ((w*.32,0), (0,w), (-w*.48,0), (0,-w)):
            vertices.append((x+c*(r+u)-s*v, y+s*(r+u)+c*v, z+h))
    vertices.append((x+c*(.055+reach), y+s*(.055+reach), z+height))
    faces = [(3,2,1,0)]
    for i in range(4):
        j = (i+1) % 4
        faces.extend(((i,j,j+4,i+4), (i+4,j+4,8)))
    k.mesh(vertices, faces, color, tier=1)


def _pot(k, x, y, z, variety):
    # 陶盆设在实墙窗间带，盘底自 +.160 起，远离原有木花箱及栏板。
    clay = ('#ac6648', '#50766a', '#c8ab83')[variety % 3]
    k.cyl(x, y, z+.190, .192, .060, _BRONZE, top=.224, n=12)
    k.cyl(x, y, z+.235, .152, .030, clay, n=12)
    k.cyl(x, y, z+.455, .168, .410, clay, top=.243, n=12)
    k.cyl(x, y, z+.687, .262, .054, clay, n=12)
    k.cyl(x, y, z+.723, .228, .018, 'walnut', n=12)
    greens = ('#557044', '#819251', '#395940', '#708644')
    for i in range(9):
        t = (i*5 + variety) % 9
        _leaf(k, x, y, z+.732, i*_tau/9 + variety*.47, .225 + .012*t,
              .810 - .044*t, greens[(i+variety) % 4])


def build(k):
    if (k.code != 'A06' or k.lot.get('seed') != 165922
            or (k.lot['w'], k.lot['d']) != (30, 23) or k.lot != k.plan['lots'][11]):
        return
    rng = _Random(k.lot['seed'])
    height = rng.uniform(3.06, 3.45)
    setback = rng.randrange(6, 10)
    _masonry(k, _BASE+height-.55)
    _porch(k)
    _intercom(k)
    for level in range(1, 10):
        for side in (-1, 1):
            _balcony(k, level, _BASE+level*height, side, setback)

    # 仅针对 seed=165922 的花箱分布；正面朝北，背面采光较好的位置多放几盆。
    for level, side, x in ((1,-1,-7.65), (1,1,2.55), (2,1,7.65), (3,-1,7.65),
                           (4,1,-7.65), (5,-1,2.55), (6,-1,-2.55), (7,1,7.65),
                           (8,1,-2.55), (9,1,-7.65)):
        wall = (_FRONT if side < 0 else _REAR) - side*(1.32 if level >= setback else 0)
        _pot(k, x, wall+side*.57, _BASE+level*height, level+side)
