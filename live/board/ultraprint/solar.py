"""E2 地面光伏场。保留 Ultra 的三排九组，压低坡度以留足连续底板。"""

from forms import M, box, union


_BASE = 1.2


def panels(b):
    """深蓝分色体。每组南低北高，整面贴合底板，分缝露出灰色。"""
    w, d, h = b["w"], b["d"], b["h"]
    pitch_x, pitch_y = w / 3, d / 3
    pw, pd = pitch_x - .9, pitch_y - 1.2
    panel = M.hull_points([
        (x, y, z)
        for x in (0, pw)
        for y, top in ((0, _BASE + .2), (pd, h))
        for z in (_BASE, top)
    ])
    return union(
        panel.translate((i * pitch_x + .45, j * pitch_y + .6, 0))
        for i in range(3) for j in range(3)
    )


def build(b):
    return box(0, 0, 0, b["w"], b["d"], _BASE) + panels(b)
