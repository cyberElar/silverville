"""ARCH & PAPER · 四册河岸隧道书、装订色票和拱廊雨篷配件。坐标沿用 CloseFront。"""

from math import cos as _cos, pi as _pi, sin as _sin


_TABLE = .8 + .095 / 2
_PAPER = '#f5e5bd'
_INK = '#183f3e'
# 沿街按晨、昼、暮、夜排列。封套、衬纸、河面、折帆、日月。
_EDITIONS = (
    ('#28635b', '#ebac79', '#7eb7aa', '#bc5138', '#f9c76d'),
    ('#254866', '#9bcabd', '#398282', '#db743f', '#ffda82'),
    ('#933f36', '#e89c6b', '#3c7275', '#e7ae53', '#ffb249'),
    ('#343452', '#6683a3', '#34506b', '#c7745c', '#ffe8ab'),
)


def _strip(k, pairs, offset, mat, tier):
    """依次连接横截线，沿背面方向挤出。端头封闭，折痕处共用顶点。"""
    front = [p for pair in pairs for p in pair]
    n = len(front)
    back = [(x + offset[0], y + offset[1], z + offset[2]) for x, y, z in front]
    faces = [(0, n, n + 1, 1), (n - 1, 2*n - 1, 2*n - 2, n - 2)]
    for i in range(0, n - 2, 2):
        j = n + i
        faces.extend(((i, i+1, i+3, i+2), (j+2, j+3, j+1, j),
                      (i+2, j+2, j, i), (i+1, j+1, j+3, i+3)))
    k.mesh(front + back, faces, mat, tier=tier)


def _cut(k, x, y, z, outline, depth, mat, tier=1):
    """朝街看为逆时针的凸形纸板。"""
    n = len(outline)
    vertices = [(x + u, v, z + h) for v in (y, y + depth) for u, h in outline]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2*n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i + n, j + n, j))
    k.mesh(vertices, faces, mat, tier=tier)


def _arch(k, x, y, z, rise, radius, width, depth, mat, tier=0, seat=0):
    radii = (radius, radius - width)
    pairs = [tuple((x - r, y, z) for r in radii)]
    for i in range(25):
        a = _pi * i / 24
        pairs.append(tuple((x - r * _cos(a), y,
                            z + rise + min(r * _sin(a), radius - seat)) for r in radii))
    pairs.append(tuple((x + r, y, z) for r in radii))
    _strip(k, pairs, (0, depth, 0), mat, tier)


def _town(k, x, z, edition):
    # 后景排屋，山墙切成五边形，屋脊上方留给悬挂的日月。
    heights = ((.302, .346, .307, .281), (.349, .296, .321, .365),
               (.31, .368, .334, .298), (.277, .316, .347, .32))
    for j, h in enumerate(heights[edition]):
        u = x + (j - 1.5) * .086
        color = ('#a55c43', '#deb078', '#39716a', '#844b44')[(j + edition) % 4]
        _cut(k, u, .514, z, ((-.042, 0), (.042, 0), (.042, h - .034),
                             (0, h), (-.042, h - .034)), .024, color)
        for side in (-1, 1):
            k.box(u + .018 * side, .510, z + h - .055, .014, .008, .023,
                  _PAPER if edition == 3 else _INK, tier=2)
        k.box(u, .509, z + h - .078, .068, .010, .008, 'oak', tier=2)
        k.box(u, .509, z + .079, .03, .010, .078, _INK, tier=2)


