"""北岸书店。坐标沿用 CloseFront，原点在街面五开间的正中。"""


def _strip(k, pairs, delta, mat, tier=2):
    """沿法线挤出一串共边四边形。折角共用截面，笔画内侧不封面。"""
    loop = pairs[0] == pairs[-1]
    base = [v for pair in (pairs[:-1] if loop else pairs) for v in pair]
    n = len(base)
    vertices = base + [tuple(a+b for a, b in zip(v, delta)) for v in base]
    faces = []
    for i in range(0, n if loop else n-2, 2):
        j = (i+2) % n
        faces.extend(((i, i+1, j+1, j), (n+i, n+j, n+j+1, n+i+1),
                      (i, j, j+n, i+n), (j+1, i+1, i+1+n, j+1+n)))
    if not loop:
        faces.extend(((1, 0, n, n+1), (n-2, n-1, 2*n-1, 2*n-2)))
    # 第一个面必须背向挤出方向，兼容左右翻转的截面。
    a, b, c = (base[i] for i in (0, 1, 2))
    u = [x-y for x, y in zip(b, a)]
    v = [x-y for x, y in zip(c, a)]
    if sum(delta[i]*(u[i-2]*v[i-1]-u[i-1]*v[i-2]) for i in range(3)) > 0:
        faces = [f[::-1] for f in faces]
    k.mesh(vertices, faces, mat, tier=tier)


def _frames(k, x, gap):
    # 原竖梃 47 × 130，临街面 y=-.079。木压条留边，铜皮只包迎雨面。
    for dx in (-.25, 0, .25):
        u = x + dx*gap
        for lo, hi in ((.498, 2.542), (2.618, 2.922)):
            z = (lo+hi)/2
            k.box(u, -.092, z, .045, .026, hi-lo, 'walnut', bevel=.004, tier=0)
            k.box(u, -.113, z, .027, .016, hi-lo, 'copper', bevel=.003, tier=1)
            # 榫头外的护套和可拆卸压条钉。
            for end in (lo+.035, hi-.035):
                k.box(u, -.130, end, .042, .018, .064, 'brass', bevel=.003, tier=1)
                k.cyl(u, -.143, end, .008, .008, 'iron', axis='Y', n=8, tier=2)
        for z in (1.10, 1.94):
            k.cyl(u, -.125, z, .007, .008, 'brass', axis='Y', n=10, tier=2)

    # 横档仅包覆原有不透光的 76 mm 范围。下沿为向街面出挑的滴水鼻。
    for z in (2.58, 2.96):
        # Upper rail terminates against the 360 mm column cap.
        span = gap - (.362 if z > 2.9 else .288)
        k.box(x, -.105, z, span, .040, .073, 'walnut', bevel=.006, tier=0)
        k.box(x, -.135, z+.014, span, .020, .040, 'copper', bevel=.003, tier=1)
        k.box(x, -.151, z-.016, span, .052, .020, 'brass', bevel=.003, tier=1)

    # 黄铜窗台下方实板 y=-.124，四块浮雕框与玻璃分格同轴。
    # 端格内收，避开两处跨柱的盆栽及两端落水管。
    for j in (-3, -1, 1, 3):
        u = x + j*gap/8
        w = gap/4 - (.53 if abs(j) == 3 else .115)
        for z in (.092, .341):
            k.box(u, -.145, z, w, .042, .042, 'walnut', bevel=.006, tier=0)
            k.box(u, -.174, z, w-.026, .016, .016, 'copper', tier=1)
        for s in (-1, 1):
            v = u+s*(w/2-.021)
            k.box(v, -.145, .2165, .042, .042, .207, 'walnut', bevel=.006, tier=0)
            k.box(v, -.174, .2165, .016, .016, .233, 'copper', tier=1)
            for z in (.138, .295):
                k.cyl(v, -.186, z, .009, .008, 'brass', axis='Y', n=10, tier=2)


