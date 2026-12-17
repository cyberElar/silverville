"""O14 · 单坡塔冠的低檐集水槽、斜边泛水和东向入口。"""

# facades._building 按原 lot 359 (seed 150254, chisel, sign +1) 离线重放。
# 仅将 x、y、a 置零，取 City roof 2 面的两个对角点，含低端 12% 抬高。
_LOW = (-7.352812463885098, -6.00929743793328, 75.92078991896423)
_HIGH = (13.984355140685604, 9.258535043783812, 78.0697)


def _extrude(k, ring, delta, mat, tier):
    """截面法向与挤出方向同向，首尾封闭。"""
    n = len(ring)
    vertices = list(ring) + [tuple(a + b for a, b in zip(p, delta)) for p in ring]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j+n, i+n))
    k.mesh(vertices, faces, mat, tier=tier)


def _sheet(k, x0, x1, y0, y1, z, sx, sy, h, mat, tier=0):
    # 左下角底标高 z，两个方向的真实坡度，厚度沿 Z 计。
    ring = [(x, y, z + sx*(x-x0) + sy*(y-y0))
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    _extrude(k, ring, (0, 0, h), mat, tier)


def _flashing(k):
    x0, y0, z0 = _LOW
    x1, y1, z1 = _HIGH
    length = x1 - x0
    slope = (z1-z0) / length
    # 两条斜檐：压边、折返立面和外翻滴水。低端出水口伸入天沟。
    for side, y in ((-1, y0), (1, y1)):
        def strip(a, b, bottom, height, mat, tier, start, end):
            lo, hi = sorted((y+side*a, y+side*b))
            _sheet(k, start, end, lo, hi, z0+(start-x0)*slope+bottom,
                   slope, 0, height, mat, tier)

        strip(-.110, .084, -.003, .026, 'zinc', 0, x0-.102, x1-.122)
        strip(.056, .078, -.108, .109, 'iron', 0, x0-.095, x1+.054)
        strip(.074, .109, -.112, .025, 'copper', 1, x0-.090, x1+.050)
        # 每段约 2.67 m，搭接盖片随屋面起坡，紧固在立边而非排水面。
        for i in range(1, 8):
            x = x0 + length*i/8
            z = z0 + (x-x0)*slope
            _sheet(k, x-.034, x+.034, y-.09, y+.09,
                   z+.020-.034*slope, slope, 0, .017, 'steel', 1)
            k.box(x, y+side*.087, z-.031, .060, .024, .115, 'steel', tier=1)
            k.cyl(x, y+side*.103, z-.044, .016, .018, 'iron', n=6, axis='Y', tier=2)

    mid = (y0+y1)/2
    span = y1-y0
    _sheet(k, x1-.12, x1+.086, y0-.086, y1+.086, z1-.12*slope-.003,
           slope, 0, .026, 'zinc')
    k.box(x1+.068, mid, z1-.049, .024, span+.16, .109, 'iron', tier=0)
    k.box(x1+.092, mid, z1-.102, .034, span+.15, .025, 'copper', tier=1)
    _sheet(k, x0-.102, x0+.116, y0+.112, y1-.112,
           z0-.102*slope-.003, slope, 0, .026, 'zinc')
    k.box(x0-.086, mid, z0-.025, .024, span-.050, .035, 'copper', tier=1)


def _outlet(k, x, y, z):
    """槽背开口接入封板内的回收立管。仅建模外露的喉口和可拆拦叶罩。"""
    # 封板下沿在 z-.293。进水口与槽底齐平，向内收至原墙面。
    k.box(x-.008, y, z-.098, .022, .36, .102, 'rubber', tier=1)
    for sign in (-1, 1):
        k.box(x-.057, y+sign*.179, z-.096, .116, .021, .100, 'copper', tier=1)
        k.box(x-.185, y+sign*.212, z-.139, .294, .030, .024, 'iron', tier=1)
        k.cyl(x-.294, y+sign*.212, z-.120, .015, .018, 'steel', n=6, tier=2)
    k.box(x-.056, y, z-.055, .126, .376, .020, 'copper', tier=1)
    # 倾斜栅条下端落在可提起的横框上，上端扣入檐板下的支座。
    k.box(x-.250, y, z-.119, .032, .440, .026, 'steel', tier=1)
    k.box(x-.125, y, z-.059, .026, .383, .027, 'steel', tier=1)
    for j in range(-4, 5):
        v = y + j*.039
        k.beam((x-.248, v, z-.113), (x-.126, v, z-.055), .009, 'brass', tier=2)


def _gutter(k):
    x, y0, z = _LOW
    y1 = _HIGH[1]
    mid = (y0+y1)/2
    half = (y1-y0)/2
    # 槽底由中脊向两端找坡，末段反坡回收。槽外沿低于屋面，堵塞时外溢。
    run = half-.62

    def bed(t):
        return z-.145 + .006*abs(abs(t)-run)

    # 连续折板仅在坡度变化处设截面，槽内无横隔。外壁上口保持水平。
    for outer in (False, True):
        vertices = []
        faces = [(3, 2, 1, 0)]
        end = half + (.006 if outer else .003)
        for t in (-end, -run, 0, run, end):
            if outer:
                a, b, bottom, top = x-.407, x-.383, bed(t)-.025, z-.042
            else:
                a, b, bottom, top = x-.395, x+.002, bed(t)-.022, bed(t)
            n = len(vertices)
            vertices.extend((u, mid+t, h) for u, h in
                            ((a, bottom), (a, top), (b, top), (b, bottom)))
            if n:
                for i in range(n-4, n):
                    j = n-4 if i == n-1 else i+1
                    faces.append((i, j, j+4, i+4))
        faces.append((n, n+1, n+2, n+3))
        k.mesh(vertices, faces, 'iron' if outer else 'zinc', tier=0)
    # 在两个进水口处断开背板，墙内管线不穿越玻璃。
    for a, b in ((-half+.001, -run-.18), (-run+.18, run-.18), (run+.18, half-.001)):
        k.box(x-.012, mid+(a+b)/2, z-.075, .034, b-a, .148, 'zinc', tier=0)
    for sign in (-1, 1):
        k.box(x-.198, mid+sign*(half+.009), z-.083, .416, .023, .166, 'iron', tier=0)
        _outlet(k, x, mid+sign*run, z)
    k.box(x-.399, mid, z-.030, .051, 2*half+.04, .036, 'copper', bevel=.006, tier=0)

    # 支架板全部在低端金属封板内。斜肋下端距封板底边仍有余量。
    for i in range(-6, 7):
        t = i*(half-.22)/6
        y, seat = mid+t, bed(t)-.022
        k.box(x-.016, y, z-.215, .035, .159, .130, 'iron', tier=1)
        k.box(x-.217, y, seat-.014, .389, .071, .032, 'steel', tier=1)
        _extrude(k, [(x-.329, y+.013, seat-.029),
                     (x-.030, y+.013, z-.265),
                     (x-.030, y+.013, seat-.029)], (0, -.026, 0), 'zinc', 1)
        for dy in (-.056, .056):
            k.cyl(x-.041, y+dy, z-.237, .015, .021, 'steel', n=6, axis='X', tier=2)


def _stays(k, y, pitch, top):
    # 六根斜拉杆逐根对齐首层石材竖缝，跨过正中的三片原标志。
    for j in (-3, -2, -1, 1, 2, 3):
        x = pitch*j
        wall = (x, y-.116, 4.862)
        foot = (x, y-1.207, top+.094)
        k.box(x, y-.024, wall[2], .221, .053, .238, 'iron', bevel=.009, tier=0)
        k.box(x, foot[1], top+.021, .212, .202, .046, 'iron', bevel=.008, tier=0)
        for side in (-1, 1):
            u = x + side*.046
            k.box(u, y-.096, wall[2], .023, .106, .102, 'steel', tier=0)
            k.box(u, foot[1], top+.083, .023, .101, .098, 'steel', tier=0)
            for dz in (-.080, .080):
                k.cyl(x+side*.077, y-.057, wall[2]+dz, .015, .020,
                      'steel', n=6, axis='Y', tier=2)
            k.cyl(x+side*.078, foot[1], top+.051, .014, .019, 'steel', n=6, tier=2)
        for point in (wall, foot):
            k.cyl(*point, .028, .146, 'brass', axis='X', tier=0)
        k.beam(foot, wall, .021, 'steel', n=12, tier=0)
        a, b = [tuple(f+t*(w-f) for f, w in zip(foot, wall)) for t in (.19, .34)]
        k.beam(a, b, .036, 'zinc', n=6, tier=1)


def _soffit(k, y, width, underside, center):
    # 内缩木格栅装在三道横龙骨上。东向低角度日照下，灯槽两侧保留遮光边。
    for offset in (.141, .676, 1.202):
        k.box(0, y-offset, underside-.010, width-.11, .060, .024, 'iron', tier=0)
    for i in range(-42, 43):
        x = i*(width-.22)/84
        if abs(x-center) < .98:
            continue
        k.box(x, y-.675, underside-.046, .085, 1.171, .052,
              'oak', bevel=.006, tier=1)
    for side in (-1, 1):
        x = center+side*.487
        k.box(x, y-.675, underside-.037, .93, 1.171, .034, 'walnut', tier=0)
        for offset in (.33, 1.02):
            k.box(x, y-offset, underside-.062, .735, .112, .020, 'iron', tier=1)
            k.box(x, y-offset, underside-.079, .664, .064, .018, 'light', tier=1)
    # 位于原雨棚下皮，退离原有前脸压条，阻断雨水沿底板回流。
    k.box(0, y-1.293, underside-.015, width-.048, .026, .036, 'copper', tier=0)


def _entry(k, y, pitch):
    # 12 开间，门是第 7 格。玻璃从 .052 到 .948，中央金属带占净宽的 .042。
    c = pitch/2
    for x in (0, pitch):
        k.box(x, y-.034, 2.035, .168, .072, 3.754, 'iron', bevel=.009, tier=0)
        k.box(x, y-.079, 2.035, .042, .022, 3.745, 'brass', tier=1)
        for z in (.405, 1.995, 3.623):
            u = x + (.092 if x == 0 else -.092)
            k.cyl(u, y-.051, z, .025, .184, 'steel', tier=1)
            for dz in (-.066, .066):
                k.cyl(u, y-.051, z+dz, .029, .020, 'iron', tier=2)
    k.box(c, y-.043, 3.878, pitch-.164, .093, .085, 'iron', tier=0)
    # 两扇门的拉手只落在 96.62 mm 的原金属带上。
    for side in (-1, 1):
        x = c+side*.025
        k.cyl(x, y-.115, 1.352, .016, 1.022, 'brass', tier=1)
        for z in (.924, 1.78):
            k.cyl(x, y-.010, z, .022, .024, 'iron', axis='Y', tier=1)
            k.cyl(x, y-.067, z, .012, .097, 'steel', axis='Y', tier=1)
    # 广场 z=.145，门下口 z=.16。仅收门槛，不在石材窗台上叠加踏步。
    _sheet(k, .091, pitch-.091, y-.240, y, .128, 0, .015/.240, .018, 'steel', 1)
    # 右侧读卡器，左侧凸起的黄铜楼号。
    k.box(pitch, y-.112, 1.276, .120, .051, .219, 'zinc', bevel=.009, tier=1)
    k.box(pitch, y-.143, 1.276, .101, .018, .194, 'rubber', tier=1)
    k.box(pitch, y-.155, 1.34, .061, .009, .009, 'light', tier=2)
    k.box(0, y-.100, 1.653, .182, .026, .191, 'iron', bevel=.005, tier=1)
    for x, z, h in ((-.049, 1.653, .120), (.051, 1.653, .120), (.012, 1.682, .062)):
        k.box(x, y-.119, z, .015, .014, h, 'brass', tier=2)
    k.box(.038, y-.121, 1.645, .068, .020, .014, 'brass', tier=2)


def build(k):
    lot = k.lot
    if k.code != 'O14' or lot['seed'] != 150254:
        return
    _flashing(k)
    _gutter(k)
    width = lot['w'] - 1.58
    pitch = width / round(width/2.62)
    y = 1.74 - lot['d']/2
    lobby = 4.86
    top = .16 + lobby*(.806 + .059/2)
    underside = .16 + lobby*(.806 - .059/2)
    _stays(k, y, pitch, top)
    _soffit(k, y, width*.51, underside, pitch/2)
    _entry(k, y, pitch)
