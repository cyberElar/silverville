"""O01 · 收分幕墙、高檐翼冠及顺坡光伏检修区。"""

# facades._building 在 lot 14 (seed 825947, chisel, sign +1) 的局部顶点采样。
# 各层角点沿高度比例的平方收分，层内则是相邻两圈之间的直线。
_BASE = 5.02
_EAVE = 162.10556995002446
_RISE = (_EAVE - _BASE) / 44
_FOOT = (-16.71, 16.71, -13.76, 14.84)
_HEAD = (-12.408908948545832, 15.950983932096324,
         -10.901993357719968, 13.367693547916348)
_LOW = 162.57290155602152  # 原生成器将低边抬到 roof_depth 的 12%
_HIGH = 166.0
_SLOPE = (_HIGH - _LOW) / (_HEAD[1] - _HEAD[0])
_BAYS = (10, 10, 11, 10)  # 原 cols[end] 经面数预算裁减后，从临街面逆时针数
_DIR = ((1, 0), (0, 1), (-1, 0), (0, -1))


def _roof(x):
    return _HIGH + (x - _HEAD[1]) * _SLOPE


def _wall(side):
    """以跨数定位，out 为墙外法向距离，along 为顺墙微调，均为米。"""
    dx, dy = _DIR[side]

    def point(bay, z, out=0., along=0.):
        f = min(44., max(0., (z - _BASE) / _RISE))
        i = int(f)
        t = (i*i + (2*i + 1)*(f-i)) / (44*44)
        x0, x1, y0, y1 = (a + (b-a)*t for a, b in zip(_FOOT, _HEAD))
        x, y = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))[side]
        u = along + bay * (x1-x0 if dx else y1-y0) / _BAYS[side]
        return x + dx*u + dy*out, y + dy*u - dx*out, z

    return point


def _span(k, a, b, mat, tier):
    """两端同序，截面正法线指向 b。各边对应平行，端面均为凸多边形。"""
    n = len(a)
    faces = [tuple(reversed(range(n))), tuple(range(n, n*2))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, n+j, n+i))
    k.mesh(a+b, faces, mat, tier=tier)


def _curtain(k, side):
    p = _wall(side)
    count = _BAYS[side]
    middle = 4 if count == 11 else 3
    ribs = (1, middle, count-middle, count-1)
    for bay in ribs:
        outer = bay in (1, count-1)
        nose = .164 if outer else .100
        # 128 mm 底座落在最窄 173 mm 的原实框内，冠部收窄以减少遮阳。
        profile = ((-.064, -.004), (-.064, .031), (-.036, nose),
                   (.036, nose), (.064, .031), (.064, -.004))

        def section(z):
            return [p(bay, z, v, u) for u, v in profile]

        for i in range(44):
            z = _BASE + _RISE*i
            _span(k, section(z+.010), section(z+_RISE-.010),
                  'steel' if outer else 'zinc', 0 if outer else 1)

        # 设备层另起一节，止于斜檐翻边下方。
        top = _roof(p(bay, _EAVE)[0])
        _span(k, section(_EAVE+.01), section(top-.205), 'brass', 0)

        # 从街面能看清的底端可拆锁片，两颗沿墙法向安装的六角螺栓。
        _, dy = _DIR[side]
        z = _BASE + .225
        k.box(*p(bay, z, nose+.009), .024 if dy else .068,
              .068 if dy else .024, .210, 'iron', tier=2)
        for dz in (-.061, .061):
            k.cyl(*p(bay, z+dz, nose+.028), .016, .016, 'brass',
                  n=6, axis='X' if dy else 'Y', tier=2)

    # 每九层的原 sill 带。顺着竖盖断开，以免横竖压盖穿插。
    stops = (0, *ribs, count)
    for floor in (9, 18, 27, 36):
        z = _BASE + (floor-1+.056)*_RISE
        drip = ((-.004, -.035), (-.004, .050), (.122, .023), (.122, -.035))
        for left, right in zip(stops, stops[1:]):
            a = [p(left, z+h, v, .084) for v, h in drip]
            b = [p(right, z+h, v, -.084) for v, h in drip]
            _span(k, a, b, 'steel', 1)

    # 分段檐口贴在斜屋面以下，低边不设凸起的挡水坎。
    def fascia(bay, u):
        z = _roof(p(bay, _EAVE, 0., u)[0])
        return [p(bay, z+h, v, u) for v, h in
                ((-.005, -.154), (-.005, -.016), (.185, -.055),
                 (.185, -.108), (.125, -.154))]

    for i in range(count):
        _span(k, fascia(i, .008), fascia(i+1, -.008), 'steel', 0)