def _awning(k, x, gap):
    # 原帆布从 (-.30,3.04) 降至 (-1.58,2.68)，两侧已有黄铜斜撑。
    # 檐下背轨挂在招牌底线，后缘压住布头，前杆在垂幔内侧。
    width = gap-.25
    k.box(x, -.324, 3.06425, width-.098, .048, .0485, 'patina', bevel=.006, tier=0)
    k.cyl(x, -1.526, 2.658, .025, width-.158, 'iron', n=16, axis='X', tier=0)
    for i in (-5, -2, 2, 5):
        u = x + width*i/12
        k.box(u, -.277, 3.044, .071, .046, .089, 'copper', bevel=.006, tier=1)
        k.cyl(u, -.249, 3.047, .012, .010, 'brass', axis='Y', n=6, tier=2)
        # 布缝下的弓肋，留出末端抱箍位置。
        k.beam((u, -.297, 3.0195), (u, -1.506, 2.6795), .018, 'iron', n=10, tier=1)
        k.cyl(u, -1.526, 2.658, .032, .053, 'copper', n=14, axis='X', tier=1)
        k.box(u, -1.5585, 2.634, .045, .016, .085, 'brass', bevel=.002, tier=2)
        k.cyl(u, -1.543, 2.607, .009, .015, 'iron', n=8, axis='Y', tier=2)

    for s in (-1, 1):
        # 前杆端座接原斜撑。端座仅伸到原有杆件的内侧，远离柱灯。
        u = x+s*(width/2-.049)
        k.box(u, -1.526, 2.654, .060, .076, .060, 'brass', bevel=.008, tier=0)
        k.cyl(u, -1.482, 2.655, .017, .012, 'iron', n=12, axis='Y', tier=2)
        k.cyl(u, -1.469, 2.655, .011, .014, 'steel', n=6, axis='Y', tier=2)


# 字模坐标以 8.75 mm 为单位。每行是一条笔画各转角处的成对边点。
_LETTERS = {
    'A': (((0,0,1,0), (2,8,2.4,7), (3.5,8,3.1,7), (5.5,0,4.5,0)),
          ((1.5,2.5,4,2.5), (1.7,3.5,3.8,3.5))),
    'D': (((0,0,1,1), (0,8,1,7), (3.5,8,3,7), (5,6.5,4,6),
           (5,1.5,4,2), (3.5,0,3,1), (0,0,1,1)),),
    'E': (((5,8,5,7), (0,8,1,7), (0,0,1,1), (5,0,5,1)),
          ((1,3.5,1,4.5), (4,3.5,4,4.5))),
    'I': (((2,0,3,0), (2,8,3,8)),),
    'L': (((0,8,1,8), (0,0,1,1), (5,0,5,1)),),
    'R': (((0,0,1,0), (0,8,1,7), (4,8,3.5,7), (5,7,4,6.5),
           (5,4.5,4,5), (4,3.5,3.5,4.5), (1,3.5,1,4.5)),
          ((2,3.5,3.2,3.5), (4.1,0,5.3,0))),
    'S': (((5,8,5,7), (1,8,1.5,7), (0,7,1,6.5), (0,4.5,1,5),
           (1,3.5,1.5,4.5), (3.5,3.5,4,4.5), (4,3,5,3.5),
           (4,1.5,5,1), (3.5,1,4,0), (0,1,0,0)),),
    'T': (((0,7,0,8), (5,7,5,8)), ((2,0,3,0), (2,7,3,7))),
    'V': (((0,8,1,8), (2,0,2.4,1), (3.5,0,3.1,1), (5.5,8,4.5,8)),),
}


def _caption(k, x, word):
    # 楔形木托贴合展台前沿 y=.210，牌面仰向街道，低于 D4 到书脊下缘的视线。
    _strip(k, [((x-.168,y,.785), (x-.168,y,z)) for y,z in ((.126,.824),(.210,.887))],
           (.336,0,0), 'walnut', 1)

    def point(u, v):
        return (x+u, .1146+.8*v, .8392+.6*v)

    _strip(k, [(point(-.168,v), point(.168,v)) for v in (0,.105)],
           (0, .0114, -.0152), 'brass', 1)
    for side in (-1, 1):
        u = side*.149
        k.beam(point(u,.0525), (x+u,.1506,.8787), .009, 'iron', tier=2)
    for j, letter in enumerate(word):
        left = (j-2)*.054-.021875
        for stroke in _LETTERS[letter]:
            pairs = [(point(left+.00875*a,.0175+.00875*b), point(left+.00875*c,.0175+.00875*d))
                     for a,b,c,d in stroke]
            _strip(k, pairs, (0,-.0048,.0064), 'iron')


