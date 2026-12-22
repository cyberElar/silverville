"""L01–L25 联排白模。各户共用连续基座，正面朝 -Y，单位毫米。"""
from forms import box, loft, recess, union


# 按 Ultra 的 R 门牌查表，避免打印脚本依赖整份漫游场景。
# 来源为 studio-board.gz 的 source 对应的 Live 地块，采用 neighborhood.py
# 中的 floor(x/53 + y/73) 分区和 detail/sites/rowhouse.py 的 _door_side。
_FLAT = {
    1, 2, 3, 9, 10, 11, 12, 13, 17, 18, 26, 27, 28, 32, 48, 54, 55, 57,
    68, 69, 70, 71, 72, 74, 75, 76, 81, 83, 94, 97, 98, 99, 100,
}
_THREE_STOREYS = {
    4, 5, 6, 7, 8, 14, 15, 16, 24, 25, 48, 59, 60, 61, 62, 63, 78, 79,
    80, 82, 87, 89, 90, 91,
}
_RIGHT_DOOR = {
    2, 5, 6, 8, 9, 10, 11, 13, 16, 17, 19, 24, 25, 29, 30, 31, 35, 36,
    37, 38, 39, 40, 43, 44, 50, 52, 53, 54, 58, 59, 61, 62, 65, 69, 71,
    72, 73, 74, 77, 78, 79, 80, 84, 85, 87, 89, 92, 93, 94, 95, 96, 98, 99,
}


def build(b):
    w, d, h = b['w'], b['d'], b['h']
    members = b['members']  # 已按街道局部 X 排列，门牌号不一定相邻。
    pitch = w / len(members)
    rise = .90
    eaves = h - rise
    solids = [box(0, 0, 0, w, d, eaves - .35)]
    cuts = []
    for i, member in enumerate(members):
        number = int(member[1:])
        x = pitch * i
        cx = x + pitch / 2
        # 每户叠两层同形实心屋顶，露出的下层构成随坡的分户槽。
        # 两端山墙齐边，屋脊留 0.7 mm 平面，避免打印尖刃。
        left = .32 if i else 0
        right = .32 if i + 1 < len(members) else 0
        for start, width, drop in ((x, pitch, .4), (x + left, pitch - left - right, 0)):
            z = eaves - drop
            if number in _FLAT:
                solids.append(box(start, 0, z - .5, width, d, rise + .5))
            else:
                solids.append(box(start, 0, z - .5, width, d, .5))
                solids.append(loft(start, 0, z, width, d, rise, width, .7))

        # 单扇偏置入户门，楼上合并窗格，后墙只刻起居室窗。
        door = cx + (.36 if number in _RIGHT_DOOR else -.36)
        cuts.append(recess(door - .4, .60, .8, 1.18, .44))
        windows = (2.28, 3.52) if number in _THREE_STOREYS else (2.65,)
        for sill in windows:
            cuts.append(recess(cx - .65, sill, 1.3, .70))
        cuts.append(box(cx - .65, d - .4, 1.05, 1.3, .65, .85))
    return union(solids) - union(cuts)
