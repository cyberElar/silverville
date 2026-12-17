"""O10 · Market Street，338 号斜切塔楼的层间披水和屋顶机组。"""

import math as _math
from random import Random as _Random


def _envelope(lot):
    # 仅重放 facades._building 的 tower / lod 0 / cut 分支。
    # stone、pane、frame、roof、paint、plant 六组调色板先于体型抽样。
    rng = _Random(lot["seed"])
    for count in (7, 8, 7, 4, 6, 4):
        rng.randrange(count)
    mode = rng.choice(("fold", "recede", "slab", "cut", "chisel"))
    if mode != "cut":
        raise ValueError("O10 的原始斜切轮廓已改变")
    rng.randrange(7)  # trim
    w, d = lot["w"] - 1.58, lot["d"] - 1.74 - .66
    cy = (1.74 - .66) / 2
    depth = min((lot["h"] - .16) * .12, rng.uniform(2.4, 5.))
    roof = lot["h"] - depth
    base = .16 + 4.86
    floors = round((roof - .16 - 4.86) / rng.uniform(3.4, 4.02))
    for _ in range(3):  # 亮窗率、异色率、框宽
        rng.random()
    sign = rng.choice((-1, 1))
    cut = rng.uniform(.17, .37)
    outline = ((cut - .5, -.5), (.5, -.5), (.5, .5 - cut),
               (.5 - cut, .5), (-.5, .5), (-.5, cut - .5))
    lower = [(x*w, y*d + cy) for x, y in outline]
    # 原楼的预算足以保留全部 26 层和 34 开间。这里从临街面起计。
    bays = [round(_math.dist(a, b) / 2.62)
            for a, b in zip(lower, lower[1:] + lower[:1])]
    if floors != 26 or bays != [7, 6, 4, 7, 6, 4]:
        raise ValueError("O10 幕墙分格与 338 号地块不符")
    rw, rd = w * .9, d * .9
    tx, ty = .1*w*.35*sign, cy + .1*d*.16
    upper = [(x*rw + tx, y*rd + ty) for x, y in outline]
    return lower, upper, bays, base, floors, roof, depth, rw, rd, tx, ty


def _prism(k, start, end, mat, tier):
    """两个凸截面按同一顺序排列，从 end 外侧看为逆时针。"""
    n = len(start)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(start + end, faces, mat, tier=tier)


