"""按 src/civic.js 的 campus、sports 和 Ultra 学校细节缩绘，单位为毫米。"""

from forms import box, cyl, loft, recess, union


def build(b):
    code, w, d, h = b["id"], b["w"], b["d"], b["h"]
    # 教学楼宽度、前墙位置、楼顶高度、层数、门厅中轴与宽度。
    span, front, roof, floors, entry, hall = {
        "S1": (w, 2.0, h - 1.8, 2, w / 2, 5.2),
        "S2": (w, 4.1, h - .6, 4, 4.7, 4.6),
        "S3": (w - 4, 1.8, h - 2.7, 3, (w - 4) / 2, 3.8),
    }[code]
    left, end = entry - hall / 2, span
    parts = [
        box(0, front, 0, span, d - front, roof),
        box(left, 0, 0, hall, front + .3, 2.6),
    ]
    cuts = [recess(entry - 1, .45, 2, 1.5, .5)]
    if code == "S1":
        # 小学横向双坡顶，脊线压平，避免薄刃。
        parts.append(loft(0, front, roof, w, d - front, h - roof, w, .8))
    elif code == "S2":
        # 初中东侧三层翼楼与偏西门厅之间留出内庭，屋面合并为三排光伏。
        end = w - 4.8
        parts.append(box(end, 0, 0, w - end, front + .3, 7.7))
        for i in range(3):
            parts.append(box(2.2, front + .5 + i * 1.8, roof, w - 4.4, 1.2, h - roof))
            z = 1 + i * 2.4
            cuts.extend([recess(end + .8, z, 3.2, .9),
                         box(w - .4, .8, z, .65, 2.5, .9)])
    else:
        # 高中东端钟楼。表盘浅刻入墙，指针与背板连成实体。
        parts.append(box(span, front, 0, w - span, d - front, h))
        x, z = w - 2, h - 1.7
        dial = cyl(0, 0, 0, 1.2, .7).rotate((90, 0, 0)).translate((x, front + .4, z))
        hands = union([box(x - .3, front - .4, z - .3, .6, 1, 1.6),
                       box(x - .3, front - .4, z - .3, 1.6, 1, .6)])
        cuts.append(dial - hands)
        for i in range(3):
            cuts.append(recess(span + 1, .7 + i * 1.9, 2, .85, y=front))

    # 每层只刻两组浅窗。正面留出门厅和翼楼，背面保留中间实墙。
    for i in range(floors):
        z = (i + .5) * roof / floors - .45
        for x in (.9, span / 2 + .6):
            cuts.append(box(x, d - .4, z, span / 2 - 1.5, .65, .9))
        gap = hall / 2 + .7 if i == 0 else .6
        for start, stop in ((.8, entry - gap), (entry + gap, end - .8)):
            cuts.append(recess(start, z, stop - start, .9, y=front))
    return union(parts) - union(cuts)
