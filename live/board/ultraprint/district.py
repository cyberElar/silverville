"""B2 双塔办公园区，按 src/civic.js 的临河面朝向缩绘。"""

from math import cos, sin, pi

from forms import M, box, cyl, recess, union


def _round_tower(x, y, base, h):
    # 原塔三段收分，合并相邻开间，把斜撑做成与幕墙相嵌的浮雕。
    radii = (4.75, 5.08, 5.41, 5.23, 5.05, 4.87, 4.37, 3.87, 3.37)
    pitch = (h - 4 - base) / 8
    step = pi / 7
    parts = []

    def point(angle, r, z):
        return x + r * sin(angle), y - r * cos(angle), z

    for i, (r0, r1) in enumerate(zip(radii, radii[1:])):
        z = base + i * pitch
        parts.append(cyl(x, y, z, r0, pitch, r1, n=56))
        for j in range(7):
            angle = (2*j + i) * step
            for direction in (-1, 1):
                parts.append(M.hull_points([
                    point(a + shift / r, r + dr, level)
                    for a, r, level in ((angle, r0, z), (angle + direction*step, r1, z+pitch))
                    for shift in (-.55, .55) for dr in (-.38, .46)
                ]))
        if i in (2, 5):
            parts.append(cyl(x, y, z-.5, r0+.7, 1, n=56))

    # 实心斜冠，最高点在西侧。
    parts.append(cyl(x, y, h-4.3, 3.88, .8, n=56))
    parts.append(M.hull_points([
        point(a, radius, z)
        for a in (j*pi/14 for j in range(28))
        for radius, z in ((3.32, h-4), (3.18, h-1.1*(1+sin(a))))
    ]))
    return union(parts)


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    base = 4.5
    parts = [box(0, 0, 0, w, d, 1.6), box(13, 11, 1, 4, 4.2, base-1)]
    cuts = []

    # 两座门厅错开，后方连廊落地，前场向河岸打开。
    for x, y, size in ((7.5, 7.9, 12.4), (20.1, 6.4, 10.4)):
        parts.append(box(x-size/2, y, 1, size, size, base-1))
        for bay in (-1, 0, 1):
            sill = 1.6 if bay == 0 else 2.1
            cuts.append(recess(x+bay*size/3-1.23, sill, 2.46, 3.6-sill, .47, y))
    parts.append(_round_tower(7.5, 14.1, base, h))

    # 副楼向后、向左退台。窗带转过四角，每道保留实心内核。
    z = base
    for x, y, width, depth, rise, count in (
        (15.7, 7.2, 8.8, 8.8, 8, 3),
        (15.8, 8.5, 7.6, 7.4, 6.5, 2),
        (16.0, 9.8, 6.2, 5.9, 5.2, 2),
    ):
        parts.append(box(x, y, z, width, depth, rise))
        for i in range(count):
            sill = z + (i+.5)*rise/count - .58
            outer = box(x-.2, y-.2, sill, width+.4, depth+.4, 1.16)
            inner = box(x+.4, y+.4, sill-.1, width-.8, depth-.8, 1.36)
            cuts.append(outer - inner)
        z += rise
    parts.append(box(17.1, 11, z, 3.8, 3.2, 1.3))

    # 把水池中成排的薄片雕塑合为一道厚弧墙。
    cuts.append(box(3.3, 2, 1.2, 8.4, 3.4, .6))
    plaza = union(parts) - union(cuts)
    sculpture = M.hull_points([
        (7.5+dx, y, z)
        for dx in (-2.6, -1.3, 0, 1.3, 2.6)
        for y in (3, 4.4) for z in (.8, 4.45-.26*dx*dx)
    ])
    return plaza + sculpture
