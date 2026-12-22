"""B1 河湾市集。中央高厅、两翼商铺和围绕喷泉的两排摊位。"""

from forms import M, box, cyl, loft, recess, union


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    cx = w / 2
    wing = cx - 3
    front = 7.6
    solids = [box(0, 0, 0, w, d, 1.2),
              box(0, front, 1, w, d - front - .8, h - 4.1),
              box(wing, 6, 1, 6, d - 6, h - 2.4)]

    # 入口雨棚下侧斜接门楣，双门中间留实心门框。
    profile = [(6.2, 3), (6, 3), (5, 4), (5, 4.6), (6.2, 4.6)]
    solids.append(M.hull_points([(x, y, z) for x in (wing, cx + 3) for y, z in profile]))
    cuts = [recess(x, 1.2, 1.8, 1.8, .48, 6) for x in (cx - 2.2, cx + .4)]
    cuts.append(recess(cx - 2.2, 5.2, 4.4, 1.6, y=6))

    # 中厅天窗分成四扇，翼楼露台上的格栅以实心浮雕表现。
    solids.append(loft(cx - 2.5, 7, h - 1.5, 5, d - 8, 1.5, 3, d - 10))
    for i in range(1, 4):
        cuts.append(box(cx - 2, 8 + i * (d - 10) / 4 - .35, h - .4, 4, .7, .6))
    for x, edge, terrace in ((0, -.2, 1), (w - wing, w - .4, w - 5)):
        for i in range(2):
            left = x + .8 + i * (wing - .8) / 2
            span = (wing - .8) / 2 - .8
            cuts.extend([recess(left, 1.6, span, 1.6, y=front),
                         recess(left, 4, span, 1.1, y=front)])
            shade = [(front + .2, 3.2), (front, 3.2), (front - .5, 3.7),
                     (front - .5, 4), (front + .2, 4)]
            solids.append(M.hull_points([(u, y, z) for u in (left, left + span) for y, z in shade]))
            cuts.append(box(edge, 8.6 + 4 * i, 2, .6, 3, 2.9))
        solids.append(box(terrace, 9.2, h - 3.3, 4, 5.6, 1.2))
        for i in range(3):
            cuts.append(box(terrace - .2, 10.2 + 1.4 * i, h - 2.5, 4.4, .8, .6))

        # 摊位以实墙托住篷顶，正面浅刻出柜台。
        for i in range(2):
            left = x + .7 + i * (wing - .6) / 2
            for y in (.5, 3.5):
                solids.append(box(left, y, 1, 3.2, 2.1, 2))
                cuts.append(recess(left + .45, 1.8, 2.3, .7, y=y))
    solids.append(cyl(cx, 2.6, 1, 1.9, .8))
    cuts.append(cyl(cx, 2.6, 1.4, 1.15, .6))
    return union(solids) - union(cuts)
