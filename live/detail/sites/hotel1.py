"""H01 · 大学街酒店。所有尺寸均在原地块局部坐标系内，单位为米。"""

# 离线重放 facades._building(seed=803209, lod=0) 的 fold 正立面。
# 取首尾两圈的 (左端 X, 右端 X, Y, Z)。中间圈按 profile 的 t² 生成，
# 各层圈之间则是直线放样，不能直接在任意高度套用抛物线。
_BASE = (-8.265443913967374, 13.71, -10.26, 5.02)
_TOP = (-3.4698604572041436, 12.605770654191168, -6.432649269669165, 68.43921455835084)
_FLOORS = 16
_BAYS = 7
_RISE = (_TOP[3] - _BASE[3]) / _FLOORS
_ENT = (_BASE[0] + _BASE[1]) / 2
_PITCH = (_BASE[1] - _BASE[0]) / _BAYS
_AWN = 13.9842
_SOFFIT = 3.93379
_CROWN = 4.22053


def _ring(i):
    t = (i / _FLOORS) ** 2
    return tuple(a + (b - a) * t for a, b in zip(_BASE[:3], _TOP[:3]))


def _section(k, x, width, yz, mat, tier):
    """沿 X 挤出凸截面，沿 +X 看向原点时 YZ 轮廓逆时针。"""
    n = len(yz)
    vertices = [(x + dx, y, z) for dx in (-width / 2, width / 2) for y, z in yz]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(vertices, faces, mat, tier=tier)


