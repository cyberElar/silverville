"""C4 综合医院。按 src/civic.js 的住院楼、东翼和门厅缩绘，单位为毫米。"""

from forms import box, cyl, recess, union


def cross(b):
    """屋顶十字单独分色，底面与六层住院楼平顶共面。"""
    x, y, z = 4.8, b["d"] - 7.2, b["h"] - 1.2
    return union([box(x - 3.6, y - 1.2, z, 7.2, 2.4, 1.2),
                  box(x - 1.2, y - 3.6, z, 2.4, 7.2, 1.2)])


def build(b):
    w, d, roof = b["w"], b["d"], b["h"] - 1.2
    front, back, east = d - 13.2, d - 1.2, w - 9.9
    parts = [
        box(0, front, 0, 20.4, back - front, roof),
        box(east, 6.6, 0, w - east, d - 6.6, 7.5),
        box(20, 13.8, 0, east - 19.6, 5.4, 6.6),
        box(2, 2.4, 0, 16.4, front - 2, 5),
        # 落客雨棚下实心回填，仅挑出 0.4 mm，避免悬空细柱。
        box(4.2, .4, 0, 12, 2.4, 2.2),
        box(4.2, 0, 2.2, 12, 2.8, 1.2),
        box(8.2, front - .45, 8.8, 4, .6, 1.4),
        box(9.5, front - .45, 7.5, 1.4, .6, 4),
        cyl(14.5, d - 7.2, roof, 4.6, .8, n=48),
        cross(b),
    ]
    cuts = [
        recess(8, .6, 4.4, 1.6, .5, .4),
        recess(5.4, .8, 1.6, 1, .4, .4),
        recess(13.4, .8, 1.6, 1, .4, .4),
        recess(3.2, 3.8, 14, .7, .4, 2.4),
    ]
    # 住院楼前窗带让开立面十字，背面和东翼用通长窗带。
    for i in range(6):
        z = .85 + 2.5 * i
        cuts.append(box(1.2, back - .4, z, 18, .65, .9))
        cuts.append(box(-.25, front + 1.2, z, .65, 9.6, .9))
        if i >= 2:
            for x in (1.2, 13.2):
                cuts.append(recess(x, z, 6, .9, .4, front))
        if i < 3:
            cuts.extend([recess(east + 1.2, z, 7.5, .9, .4, 6.6),
                         box(w - .4, 7.8, z, .65, d - 9, .9),
                         box(east + 1.2, d - .4, z, 7.5, .65, .9)])
    # 停机坪字母 H 直接刻入圆台。
    for x in (12.5, 15.5):
        cuts.append(box(x, d - 9.6, roof + .4, 1, 4.8, .6))
    cuts.append(box(13, d - 7.7, roof + .4, 3, 1, .6))
    return union(parts) - union(cuts)
