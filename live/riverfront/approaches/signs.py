"""精细城区近岸引道。里程 s 离桥递增，负偏距出桥，正偏距上桥。"""
from math import ceil


def _straight(arm, s, v):
    # 直杆沿纵坡逐段贴地，箭头与杆共边，避免白漆在坡面上交叠。
    direction = 1 if v < 0 else -1
    a, b = sorted((s-1.9*direction, s+.66*direction))
    arm.paint('white', a, b, v, .24, .018)
    arm.face('white', [arm.pt(s+direction*x, v+direction*y, .018)
                       for x,y in ((.66,-.55),(1.9,0),(.66,.55))])


def _lanes(arm, code):
    L = arm.length
    # 最早的右转在距接收路中心 11.85 m 处起弯。停止线退至两侧护栏端头之前。
    stop = L-12.45
    for side in (-1, 1):
        arm.paint('yellow', 0, stop, side*.144, .13)
        arm.paint('white', 0, stop, side*6, .14)
        for a in range(3, int(L-34), 7):
            arm.paint('white', a, a+2.8, side*3, .15)
        arm.paint('white', L-31, stop-.5, side*3, .15)
        for v in (1.5, 4.5):
            for s in (24, L/2, L-63):
                _straight(arm, s, side*v)
    # 两条进桥车道平行上坡。出桥预告和路口箭头都按驾驶方向分左右。
    for v in (1.5, 4.5):
        _straight(arm, L-20, v)
        # 坡脚的双折线指向上层，与下层桥口既有的绿色向下信号区分。
        for s in (L-17.6, L-16.5):
            for side in (-1, 1):
                wing = [(0,0),(.25,0),(.76,.56),(.51,.56)]
                arm.face('yellow', [arm.pt(s+x, v+side*y, .018) for x,y in wing[::side]])
    for s in (L-37, L-20):
        arm.arrow(s, -1.62, 1)
        arm.arrow(s, -4.38, -1)
    arm.paint('white', stop-.46, stop, -3.05, 5.62)
    # Keep the crosswalk wash clear of the corner of R077's front lawn.
    offset,width = (-.12,14.72) if code=='T2E' else (0,14.96)
    arm.paint('walk', L-9.8, L-7.2, offset, width, .006)
    for i in range(-7, 8):
        arm.paint('white', L-9.7, L-7.3, i*.78, .39)


def _panel(arm, station, side):
    """在外栏立柱正上方夹装。板底高于步道 2.1 m，内缘在车道之外。"""
    span = arm.length-12.1
    pitch = span/ceil(span/3.5)
    s = round(station/pitch)*pitch
    post = side*(arm.width(s)-.16)
    center = post-side*.39
    arm.band('silver', s-.045, s+.045, post, .09, 1.34, .86)
    arm.band('steel', s-.055, s+.055, center, .88, 2.19, .88)

    def face(direction, material, points, depth=.065):
        # 面向来车的局部坐标，x 向驾驶员右侧，y 向上。背面独立绕序。
        arm.face(material, [arm.pt(s-direction*depth, center-direction*x, 2.63+y)
                            for x,y in points])
    return face


def _junction(arm, direction):
    # 出桥为双向分流，进桥为两侧转入、各走一条车道，避免画成缩道。
    face = _panel(arm, arm.length-(43 if direction > 0 else 21), -direction)
    face(direction, 'yellow', [(-.40,-.40),(.40,-.40),(.40,.40),(-.40,.40)])
    for side in (-1, 1):
        def ink(*points):
            face(direction, 'steel', [(side*x,y) for x,y in points[::side]], .075)
        if direction > 0:
            ink((.035,-.30),(.125,-.30),(.125,-.04),(.035,0))
            ink((.035,0),(.125,-.04),(.215,.05),(.15,.115))
            ink((.065,.20),(.30,-.035),(.30,.20))
        else:
            ink((.08,-.04),(.225,-.25),(.315,-.25),(.17,-.04))
            ink((.08,-.04),(.17,-.04),(.17,.09),(.08,.09))
            ink((.03,.09),(.22,.09),(.125,.29))


def guide(arm, code):
    if arm.through:
        # 保留有对面支路时的直行提示，不能套用丁字口标志。
        arm.markings()
        return
    _lanes(arm, code)
    for direction in (-1, 1):
        _junction(arm, direction)
    if code == 'T2E':
        # 北桥东端沿里程逆时针回转。在同一外栏两面分别示左、右弯。
        for s in (91, 126, 164, 190):
            face = _panel(arm, s, -1)
            for direction in (-1, 1):
                for half in (-1, 1):
                    wing = [(-.30,0),(-.03,0),(.27,.34),(0,.34)]
                    points = [(direction*x,half*y) for x,y in wing[::direction*half]]
                    face(direction, 'reflective', points)
