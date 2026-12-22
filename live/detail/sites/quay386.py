"""386 · ORCHARD PRINTS。坐标沿用 Frontage，临街面朝 -Y。"""


_ENAMEL = '#1a3540'
_INKS = ('#197e90', '#b84352', '#e4a43a', '#242931')


def _relief(k, x, back, z, outline, depth, mat, tier=0):
    """凸形印版，沿 XZ 轮廓收一圈斜口，正面朝街。"""
    count = len(outline)
    cx = sum(u for u, v in outline) / count
    cz = sum(v for u, v in outline) / count
    area = sum(outline[i-1][0]*v - outline[i-1][1]*u
               for i, (u, v) in enumerate(outline))
    if area < 0:
        outline = outline[::-1]
    verts = [(x+cx+(u-cx)*s, back-t, z+cz+(v-cz)*s)
             for t, s in ((0, 1), (depth*.65, 1), (depth, .91))
             for u, v in outline]
    faces = [tuple(reversed(range(count))), tuple(range(2*count, 3*count))]
    for start in (0, count):
        for i in range(count):
            a, b = start+i, start+(i+1) % count
            faces.append((a, b, b+count, a+count))
    k.mesh(verts, faces, mat, tier=tier)


def _seal(k, x):
    # 原招牌前皮 -0.50。字组之间留出的两块空地各装一枚双色果实。
    z = 3.61
    k.cyl(x, -.514, z, .272, .028, 'brass', n=48, axis='Y', tier=0)
    k.cyl(x, -.537, z, .249, .018, _ENAMEL, n=48, axis='Y', tier=0)
    half = ((.010, -.148), (.066, -.170), (.109, -.156), (.150, -.108),
            (.177, -.037), (.174, .030), (.148, .077), (.102, .101),
            (.062, .097), (.010, .070))
    seed = ((.025, -.021), (.048, -.033), (.059, -.062),
            (.046, -.078), (.026, -.057))
    for s, ink in ((-1, _INKS[2]), (1, _INKS[1])):
        _relief(k, x, -.546, z, [(s*u, v) for u, v in half], .025, ink)
        _relief(k, x, -.571, z, [(s*u, v) for u, v in seed], .016, 'walnut', 1)
        # 中间的翼条向外收细，两端各留一枚可拆螺钉。
        for dz in (-.063, .063):
            k.box(x+s*.420, -.510, z+dz, .227, .020, .021,
                  'brass', bevel=.003, tier=1)
        wing = ((.315, -.022), (.684, -.011), (.71, 0),
                (.684, .011), (.315, .022))
        _relief(k, x, -.500, z, [(s*u, v) for u, v in wing], .024, 'brass')
        for u in (.350, .643):
            k.cyl(x+s*u, -.528, z, .008, .008, 'iron', n=6, axis='Y', tier=2)
    _relief(k, x, -.546, z, ((-.010, .109), (.011, .109),
                             (-.015, .193), (-.044, .186)), .022, 'brass')
    _relief(k, x, -.546, z, ((.018, .119), (.039, .162), (.078, .190),
                             (.142, .189), (.115, .144), (.076, .122)), .024, 'patina')


def _proof(k, x):
    # 门柱原压条内净宽 186 mm。窄条校色样的顶端低于壁灯底座。
    k.box(x, -.247, 1.30, .154, .018, .548, 'brass', bevel=.003, tier=0)
    k.box(x, -.264, 1.30, .131, .016, .523, 'porcelain', bevel=.003, tier=0)
    for i, ink in enumerate(_INKS):
        k.cyl(x, -.280, 1.398-i*.095, .038, .016, ink, n=16, axis='Y', tier=0)
    # 四向套准标及上下两对固定钉。
    k.cyl(x, -.280, 1.497, .024, .016, 'iron', n=24, axis='Y', tier=1)
    k.cyl(x, -.292, 1.497, .012, .008, 'porcelain', n=16, axis='Y', tier=2)
    for s in (-1, 1):
        k.box(x+.041*s, -.277, 1.497, .021, .010, .009, 'iron', tier=2)
        k.box(x, -.277, 1.497+.041*s, .009, .010, .021, 'iron', tier=2)
        for dz in (-.241, .241):
            k.cyl(x+s*.047, -.276, 1.30+dz, .008, .008, 'brass', n=8, axis='Y', tier=2)


