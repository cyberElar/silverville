"""C2 法院。将 Ultra 的六柱门廊压成与墙相连的半圆浮雕。"""

from forms import box, cyl, loft, recess, union


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    center, roof = w / 2, h - 2
    porch, wall = 1.2, 1.4
    parts = [
        box(0, 0, 0, w, d, .6),
        box(0, .6, .6, w, d - .6, .6),
        box(.08, wall, porch, w - .16, d - wall - .3, roof - 1.1 - porch),
        # 檐下逐层外扩，托住檐枋，柱间不留悬空顶板。
        loft(.08, wall, roof - 1.1, w - .16, d - wall - .3,
             .5, w, d - .9, dy=-.1),
        box(0, .9, roof - .6, w, d - .9, .6),
        loft(0, .9, roof, w, d - .9, h - roof, .6, d - .9),
    ]
    for sign in (-1, 1):
        for offset in (.8, 2, 3.2):
            parts.append(cyl(center + sign * offset, wall - .08, porch,
                             .30, roof - .6 - porch, n=16))

    # 山花内的浅凹三角，保留两边的斜向压线和中央门洞上方的横梁。
    pediment = loft(center - 1.65, .8, roof + .1, 3.3, .5, .95, .6, .5)
    door = recess(center - .5, porch, 1, 3.8, .4, y=wall)
    return union(parts) - union([pediment, door])
