"""A01–A06 滨水公寓，十层、每层五户。单位为毫米。"""

from forms import box, recess, union


# 按 live/detail/sites/apartment*.py 的地块种子复算 neighborhood.py 的退台前层数。
_SETBACK = {"A01": 9, "A02": 7, "A03": 7, "A04": 8, "A05": 7, "A06": 8}


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    setback = _SETBACK[b["id"]]
    roof = h - 1.55
    pitch = roof / 10
    terrace = setback * pitch
    step = .66
    body = union([
        box(0, 0, 0, w, d, terrace),
        box(0, step, terrace, w, d - 2 * step, roof - terrace),
        box(.23 * w - 1.32, d / 2 - 1.025, roof, 2.64, 2.05, h - roof),
    ])

    # 首层中央门厅和两侧窗带均高于底面，整块底板可直接贴床。
    bay = w / 5
    cuts = [
        recess(2 * bay, .60, bay, 1.20, .50),
        recess(.80, .84, 2 * bay - 1.60, .80),
        recess(3 * bay + .80, .84, 2 * bay - 1.60, .80),
        box(.80, d - .40, .84, w - 1.60, .65, .80),
    ]
    for level in range(1, 10):
        z = level * pitch + (pitch - .80) / 2
        inset = step if level >= setback else 0
        # 前后三开间阳台错侧，每三层换边。退台层为通长阳台。
        width = w - 1.60 if level == setback else 3 * bay - .80
        x = .80 if level % 6 < 3 else w - .80 - width
        cuts.append(recess(x, z, width, .80, .40, inset))
        cuts.append(box(w - x - width, d - inset - .40, z, width, .65, .80))
        # 侧墙各留一列窗，避免缩印独立窗棂。
        for side in (-.25, w - .40):
            cuts.append(box(side, d / 2 - .90, z, .65, 1.80, .80))
    return body - union(cuts)
