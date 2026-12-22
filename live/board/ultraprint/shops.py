"""M01–M04 沿街商铺，单位为毫米，橱窗朝向 y=0。"""

from forms import M, box, recess, union


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    shop = b["id"]
    front = .70
    body = box(0, front, 0, w, d - front, h - .70)
    # 沿用街铺平屋顶上居中的设备间。
    roof = box(.27 * w, .28 * d + front / 2, h - .80, .46 * w, .44 * d, .80)

    # 雨篷下侧以 45° 斜面接入门楣，前沿留实心垂边。
    inset = .42 if shop == "M04" else .70
    profile = [(front, 1.85), (0, 2.55), (0, 2.95), (front, 3.35),
               (front + .15, 3.35), (front + .15, 1.85)]
    awning = M.hull_points([(x, y, z) for x in (inset, w - inset) for y, z in profile])

    # M01、M03 参考木作铺和印刷铺的侧门大橱窗，书店和咖啡吧用中门配双橱窗。
    if shop in ("M01", "M03"):
        left = shop == "M01"
        door = .65 if left else w - 1.85
        displays = [(2.55 if left else .65, w - 3.20)]
    else:
        door = w / 2 - .60
        displays = [(.65, door - 1.30), (door + 1.85, door - 1.30)]
    cuts = [recess(door, .60, 1.20, 1.25, .48, front)]
    cuts.extend(recess(x, .90, width, .95, .38, front) for x, width in displays)

    for z in (3.75, 5.20):
        for x in (.75, w / 2 + .40):
            cuts.append(recess(x, z, w / 2 - 1.15, .75, y=front))
        for x in (-.25, w - .40):
            cuts.append(box(x, d / 2 + front / 2 - 1.30, z, .65, 2.60, .75))
    return union([body, roof, awning]) - union(cuts)
