"""精细版银溪高架。平面以米计，里程沿双线中轴从西向东，+1 为左侧。

measure 只需标准库和同目录的门牌表。筛选退距和端部延伸都是模型设计值，
不表示噪声预测或工程限值。城市构建在 build_line 后调用一次 add_noise(data)。
"""
from bisect import bisect_right
import json
from math import atan2, ceil, cos, dist, hypot, sin
from pathlib import Path


SETBACK = 100.0
EXTEND = 23.0
BAY = 3.0
TRACK = 2.1
WALL = 4.475             # railway.build_line 边墙顶面横向范围 4.24 .. 4.71
BASE = 16.94
TOP = 20.04
PLATFORM = 17.64
OUTER = 9.08            # 站台南缘距中轴 9.20，既有挡风板横档最外侧 8.9495
EAST_END = -111.
WEIGHTS = {'detached': 1, 'row': 1, 'apartment': 50}


def _interpolate(samples):
    positions = [s for s, _ in samples]
    if len(samples) == 1:
        return lambda s: samples[0][1]

    def at(s):
        s = min(positions[-1], max(positions[0], s))
        i = min(len(samples)-2, bisect_right(positions, s)-1)
        a, p = samples[i]
        b, q = samples[i+1]
        t = (s-a)/(b-a)
        return tuple(x+(y-x)*t for x, y in zip(p, q))
    return at


class _Line:
    def __init__(self, points):
        samples = [(0., points[0])]
        for pt in points[1:]:
            s, prev = samples[-1]
            gap = dist(prev, pt)
            if gap >= 1e-5:
                samples.append((s+gap, pt))
        if len(samples) < 2:
            raise ValueError('缺少双线铁路中轴')
        self.length = samples[-1][0]
        self.at = _interpolate(samples)

        # 完全沿用 railway.build_line 的变步长断面，柱脚在实际边墙弦线上。
        self.sections = []
        s = 0.
        while True:
            x, y = self.at(s)
            nx, ny = self.normal(s, 2.)
            self.sections.append((s, (x, y, nx, ny)))
            if s == self.length:
                break
            step = 4 if -430 < x < 480 else 12 if -950 < x < 950 else 23
            s = min(self.length, s+max(step, self.length/430))
        self.section = _interpolate(self.sections)

    def normal(self, s, reach):
        x, y = self.at(s-reach)
        u, v = self.at(s+reach)
        length = hypot(u-x, v-y)
        return (y-v)/length, (u-x)/length

    def tracks(self):
        # mobility.lane 的两条行车线，共用中轴里程，反向列车也按向东编号。
        n = max(1, int(self.length/2.1))
        step = self.length/n
        segments = []
        for side in (-1, 1):
            for i in range(n+1):
                s = i*step
                x, y = self.at(s)
                nx, ny = self.normal(s, 7.)
                x += side*TRACK*nx
                y += side*TRACK*ny
                if i:
                    segments.append((a, b, x-a, y-b, s-step, side))
                a, b = x, y
        return step, segments

    def wall(self, s, side):
        x, y, nx, ny = self.section(s)
        return x+side*WALL*nx, y+side*WALL*ny


