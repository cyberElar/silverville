"""E4 天然气热电厂。四跨检修厅、屋面通风机和背面的双烟囱。"""

from forms import box, cyl, recess, union


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    base, roof = 1.2, 5.6
    front, back = 1.2, d - 4.4
    solids = [
        box(0, 0, 0, w, d, base),
        box(1.9, front, base, w - 3.8, back - front, roof - base),
        # 东侧检修廊连同支承墙一起落地。
        box(w - 1.9, front + .6, base, 1.4, back - front - 1.2, 1.8),
    ]
    cuts = []

    # 对应 Ultra 的四组南窗和机罩。用圆形浅凹表示风机进气口。
    for bay in (9, 16.3, 23.6, 30.9):
        x = w * bay / 40
        solids.append(box(x - 1.2, front + 1, roof, 2.4, 2.4, 1.2))
        cuts.extend([cyl(x, front + 2.2, roof + .8, .62, .6),
                     recess(x - 1.1, 3.4, 2.2, 1.4, y=front)])
    cuts.append(recess(w * 30.9 / 40 - .8, base, 1.6, 1.6, y=front))

    # 两只排烟箱贴合后墙。烟囱保留实心芯部，仅在加厚的顶圈内浅刻。
    y = d - 2.4
    for x in (w * 13 / 40, w * 27 / 40):
        solids.extend([
            box(x - 1.8, back, base, 3.6, 3.8, 3.2),
            cyl(x, y, 4.4, 1.5, h - 5.6, 1.1),
            cyl(x, y, h - 1.2, 1.1, .4, 1.4),
            cyl(x, y, h - .8, 1.4, .8),
        ])
        cuts.append(cyl(x, y, h - .4, .6, .6))
    return union(solids) - union(cuts)
