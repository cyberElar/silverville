"""旧城 6A / 6B。只给 transit.shelter 的既有立柱、站杆和玻璃加装附件。"""
from math import cos as _cos, sin as _sin, pi as _pi


# movement.json 的 stops[:][0:3]，每五站沿道路里程递增，返程车的里程反向。
# plan.json 本身没有 motion。保留原始四位小数，和特写版的实例变换一致。
_STOPS = (
    (-478.2668, 103.6382, -.4442), (-331.1844, 44.8395, -.2326),
    (-108.946, 79.2249, .2958), (196.9593, 121.144, .1569), (328.0405, 168.8945, .4639),
    (-471.7774, 117.2726, 2.6974), (-327.7043, 59.533, 2.909),
    (-113.3484, 93.6688, 3.4374), (194.5999, 136.0585, 3.2985), (321.2838, 182.3985, 3.6055),
    (-313.1779, -383.8621, 1.6128), (-263.4738, -128.8825, 1.5119),
    (-232.9588, -28.6335, 1.0814), (-165.2104, 101.8824, 1.0895), (-122.3054, 421.1145, 1.8585),
    (-327.0656, -384.446, 4.7544), (-277.3497, -128.0639, 4.6535),
    (-245.2274, -22.0997, 4.223), (-177.5316, 108.3165, 4.2311), (-135.6343, 417.1709, 5.0001),
)


def _glass(k, at, box):
    # 原玻璃 y=-.922，原压条后表面 -.9445。背梁齐平于柱背，跨过两片之间
    # 的 120 mm 缝，只在上下端承托。下缘离地 214 mm，便于清扫排水。
    for rail, bolt, sign in ((.246, .364, 1), (2.623, 2.498, -1)):
        for mid in (-1.98, 1.98):
            box(mid, -.9695, rail, 3.842, .050, .064, 'iron', tier=0)
        for post in (-3.96, 0, 3.96):
            # 两端的接片止于柱外缘以内，中柱两侧共用一块。
            shift = -.062 if post > 0 else .062 if post < 0 else 0
            box(post+shift, -1.0035, rail, .226 if post else .354, .018, .052, 'zinc')
            for dx in ((0, 2*shift) if post else (-.126, 0, .126)):
                k.beam(at(post+dx, -1.0125, rail), at(post+dx, -1.0245, rail),
                       .011, 'steel', n=6, tier=2)
        for pane in (-2.97, -.99, .99, 2.97):
            for dx in (-.845, .845):
                x = pane + dx
                foot, tip = rail + sign*.032, bolt + sign*.044
                box(x, -.956, (foot+tip)/2, .082, .036, abs(tip-foot), 'steel')
                # 橡胶隔垫、背螺母与 transit.py 正面的点驳件同轴。
                k.beam(at(x, -.938, bolt), at(x, -.922, bolt), .036, 'rubber', n=16)
                k.beam(at(x, -.974, bolt), at(x, -.991, bolt), .019, 'zinc', n=6, tier=2)


# 站牌凸字。相同的行列合并成一个笔画，内边只用于分割端面，不生成内壁。
_FONT = {
    'A': (31, 17, 17, 31, 17, 17, 17), 'R': (31, 17, 17, 31, 28, 22, 19),
    'C': (31, 16, 16, 16, 16, 16, 31), 'H': (17, 17, 17, 31, 17, 17, 17),
    'M': (17, 27, 31, 21, 17, 17, 17), 'K': (17, 19, 22, 28, 22, 19, 17),
    'E': (31, 16, 16, 30, 16, 16, 31), 'T': (31, 4, 4, 4, 4, 4, 4),
    '1': (4, 12, 4, 4, 4, 4, 31), '2': (31, 1, 1, 31, 16, 16, 31),
    '3': (31, 1, 1, 15, 1, 1, 31), '4': (17, 17, 17, 31, 1, 1, 1),
    '5': (31, 16, 16, 31, 1, 1, 31),
}


def _relief(k, at, y, depth, cells, material, tier=1):
    """从道路看，屏幕向右为局部 -X。将共边的逆时针凸片沿 +Y 挤出。"""
    verts, faces, edges, ids = [], [], set(), {}
    for cell in cells:
        ring = []
        for x, z in cell:
            if (x, z) not in ids:
                ids[x, z] = len(verts)
                verts.extend((at(-x, y, z), at(-x, y+depth, z)))
            ring.append(ids[x, z])
        faces.extend((tuple(reversed(ring)), tuple(i+1 for i in ring)))
        for a, b in zip(ring, ring[1:] + ring[:1]):
            if (b, a) in edges:
                edges.remove((b, a))
            else:
                edges.add((a, b))
    faces.extend((a, b, b+1, a+1) for a, b in sorted(edges))
    k.mesh(verts, faces, material, tier=tier)


def _letter(k, at, x, char):
    rows = _FONT[char][::-1]
    cols = [tuple(r & (16 >> i) != 0 for r in rows) for i in range(5)]
    xx = [0] + [i for i in range(1, 5) if cols[i] != cols[i-1]] + [5]
    zz = [0] + [i for i in range(1, 7) if rows[i] != rows[i-1]] + [7]
    cells = []
    for l, r in zip(xx, xx[1:]):
        for b, t in zip(zz, zz[1:]):
            if cols[l][b]:
                cells.append([(x+(u-2.5)*.011, 1.614+v*.014)
                              for u, v in ((l, b), (r, b), (r, t), (l, t))])
    _relief(k, at, .010, .009, cells, 'porcelain', 2)