def _belt(k, outline, bays, z, edge=False):
    # 沿逆时针轮廓行进，右手为室外。角平分面使相邻压盖转角处留缝。
    angles = [_math.atan2(b[1] - a[1], b[0] - a[0])
              for a, b in zip(outline, outline[1:] + outline[:1])]
    for i, ((x, y), angle, count) in enumerate(zip(outline, angles, bays)):
        c, s = _math.cos(angle), _math.sin(angle)
        length = _math.dist((x, y), outline[(i + 1) % 6])
        left = _math.tan((angle - angles[i - 1]) / 2)
        right = _math.tan((angles[(i + 1) % 6] - angle) / 2)

        def section(t, mitre, profile):
            return [(x + c*(t + mitre*r) + s*r, y + s*(t + mitre*r) - c*r, z + h)
                    for r, h in profile]

        if edge:
            # 退台及屋面外缘下挂，最高点低于原板面，避开绿化和机座。
            lip = ((-.004, -.185), (.095, -.185), (.145, -.135),
                   (.145, -.045), (-.004, -.018))
            _prism(k, section(length - .012, right, lip),
                   section(.012, -left, lip), "brass", 0)
            continue

        # 通长深色承托轨埋入不透明窗下墙 4 mm，下沿露出形成阴缝。
        rail = ((-.004, .036), (.047, .036), (.072, .069),
                (.072, .227), (-.004, .227))
        _prism(k, section(length - .009, right, rail),
               section(.009, -left, rail), "iron", 0)

        # 以原竖梃为伸缩缝。西南立面和朝南的切角加深遮阳挑口。
        reach = (.254, .164, .164, .205, .365, .365)[i]
        cap = ((.069, .087), (reach - .035, .119), (reach, .149),
               (reach, .235 - .12*reach), (.069, .235))
        joint = length * (count // 2) / count
        tier = 0 if i in (0, 4, 5) else 1
        _prism(k, section(joint - .026, 0, cap),
               section(.016, -left, cap), "zinc", tier)
        _prism(k, section(length - .016, right, cap),
               section(joint + .026, 0, cap), "zinc", tier)


def _intake(k, x, y, z, span):
    # 负 X 侧装可拆进气框，机房一侧留作检修。叶片从内高向外低排水。
    half = span/2 - .105
    for h in (-.456, .456):
        k.box(x - .081, y, z + h, .17, 2*half, .068, "iron", tier=0)
    for side in (-1, 1):
        post = y + side*(half - .04)
        k.box(x - .081, post, z, .17, .08, .844, "zinc", tier=0)
        for h in (-.352, .352):
            k.cyl(x - .175, post, z + h, .023, .022, "steel", n=6, axis="X", tier=2)
    for j in range(-3, 4):
        h = z + j*.116
        profile = ((.022, .016), (.137, -.055), (.16, -.055),
                   (.16, -.025), (.022, .048))
        rings = [[(x - r, y + side*(half - .078), h + dz) for r, dz in profile]
                 for side in (-1, 1)]
        _prism(k, *rings, "steel", 1)


def _ring(k, x, y, z, profile, mat, tier):
    # 回转截面按半径、高度逆时针绕行，中心始终开口。
    n = 32
    circle = [(_math.cos(i*_math.tau/n), _math.sin(i*_math.tau/n)) for i in range(n)]
    vertices = [(x + r*c, y + r*s, z + h) for r, h in profile for c, s in circle]
    faces = []
    for row in range(len(profile)):
        a, b = row*n, ((row + 1) % len(profile))*n
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    k.mesh(vertices, faces, mat, tier=tier)


def _exhaust(k, x, y, z):
    k.cyl(x, y, z + .018, .842, .044, "rubber", n=32, tier=0)
    _ring(k, x, y, z, ((.733, .037), (.826, .037), (.826, .225),
                        (.854, .252), (.854, .277), (.762, .277),
                        (.733, .213)), "zinc", 0)
    k.cyl(x, y, z + .112, .17, .15, "iron", n=24)
    # 弦向起坡的后掠叶片，叶根咬入轮毂，叶尖与导风圈留间隙。
    for i in range(6):
        a = i*_math.tau/6
        c, s = _math.cos(a), _math.sin(a)
        blade = ((.151, -.055), (.614, -.035), (.67, .028),
                 (.646, .195), (.151, .055))
        rings = [[(x + r*c - v*s, y + r*s + v*c, z + h + .32*v)
                  for r, v in blade] for h in (.105, .131)]
        _prism(k, *rings, "steel", 1)
    k.cyl(x, y, z + .2, .127, .03, "brass", n=16)

    # 十字撑的两端分别固定在中心盖及扩口法兰，三圈护网焊在撑顶。
    k.cyl(x, y, z + .296, .104, .048, "iron", n=16, tier=2)
    for i in range(4):
        a = i*_math.pi/2
        c, s = _math.cos(a), _math.sin(a)
        k.box(x + .466*c, y + .466*s, z + .294, .74, .056, .04,
              "iron", rz=a, tier=2)
        k.cyl(x + .801*c, y + .801*s, z + .322, .02, .02, "steel",
              n=6, tier=2)
    for r in (.255, .454, .653):
        _ring(k, x, y, z, ((r - .011, .312), (r + .011, .312),
                            (r + .011, .332), (r - .011, .332)), "steel", 2)


def build(k):
    lot = k.lot
    if k.code != "O10" or (lot["seed"], lot["type"], lot["lod"]) != (443086, "tower", 0):
        return
    lower, upper, bays, base, floors, roof, depth, rw, rd, tx, ty = _envelope(lot)
    rise = (roof - base) / floors
    for i in range(floors):
        # _building 在首次越过 .82 的楼层底部水平退台。
        z = base + i*rise
        if i/floors <= .82 < (i + 1)/floors:
            _belt(k, lower, bays, z, edge=True)
        _belt(k, upper if (i + 1)/floors > .82 else lower, bays, z)
    _belt(k, upper, bays, roof, edge=True)

    x = tx - rw*.331
    for j in (-1, 0, 1):
        y = ty + j*rd*.195
        _intake(k, x - rw*.049, y, roof + depth*.215, rd*.148)
        _exhaust(k, x, y, roof + depth*.43)