def _home(lot, tracks):
    """近侧轨道线段与有向房屋矩形的最短距离，含折点对墙面内部的投影。"""
    x, y, a = lot['x'], lot['y'], lot['a']
    w, d = lot['w']/2, lot['d']/2
    c, sn = cos(a), sin(a)
    step, segments = tracks
    radius = hypot(w, d)
    # 先按稀疏轨道点给出上界，再排除外接圆都够不到的线段。
    bound = min(hypot(u-x, v-y) for u, v, *_ in segments[::16])
    best = center_best = float('inf')
    for u, v, dx, dy, s, side in segments:
        rx, ry = u-x, v-y
        if max(abs(rx), abs(ry)) > bound+radius+abs(dx)+abs(dy):
            continue
        # 在房屋坐标中，线段起点 (p,q)，增量 (du,dv)。
        p, q = c*rx+sn*ry, c*ry-sn*rx
        du, dv = c*dx+sn*dy, c*dy-sn*dx
        length2 = du*du+dv*dv
        if not length2:
            continue
        gap = min(hypot(max(0., abs(i)-w), max(0., abs(j)-d))
                  for i, j in ((p, q), (p+du, q+dv)))
        # 保护带已在 plan.py 检核。若后续移动地块压轨，不能报正退距。
        if (min(p, p+du) <= w and max(p, p+du) >= -w and
                min(q, q+dv) <= d and max(q, q+dv) >= -d and
                abs(p*dv-q*du) <= w*abs(dv)+d*abs(du)):
            raise ValueError(f'住宅压轨 {(x, y)}')
        for i, j in ((-w, -d), (-w, d), (w, d), (w, -d)):
            t = ((i-p)*du+(j-q)*dv)/length2
            if 0 < t < 1:
                gap = min(gap, hypot(p+t*du-i, q+t*dv-j))
        # 外墙最近点可能是角点。独立投影屋心，避免整幅屏障向该角点偏移。
        t = min(1., max(0., -(p*du+q*dv)/length2))
        center = hypot(p+t*du, q+t*dv)
        best = min(best, gap)
        if center < center_best:
            center_best = bound = center
            sign = side
            along = s+step*t
            half = (abs(du)*w+abs(dv)*d)/length2**.5
    return dict(side=sign, distance_m=round(best, 4), center_m=round(center_best, 4),
                s_m=round(along, 4), half_span_m=round(half, 4), selected=best <= SETBACK)


def _supports(line, river):
    """只在原有连续边墙上落脚，留出站台及河道主跨两端的检修距离。"""
    banks = _interpolate(sorted((y, (a, b)) for a, y, b in river)) if river else None
    spans, gaps = [], []
    last = None
    for s, (x, y, _, _) in line.sections:
        reason = 'station' if -239 <= x <= EAST_END else None
        if banks:
            lo, hi = banks(y)
            # Both parapets continue across the viaduct. Stop at the last
            # complete section on land, allowing for the offset of the wall.
            if lo-2.5 <= x <= hi+2.5:
                reason = 'river'
        if reason:
            if last is None:
                gaps.append(dict(reason=reason, start_m=spans[-1][1] if spans else 0.,
                                 end_m=line.length))
        elif not spans or last:
            if last:
                gaps[-1]['end_m'] = s
            spans.append([s, s])
        else:
            spans[-1][1] = s
        last = reason
    return [(a+.25, b-.25) for a, b in spans if b-a >= 2*BAY+.5], gaps


def _station_screens(line, gaps, homes, intervals):
    """T1 南站台。只使用已核对的两段外缘和东端桥面，不能沿站台黄线延伸。"""
    gap = next((g for g in gaps if g['reason'] == 'station'), None)
    if not gap:
        return
    # 银溪站既有固定直线段，轴线如改道应重查楼梯、雨棚和桥面。
    s = gap['end_m']
    x, y = line.at(s)
    origin = s-x
    if (not EAST_END+1 < x < -100 or abs(y-247) > .001 or
            dist(line.at(origin-167), (-167, 247)) > .001):
        return
    near = [h['s_m']-origin for h in homes if h['selected'] and h['side'] == -1]

    def add(a, b, mount, offset, side=-1):
        intervals.append(dict(mount=mount, side=side, start_m=origin+a, end_m=origin+b,
                              length_m=b-a, bays=ceil((b-a)/BAY),
                              start_xy=(a, 247+side*offset), end_xy=(b, 247+side*offset)))

    # 既有挡风板背面。避开电梯及整段楼梯；东梯最上层平台止于 X=-125.495。
    # 末跨只在梯口以东布置，向东挑出 1.6 m，和站外屏纵向搭接 1.4 m。
    for a, b in ((-166.5, -143.5), (-121.5, EAST_END+1.6)):
        if any(a <= u <= b for u in near):
            add(a, b, 'platform', OUTER)

    # 站台外至第一个完整边墙断面之间仍有连续桥面。新短墙落到翼板上，
    # 和原轨旁屏共用一根立柱，不在站台端横设堵头或向街道下立柱。
    for side in (-1, 1):
        joint = next((i for i in intervals if i['mount'] == 'parapet' and
                      i['side'] == side and abs(i['start_m']-s-.25) < .001), None)
        if joint:
            joint['shared_start'] = True
            add(EAST_END+.2, x+.25, 'deck', WALL, side)


