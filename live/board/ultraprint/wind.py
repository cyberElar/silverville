"""E1 单台风机。机头朝 -Y，底板平放打印。"""

from forms import box, cyl, union, loft, M


def build(b):
    if b['w']>30:
        return union([box(0,0,0,b['w'],b['d'],1.2), *[
            turbine(dict(w=10.8,d=b['d'],h=height)).translate((i*13.25,0,0))
            for i,height in enumerate((22.95,24.95,22.95))]])
    return turbine(b)


def turbine(b):
    w, d, h = b["w"], b["d"], b["h"]
    x, y, z = w / 2, d * .55, h - 3.95
    parts = [
        box(0, 0, 0, w, d, 1.2),
        cyl(x, y, 1.15, 2.7, .85, 2.25),
        cyl(x, y, 1.95, 1.85, .55),
        cyl(x, y, 2.4, 1.44, z - 2.4, 1.06),
        # 塔脚检修门与两级实心踏步。
        box(x - .65, y - 1.7, 1.95, 1.3, .85, 2.8),
        box(x - 1, .25, 1.15, 2, 1.4, .45),
        box(x - 1, .95, 1.55, 2, 1.5, .45),
        # 偏航座逐层扩宽，托住机舱尾部。
        loft(x - .8, y - .8, z - 2.5, 1.6, 1.6, 1.7, 2.4, 3.5, 0, .6),
        box(x - 1.2, y - 1.15, z - .85, 2.4, 3.5, 2.05),
        cyl(0, 0, 0, 1.4, 2.43).rotate((90, 0, 0)).translate((x, y, z)),
        cyl(0, 0, 0, 1.07, .74, .62).rotate((90, 0, 0)).translate((x, y - 2.41, z)),
    ]

    # 下叶尖背面融入塔筒，前缘向外渐伸，避免从空中起印。
    parts.extend([
        loft(x - .45, y - 1, z - 6, 1.2, .7, 1.6, 1.35, 1.55, .95, -.95),
        loft(x + .425, y - 2.375, z - 4.4, 1.35, 1.55, 4.5, 1.8, 1.55, -1.1),
    ])
    # 上叶下缘由轮毂向外爬升。截短叶尖，厚度保持 1.45 mm。
    profile = [(.45, -1), (x - .25, 2.8), (x - .95, 3.95), (1.65, 1.95), (.45, .85)]
    for sign in (-1, 1):
        parts.append(M.hull_points([(x + sign * r, y - offset, z + dz)
                                    for r, dz in profile for offset in (2.375, .925)]))
    return union(parts)
