"""O15 · lane 26。正面铝翼、吊杆雨棚节点与无框玻璃门厅。"""


# 用原 lot 372 在局部坐标重放 facades._building (seed 933218, fold)。
# 首层正面、最后一道窗楣顶边均按左端 X、右端 X、面 Y、标高记录。
# 中间 22 道边线遵循 profile(t) 的二次收分，层内则是直线放样。
_LOW = (-3.040841385088985, 11.4675, -10.04255, 5.02)
_HIGH = (.6856931987793207, 10.309196354312324, -5.33931498967017, 99.87926701539001)
_Y = _LOW[2]
_DOOR = (4.590546183467822, 7.703920177976837, 7.976909129478672, 11.090283123987687)
_SILL = .5731
_PLAZA = .145


def _section(k, left, right, y, z, profile, mat, tier):
    """沿 X 挤出凸截面。截面坐标为向街出挑量、高差，按顺时针排列。"""
    n = len(profile)
    vertices = [(x, y-r, z+h) for x in (left, right) for r, h in profile]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for a in range(n):
        b = (a+1) % n
        faces.append((a, b, b+n, a+n))
    k.mesh(vertices, faces, mat, tier=tier)


def _edge(i):
    t = i/22
    return tuple(a+(b-a)*(t if j == 3 else t*t)
                 for j, (a, b) in enumerate(zip(_LOW, _HIGH)))


def _shades(k):
    # 西向窗楣净高 .095 × 4.311785。背板随本层墙面倾斜，正面铣平。
    # 三片铝翼共用斜托上弦，外缘低，中央支座上方留 24 mm 伸缩缝。
    def seat(r):
        return -.112 - .105*(r-.068)

    for i in range(1, 23):
        left, right, y, z = _edge(i)
        _, _, y0, z0 = _edge(i-1)
        lean = (y-y0)/(z-z0)
        mid = (left+right)/2
        plate = ((.370*lean-.003, -.370), (.046*lean-.003, -.046),
                 (.068, -.046), (.068, -.370))
        web = ((.068, -.344), (.068, seat(.068)),
               (.990, seat(.990)), (.990, -.257), (.860, -.278))
        for j in range(5):
            x = mid+(j-2)*(right-left-.78)/4
            _section(k, x-.125, x+.125, y, z, plate, 'iron', 0)
            _section(k, x-.046, x+.046, y, z, web, 'zinc', 0)
            if i <= 4:
                for side in (-1, 1):
                    k.cyl(x+side*.087, y-.081, z-.094, .022, .026,
                          'steel', n=6, axis='Y', tier=2)

        for j in range(3):
            r = .104+j*.310
            # 上表面折向薄鼻端，底部留平直的贴合面。
            foil = tuple((r+u, seat(r+u)+h) for u, h in (
                (0, .018), (.025, .065), (.097, .076), (.249, .038),
                (.268, .022), (.268, 0), (0, 0)))
            for a, b in ((left+.12, mid-.012), (mid+.012, right-.12)):
                _section(k, a, b, y, z, foil, 'steel', 1 if j == 1 else 0)


def _canopy(k):
    # 原雨棚偏向橱窗，吊点沿原板分布。檐下灯具与吊杆共轴检修。
    center, width, top, bottom = 4.213329307455508, 11.69685, 4.22053, 3.93379
    for f in (-.45, -.15, .15, .45):
        x = center+width*f
        k.box(x, _Y-.028, 4.803, .204, .060, .282, 'iron', tier=1)
        k.box(x, _Y-1.17, top+.023, .218, .258, .046, 'iron', tier=1)
        a, b = (x, _Y-.114, 4.803), (x, _Y-1.17, top+.103)
        k.beam(a, b, .030, 'steel', n=12, tier=1)
        for u, v, h in (a, b):
            k.cyl(u, v, h, .071, .112, 'zinc', axis='X', tier=1)
            k.cyl(u, v, h, .033, .154, 'steel', n=8, axis='X', tier=2)
        for side in (-1, 1):
            k.cyl(x+side*.073, _Y-.068, 4.902, .016, .020,
                  'steel', n=6, axis='Y', tier=2)
        k.cyl(x, _Y-.76, bottom-.025, .135, .05, 'iron', n=24, tier=1)
        k.cyl(x, _Y-.76, bottom-.060, .112, .02, 'light', n=24, tier=2)


