"""H05 · 切角旅馆。坐标为 344 号地块的局部米制坐标。"""
from math import atan2, cos, hypot, pi, sin


# 离线重放 live/facades.py 的 _building，只将 x、y、a 归零。
# seed 892068 / lod 1 / cut / sign -1。预算削减后的列数按边的起点排列。
_LOW = ((-5.735829425590075, -8.2807), (14.6414, -8.2807),
        (14.6414, 3.995545959696639), (5.735829425590075, 9.3607),
        (-14.6414, 9.3607), (-14.6414, -2.915545959696639))
_HIGH = ((-6.187144483031068, -7.1163676), (12.152362, -7.1163676),
         (12.152362, 3.932253763726975), (4.137348483031067, 8.7608924),
         (-14.202158, 8.7608924), (-14.202158, -2.287728963726975))
_BAYS = (5, 3, 2, 5, 3, 2)
_JAMB = .15775649881377873
_BASE = 5.02
_ROOF = 50.28878709964437
_RISE = (_ROOF - _BASE) / 12
_STEP = _BASE + 9 * _RISE
_PLANT = (-1.024898, .8222624, 54.9252)
_ENTRY = 4.452785287204963
_WALL = _LOW[0][1]
_NOSE = _WALL - 1.37
_SOFFIT, _DECK = 3.93379, 4.22053


