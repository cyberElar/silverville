"""C1 市政厅，按 Ultra 的柱廊、四面钟和折面塔冠缩绘。"""

from forms import box, cyl, union, loft, recess, M


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    cx, cy = w / 2, d / 2
    # 四扇高窗之间的实墙兼作门廊柱，台阶在前缘连成整块。
    hall = union([
        box(0, 0, 0, w, d, 1.2),
        box(.22, .45, 1.2, w - .44, d - .67, .45),
        box(.25, .9, 1.65, w - .5, d - 1.15, 4.1),
        box(0, .65, 5.75, w, d - .65, .6),
        loft(0, .65, 6.35, w, d - .65, 1.25, .65, d - .65),
    ])
    cuts = [recess(cx - .85, 1.65, 1.7, 3.25, .48, .9)]
    for offset in (-2.82, -1.57, 1.57, 2.82):
        cuts.append(recess(cx + offset - .32, 2.24, .64, 2.56, y=.9))

    # 以塔心作旋转中心。凹下钟盘，留下与盘底相连的两根 0.64 mm 宽指针。
    r = 2.25
    clock = cyl(0, 0, -.2, 1.6, .62).rotate((-90, 0, 0))
    hands = union([box(-.32, -.3, -.23, .64, .85, length + .23)
                   .rotate((0, angle, 0)) for angle, length in ((-25, .94), (53, .72))])
    dial = (clock - hands).translate((0, -r, 9.9))
    tower = box(-r, -r, 6.3, 2*r, 2*r, 5.7)
    tower -= union([dial.rotate((0, 0, a)) for a in range(0, 360, 90)])

    # 折面塔冠保留东西向短脊，旗杆加粗至 1.2 mm，旗底以斜坡托住。
    crown = M.hull_points([
        (sx*x, sy*y, z) for sx in (-1, 1) for sy in (-1, 1)
        for x, y, z in ((2.2, 1.4, 12.5), (1.4, 2.2, 12.5),
                        (.65, 1.96, 13.7), (1.25, .6, 14.6))
    ])
    top = union([tower, box(-2.5, -2.5, 12, 5, 5, .6), crown,
                 box(-.6, -.6, 14.5, 1.2, 1.2, h - 14.5),
                 loft(-.5, -.6, 14.6, 1.1, 1.2, .8, 1.9, 1.2, dx=.4),
                 box(-.5, -.6, 15.4, 1.9, 1.2, h - 15.4)])
    return union([hall - union(cuts), top.translate((cx, cy, 0))])
