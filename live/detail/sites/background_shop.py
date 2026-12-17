"""旧城区沿街小店。所有尺寸均为 _building 的局部米制坐标。"""

from random import Random as _Random


_EXCLUDED = {'X327', 'X335', 'X346', 'X358', 'X386', 'X465'}
_PAINT = ('#264b4d', '#973d31', '#c59a4d', '#d2c2a4', '#34455a', '#5d7567')
_PLAZA = .145


def _front(lot):
    # 与 facades._building 的 shop 分支同步。choice 的序列长度影响后续抽样。
    rng = _Random(lot['seed'])
    old = rng.random() < .47
    for count in (6 if old else 7, 8, 7, 4):
        rng.randrange(count)
    paint = rng.choice(_PAINT)
    rng.randrange(4)
    mode = rng.choice(('slab', 'recede', 'court'))
    rng.randrange(7)
    lod = lot['lod']
    width = lot['w'] - (.54 if lod == 2 else 1.58)
    y = (.55 if lod == 2 else 1.74) - lot['d'] / 2
    height = lot['h'] - .16
    clear = height - min(.12 * height, rng.uniform(.83, 2.4))
    lobby = min(clear, 3.95)
    if not round((clear - lobby) / rng.uniform(3.4, 4.02)):
        lobby = clear
    # 这批 shop 的开间均未触发面数预算缩减。court 仅切去后院。
    cols = max(1, round(width / (3.12, 4.28, 99)[lod]))
    pitch = width / cols
    door = (cols // 2 + .5) * pitch - width / 2
    # 本批门前可能触发 >4.2 m 亮窗细分的只有三开间首窗。
    # 原 facade 将亮窗右下角回写到 bl，后继门缝下端随之偏移，上端不变。
    skew = 0.
    if cols == 3 and pitch*.896 > 4.2:
        for _ in range(3):  # lt, tint, thickness
            rng.random()
        rng.choice((-1, 1))
        if rng.random() < .32:
            pane = .896 * pitch
            skew = .5 * (.052*pitch + .2*pane + .8*min(.76*pane, 3.22))
    return width, y, lobby, pitch, door, paint, old, mode, skew


def _shelter(k, width, y, lobby, door, paint, compact):
    # 原雨篷底至玻璃顶仅有 .0215 个门厅高，灯槽与扩散罩合计 52 mm。
    glass = .16 + .755 * lobby
    if compact:
        # 单片大橱窗只有 550 mm 退界。在实心过梁上挂一块向街面找坡的折边篷。
        span = width * .214
        bottom = glass + .115
        section = ((0, .095), (-.442, .015), (-.442, .065), (0, .145))
        verts = [(x, y + v, bottom + z) for x in (-span/2, span/2) for v, z in section]
        k.mesh(verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
                       (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], paint, tier=0)
        k.box(0, y-.457, bottom+.011, span, .03, .108, paint, tier=0)
        k.box(0, y-.022, bottom+.177, span, .044, .075, 'zinc')
        # 灯槽顶面压入斜板，前沿留出滴水边。
        soffit = bottom + .046
        depth = .314
        top = bottom + .069
        reach = .41
    else:
        span = .74 * width
        soffit = .16 + .7765 * lobby
        top = .16 + .8355 * lobby
        depth = .965
        reach = 1.19

    lamp = min(span * .55, width * .153)
    k.box(door, y-depth, soffit-.016, lamp, .077, .032, 'iron')
    k.box(door, y-depth, soffit-.042, lamp-.06, .048, .02, 'light')
    # 吊点落在原店标两侧，上锚板止于首层楼板以下。
    for side in (-1, 1):
        x = side * span * .414
        z = .16 + lobby * .948
        k.box(x, y-.019, z, .104, .038, .204, 'iron')
        if compact:
            k.box(x, y-reach, top+.014, .098, .06, .044, 'zinc')
        else:
            k.box(x, y-reach, top+.014, .098, .106, .028, 'zinc')
        k.beam((x, y-.028, z), (x, y-reach, top+.023), .016, 'steel')
        for dz in (-.067, .067):
            k.cyl(x, y-.045, z+dz, .014, .014, 'brass', n=6, axis='Y', tier=2)


def _blade(k, x, y, z, paint, motif):
    # 双面搪瓷挑牌，固定在最外侧的实墙窄垛。两根短臂抵抗风致扭转。
    k.box(x, y-.018, z, .09, .036, .333, 'iron', tier=0)
    cy = y - .285
    k.cyl(x, cy, z, .19, .046, 'brass', n=24, axis='X', tier=0)
    for side in (-1, 1):
        k.box(x, y-.082, z+side*.077, .041, .092, .033, 'iron', tier=0)
        k.cyl(x, y-.042, z+side*.135, .013, .012, 'steel', n=6, axis='Y', tier=2)
        k.cyl(x+side*.031, cy, z, .17, .016, paint, n=24, axis='X', tier=0)
        fx = x + side*.047
        ink = 'iron' if paint in ('#d2c2a4', '#c59a4d') else 'porcelain'
        if motif == 0:  # 外带杯
            k.box(fx, cy, z-.019, .016, .106, .133, ink)
            k.box(fx, cy, z+.071, .016, .145, .025, ink)
            k.cyl(x+side*.061, cy, z-.01, .027, .012, 'brass', n=10, axis='X', tier=2)
        elif motif == 1:  # 书脊
            for i, h in enumerate((.138, .177, .119)):
                k.box(fx, cy+(i-1)*.059, z-.077+h/2, .016, .041, h, ink)
        else:  # 礼盒
            for i in (-1, 1):
                k.box(fx, cy+i*.049, z-.033, .016, .076, .093, ink)
            k.box(fx, cy, z+.04, .016, .197, .029, ink)
            k.cyl(fx, cy, z+.085, .028, .016, 'brass', n=10, axis='X')


def _seat(k, x, y, length, wood):
    # 窗台下矮凳。脚板、双道支架、纵向联梁和留排水缝的木条。
    cy = y - .256
    k.box(x, cy, _PLAZA+.224, length*.72, .061, .054, 'iron', tier=0)
    for side in (-1, 1):
        dx = x + side*(length*.36+.026)
        k.box(dx, cy, _PLAZA+.015, .106, .343, .03, 'iron', tier=0)
        k.box(dx, cy, _PLAZA+.142, .052, .166, .224, 'iron', tier=0)
        k.box(dx, cy, _PLAZA+.275, .071, .38, .042, 'iron', tier=0)
        for dy in (-.141, .141):
            k.cyl(dx, cy+dy, _PLAZA+.037, .016, .014, 'steel', n=6, tier=2)
    for i in range(4):
        k.box(x, cy+(i-1.5)*.101, _PLAZA+.317, length, .09, .042, wood,
              bevel=.005, tier=0)


def _herbs(k, x, y, length, paint):
    # 低矮香草槽，植株从土面生出，最高叶尖仍低于玻璃下沿。
    cy = y - .236
    for side in (-1, 1):
        k.box(x+side*length*.35, cy, _PLAZA+.026, .082, .27, .052, 'rubber', tier=0)
    k.box(x, cy, _PLAZA+.132, length, .32, .16, paint, bevel=.012, tier=0)
    k.box(x, cy, _PLAZA+.222, length-.044, .276, .02, '#46372b')
    for j in range(4):
        cx = x + (j-1.5)*length*.224
        for i, (u, v) in enumerate(((.8, .6), (-.8, .6), (0, -1), (0, 1))):
            z = _PLAZA + .224
            tip = .103 if i == 3 else .055 + .012*((i+j) % 3)
            root, reach = (.0, .02) if i == 3 else (.028, .112)
            mx, my = cx+u*(reach+root)/2, cy+v*(reach+root)/2
            mz = z+tip/2
            k.mesh([(cx+u*root, cy+v*root, z), (mx+v*.031, my-u*.031, mz),
                    (cx+u*reach, cy+v*reach, z+tip), (mx-v*.031, my+u*.031, mz),
                    (mx-u*.012, my-v*.012, mz+.01), (mx+u*.012, my+v*.012, mz-.01)],
                   [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4),
                    (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)],
                   ('#557647', '#72924d', '#47683d', '#97ab5d')[i])