def _profile(line, seg):
    """每跨由相邻柱心和一个压顶标高确定。建模和网页共用同一条折线。"""
    n = seg['bays']
    step = seg['length_m']/n
    if seg['mount'] == 'platform':
        x, y = seg['start_xy']
        points = [(x+i*step, y) for i in range(n+1)]
    else:
        points = [line.wall(seg['start_m']+i*step, seg['side']) for i in range(n+1)]
    tops = [TOP]*n
    if seg['mount'] == 'parapet':
        for i in range(n):
            # Keep full height facing nearby apartments at the east bank.
            count = n-1-i if seg.get('shared_start') or seg.get('bank_start') else min(i, n-1-i)
            tops[i] = BASE+1.08+(TOP-BASE-1.08)*min(1., (count+.5)/4)
    seg.update(points=points, base=PLATFORM if seg['mount'] == 'platform' else BASE, tops=tops)


def _measure(plan, line):
    addresses = json.loads(Path(__file__).with_name('addresses.json').read_text(encoding='utf8'))
    indices = {i: code for code, i in addresses.items()}
    tracks = line.tracks()
    homes = []
    for i, lot in enumerate(plan['lots']):
        if lot['type'] in WEIGHTS:
            homes.append(dict(index=i, address=indices[i], weight=WEIGHTS[lot['type']],
                              **_home(lot, tracks)))

    supports, gaps = _supports(line, plan['river'])
    intervals = []
    for side in (-1, 1):
        requests = []
        for h in homes:
            if h['selected'] and h['side'] == side:
                s, reach = h['s_m'], h['half_span_m']+EXTEND
                requests.append((s-reach, s+reach))
        merged = []
        for a, b in sorted(requests):
            # Do not leave a short acoustic gap between overlapping neighbourhoods.
            if merged and a <= merged[-1][1]+8*BAY:
                merged[-1][1] = max(b, merged[-1][1])
            else:
                merged.append([a, b])
        for start, end in merged:
            for lo, hi in supports:
                a, b = max(start, lo), min(end, hi)
                if b-a < 2*BAY:
                    continue
                bank_start=any(g['reason']=='river' and abs(g['end_m']+.25-a)<.001 for g in gaps)
                intervals.append(dict(mount='parapet', side=side, bank_start=bank_start,
                                      start_m=a, end_m=b, length_m=b-a,
                                      bays=ceil((b-a)/BAY), start_xy=line.wall(a, side),
                                      end_xy=line.wall(b, side)))
    _station_screens(line, gaps, homes, intervals)
    intervals.sort(key=lambda seg: (seg['side'], seg['start_m']))
    for seg in intervals:
        _profile(line, seg)
    for h in homes:
        h['screen_mounts'] = [seg['mount'] for seg in intervals
                              if seg['side'] == h['side'] and seg['start_m'] <= h['s_m'] <= seg['end_m']]
        h['screen_at_projection'] = bool(h['screen_mounts'])
        if h['selected'] and not h['screen_at_projection']:
            h['gap'] = next((g['reason'] for g in gaps if g['start_m'] <= h['s_m'] <= g['end_m']),
                            'edge')
    near = [h for h in homes if h['selected']]
    sides = [dict(side=side, length_m=round(sum(seg['length_m'] for seg in intervals
                                                if seg['side'] == side), 4),
                  bays=sum(seg['bays'] for seg in intervals if seg['side'] == side))
             for side in (-1, 1)]
    return dict(lots=len(plan['lots']), households=sum(h['weight'] for h in homes),
                selected_households=sum(h['weight'] for h in near),
                screened_households=sum(h['weight'] for h in near if h['screen_at_projection']),
                setback_m=SETBACK, axis_m=round(line.length, 4), homes=homes,
                supports_m=supports, gaps=gaps, intervals=intervals, sides=sides,
                total_m=round(sum(seg['length_m'] for seg in intervals), 4))


def measure(plan):
    """逐户退距和分侧里程。gaps 为原边墙缺口，intervals 按支承区分，搭接分别计长。"""
    return _measure(plan, _Line(plan['rail']))


def web_screens(report):
    """从 measure 或 add_noise 的报告提取屏障。世界米坐标，每跨 tops 为绝对顶标高。"""
    return [dict(mount=seg['mount'], side=seg['side'], base=seg['base'],
                 points=[[round(x, 4), round(y, 4)] for x, y in seg['points']],
                 tops=[round(z, 4) for z in seg['tops']])
            for seg in report['intervals']]


