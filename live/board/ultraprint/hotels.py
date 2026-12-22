"""H01–H06 酒店。保留折面、斜切角及东岸酒店的两次退台。"""

from forms import M, box, recess, union


def _wing(x, y, w, d, z, height, cut):
    if not cut:
        return box(x, y, z, w, d, height)
    ring = [(cut, 0), (w, 0), (w, d - cut), (w - cut, d), (0, d), (0, cut)]
    return M.hull_points([(x + u, y + v, level)
                          for level in (z, z + height) for u, v in ring])


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    code = b["id"]
    stepped = code == "H03"
    folded = code in ("H01", "H04")
    cut = 0 if stepped else (1.05 if folded else 1.65)
    lobby, crown = 3.2, 1.2
    rows = round((h - lobby - crown) / 2.2)
    pitch = (h - lobby - crown) / rows

    # 门廊直接凹入裙房，门楣与两侧石墙连成一体。
    cx = (w + cut) / 2
    solids = [_wing(0, 0, w, d, 0, lobby, cut)]
    cuts = [recess(cx - 1.9, .60, 3.8, 1.85, .45),
            recess(cx - .85, .60, 1.70, 1.60, .40, y=.45)]

    # 退台落在层间。每层三组客房窗，侧面两条横窗，转角保持实心。
    for i in range(rows):
        step = (3 * i) // rows if stepped else int(i >= rows * .6)
        x, y = step * (.80 if stepped else .45), .35 + step * .60
        width, depth = w - x - step * .20, d - y - step * .35
        z = lobby + i * pitch
        solids.append(_wing(x, y, width, depth, z, pitch, cut))
        sill = z + (pitch - .95) / 2
        span = (width - cut - 1.0) / 3
        for j in range(3):
            offset = .85 + j * span
            cuts.append(recess(x + cut + offset, sill, span - .70, .95, y=y))
            cuts.append(box(x + offset, y + depth - .40, sill, span - .70, .65, .95))
        run = (depth - cut - 2.4) / 2
        for j in range(2):
            offset = .80 + j * (run + .80)
            cuts.append(box(x - .25, y + cut + offset, sill, .65, run, .95))
            cuts.append(box(x + width - .40, y + offset, sill, .65, run, .95))

    # 屋顶机房收进主体，折面酒店留稍宽的平顶冠部。
    cap_w, cap_d = (5.4, 3.4) if folded else (3.6, 2.6)
    solids.append(box(x + (width - cap_w) / 2, y + (depth - cap_d) / 2,
                      h - crown, cap_w, cap_d, crown))
    return union(solids) - union(cuts)
