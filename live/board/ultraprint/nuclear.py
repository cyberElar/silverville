"""E3 微型核电站。按 riverfront/nuclear.py 的折边主厅与入口廊缩绘。"""

from forms import box, cyl, loft, recess, union


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    cx, cy = w / 2, d / 2 + 1.5
    front, back = cy - 7.5, cy + 7.5
    base, eave, roof = 1.2, 5.5, h - .4
    lobby = front - 3
    parts = [
        box(0, 0, 0, w, d, base),
        box(cx - 6, front, base, 12, 15, eave - base),
        loft(cx - 6, front, eave, 12, 15, roof - eave, 9, 15),
        box(cx - 5, lobby, base, 10, 3, 1.45),
        box(cx - 5.4, lobby - .4, base + 1.45, 10.8, 3.4, .65),
    ]
    cuts = [recess(cx - 1.1, base, 2.2, 1.45, y=lobby)]
    for x in (cx - 4, cx + 1.9):
        cuts.append(recess(x, base + .45, 2.1, 1, y=lobby))

    # 高窗保留宽肋。背面贴墙设备柜与台基连成一体。
    for x in (cx - 5, cx + .5):
        cuts.append(recess(x, 4.05, 4.5, .95, y=front))
        cuts.append(box(x, back - .4, 4.05, 4.5, .65, .95))
    for i in range(5):
        y = front + .4 + 3 * i
        for x in (cx - 6.25, cx + 5.6):
            cuts.append(box(x, y, 4.05, .65, 2.2, .95))
    for x in (cx - 3, cx + .6):
        parts.append(box(x, back, base, 2.4, 1.25, 1.8))
        cuts.append(box(x + .4, back + .85, base + .6, 1.6, .65, .7))

    # 三层原子轨道压成同高浮雕，交叠处相融，整条轨道都由屋面承托。
    disc = cyl(0, 0, 0, 1, .4, n=64)
    # 在短轴处加宽，消除三条轨道交汇时留下的针孔。
    orbit = disc.scale((4.12, 2.14, 1)) - disc.scale((3.4, 1.21, 1))
    for angle in (0, 60, 120):
        parts.append(orbit.rotate((0, 0, angle)).translate((cx, cy, roof)))
    parts.append(cyl(cx, cy, roof, .6, .4))
    return union(parts) - union(cuts)