def _river(k, x, z, edition):
    _, lining, water, sail, _ = _EDITIONS[edition]
    # 拱顶削平 5 mm 承托桥面。两端撑片的底边逐点贴合拱背第 6、7 段。
    _arch(k, x, .426, z, .10, .15, .026, .032, lining, seat=.005)
    k.box(x, .442, z + .2575, .342, .046, .025, _INK, tier=0)
    for side in (-1, 1):
        feet = [(side * .15 * _cos(i * _pi / 24), .10 + .15 * _sin(i * _pi / 24))
                for i in (6, 7, 8)]
        if side > 0:
            feet.reverse()
        # 拱背向上凸，按弦分成两个凸四边形，共用中间截线。
        pairs = [((x + u, .431, z + .245), (x + u, .431, z + h)) for u, h in feet]
        _strip(k, pairs, (0, .022, 0), 'oak', 1)
    for j in range(-4, 5):
        k.box(x + j * .04, .442, z + .285, .009, .011, .030, 'brass', tier=2)
    k.box(x, .442, z + .305, .334, .012, .010, 'brass', tier=2)

    # 两片错峰的浪沿夹住折帆船。前片足够低，保留船舷轮廓。
    for y, height, mat, phase in ((.308, .043, water, 0), (.386, .071, lining, 2)):
        pairs = []
        for j in range(21):
            u = x + (j - 10) * .018
            h = height + .009 * _sin((j + phase) * _pi / 2.5)
            pairs.append(((u, y, z + h), (u, y, z)))
        _strip(k, pairs, (0, .018, 0), mat, 1)
    u = x + (-.067, .043, -.025, .068)[edition]
    _cut(k, u, .334, z, ((-.049, .032), (.042, .032), (.071, .071),
                         (-.075, .071)), .040, 'walnut')
    # 船底的纸插脚隐藏在浪后。
    k.box(u, .354, z + .016, .057, .022, .032, water)
    k.box(u, .354, z + .139, .016, .016, .136, 'oak')
    _cut(k, u, .345, z, ((-.069, .080), (-.008, .080), (-.008, .202)),
         .018, _PAPER)
    _cut(k, u, .345, z, ((.008, .080), (.057, .080), (.008, .165)), .018, sail)


def _pendant(k, x, z, spring, edition):
    # 吊片略向拱心收，给斜向街景留出视差。吊杆浅埋抵消圆弧弦高。
    dx = (.042, -.027, .037, -.044)[edition]
    center = spring + .089
    pin = dx + (.008 if edition == 3 else 0)
    top = spring + (.210**2 - pin**2)**.5 + .002
    length = top - center - .049
    k.box(x + pin, .585, z + top - length/2, .016, .016, length, 'brass')
    sun = _EDITIONS[edition][-1]
    if edition != 3:
        k.cyl(x + dx, .585, z + center, .050, .020, sun, n=28, axis='Y')
        return
    # 夜册弯月的缺口直接切空，两个钝尖保留装订厚度。
    pairs = []
    for i in range(17):
        a = _pi * (i / 16 - .5)
        h = z + center + .050 * _sin(a)
        pairs.append(((x + dx - .050 * _cos(a), .575, h),
                      (x + dx + .016 - .034 * _cos(a), .575, h)))
    _strip(k, pairs, (0, .020, 0), sun, 1)


def _tunnel(k, x, edition):
    cloth, lining, _, _, _ = _EDITIONS[edition]
    spring = (.298, .366, .366, .298)[edition]
    z = _TABLE + .048
    k.box(x, .436, _TABLE + .024, .526, .38, .048, 'walnut', bevel=.005, tier=0)
    # 前后封面与内缘烫金。两侧手风琴折页按实际封面净距 270 mm 展开。
    _arch(k, x, .275, z, spring, .246, .035, .028, cloth)
    _arch(k, x, .280, z, spring, .211, .015, .018, 'brass', 1)
    _arch(k, x, .573, z, spring, .246, .036, .024, lining)
    for side in (-1, 1):
        pairs = []
        for i in range(7):
            u = x + side * (.229 - .032 * (i % 2))
            v = .303 + i * .045
            pairs.append(((u - .010, v, z + spring - .012),
                          (u + .010, v, z + spring - .012)))
        _strip(k, pairs, (0, 0, .012 - spring), _PAPER, 1)
        # 固定封套的包角和压钉，均装在外侧，不占纸景开口。
        u = x + side * .229
        k.box(u, .267, z + .034, .032, .016, .068, 'brass')
        for h in (.016, .052):
            k.cyl(u, .255, z + h, .005, .008, 'iron', n=8, axis='Y', tier=2)
    _pendant(k, x, z, spring, edition)
    _town(k, x, z, edition)
    _river(k, x, z, edition)