def _balconette(k, i, bay):
    # 上层窗台在 +.225 层高，下层窗楣在 -.176 层高。整组栏台限于
    # 两者之间的实墙，不给原本没有外门的客房虚构可进入的大阳台。
    left, right, y = _ring(i)
    lo, hi, back = _ring(i + 1)
    below = _ring(i - 1)[2]
    z = _BASE[3] + i * _RISE
    left += (lo - left) * .225
    right += (hi - right) * .225
    pitch = (right - left) / _BAYS
    cx = left + (bay + .5) * pitch
    half = .405 * pitch  # 原窗净宽为 (1 - 2 × .09420325) 个开间

    def wall(h):
        return y + h / _RISE * (back - y if h >= 0 else y - below)

    # 石质挑板、下口滴水边。板尾及钢牛腿随下一层斜墙切齐。
    front = y - .465
    _section(k, cx, 2 * half + .15, [
        (y - .526, z - .37), (wall(-.37) + .004, z - .37),
        (wall(-.265) + .004, z - .265), (y - .526, z - .265),
    ], "stone", 0)
    k.box(cx, y - .534, z - .35, 2 * half + .15, .016, .04, "brass")
    k.box(cx, front, z + .805, 2 * half + .064, .064, .05, "brass", tier=0)
    k.box(cx, front, z - .18, 2 * half - .05, .04, .04, "iron")

    for s in (-1, 1):
        x = cx + s * half
        _section(k, x, .105, [
            (y - .46, z - .413), (wall(-.595) + .005, z - .595),
            (wall(-.37) + .005, z - .37), (y - .46, z - .37),
        ], "iron", 0)
        k.box(x, front, z + .2575, .05, .05, 1.045, "iron", tier=0)
        k.cyl(x, y - .535, z - .302, .021, .018, "brass", n=8, axis="Y", tier=2)
        # 上扶手和下横杆分别收回到斜墙，侧边扁钢按两道杆的净长放样。
        for h, gap, size, mat, tier in ((.805, .032, .05, "brass", 0),
                                        (-.18, .025, .04, "iron", 1)):
            start, end = front + gap, wall(h) - .035
            k.box(x, (start + end) / 2, z + h, size, end - start, size, mat, tier=tier)
            _section(k, x, .094, [
                (end, z + h - .045), (wall(h - .045) + .004, z + h - .045),
                (wall(h + .045) + .004, z + h + .045), (end, z + h + .045),
            ], "zinc", tier)
        for j in range(1, 5):
            bottom = front + .025 + (wall(-.18) - .035 - front - .025) * j / 5
            top = front + .032 + (wall(.805) - .035 - front - .032) * j / 5
            _section(k, x, .022, [
                (bottom - .011, z - .16), (bottom + .011, z - .16),
                (top + .011, z + .78), (top - .011, z + .78),
            ], "iron", 1)

    # 中间三根加宽黄铜扁条呼应门楣，控制杆间净距不超过 100 mm。
    spans = 2 * round(half / .112)
    for j in range(1, spans):
        x = cx + (2 * j / spans - 1) * half
        accent = abs(j - spans // 2) <= 1
        k.box(x, front, z + .31, .038 if accent else .022, .024, .94,
              "brass" if accent else "iron")


def _stay(k, x):
    # 原雨棚顶上增设拉杆，墙端在大堂石梁，外端底脚坐在挑檐上。
    y = _BASE[2]
    k.box(x, y - .022, 4.735, .21, .044, .305, "iron", bevel=.006)
    k.box(x, y - 1.185, _CROWN + .021, .20, .25, .042, "iron", bevel=.005)
    a, b = (x, y - .12, 4.735), (x, y - 1.185, _CROWN + .123)
    for end, (px, py, pz) in enumerate((a, b)):
        for s in (-1, 1):
            # 双耳铰座与穿销。轴端的六角锁母留出扳手空间。
            k.box(px + s * .046, py + (.018 if not end else 0),
                  pz - (.023 if end else 0), .026, .116, .116, "zinc")
            k.cyl(px + s * .068, py, pz, .032, .018, "brass", n=6, axis="X", tier=2)
        k.cyl(px, py, pz, .024, .066, "steel", n=12, axis="X")
    # 分段接入中央六角调节套筒，便于从两侧上扳手。
    c, d = [tuple(u + f * (v - u) for u, v in zip(a, b)) for f in (.41, .59)]
    k.beam(a, c, .025, "iron", n=12)
    k.beam(c, d, .039, "brass", n=6)
    k.beam(d, b, .025, "iron", n=12)
    for dx in (-.066, .066):
        for dz in (-.109, .109):
            k.cyl(x + dx, y - .053, 4.735 + dz, .017, .018,
                  "steel", n=6, axis="Y", tier=2)
        for dy in (-.09, .09):
            k.cyl(x + dx, y - 1.185 + dy, _CROWN + .051, .016, .018,
                  "steel", n=6, tier=2)


def _lantern(k, x):
    # 地面层石柱宽 .32649 m，壁灯背板与侧翼全部收在柱内。
    y, z = _BASE[2], 2.32
    k.box(x, y - .026, z, .242, .052, 1.42, "iron", bevel=.009, tier=0)
    for side in (-1, 1):
        k.box(x + side * .134, y - .018, z, .026, .036, 1.16, "brass", bevel=.004)
        k.box(x, y - .088, z + side * .449, .094, .072, .064, "brass", tier=0)
        k.cyl(x, y - .228, z + side * .449, .114, .078, "iron", n=8, tier=0)
        k.cyl(x, y - .228, z + side * .507, .082, .038, "brass", n=8)
        k.cyl(x, y - .228, z + side * .548, .046, .044, "iron", n=8)
        for dx in (-.078, .078):
            k.cyl(x + dx, y - .062, z + side * .64, .014, .02,
                  "brass", n=6, axis="Y", tier=2)
        k.cyl(x, y - .228, z + side * .35, .084, .024, "brass", n=12, tier=0)
        k.cyl(x, y - .228, z + side * .386, .078, .048, "light", n=12, tier=0)
    k.cyl(x, y - .228, z, .078, .676, "light", n=12, tier=0)
    for dx in (-.068, .068):
        for dy in (-.068, .068):
            k.cyl(x + dx, y - .228 + dy, z, .009, .82, "brass", n=8)


def _portico(k):
    y = _BASE[2]
    edge = y - 1.3875  # 原石材封檐板最外面
    for s in (-1, 1):
        _lantern(k, _ENT + s * .5 * _PITCH)
        for col in (.5, 1.5):
            _stay(k, _ENT + s * col * _PITCH)

    # 靠墙斜泛水，从石梁脚收至原棚顶；街侧压条与滴水唇咬住檐口。
    _section(k, _ENT, _AWN, [
        (y - .105, _CROWN), (y, _CROWN),
        (y, _CROWN + .115), (y - .105, _CROWN + .024),
    ], "zinc", 1)
    k.box(_ENT, edge - .031, 4.207, _AWN, .062, .038, "brass", tier=0)
    k.box(_ENT, edge - .041, 3.958, _AWN, .082, .035, "iron", tier=0)
    k.box(_ENT, edge - .016, 4.082, .334, .032, .199, "iron", bevel=.005, tier=0)
    for s in (-1, 1):
        k.box(_ENT + s * .06, edge - .046, 4.082, .029, .028, .15, "light", tier=0)
        for j, length in enumerate((.57, .94, 1.31)):
            k.box(_ENT + s * (.202 + length / 2), edge - .014,
                  4.032 + j * .05, length, .028, .022, "brass")
    k.box(_ENT, edge - .046, 4.082, .091, .028, .023, "light", tier=0)

    # 分段木格栅与中央检修灯列，最下端仍高于玻璃顶 (3.8293)。
    panel = (_AWN - .08) / 5
    for j in range(-2, 3):
        x = _ENT + panel * j
        for dy in (.124, .29, .456, .924, 1.09, 1.256):
            k.box(x, y - dy, _SOFFIT - .022, panel - .022, .134, .044,
                  "walnut" if j % 2 else "oak", bevel=.004)
    for j in range(-5, 6):
        x = _ENT + j * _AWN / 11
        k.cyl(x, y - .69, _SOFFIT - .023, .142, .046, "iron", tier=0)
        k.cyl(x, y - .69, _SOFFIT - .056, .122, .02, "brass", tier=0)
        k.cyl(x, y - .69, _SOFFIT - .074, .095, .016, "light", tier=0)


def build(k):
    lot = k.lot
    if k.code != "H01" or (lot["type"], lot["seed"], lot["lod"], lot["w"],
                           lot["d"], lot["h"]) != ("hotel", 803209, 0, 29, 24, 71):
        return
    _portico(k)
    # 首层挑空给雨棚拉杆；每四层成对设置，分列门廊两翼。
    for i in range(1, _FLOORS, 4):
        for level in (i, i + 1):
            for bay in (1, 5):
                _balconette(k, level, bay)
