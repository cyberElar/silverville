"""A05 河湾公寓。以原有石材挑板、油铜扶手和窗间墙为安装基准。"""

from random import Random as _Random


_BRONZE = "#584b40"
_VERDIGRIS = "#497873"
_CEDAR = "#a77954"


def _section(k, x, width, y, z, profile, material, tier, direction=-1):
    """沿 X 挤出凸截面。剖面坐标为向墙外的距离和相对标高，逆时针。"""
    yz = [(y + direction * u, z + v) for u, v in profile]
    if direction < 0:
        yz.reverse()
    n = len(yz)
    verts = [(end, a, b) for end in (x - width / 2, x + width / 2) for a, b in yz]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    k.mesh(verts, faces, material, tier=tier)


def _side_rail(k, x, side, wall, face, z, wide, sill):
    # 原扶手底为 +1.135，板面 +.160。竖杆向外偏心，留出花箱检修缝。
    # 末柱轴线距原玻璃 80 mm，柱脚与玻璃转角处已有的收边留 4 mm 缝。
    end = 2.68 if wide else 1.36
    posts = (.26, 1.47, end) if wide else (.26, end)
    line = x + side * .012
    for u in posts:
        y = wall + face * u
        k.box(line, y, z + .202, .068, .072, .09, "iron", tier=0)
        k.box(line, y, z + .692, .046, .046, .894, _BRONZE, tier=0)
        k.cyl(line + side * .039, y, z + .209, .013, .012,
              "brass", n=6, axis="X", tier=2)

    # 内端距中窗轴 1.63 m。窗台外挑 .205、顶面 +.436，
    # 短横档在其上方跨至第一根立柱，前两根细杆留在窗洞边线之外。
    rise = .472 if sill else .269
    offset = x + side * .022
    k.box(offset, wall + face * .118, z + rise, .022, .242, .036, _BRONZE)
    for u in (.060, .168):
        k.box(offset, wall + face * u, z + (rise + .016 + 1.138) / 2,
              .020, .024, 1.138 - rise - .016, _BRONZE)

    # 每跨三组扁条，宽窄交替。大露台中柱把净跨控制在 1.2 m 左右。
    for a, b in zip(posts, posts[1:]):
        count = round((b - a) / .11)
        k.box(line, wall + face * (a + b) / 2, z + .269,
              .036, b - a - .042, .036, _BRONZE)
        for j in range(1, count):
            accent = j % 3 == 2
            k.box(offset, wall + face * (a + j * .11), z + .7115,
                  .022, .046 if accent else .022, .853,
                  _VERDIGRIS if accent else _BRONZE, tier=1)


def _drip(k, x, edge, face, z, width, wide):
    # 原板外口 -.05 到 +.16。斜鼻下沿离开石材，分段留 16 mm 的伸缩缝。
    count = 5 if wide else 3
    pitch = width / count
    profile = ((-.003, .062), (.036, .023), (.057, .024),
               (.057, .091), (-.003, .120))
    for i in range(count):
        cx = x + (i + .5 - count / 2) * pitch
        _section(k, cx, pitch - .016, edge, z, profile, _VERDIGRIS, 1, face)
        for sign in (-1, 1):
            k.cyl(cx + sign * (pitch / 2 - .115), edge + face * .062, z + .062,
                  .011, .012, "steel", n=6, axis="Y", tier=2)


def _shade(k, wall, z, joints, roof=False):
    # 临街面朝西南。支臂落在窗间墙，楼层基准以下 80 mm 起装，
    # 最低点仍高于下一层窗头 96 mm。叶片向街道下倾，前后留排水缝。
    blades = 6 if roof else 3
    reach = .21 + blades * .226
    bracket = ((.028, -.406), (reach, -.274), (reach, -.174), (.028, -.124))
    for x in joints:
        k.box(x, wall - .017, z - .267, .174, .040, .374, _BRONZE, tier=0)
        _section(k, x, .088, wall, z, bracket, _VERDIGRIS, 0)
        for dz in (-.428, -.103):
            k.cyl(x, wall - .044, z + dz, .014, .016, "steel", n=6, axis="Y", tier=2)
        k.cyl(x, wall - reach - .006, z - .224, .024, .016,
              "brass", n=12, axis="Y", tier=2)

    for left, right in zip(joints, joints[1:]):
        width = right - left - .084
        mid = (left + right) / 2
        for i in range(blades):
            u = .090 + i * .226
            # 木色铝翼，圆钝前缘。两端各入支臂 2 mm。
            blade = ((u, -.212), (u + .172, -.263), (u + .198, -.251),
                     (u + .198, -.224), (u + .026, -.167), (u, -.178))
            _section(k, mid, width, wall, z, blade, _CEDAR, 0)
        k.box(mid, wall - reach + .052, z - .224, width, .072, .078, _BRONZE, tier=1)


def _coping(k, half_x, center, half_y, z):
    # 四角斜接的一圈折边。内坡向锌屋面回水，外滴边下翻，避开屋顶光伏。
    profile = ((-.135, .278), (.004, .278), (.004, .142), (.039, .142),
               (.064, .307), (.040, .344), (-.135, .313))
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    verts = [(sx * (half_x + u), center + sy * (half_y + u), z + h)
             for u, h in profile for sx, sy in corners]
    faces = []
    for i in range(len(profile)):
        a, b = 4 * i, 4 * ((i + 1) % len(profile))
        for j in range(4):
            m = (j + 1) % 4
            faces.append((a + j, a + m, b + m, b + j))
    k.mesh(verts, faces, _VERDIGRIS, tier=0)


def build(k):
    lot = k.lot
    if k.code != "A05" or lot["seed"] != 487908:
        return
    # 与 _Lot.apartment() 的头两次抽样及 _Lot.pt() 的地面偏移一致。
    rng = _Random(lot["seed"])
    height = rng.uniform(3.06, 3.45)
    setback = rng.randrange(6, 10)
    span = min(lot["w"] - 4, 25.5)
    front = -lot["d"] / 2 + 3.25
    rear = min(lot["d"] / 2 - 2.1, 8.6)
    bay = span / 5
    for level in range(1, 10):
        z = .16 + height * level
        retreat = 1.32 if level >= setback else 0
        wide = level == setback
        depth = 1.52 + (retreat if wide else 0)
        width = span if wide else span * .58
        swing = 1 if level % 6 < 3 else -1
        for face, wall in ((-1, front + retreat), (1, rear - retreat)):
            x = 0 if wide else span * .21 * face * swing
            for side in (-1, 1):
                ex = x + side * (width / 2 - .05)
                _side_rail(k, ex, side, wall, face, z, wide, abs(ex) < bay / 2)
            _drip(k, x, wall + face * depth, face, z, width, wide)

        # 一层门篷两侧不加挑件，退台整板已覆盖全部窗跨。
        if level > 1 and not wide:
            joints = [swing * u for u in (.5 * bay, 1.5 * bay, span / 2 - .15)]
            _shade(k, front + retreat, z, sorted(joints))

    top = .16 + 10 * height
    outer = span / 2 - .15
    _shade(k, front + 1.32, top,
           (-outer, -1.5 * bay, -.5 * bay, .5 * bay, 1.5 * bay, outer), roof=True)
    _coping(k, span / 2 + .24, (front + rear) / 2, (rear - front) / 2 - 1.32 + .25, top)