def build(k):
    if k.code in _EXCLUDED or k.lot['type'] != 'shop':
        return
    width, y, lobby, pitch, door, paint, old, mode, skew = _front(k.lot)
    lod = k.lot['lod']
    compact = lod == 2
    _shelter(k, width, y, lobby, door, paint, compact)
    side = -1 if door > .01 or old else 1
    _blade(k, side*(width/2-.026*pitch), y, .16+.65*lobby, paint,
           ('slab', 'recede', 'court').index(mode))
    if not compact:
        # 双扇门中缝只有 .042 × .896 个开间宽，拉手和底座均在金属带内。
        head = .16 + .755*lobby
        # 首窗亮区底边上移 (1-.87)*.25 倍净高，门缝下端承接一半。
        rise = .67*lobby * (1-.13*.25*.5 if skew else 1)
        slope = skew / rise
        for z in (.99, 1.39):
            k.cyl(door+(head-z)*slope, y-.042, z, .026, .084, 'brass', n=10, axis='Y')
        k.beam((door+(head-.945)*slope, y-.084, .945),
               (door+(head-1.435)*slope, y-.084, 1.435), .018, 'brass', n=12)
        x = door - pitch/2
        k.box(x, y-.023, 1.31, .124, .046, .231, 'iron', bevel=.008)
        k.cyl(x, y-.055, 1.275, .032, .018, 'brass', n=12, axis='Y', tier=2)
        k.box(x, y-.054, 1.365, .07, .016, .018, 'light', tier=2)

    depth = .43 if compact else .83
    mat = min(1.84, pitch*.56)
    k.box(door+skew, y-depth/2-.024, _PLAZA+.008, mat, depth, .016, 'rubber',
          bevel=.003, tier=0)
    for i in range(7):
        k.box(door+skew, y-.024-depth*(i+1)/8, _PLAZA+.019, mat-.084, .022, .006, 'zinc', tier=2)
    # lod 0 原花箱在 ±.30044W，矮凳放在左侧花箱和偏右的门之间。
    cx = -.13*width if lod == 0 else side*.277*width
    _seat(k, cx, y, min(1.94, width*.112), 'walnut' if old else 'oak')
    if lod != 0:
        _herbs(k, -side*.337*width, y, min(1.3, width*.079), paint)
