"""O01–O16。依照 Ultra 的塔身轮廓缩绘，按实体总图限定外包尺寸。"""

from forms import M, box, recess, union


# 对 16 个原始 lot 重放 facades._building，记录模式、偏移方向、
# 对角削切比例、顶部收分比例和换算后的冠部高度（mm）。编号独立于地块顺序。
_PROFILES = {
    "O01": ("chisel",  1, 0,     .1514, 1.16),
    "O02": ("cut",    -1, .1894, 0,     1.63),
    "O03": ("chisel",  1, 0,     .2246, 1.18),
    "O04": ("chisel", -1, 0,     .1717, 1.23),
    "O05": ("chisel", -1, 0,     .1478,  .97),
    "O06": ("recede",  1, 0,     0,     1.65),
    "O07": ("slab",   -1, 0,     0,     1.47),
    "O08": ("slab",   -1, 0,     0,     1.53),
    "O09": ("chisel", -1, 0,     .1556, 1.53),
    "O10": ("cut",     1, .3166, 0,     1.15),
    "O11": ("cut",     1, .2677, 0,     1.68),
    "O12": ("chisel",  1, 0,     .2695, 1.47),
    "O13": ("fold",   -1, .3448, .1811, 1.32),
    "O14": ("chisel",  1, 0,     .3075,  .99),
    "O15": ("fold",    1, .3674, .3367, 1.65),
    "O16": ("chisel", -1, 0,     .1926, 1.76),
}


def build(b):
    w, d, h = b["w"], b["d"], b["h"]
    mode, sign, cut, taper, crown = _PROFILES[b["id"]]
    lobby, roof = 3.6, h - max(1.2, crown)
    plan = [(cut, 0), (1, 0), (1, 1), (0, 1)]
    if cut:
        plan = [(cut, 0), (1, 0), (1, 1-cut), (1-cut, 1), (0, 1), (0, cut)]

    def point(u, v, z, inset):
        x = w * (u + inset * (.5 + .35 * sign - u))
        y = d * (v + inset * (.66 - v))
        return x, y, z

    def ring(z, inset):
        return [point(u, v, z, inset) for u, v in plan]

    # 门厅下保留连续底板，入口位于切角后剩余街面正中。
    parts = [M.hull_points(ring(0, 0) + ring(lobby, 0))]
    entry = w * (1 + cut) / 2
    cuts = [recess(entry - 1.3, .7, 2.6, 2.1, depth=.48)]
    if mode == "cut":
        levels = [(0, .82, 0, 0), (.82, 1, .1, .1)]
    elif mode == "recede":
        levels = [(0, .46, 0, 0), (.46, .76, .145, .145), (.76, 1, .31, .31)]
    else:
        # 三段直线近似原幕墙的二次收分。
        levels = [(a, c, taper*a*a, taper*c*c) for a, c in
                  ((0, .46), (.46, .76), (.76, 1))]

    for a, c, i0, i1 in levels:
        z0, z1 = lobby + a*(roof-lobby), lobby + c*(roof-lobby)
        parts.append(M.hull_points(ring(z0, i0) + ring(z1, i1)))

        # 正背各两条幕墙带，侧面各一条。槽随塔身倾斜，深度固定 0.4 mm。
        for u, v, side in ((.3, 0, False), (.7, 0, False), (0, .5, True)):
            for opposite in (False, True):
                points = []
                for z in (z0 + .6, z1 - .6):
                    inset = i0 + (i1-i0)*(z-z0)/(z1-z0)
                    px, py = (u, cut+(1-cut)*v) if side else (cut+(1-cut)*u, v)
                    if opposite:
                        px, py = 1-px, 1-py
                    x, y, _ = point(px, py, z, inset)
                    for depth in (-.25, .4):
                        offset = -depth if opposite else depth
                        if side:
                            points.extend([(x+offset, y-1, z), (x+offset, y+1, z)])
                        else:
                            points.extend([(x-.55, y+offset, z), (x+.55, y+offset, z)])
                cuts.append(M.hull_points(points))

    if taper:
        # 高檐朝向与原塔相同。低侧连入实体，省略悬挑的翼片。
        cap = [point(u, v, h - (h-roof)*.88*(1-u if sign > 0 else u), i1)
               for u, v in plan]
        parts.append(M.hull_points(ring(roof, i1) + cap))
    else:
        x, y, _ = point(.5, .5, roof, i1)
        rw, rd = .465*w*(1-i1), .434*d*(1-i1)
        parts.append(box(x-rw/2, y-rd/2, roof, rw, rd, h-roof))
        cuts.append(box(x-rw/4, y-.4, h-.4, rw/2, .8, .65))
    return union(parts) - union(cuts)
