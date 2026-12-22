"""D001–D200 独栋白模。尺寸单位为毫米，街面朝向 y=0。"""

from forms import box, loft, recess, union


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    number = int(b["id"][1:])
    # 奇数为双坡，交替让山墙面街或朝侧面。偶数为四坡。
    if number % 2 == 0:
        ridge = (.68, d * .48)
    elif number % 4 == 1:
        ridge = (.68, d)
    else:
        ridge = (w, .68)

    # 向内收墙身给檐口留出一半喷嘴宽度。檐口和坡顶连成实心。
    inset = .20
    eave = h - 1.40
    body = box(inset, inset, 0, w - 2 * inset, d - 2 * inset, eave)
    fascia = box(0, 0, eave, w, d, .30)
    roof = loft(0, 0, eave + .30, w, d, 1.10, *ridge)

    # 入口下保留连续底座。上层两窗合并成一槽，避免细窗棂。
    cuts = [
        recess(.65, .60, .85, 1.10, y=inset),
        recess(w - 1.55, .95, .90, .75, y=inset),
        recess((w - 1.60) / 2, 2.15, 1.60, .65, y=inset),
        box((w - 1.60) / 2, d - inset - .40, 2.15, 1.60, .65, .65),
    ]
    for x in (inset - .25, w - inset - .40):
        cuts.append(box(x, (d - 1.40) / 2, 2.15, .65, 1.40, .65))

    return union([body, fascia, roof]) - union(cuts)