def _seats(m, p, seg):
    """按真实支承面确定基座。站台末端外挑段用端板、变高托座承托。"""
    a, y = seg['start_xy']
    b = seg['end_xy'][0]
    if seg['mount'] == 'deck':
        # 原墙始于末柱以西 0.25 m。翼板宽至 4.68 m，短墙外皮在 4.665 m。
        left, right = a-.16, b-.25
        m.box((left+right)/2, y, (BASE+16.13)/2, right-left, .38, BASE-16.13,
              p['concrete'], 0.)
    if seg['mount'] == 'platform' and b > EAST_END:
        # 东端板贴站台竖面，所有托座均在站台面以下，避开板沿灯带。
        m.box(EAST_END+.04, y, 17.04, .08, .23, 1.20, p['dark'], 0.)
        for length, bottom, top in ((b+.10-EAST_END-.08, 17.39, PLATFORM),
                                    (1.05, 17.09, 17.39), (.53, 16.79, 17.09)):
            m.box(EAST_END+.08+length/2, y, (bottom+top)/2, length, .22, top-bottom,
                  p['alloy'], 0.)


def build_noise(m, p, points, river, plan):
    """向指定 Urban 写入实体构件。沿用铁路色板，glazing 可替换默认蓝色窗板。"""
    line = _Line(points)
    report = _measure(dict(lots=plan['lots'], river=river), line)
    for seg in report['intervals']:
        side, n = seg['side'], seg['bays']
        _seats(m, p, seg)
        platform = seg['mount'] == 'platform'
        feet, base, tops = seg['points'], seg['base'], seg['tops']
        for i, ((x, y), (u, v)) in enumerate(zip(feet, feet[1:])):
            angle = atan2(v-y, u-x)
            width = hypot(u-x, v-y)-.14
            top = tops[i]
            sill = min(18.54 if platform else 18.40, top-.45)

            def panel(z0, z1, depth, material, offset=0.):
                m.box((x+u)/2-side*sin(angle)*offset, (y+v)/2+side*cos(angle)*offset,
                      (z0+z1)/2, width, depth, z1-z0, p[material], angle)

            # 向轨侧深色吸声盒，外侧搪瓷背板，水平折边与顶部防雨压条。
            panel(base, base+.10, .19, 'dark')
            panel(base+.10, sill-.08, .122, 'dark', -.014)
            panel(base+.10, sill-.08, .028, 'roof', .061)
            for f in (.33, .67):
                z = base+.10+f*(sill-.08-base-.10)
                panel(z, z+.035, .17, 'alloy')
            panel(sill-.08, sill, .18, 'teal')
            if 'glazing' in p:
                # 与街面玻璃一致，双面单片嵌在框内。避免从斜角看穿两个
                # Fresnel 界面时，背面发生全反射，挡住列车。
                tx, ty = cos(angle)*.07, sin(angle)*.07
                pane = [(x+tx, y+ty, sill), (u-tx, v-ty, sill),
                        (u-tx, v-ty, top-.075), (x+tx, y+ty, top-.075)]
                m.face(pane[::-side], p['glazing'])
            else:
                panel(sill, top-.075, .032, 'glass')
            panel(top-.075, top, .20, 'alloy')
        for i, (x, y) in enumerate(feet):
            if i == n and seg['mount'] == 'deck':
                continue  # 末柱由相接的原边墙段生成
            a, b = feet[max(0, i-1)], feet[min(n, i+1)]
            angle = atan2(b[1]-a[1], b[0]-a[0])
            top = max(tops[max(0, i-1):i+1])
            w, d = (.20, .21) if platform else (.30, .34)
            m.box(x, y, base+.04, w, d, .08, p['alloy'], angle)
            m.box(x, y, (base+.08+top)/2, .14, .18 if platform else .22,
                  top-base-.08, p['dark'], angle)
    return report


def add_noise(plan):
    """同铁路集合前缀供 UE5 和 WebGL 选取。透明网格须避开 City 的不透明合批。"""
    from quayside import glazing
    from railway import Urban, _paint

    mesh = Urban('Silver Creek | Regional rail • Screens')
    mesh.name = 'Trackside | Noise screens'
    pane = glazing()
    pane['finish'] = 'glazing'
    report = build_noise(mesh, dict(_paint(), glazing=pane), plan['rail'], plan['river'], plan)
    mesh.finish()
    return report
