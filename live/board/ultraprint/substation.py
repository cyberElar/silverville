"""G1 变电站。临街三柜合为检修间，后方两台主变各保留三相套管。"""

from forms import box, cyl, loft, recess, union


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    base, lid = 1.2, h - 1.2
    solids = [box(0, 0, 0, w, d, base),
              box(.6, .3, base, w - 1.2, 2, 2)]
    cuts = []
    for x in (w / 2 - 2.2, w / 2, w / 2 + 2.2):
        cuts.append(recess(x - .7, base, 1.4, 1.4, y=.3))
        solids.append(box(x - .7, .7, base + 2, 1.4, 1.2, .4))

    # 两侧各用一道凹口分出两片厚散热肋，肋根与油箱连成实心。
    depth = (d - 3.1 - .8 - .3) / 2
    for y in (3.1, 3.1 + depth + .8):
        cy = y + depth / 2
        solids.append(box(.5, y, base, w - 1, depth, lid - .6 - base))
        for x in (.4, w - .9):
            cuts.append(box(x, cy - .35, base, .5, .7, lid - base))
        solids.append(loft(1.1, y, lid - .6, w - 2.2, depth, .6,
                           w - 2.6, depth - .4))
        for x in (w / 2 - 2, w / 2, w / 2 + 2):
            solids.append(cyl(x, cy, lid, .7, h - lid, .6, n=16))
    return union(solids) - union(cuts)
