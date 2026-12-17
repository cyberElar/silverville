"""T3 双步桥。沿用 crossings._walk 的板缝、分跨和两岸错开的开口。"""

from bisect import bisect_right as _right
from math import ceil as _ceil


_Y = -45.
_TOP = .230
_FACES = ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
          (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def _bank(rows, y, col):
    i = _right(rows, y, key=lambda p: p[1])
    a, b = rows[i-1], rows[i]
    return a[col] + (b[col]-a[col]) * (y-a[1]) / (b[1]-a[1])


def _shoe(k, x, y, inward):
    # 端柱中心正落在断面上。底板向跨内收，外排锚栓也要穿过钢边梁。
    centre = x + inward*.066
    k.box(centre, y, .247, .306, .206, .038, 'iron', bevel=.006, tier=0)
    k.cyl(x, y, .317, .089, .110, 'zinc', n=10, top=.065)
    k.cyl(x, y, .379, .070, .022, 'brass', n=10)
    for side in (-1, 1):
        # 端部两排孔均在跨内，最近一排离柱轴 86 mm，横向错开锥脚。
        dx = inward*.020 if inward == -side else side*.121
        dy = .068 if inward == -side else .059
        for s in (-1, 1):
            k.cyl(centre+dx, y+s*dy, .274, .017, .019, 'steel', n=6, tier=2)


def _saddle(k, x, y):
    # 原木扶手轴高 1.429，条灯上缘 1.358。托鞍低于握持面，横销从两侧拆卸。
    k.box(x, y, 1.402, .194, .146, .064, 'brass', bevel=.011)
    for s in (-1, 1):
        k.cyl(x, y+s*.079, 1.406, .018, .018, 'iron', n=8, axis='Y', tier=2)


def _lantern(k, x, y, s):
    # 仅在已有发光柱头下设置低位灯。灯盒坐在下两道横杆之间，内倾出光。
    k.cyl(x, y, 1.548, .078, .023, 'iron', n=12, top=.065)
    k.box(x, y-s*.077, .626, .178, .091, .146, 'iron', bevel=.011, tier=0)
    # 黄铜框正面每升高 3 mm 挑出 1 mm，面光源法线指向桥面。
    for w, h, mat in ((.158, .051, 'brass'), (.124, .024, 'light')):
        verts = []
        for dz in (-h, h):
            face = .155 + dz/3
            near, far = (.119, face) if mat == 'brass' else (face-.003, face+.015)
            a, b = sorted((y-s*near, y-s*far))
            verts.extend((x+u, v, .620+dz) for u, v in
                         ((-w/2, a), (w/2, a), (w/2, b), (-w/2, b)))
        k.mesh(verts, _FACES, mat)
    k.box(x, y-s*.126, .697, .202, .145, .022, 'zinc', bevel=.004)


def _knee(k, x, y, s, direction):
    """水侧弧形木撑，两端销固在原下、上横杆，中段贴合中横杆。"""
    # 在 XZ 平面逐层放宽上肩。截面按 +Z 法向绕行，南北镜像不翻面。
    verts = []
    faces = [(3, 2, 1, 0)]
    for z, u, v in ((.444, .061, .194), (.573, .097, .224),
                    (.759, .206, .324), (.922, .368, .512),
                    (1.084, .556, .816)):
        left, right = sorted((x+direction*u, x+direction*v))
        a, b = sorted((y+s*.016, y+s*.073))
        i = len(verts)
        verts.extend(((left, a, z), (right, a, z), (right, b, z), (left, b, z)))
        if i:
            for j in range(4):
                p, q = i+j, i+(j+1)%4
                faces.append((p-4, q-4, q, p))
    faces.append((i, i+1, i+2, i+3))
    k.mesh(verts, faces, 'oak', tier=0)
    for dx, z in ((.138, .489), (.617, 1.039)):
        k.cyl(x+direction*dx, y+s*.079, z, .022, .019, 'brass',
              n=8, axis='Y', tier=2)


def _keys(k, lo, hi, start, end, s):
    # 在每四板一组的中缝两侧嵌入成对的半蝶榫。保留原 9 mm 排水缝，
    # 每半榫各锁一块板，湿胀时可单独滑移。外露 3 mm，位于骑行带外。
    count = _ceil((hi-lo)/.34)
    pitch = (hi-lo)/count
    y = _Y+s*2.784
    for j in range(2, count, 4):
        x = lo+j*pitch
        if not start+.16 < x < end-.16:
            continue
        for d in (-1, 1):
            outline = [(x+d*u, y+v) for u, v in
                       ((.006, -.029), (.121, -.067), (.121, .067), (.006, .029))]
            if d < 0:
                outline.reverse()
            verts = [(a, b, z) for z in (_TOP-.019, _TOP+.003) for a, b in outline]
            k.mesh(verts, _FACES, 'walnut')
            k.cyl(x+d*.082, y, _TOP+.001, .016, .009, 'brass', n=8, tier=2)


def _landing(k, end, island):
    # city.py 石道顶面 .226。两端与木面已有约 6 cm 搭接，压条在搭接外落脚。
    # 六片可独立拆换的过渡板，中间留弹性嵌条，止于两边柱脚之前。
    for i in range(6):
        y = _Y+(i-2.5)*.95
        k.box(end, y, .222, .038, .944, .024, 'rubber')
        for d in (-1, 1):
            z = .221 if d == island else .222
            k.box(end+d*.086, y, z, .131, .944, .024, 'brass', bevel=.004)
            for t in (-1, 1):
                k.cyl(end+d*.117, y+t*.362, z+.010, .014, .009, 'steel',
                      n=8, tier=2)


def build(k):
    plan = k.plan
    for col, island in ((0, 1), (2, -1)):
        shore = plan['walkEnds'][col//2][0] + island*8
        end = _bank(plan['island'], _Y, col) + island*3
        lo, hi = sorted((shore, end))
        _landing(k, end, island)
        for s in (-1, 1):
            y = _Y+s*3.08
            # 与 _guard 一致，按每根栏杆所在的纬线单独裁切滨水步道开口。
            limit = _bank(plan['river'], y, col) - island*(10-4.23)
            a, b = (max(lo, limit), hi) if island > 0 else (lo, min(hi, limit))
            n = _ceil((b-a)/2.32)
            if n < 1:
                continue
            _keys(k, lo, hi, a, b, s)
            for j in range(n+1):
                x = a+(b-a)*j/n
                _shoe(k, x, y, 1 if j == 0 else -1 if j == n else 0)
                _saddle(k, x, y)
                if j % 4 == 0:
                    _lantern(k, x, y, s)
                if j:
                    _knee(k, x, y, s, -1)
                if j < n:
                    _knee(k, x, y, s, 1)