def _intake(k, y):
    """+X 设备层实墙上的独立百叶盒。向外落水，内侧留背腔。"""
    x = _HEAD[1]
    z = _EAVE + .46
    k.box(x+.021, y, z+1.35, .052, 2.13, 2.70, 'rubber', tier=0)
    for sign in (-1, 1):
        jamb = y+sign*1.035
        k.box(x+.166, jamb, z+1.35, .246, .090, 2.70, 'iron', tier=0)
        for dz in (.16, 1.35, 2.54):
            k.cyl(x+.296, jamb, z+dz, .021, .018, 'steel', n=6, axis='X', tier=2)

    def vane(h, shape, half, mat, tier):
        ends = [[(x+v, y+u, z+h+dz) for v, dz in shape] for u in (-half, half)]
        _span(k, *ends, mat, tier)

    sill = ((-.004, -.074), (-.004, .002), (.341, -.043), (.341, -.103))
    hood = ((-.004, -.002), (-.004, .118), (.407, .060), (.407, -.002))
    vane(0., sill, 1.114, 'steel', 0)
    vane(2.70, hood, 1.114, 'steel', 0)
    # 斜叶片的前缘折成下唇。叶片两端各吃入侧框 4 mm。
    blade = ((.080, .077), (.080, .108), (.272, -.048),
             (.272, -.093), (.250, -.089))
    for i in range(14):
        vane(.135 + .185*i, blade, .994, 'zinc', 1)
    k.box(x+.391, y, z+2.676, .030, 2.218, .050, 'brass', tier=2)


def _crest(k, y, height):
    """高檐内退的变截面翼板。两块顺坡锚座和斜拉杆沿坡排布，留出排水路线。"""
    x = _HEAD[1] - .57
    rear = x - 1.55
    for cx, half in ((x, .30), (rear, .18)):
        def plate(h):
            return [(cx+u, y+v, _roof(cx+u)+h)
                    for u, v in ((-half, -.218), (half, -.218),
                                 (half, .218), (-half, .218))]

        _span(k, plate(-.006), plate(.084), 'iron', 0)
        for sign in (-1, 1):
            k.cyl(cx, y+sign*.155, _roof(cx)+.099, .032, .038,
                  'steel', n=6, tier=2)

    bottom = _roof(x) + .076
    top = _HIGH + height
    # 背缘随高度前移，迎风边倒角。上下轮廓使用同一坡度。
    def foil(z, back, lip=0.):
        return [(x+u, y+v, z+_SLOPE*u)
                for u, v in ((back-lip, -.081-lip), (.135, -.081-lip),
                             (.209+lip, -.040), (.209+lip, .040),
                             (.135, .081+lip), (back-lip, .081+lip))]

    _span(k, foil(bottom, -.245), foil(top, -.045), 'steel', 0)
    _span(k, foil(top-.004, -.045, .016), foil(top+.074, -.045, .016), 'brass', 0)

    # 拉杆两端的耳座和贯穿销。上耳座位于翼板背缘的 72% 高处。
    foot = (rear, y, _roof(rear)+.157)
    ear = (x-.170, y, bottom+.72*(top-bottom)-.170*_SLOPE)
    k.box(*foot, .150, .120, .171, 'iron', tier=0)
    k.box(*ear, .180, .120, .138, 'iron', tier=0)
    k.beam(foot, ear, .046, 'zinc', n=10, tier=0)
    for pos in (foot, ear):
        k.cyl(*pos, .031, .158, 'brass', n=12, axis='Y', tier=2)


def _deck(k, x, y, w, d, lo, hi, mat, tier=0):
    """尺寸为水平投影，两个高度都从各自顶点处的原坡面量起。"""
    def ring(h):
        return [(x+u*w, y+v*d, _roof(x+u*w)+h)
                for u, v in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]

    _span(k, ring(lo), ring(hi), mat, tier)