def _extrude(k, origin, angle, start, end, section, mat, tier):
    """沿局部 X 挤出，截面为逆时针的 (向内距离, 相对高度)。"""
    x, y, z = origin
    c, s = cos(angle), sin(angle)
    vertices = [(x + c*u - s*v, y + s*u + c*v, z + h)
                for u in (start, end) for v, h in section]
    n = len(section)
    faces = [tuple(reversed(range(n))), tuple(range(n, n*2))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    k.mesh(vertices, faces, mat, tier=tier)


def _cornice(k, ring, z):
    # 相邻边的等距线求交，切角也连续。上沿止于屋面下，避开原花池。
    normals = []
    for i, (x, y) in enumerate(ring):
        dx, dy = x - ring[i-1][0], y - ring[i-1][1]
        length = hypot(dx, dy)
        normals.append((dy / length, -dx / length))
    miters = []
    for i, (a, b) in enumerate(normals):
        c, d = normals[(i+1) % len(ring)]
        f = 1 + a*c + b*d
        miters.append(((a+c)/f, (b+d)/f))
    section = ((-.012, -.248), (.098, -.248), (.098, -.156),
               (.272, -.156), (.272, -.071), (-.012, -.032))
    vertices = [(x + u*r, y + v*r, z+h) for r, h in section
                for (x, y), (u, v) in zip(ring, miters)]
    faces = []
    n = len(ring)
    for i in range(len(section)):
        lo, hi = i*n, (i+1) % len(section)*n
        for j in range(n):
            end = (j+1) % n
            faces.append((lo+j, lo+end, hi+end, hi+j))
    k.mesh(vertices, faces, 'patina', tier=0)


def _rooms(k, ring, first, stop):
    # 迎东、东南、南、西四面加深遮阳。北面保留短披水板。
    for side, (x, y) in enumerate(ring):
        bx, by = ring[(side+1) % len(ring)]
        a = atan2(by-y, bx-x)
        c, s = cos(a), sin(a)
        pitch = hypot(bx-x, by-y) / _BAYS[side]
        half = pitch * (.5 - _JAMB) + .096
        reach = (.406, .164, .164, .426, .548, .506)[side]
        profile = ((-reach, .058), (-reach+.042, .058), (.012, .144),
                   (.012, .246), (-reach, .168))
        for j in range(_BAYS[side]):
            u = (j+.5)*pitch
            for level in range(first, stop):
                head = _BASE + (level+.824)*_RISE
                _extrude(k, (x, y, head), a, u-half, u+half, profile, 'stone', 1)

        # 竖肋只占窗间墙中部。每三层分段，端箍横跨两肋，上下留伸缩缝。
        for j in range(1, _BAYS[side]):
            px, py = x + j*pitch*c, y + j*pitch*s
            for level in range(first, stop, 3):
                low = _BASE + level*_RISE + .098
                high = _BASE + (level+3)*_RISE - (.31 if level+3 == stop else .042)
                mid = (low + high)/2
                k.box(px+.018*s, py-.018*c, mid, .464, .056, high-low,
                      'patina', rz=a, tier=0)
                for t in (-.154, .154):
                    k.box(px+t*c+.112*s, py+t*s-.112*c, mid, .062, .146,
                          high-low-.054, 'copper', rz=a, tier=1)
                k.box(px+.203*s, py-.203*c, low+.185, .396, .046, .092,
                      'brass', rz=a, tier=2)


def _sconce(k, x):
    # 入口两侧壁灯，灯罩前设两根护条，后座宽度小于 424 mm 石柱。
    y = _WALL - .176
    k.box(x, _WALL-.032, 2.14, .272, .078, 1.42, 'iron', bevel=.012)
    k.cyl(x, y, 2.14, .081, 1.024, 'light')
    for side in (-1, 1):
        k.box(x, _WALL-.121, 2.14+side*.564, .172, .154, .082, 'brass')
        k.cyl(x, y, 2.14+side*.564, .114, .118, 'brass')
        k.cyl(x, y, 2.14+side*.653, .071, .066, 'patina', tier=2)
        k.cyl(x+side*.069, y-.077, 2.14, .011, 1.04, 'copper', n=8, tier=2)
        for dx in (-.097, .097):
            k.cyl(x+dx, _WALL-.076, 2.14+side*.644, .012, .015,
                  'steel', n=6, axis='Y', tier=2)


def _marquee(k):
    # 牌盒后下部扣在原雨棚鼻端。几何字的每笔均落在独立背板上。
    z = 4.318
    k.box(_ENTRY, _NOSE-.051, z, 2.78, .122, .748, 'iron', bevel=.018, tier=0)
    k.box(_ENTRY, _NOSE-.122, z, 2.692, .032, .668, 'patina', bevel=.006)
    for side in (-1, 1):
        for h, w in ((-.092, .314), (0, .456), (.092, .314)):
            k.box(_ENTRY+side*1.035, _NOSE-.15, z+h, w, .038, .032, 'brass')
        k.box(_ENTRY+side*1.132, _NOSE+.14, _DECK+.022, .118, .302, .056, 'zinc')
        k.beam((_ENTRY+side*1.132, _NOSE+.25, _DECK+.044),
               (_ENTRY+side*1.132, _NOSE, z+.224), .026, 'steel')

    def stroke(x, h, width, height):
        k.box(_ENTRY+x, _NOSE-.163, z+h, width, .062, height, 'porcelain',
              bevel=.006, tier=1)

    for x in (-.648, -.352, -.148, .148):
        stroke(x, 0, .068, .486)
    stroke(-.5, 0, .232, .068)
    for side in (-1, 1):
        stroke(0, side*.209, .232, .068)
        stroke(.5, side*.209, .364, .068)
        stroke(.5-side*.148, side*.1045, .068, .141)
    stroke(.5, 0, .364, .068)


def _arrival(k):
    pitch = (_LOW[1][0] - _LOW[0][0]) / _BAYS[0]
    width = 14.934228
    # 雨棚吊杆对齐大堂石柱，全部锚在窗头以上。原窗头为 3.8293。
    for i in (-1.5, -.5, .5, 1.5):
        x = _ENTRY + i*pitch
        _sconce(k, x)
        k.box(x, _WALL-.032, 4.792, .226, .078, .306, 'iron', bevel=.01)
        k.box(x, _NOSE+.17, _DECK+.027, .196, .254, .068, 'zinc', bevel=.009)
        a, b = (x, _WALL-.082, 4.792), (x, _NOSE+.17, _DECK+.088)
        k.beam(a, b, .026, 'steel', n=10)
        for point in (a, b):
            k.cyl(*point, .058, .138, 'brass', axis='X')
        for dx in (-.078, .078):
            for dz in (-.106, .106):
                k.cyl(x+dx, _WALL-.082, 4.792+dz, .014, .03,
                      'steel', n=6, axis='Y', tier=2)
    for side in (-1, 1):
        k.box(_ENTRY+side*(width+2.8)/4, _NOSE-.016, _SOFFIT+.064,
              (width-2.8)/2, .046, .08, 'brass')
    for i in range(10):
        k.box(_ENTRY, _WALL-.106-i*.124, _SOFFIT-.014, width-.084, .094,
              .042, 'oak', bevel=.005)
    for i in range(-4, 5):
        x = _ENTRY+i*1.642
        k.cyl(x, _WALL-.85, _SOFFIT-.045, .108, .032, 'iron')
        k.cyl(x, _WALL-.85, _SOFFIT-.066, .082, .018, 'light', tier=2)
    _marquee(k)


def build(k):
    """H05 在第十层起退台，两段窗间肋各自收于檐口下。"""
    _rooms(k, _LOW, 0, 9)
    _cornice(k, _LOW, _STEP)
    _rooms(k, _HIGH, 9, 12)
    _cornice(k, _HIGH, _ROOF)
    _arrival(k)