def _frontispiece(k, point, number, cloth):
    """左页卷首图，右页卷次。图案按纸面毫米绘制，全部落在平整的版心内。"""
    def relief(color, *rows):
        _strip(k, [(point(a/1000, b/1000, .067), point(c/1000, d/1000, .067))
                   for a,b,c,d in rows], (0,-.0064,.0048), color)

    if number == 1:  # 罗盘
        for s in (-1, 1):
            relief(cloth, (-95+s*4,151,-95+s*4,179), (-95+s*52,161,-95+s*52,169))
            relief('brass', (-109,165+s*19,-81,165+s*19), (-99,165+s*77,-91,165+s*77))
    elif number == 2:  # 潮汐与落日
        relief('copper', (-120,191,-70,191), (-120,206,-70,206),
               (-107,219,-83,219))
        for v in (119, 142, 165):
            relief(cloth, *((u,v+h,u,v+h+9) for u,h in
                           ((-151,0),(-123,9),(-95,-2),(-67,7),(-39,0))))
    elif number == 3:  # 羽笔
        relief(cloth, (-144,86,-135,86), (-64,239,-55,239))
        relief('patina', (-130,141,-119,141), (-110,204,-86,204), (-82,229,-73,229))
        relief('patina', (-100,138,-87,138), (-78,179,-54,179), (-57,220,-48,220))
    else:  # 阁楼灯火
        relief(cloth, (-150,179,-141,172), (-95,231,-95,215), (-40,179,-49,172))
        for u in (-132,-68):
            relief('walnut', (u,110,u+10,110), (u,170,u+10,170))
        relief('brass', (-108,136,-82,136), (-108,163,-82,163))
        relief(cloth, (-141,95,-49,95), (-141,104,-49,104))
    for v in (100, 220):
        relief('brass', (52,v,138,v), (52,v+8,138,v+8))
    if number == 4:
        relief(cloth, (61,138,71,138), (61,190,71,190))
        relief(cloth, (82,190,92,190), (100,138,103,148),
               (114,138,111,148), (132,190,122,190))
    else:
        for i in range(number):
            u = 90+21*(i-(number-1)/2)
            relief(cloth, (u,138,u+10,138), (u,190,u+10,190))


def _folio(k, x, number, cloth):
    # 台面 z=.8475，左端 x=-1.408；靠外的一格净宽约 .74。
    # 展托后倾，脚撑、书挡和书页共用一套切向/法向坐标。
    def p(u, v, h):
        return (x+u, .461+.6*v-.8*h, .919+.8*v+.6*h)

    def board(w, v0, v1, h, depth, mat, tier):
        _strip(k, [(p(-w/2,v,h), p(w/2,v,h)) for v in (v0,v1)],
               (0,-.8*depth,.6*depth), mat, tier)

    k.box(x, .611, .8615, .350, .362, .028, 'walnut', bevel=.005, tier=0)
    for side in (-1,1):
        u = .134*side
        for y, v in ((.485,.046), (.747,.225)):
            k.cyl(x+u, y, .8835, .024, .016, 'iron', tier=0)
            k.beam((x+u,y,.8915), p(u,v,0), .012, 'brass', n=10, tier=0)
        k.cyl(x+u, .691, .8795, .008, .008, 'brass', n=8, tier=2)
    board(.416, 0, .322, 0, .022, 'oak', 0)
    board(.416, 0, .019, .022, .065, 'walnut', 1)
    board(.400, .019, .309, .022, .016, cloth, 0)
    for s in (-1,1):
        # 两侧书芯从书沟向外摊开，再沿切口收薄。
        profile = ((.008,.054), (.032,.067), (.158,.067), (.191,.057))
        _strip(k, [(p(s*u,.026,.038), p(s*u,.026,h)) for u,h in profile],
               (0,.165,.22), 'porcelain', 1)
        u = s*.173
        k.beam(p(u,.010,.087), p(u,.010,.106), .009, 'brass', tier=2)
        k.beam(p(u,.010,.105), p(u,.068,.071), .009, 'brass', tier=2)
        k.beam(p(u,.067,.071), p(u,.092,.071), .009, 'brass', tier=2)
    board(.016, .034, .309, .038, .016, 'red', 1)
    _frontispiece(k, p, number, cloth)


def build(k):
    gap = (k.lot['w']-.85)/5
    selection = ((-2, 'ATLAS', '#345a67'), (-1, 'TIDES', '#155048'),
                 (1, 'VERSE', '#72384a'), (2, 'TALES', '#934329'))
    for number, (bay, word, cloth) in enumerate(selection, 1):
        x = bay*gap
        _frames(k, x, gap)
        _awning(k, x, gap)
        _caption(k, x-.398, word)
        _folio(k, x-1.161, number, cloth)
