"""B3 双跨厂房。南面两座装卸月台，锯齿顶沿进深方向延伸。"""

from forms import box, loft, recess, union


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    bay, front, deck = w / 2, 1.6, 1.2
    eave = h - 2.6
    solids = [
        box(0, 0, 0, w, d, deck),
        box(0, front, deck, w, d - front, eave - deck),
    ]
    cuts = []
    for x in (bay / 2, w - bay / 2):
        # 两坡不对称，脊顶留 1.6 mm 平面，跨间留 0.8 mm 谷沟。
        solids.append(loft(x - bay / 2 + .4, front, eave, bay - .8, d - front,
                           h - eave, 1.6, d - front, dx=2.4))
        cuts.extend([
            recess(x - 2.2, deck, 4.4, 3.4, depth=.5, y=front),
            recess(x - 1.6, 5.3, 3.2, .8, y=front),
            box(x - 2.5, d - .4, 3.4, 5, .65, 1.6),
        ])

    # 侧窗保留三个大开间，避免细窗棂和外挑遮阳板。
    pitch = (d - front) / 3
    for x in (-.25, w - .4):
        for i in range(3):
            cuts.append(box(x, front + i * pitch + .6, 3.4, .65, pitch - 1.2, 1.6))
    return union(solids) - union(cuts)
