"""O08 · 河侧竖翼、南向分段遮阳檐与机房顶的三阶光伏架。"""


# 离线重放 facades._building(plan['lots'][331])，将顶点转回地块局部坐标。
# seed 322095 → slab，长面 9 跨，短面 7 跨，18 层标准层。
_HALF = 11.36085
_FRONT, _BACK = -8.30735, 9.38735
_BASE, _ROOF = 5.02, 71.6667607923185
_RISE = (_ROOF - _BASE) / 18
_BELTS = (3, 9, 15)


def _prism(k, section, start, end, mat, tier=0, vertical=False):
    """逆时针 YZ 截面沿 X 拉伸，竖翼用 XY 截面沿 Z 拉伸。"""
    n = len(section)
    vertices = [(u, v, t) if vertical else (t, u, v)
                for t in (start, end) for u, v in section]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    k.mesh(vertices, faces, mat, tier=tier)


def _level(i):
    # 原腰带中心在层高的 5%，上下各 .037 层。顶层移到封顶下的实墙。
    return _BASE + (i + .05)*_RISE if i < 18 else _ROOF - .17


def _river(k):
    # -X 临河。翼尖略偏向 +Y，仍完全落在竖梃的正投影内
    # （半宽 .058906368243228376 * 17.6947 / 7 = .1489 m）。
    pitch = (_BACK - _FRONT) / 7
    for j in range(1, 7):
        y = _FRONT + j*pitch
        foil = [(-_HALF-r, y+s) for r, s in (
            (.320, -.066), (.320, .066), (.705, .112),
            (.752, .097), (.752, .057), (.670, .028))]
        for i in range(19):
            z = _level(i)
            # 共用端座跨过 26 mm 伸缩缝。腰带处直接坐在原外沿，
            # 首尾端座同样固定于不透明区，座背嵌入 4 mm。
            root = .236 if i in _BELTS else -.004
            k.box(-_HALF - (root+.320)/2, y, z, .320-root, .216, .232,
                  'iron', bevel=.012, tier=0)
            if i in (0, 1, 3, 9, 15, 18):
                k.cyl(-_HALF-.28, y+.118, z, .023, .020, 'steel',
                      axis='Y', n=6, tier=2)
            if i < 18:
                _prism(k, foil, z+.013, _level(i+1)-.013,
                       'brass' if j in (1, 6) else 'patina', vertical=True)


def _south(k):
    # +Y 朝南偏东。每三跨独立安装，接缝下方保留共用托臂。
    pitch = 2*_HALF/9
    for i in range(1, 19):
        z = _level(i)

        def seat(r, h=0):
            return _BACK+r, z+.035-.13*r+h

        # 折边翼板与变截面托臂共用 13% 排水坡。前缘收在用地线内。
        section = (seat(.268), seat(.605), seat(.637, .020),
                   seat(.637, .048), seat(.303, .103), seat(.268, .078))
        root = .236 if i in _BELTS else -.004
        arm = ((_BACK+root, z-.114), (_BACK+.577, z-.103),
               seat(.577), seat(root))
        for j in range(10):
            x = max(-_HALF+.19, min(_HALF-.19, -_HALF+j*pitch))
            _prism(k, arm, x-.072, x+.072, 'iron', tier=1 if j % 3 else 0)
        for j in (0, 3, 6):
            left = -_HALF+j*pitch + (.065 if j == 0 else .012)
            right = -_HALF+(j+3)*pitch - (.065 if j == 6 else .012)
            _prism(k, section, left, right, 'brass' if i in _BELTS else 'steel')


def _solar(k):
    # 机房顶 x=±5.28279525，y=.54±3.8397499。三行朝 +Y 下倾，
    # 行间净宽 .72 m，东西两端各留 .89 m；原设备、花池都在下层屋面。
    deck = k.lot['h']
    for row in range(3):
        cy = .54 + (1-row)*2.16
        height = deck + .82 + row*.46

        def surface(dy, offset=0):
            return cy+dy, height-.265*dy+offset

        def strip(mid, half, bottom, top):
            return (surface(mid-half, bottom), surface(mid+half, bottom),
                    surface(mid+half, top), surface(mid-half, top))

        for side in (-.5, .5):
            y = cy+side
            _prism(k, strip(side, .088, -.166, 0), -4.31, 4.31, 'zinc')
            for x in (-3.52, 0, 3.52):
                k.box(x, y, deck+.06, .34, .30, .12, 'concrete', bevel=.016, tier=0)
                for dx in (-.116, .116):
                    k.cyl(x+dx, y, deck+.135, .024, .030, 'steel', n=6, tier=2)
                # 柱头斜切，直接承托斜檩条的下翼缘。
                post = ((y-.066, deck+.12), (y+.066, deck+.12),
                        surface(side+.066, -.166), surface(side-.066, -.166))
                _prism(k, post, x-.066, x+.066, 'iron')
                # 圆撑端截面垂直于杆轴，斜接端略入柱内，避免露出半个端盖。
                if row and side < 0:
                    k.beam((x, y+.036, deck+.215),
                           (x, cy+.464, height-.415), .035, 'steel', tier=1)
            if row:
                for sign in (-1, 1):
                    k.beam((sign*.052, y, deck+.215),
                           (sign*3.468, y, height-.265*side-.26),
                           .031, 'steel', tier=1)

        for j in range(-2, 3):
            x = j*1.76
            _prism(k, strip(0, .72, 0, .059), x-.866, x+.866, 'solar')


def build(k):
    lot = k.lot
    if k.code != 'O08' or (lot['type'], lot['seed'], lot['lod'], lot['w'],
                           lot['d'], lot['h']) != ('office', 322095, 0, 24.3017, 20.0947, 75.3365):
        return
    _river(k)
    _south(k)
    _solar(k)