def _pv_row(k, x, y):
    # 每排七块。支轨沿落水方向，两端收在框下；间断式泛水座留出排水通道。
    for v in (y-.57, y+.57):
        for i in range(-2, 3):
            _deck(k, x+i*1.88, v, .36, .21, -.004, .103, 'iron')
        _deck(k, x, v, 7.97, .078, .100, .184, 'zinc')
    for i in range(-3, 4):
        u = x+i*1.15
        _deck(k, u, y, 1.126, 1.986, .181, .221, 'steel')
        _deck(k, u, y, 1.078, 1.934, .218, .237, 'solar')


def _walk(k, y):
    # 两侧纵梁与扶手共用支点。中间横向开口与两组光伏之间的通道对齐。
    for side in (-1, 1):
        v = y+side*.559
        _deck(k, -.36, v, 18.18, .096, .098, .203, 'iron')
        for start, end in ((-9.32, -1.41), (-.19, 8.61)):
            for i in range(7):
                x = start+(end-start)*i/6
                _deck(k, x, v, .24, .204, -.004, .102, 'zinc')
                k.cyl(x, v, _roof(x)+.752, .031, 1.118, 'steel', n=8, tier=0)
            for h, r, mat, tier in ((1.31, .037, 'brass', 0), (.781, .023, 'steel', 1)):
                k.beam((start, v, _roof(start)+h), (end, v, _roof(end)+h),
                       r, mat, n=8, tier=tier)
    # 分块防滑踏板的侧边止于立柱内侧，板缝向下透水。
    for i in range(15):
        x = -.36+(i-7)*1.212
        _deck(k, x, y, 1.194, 1.044, .200, .249, 'steel')
        _deck(k, x-.53, y, .049, 1.014, .246, .263, 'iron', 2)


def _vent(k, y):
    """高侧的矮型排风罩。底部连续泛水，低侧检修盖正对栈道。"""
    x = 10.30
    _deck(k, x, y, 3.08, 3.88, -.005, .165, 'zinc')
    _deck(k, x, y, 2.96, 3.64, .160, 1.355, 'iron')
    _deck(k, x, y, 3.26, 4.22, 1.350, 1.446, 'steel')
    for v in (-1.5, -.5, .5, 1.5):
        _deck(k, x, y+v, 3.22, .036, 1.442, 1.493, 'zinc', 1)
    for side in (-1, 1):
        for u in (-1.43, 0., 1.43):
            _deck(k, x+u, y+side*1.926, .086, .222, .163, 1.352, 'steel')
        # 每跨单独落在两根立梃之间，叶片沿墙长跟坡，横断面朝外下折。
        for bay in (-.715, .715):
            for i in range(6):
                h = .329+i*.176
                ends = []
                for u in (-.676, .676):
                    a = x+bay+u
                    ends.append([(a, y+side*v, _roof(a)+h+dz)
                                 for v, dz in ((1.842, .051), (2.018, -.075),
                                               (2.018, -.028), (1.842, .089))])
                if side < 0:
                    ends.reverse()
                _span(k, *ends, 'zinc', 1)
    _deck(k, 8.790, y, .068, 1.35, .291, 1.267, 'zinc', 1)
    for v in (-.53, .53):
        for h in (.418, 1.139):
            k.cyl(8.746, y+v, _roof(8.756)+h, .031, .026, 'brass',
                  n=6, axis='X', tier=2)


def _roof_plant(k):
    y = (_HEAD[2]+_HEAD[3])*.5
    for side in (-1, 1):
        for v in (2.10, 4.15, 7.07, 9.12):
            for x in (-5.4, 3.8):
                _pv_row(k, x, y+side*v)
    _walk(k, y)
    _vent(k, y)


def build(k):
    lot = k.lot
    if k.code != 'O01' or lot['seed'] != 825947:
        return
    if (lot['type'], lot['w'], lot['d'], lot['h'], lot['lod']) != ('spire', 35, 31, 166, 0):
        return
    for side in range(4):
        _curtain(k, side)
    pitch = (_HEAD[3]-_HEAD[2]) / 10
    for bay in (1.5, 2.5, 7.5, 8.5):
        _intake(k, _HEAD[2]+bay*pitch)
    for i in range(-4, 5):
        _crest(k, _HEAD[2]+(5+.4*i)*pitch, 2.28-.425*abs(i))
    _roof_plant(k)