def _swatches(k, x, edition):
    # 桌面右侧的装帧纸样。双耳夹持贯穿轴，逐张沿轴退让，不让扇面互穿。
    cloth, lining, water, sail, _ = _EDITIONS[edition]
    k.box(x, .453, _TABLE + .017, .318, .232, .034, 'oak', bevel=.005, tier=0)
    pivot = _TABLE + .101
    for y in (.381, .525):
        k.box(x, y, pivot - .022, .068, .022, .090, 'walnut', bevel=.003, tier=0)
    k.cyl(x, .453, pivot, .010, .152, 'brass', axis='Y', tier=0)
    for y in (.365, .541):
        k.cyl(x, y, pivot, .017, .010, 'brass', n=16, axis='Y', tier=2)
    k.box(x, .357, pivot, .018, .006, .006, 'iron', tier=2)

    colors = (cloth, _PAPER, sail, water, lining, '#b16c43', _INK)
    for i, step in enumerate((0, -1, 1, -2, 2, -3, 3)):
        a = step * .197
        y = .394 + i * .017
        c, s = _cos(a), _sin(a)

        def pt(u, h):
            return (u*c + h*s, h*c - u*s)

        outline = (pt(-.036, -.028), pt(.036, -.028), pt(.036, .188),
                   pt(.024, .200), pt(-.024, .200), pt(-.036, .188))
        _cut(k, x, y, pivot, outline, .015, colors[i], 0 if i in (0, 5, 6) else 1)
        # 每张色票露出的纸角各有一枚压箔圆点。
        dx, dz = pt(.017 if step >= 0 else -.017, .18)
        k.cyl(x + dx, y - .0035, pivot + dz, .007, .007,
              'brass', n=12, axis='Y', tier=2)

    # 首张封签上的分尖钢笔浮雕，笔缝一直开到圆形气孔。
    for side in (-1, 1):
        half = [(.003, .066), (.025, .096), (.016, .144), (.003, .144)]
        if side < 0:
            half = [(-u, h) for u, h in reversed(half)]
        _cut(k, x, .384, pivot, half, .010, 'brass', 2)
    k.cyl(x, .380, pivot + .100, .008, .008, _INK, n=12, axis='Y', tier=2)
    k.box(x, .389, pivot + .154, .038, .010, .010, 'brass', tier=2)


def _arcade(k, gap):
    # Kit already places this shop at the CloseFront origin and yaw.
    # Retain the four canvas drops and keep the central entrance clear.
    edge = (gap-.25)/2
    for bay in (-2, -1, 1, 2):
        x = gap*bay
        # Sloping cloth runs (-.30, 3.04) to (-1.58, 2.68). Seat a roller
        # and hem tube beneath it and hang the roller from the lower cornice.
        k.beam((x-edge+.13, -.346, 2.982), (x+edge-.13, -.346, 2.982),
               .041, 'walnut', n=12)
        k.beam((x-edge, -1.531, 2.66), (x+edge, -1.531, 2.66),
               .032, 'iron', n=12, tier=0)
        for sign in (-1, 1):
            support = x+sign*(edge-.205)
            # Return around the back of the fabric at y=-.30, so the
            # bracket cannot break through the canvas at its high edge.
            k.box(support, -.362, 3.073, .144, .274, .034,
                  'iron', bevel=.004)
            k.box(support, -.258, 3.013, .042, .052, .094, 'zinc')
            k.box(support, -.291, 2.974, .038, .114, .031, 'zinc')
            k.beam((support-.034, -.346, 2.972), (support+.034, -.346, 2.972),
                   .052, 'brass', n=12)
            for dx in (-.047, .047):
                k.cyl(support+dx, -.451, 3.049, .012, .017,
                      'brass', n=6, tier=2)
            # Clamped eye at the outer end of the existing inclined stay.
            tip = x+sign*edge
            k.beam((tip-.038, -1.531, 2.655), (tip+.038, -1.531, 2.655),
                   .038, 'brass', n=12)
            k.beam((tip+sign*.036, -1.531, 2.655), (tip+sign*.053, -1.531, 2.655),
                   .024, 'iron', n=6, tier=2)
        for dx in (-gap*.225, gap*.225):
            k.beam((x+dx, -.346, 3.01), (x+dx, -1.531, 2.6765),
                   .016, 'zinc', n=8)


def build(k):
    gap = (k.lot['w'] - .85) / 5
    half_table = .41 * (gap - .16)
    for edition, bay in enumerate((-2, -1, 1, 2)):
        # 避开中门与每跨原有的百科全书、叠书和喜林芋。
        x = bay * gap
        _tunnel(k, x - half_table + .281, edition)
        _swatches(k, x + .60, edition)
    _arcade(k, gap)