def _lobby(k):
    left, m1, m2, right = _DOOR
    mid = (m1+m2)/2
    # 复用原双扇玻璃。门头位于玻璃顶 3.8293 与原棚底 3.93379 之间。
    k.box(mid, _Y-.133, 3.881, right-left+.38, .270, .086, 'iron', tier=0)
    k.box(mid, _Y-.279, 3.887, right-left+.32, .022, .036, 'brass', tier=1)
    for side, edge in ((-1, left), (1, right)):
        # 玻璃肋立于两侧石垛范围内，底靴和顶靴夹固，后缘用点驳件连接。
        x = edge+side*.100
        k.box(x, _Y-.121, 2.210, .038, .196, 3.036, 'glass', tier=1)
        for low, high in ((_SILL, .692), (3.728, 3.838)):
            z = (low+high)/2
            k.box(x, _Y-.120, z, .124, .244, high-low, 'zinc', tier=1)
            k.box(x, _Y-.252, z, .096, .020, .035, 'brass', tier=2)
        for z in (1.006, 2.204, 3.414):
            k.box(x, _Y-.018, z, .108, .040, .121, 'iron', tier=1)
            k.cyl(x, _Y-.068, z, .036, .088, 'steel', axis='X', tier=1)
            k.cyl(x, _Y-.068, z, .020, .108, 'brass', n=6, axis='X', tier=2)

        # 两把拉手均落在原有 273 mm 宽中梃内。
        x = mid+side*.068
        k.cyl(x, _Y-.134, 1.711, .023, 1.006, 'brass', tier=1)
        for sign in (-1, 1):
            z = 1.711+sign*.380
            k.cyl(x, _Y-.013, z, .047, .030, 'iron', axis='Y', tier=1)
            k.cyl(x, _Y-.081, z, .018, .106, 'steel', axis='Y', tier=1)
            k.cyl(x, _Y-.134, 1.711+sign*.506, .023, .006, 'steel', tier=2)


def _approach(k):
    left, _, _, right = _DOOR
    a, b = left-.24, right+.24
    rise = (_SILL-_PLAZA)/3
    # 平台及两级踏面均落地，石板在前缘让出止滑金属条和倒角鼻口。
    for j, (back, front) in enumerate(((0, 1.10), (1.10, 1.40), (1.40, 1.70))):
        z = _SILL-j*rise
        base = _PLAZA-.012
        k.box((a+b)/2, _Y-(back+front)/2, (base+z-.052)/2,
              b-a, front-back, z-.052-base, 'concrete', tier=0)
        _section(k, a, b, _Y, z, ((back, -.052), (back, 0),
                 (front-.084, 0), (front-.084, -.052)), 'stone', 0)
        _section(k, a, b, _Y, z, ((front-.084, -.052), (front-.084, 0),
                 (front-.044, 0), (front-.044, -.052)), 'brass', 0)
        _section(k, a, b, _Y, z, ((front-.044, -.052), (front-.044, 0),
                 (front-.012, 0), (front, -.012), (front, -.052)), 'zinc', 0)

    # 沿橱窗侧向接入。坡脚埋入广场，坡顶与门槛平齐，不抬高窗台。
    run = 12.5*(_SILL-_PLAZA)
    for back, front, mat in ((0, .060, 'zinc'), (.060, 1.04, 'stone'), (1.04, 1.10, 'zinc')):
        vertices = [(x, _Y-r, h) for x, top in ((a-run, _PLAZA), (a, _SILL))
                    for r, h in ((front, .116), (back, .116), (back, top), (front, top))]
        k.mesh(vertices, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
                          (2, 3, 7, 6), (3, 0, 4, 7)], mat, tier=0)


def build(k):
    lot = k.lot
    if k.code != 'O15' or (lot['type'], lot['seed'], lot['w'], lot['d'], lot['h'], lot['lod']) != (
            'tower', 933218, 24.515, 23.5651, 104.1185, 1):
        return
    _shades(k)
    _canopy(k)
    _lobby(k)
    _approach(k)