def _gallery(k, x, width):
    # 后墙正面 3.33，三张原画的背面 3.2375，顶边 2.315。
    # 每开间一段挂轨，两端可卸止挡，滑块下各有一支吊杆。
    span = width-.16
    k.box(x, 3.300, 2.500, span, .060, .062, 'walnut', tier=0)
    k.box(x, 3.262, 2.522, span, .016, .018, 'brass', tier=1)
    for s in (-1, 1):
        u = x+s*(span/2-.046)
        k.box(u, 3.255, 2.490, .049, .030, .042, 'iron', tier=1)
        k.cyl(u, 3.235, 2.490, .011, .010, 'brass', n=6, axis='Y', tier=2)
    for offset in (-.31, 0, .31):
        center = x+offset*width
        for s in (-1, 1):
            u = center+s*.084*width
            k.box(u, 3.254, 2.487, .058, .032, .046, 'brass', bevel=.004, tier=1)
            k.cyl(u, 3.233, 2.487, .010, .010, 'iron', n=6, axis='Y', tier=2)
            k.cyl(u, 3.254, 2.3895, .009, .149, 'steel', n=10, tier=1)
            k.box(u, 3.2575, 2.286, .055, .040, .058, 'iron', tier=1)
            # 下部两点缓冲限位，让悬挂画框保持垂直。
            k.cyl(u, 3.28375, 1.017, .026, .0925, 'rubber', n=12, axis='Y', tier=2)


def _easel(k, x):
    # 台面 .8475，画框底边 .855，正面 .5225。铜唇只扣住黑框下沿。
    for s in (-1, 1):
        u = x+s*.195
        k.box(u, .550, .85125, .066, .055, .0075, 'rubber', tier=2)
        k.box(u, .5105, .8625, .066, .024, .030, 'brass', bevel=.003, tier=1)
        k.box(u, .6975, .8655, .066, .240, .036, 'walnut', bevel=.003, tier=1)
        k.box(u, .5935, 1.1275, .044, .032, .488, 'oak', tier=1)
        # 斜撑两端分别按立柱背面与底脚上表面切平。
        profile = ((.6095, 1.257), (.763, .8835), (.791, .8835), (.6095, 1.325))
        verts = [(u+dx, y, z) for dx in (-.012, .012) for y, z in profile]
        k.mesh(verts, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                       (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'brass', tier=1)
        for y, z, offset in ((.5935, 1.291, .027), (.777, .866, .038)):
            k.cyl(u+s*offset, y, z, .012, .010, 'brass', n=8, axis='X', tier=2)
        k.cyl(u, .4935, .863, .008, .010, 'iron', n=6, axis='Y', tier=2)


def _brayer(k, x, ink):
    """手印胶辊卧放在左侧托架上。轴颈搁在双座上，胶面不触底。"""
    k.box(x, .508, .8625, .394, .514, .030, 'walnut', bevel=.005, tier=1)
    k.box(x, .632, .8865, .272, .190, .018, 'zinc', bevel=.003, tier=1)
    k.cyl(x, .632, .971, .064, .236, ink, n=28, axis='X', tier=1)
    for s in (-1, 1):
        k.cyl(x+s*.127, .632, .971, .046, .018, 'iron', n=20, axis='X', tier=1)
        k.cyl(x+s*.146, .632, .971, .015, .020, 'steel', n=12, axis='X', tier=1)
        k.box(x+s*.146, .632, .91675, .019, .080, .0785, 'oak', tier=1)
        k.box(x+s*.166, .569, .971, .020, .190, .044, 'steel', bevel=.004, tier=1)
        k.cyl(x+s*.181, .632, .971, .016, .010, 'brass', n=6, axis='X', tier=2)
    k.box(x, .486, .971, .312, .024, .044, 'steel', bevel=.003, tier=1)
    k.cyl(x, .454, .971, .028, .040, 'brass', n=16, axis='Y', tier=1)
    k.cyl(x, .361, .971, .037, .146, 'oak', n=20, axis='Y', top=.026, tier=1)
    k.cyl(x, .278, .971, .030, .020, 'walnut', n=20, axis='Y', top=.037, tier=2)
    k.box(x, .454, .91025, .078, .036, .0655, 'oak', tier=1)


def build(k):
    gap = (k.lot['w']-.85)/5
    for side in (-1, 1):
        _seal(k, side*gap*1.41)
        _proof(k, side*gap*.5)
    for bay in range(-2, 3):
        _gallery(k, bay*gap, gap-.16)
    for bay, ink in zip((-2, -1, 1, 2), _INKS):
        x = bay*gap
        _easel(k, x)
        _brayer(k, x-.729, ink)
