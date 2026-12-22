"""T1 银溪站。保留双侧站棚、中央双线和由中厅向两端上行的楼梯。"""

from math import pi, sin

from forms import box, recess, union


def screen(b):
    from layout import ZONES,pt
    bay=ZONES['T6']['railScreens'][0]
    x0,y=pt(*bay['points'][0])
    x1,_=pt(*bay['points'][-1])
    return box(x0-b['x']+b['w']/2,b['d']/2+b['y']-y-.54,8.82,x1-x0,.86,1.20)


def build(b):
    from elevated import PIER,BASE,RAISE,GAUGE,BEAM_SLOT,WIDTH,SIDE_CLEARANCE,JOINT
    w, d, h = b["w"], b["d"], b["h"]
    cx, cy = w / 2, d / 2
    base, deck = 1.2, PIER+BASE
    edge, inner = 1.5, cy - 2.9
    solids = [box(0, 0, 0, w, d, base),
              box(0, edge, base, w, d - 2 * edge, deck - base)]

    # 四条轨顶与路床连为一体，轨距按可辨认的最小沟宽放大。
    for offset in GAUGE:
        solids.append(box(0, cy + offset - .22, deck, w, .44, RAISE))

    # 先做朝街的半边。用浅凹窗带代替挑空的柱间，保留实体支承站棚。
    bay = w / 16
    side = [box(cx - 2.2, 0, base, 4.4, edge, h - .8 - base)]
    cuts = [recess(cx - 1.2, base, 2.4, 2.25, .48),
            recess(cx - 1.5, 4.35, 3, 1.05),
            recess(cx - 1.5, 6.15, 3, 1.05)]
    for j in range(16):
        # 对应 railway.py 的 16 跨正弦起拱，按 0.2 mm 层高取整。
        x = j * bay
        top = h - .2 * round(4 * (1 - sin(pi * (j + .5) / 16)))
        side.append(box(x, edge, deck, bay, inner - edge, top - deck))
        cuts.append(box(x, inner - .75, top - .4, bay, 1, .6))
        if j % 2:
            cuts.append(box(x - .32, edge - .1, top - .4, .64, inner - edge + .2, .6))
        if j not in (7, 8):
            cuts.append(recess(x + .45, deck + .45, bay - .9, 1.05, y=edge))

    # 电梯厅两侧各六跑。每跑做成一块落地实阶，向外逐级升至站台。
    run = w * .29 / 6
    for sign in (-1, 1):
        for i in range(6):
            x = cx + sign * (.10 * w + (i + .5) * run)
            side.append(box(x - run / 2, .25, base, run, edge - .25,
                            (deck + .45 - base) * (i + 1) / 6))
        for offset in (.068, .445):
            cuts.append(recess(cx + sign * w * offset - 1.15, base + .5,
                               2.3, 2.7, y=edge))

    front = union(side)
    relief = union(cuts)
    solids.extend([front, front.mirror((0, 1, 0)).translate((0, d, 0))])
    built=union(solids) - union([relief, relief.mirror((0, 1, 0)).translate((0, d, 0))])
    # Both approach beams rest on open shelves. 1 mm lateral clearance
    # per side and 1 mm at each end, with 2.9 mm of adhesive bearing.
    opening=WIDTH+2*SIDE_CLEARANCE
    seat=BEAM_SLOT+JOINT/2
    slots=union([box(x,cy-opening/2,PIER,seat+.1,opening,h)for x in (-.10,w-seat)])
    return (built-slots)+screen(b)