def _collar(k, at, z):
    # 铣孔套座。内缘沿用原 24 边锥杆的坡度，外缘削平，承接牌背。
    verts, faces = [], []
    for h in (z-.021, z+.021):
        r = .061 - .014*(h-.001)/3.17
        for i in range(24):
            c, s = _cos(i*_pi/12), _sin(i*_pi/12)
            outer = .076/max(abs(c), abs(s))
            verts.extend((at(4.665+r*c, -.09+r*s, h), at(4.665+outer*c, -.09+outer*s, h)))
    for i in range(0, 48, 2):
        j = (i+2) % 48
        faces.extend(((i, j, j+1, i+1), (i+48, i+49, j+49, j+48),
                      (i, i+48, j+48, j), (i+1, j+1, j+49, i+49)))
    k.mesh(verts, faces, 'zinc', tier=1)


def _flag(k, at, box, index):
    # 不动原双面线路牌及表格（下缘 1.9285）。新牌缩在原表格的宽度之内。
    name, color = ('ARCH', '#105758') if index < 10 else ('MARKET', '#203e69')
    number = index % 5 + 1
    reverse = index % 10 >= 5
    x = 4.665
    for z in (1.47, 1.74):
        _collar(k, at, z)
        for edge in (-.061, .061):
            k.beam(at(x+edge, .010, z), at(x+edge, .019, z), .008, 'steel', n=6, tier=2)
    box(x, -.002, 1.605, .610, .024, .328, color, tier=0, bevel=.004)
    box(x, .006, 1.778, .622, .060, .018, 'steel', bevel=.003)
    label = name + ' ' + str(number)
    for i, char in enumerate(label):
        if char != ' ':
            _letter(k, at, -x + (i-(len(label)-1)/2)*.071, char)

    # 车辆始终沿局部 +X，故线路图从乘客的右侧读往左侧。
    here = 5-number if reverse else number-1
    for i in range(5):
        u = x-.226+i*.100
        radius = .033 if i == here else .019
        k.beam(at(u, .010, 1.531), at(u, .025, 1.531), radius,
               '#ffbc32' if i == here else 'porcelain', n=16, tier=1)
        if i == here:
            k.beam(at(u, .025, 1.531), at(u, .033, 1.531), .014, 'iron', n=12, tier=2)
        if i < 4:
            left = u + radius + .006
            right = u + .100 - (.033 if i+1 == here else .019) - .006
            box((left+right)/2, .0175, 1.531, right-left, .015, .016, 'porcelain')
    _relief(k, at, .010, .015, [[(-x-.273, 1.531), (-x-.219, 1.496),
                                 (-x-.219, 1.566)]], '#ffbc32')


def _access(k, at, box):
    # 等候乘客在 +3.41，选另一端无座椅的开口。蓝牌贴左柱前表面，
    # 与玻璃白点带、檐下斜撑都错开，地面不增设任何障碍。
    box(-3.96, -.8075, 1.604, .322, .024, .368, '#14509c', tier=0, bevel=.004)
    for z in (1.441, 1.767):
        k.beam(at(-3.96, -.7955, z), at(-3.96, -.7865, z), .008, 'steel', n=6, tier=2)
    k.beam(at(-3.927, -.7955, 1.710), at(-3.927, -.7805, 1.710), .026,
           'porcelain', n=20)
    box(-3.978, -.788, 1.625, .058, .015, .018, 'porcelain')

    def arc(i, r):
        a = (109 + 233*i/20)*_pi/180
        return 3.925+r*_cos(a), 1.549+r*_sin(a)

    cells = [[arc(i, .084), arc(i+1, .084), arc(i+1, .064), arc(i, .064)]
             for i in range(20)]
    _relief(k, at, -.7955, .015, cells, 'porcelain')
    # 图形由背部、座面、腿部和脚踏四个斜接截面组成。
    sections = [((3.910, 1.675), (3.935, 1.675)),
                ((3.921, 1.565), (3.943, 1.589)),
                ((3.995, 1.565), (4.011, 1.589)),
                ((4.028, 1.485), (4.041, 1.513)),
                ((4.090, 1.506), (4.083, 1.527))]
    cells = [[a, c, d, b] for (a, b), (c, d) in zip(sections, sections[1:])]
    _relief(k, at, -.7955, .015, cells, 'porcelain')


def build(k):
    for index, (x, y, angle) in enumerate(_STOPS):
        c, s = _cos(angle), _sin(angle)

        def at(u, v, z):
            return x+c*u-s*v, y+s*u+c*v, .12+z

        def box(u, v, z, w, d, h, mat, tier=1, bevel=0):
            k.box(*at(u, v, z), w, d, h, mat, rz=angle, bevel=bevel, tier=tier)

        _glass(k, at, box)
        _flag(k, at, box, index)
        _access(k, at, box)
