"""Optional T6 paper strips. Coordinates are on the 760 × 570 mm phase 1 map."""
from pathlib import Path
from shapely import LineString, box

INK_SCREEN = '#534780'
FOOT_COLOR = '#DAD6EB'


def layout(plan):
    track = next(z for z in plan.ZONES if z['id'] == 'T6')
    axis = LineString(track['lines'][0])
    rail = next(b for b in plan.BRIDGES if b['id'] == 'T6')
    assert list(axis.coords) == [(0, rail['y']), (plan.W, rail['y'])]
    bed = axis.buffer(rail['d']/2)
    # The gap between the south edge of the ballast and T1 is the whole
    # platform allowance. Keep it clear even of the folded paper feet.
    west, north, east, _ = plan.FOOT['T1'].bounds
    platform = box(west, bed.bounds[3], east, north)
    assert north - bed.bounds[3] > 3.8
    # 30 mm is a drawing selection distance, not an acoustic prediction.
    near = {i: q for i, q in plan.FOOT.items()
            if plan.PARTS[i].get('units') and q.distance(axis) <= 30}
    # Round lengths to 5 mm. Split at road crossings and omit the mall,
    # power plant, station frontage and removable span over the river.
    runs = [('W1', 211, 236, 130), ('W2', 308, 333, 130), ('W3', 306, 331, 142),
            ('E1', 439, 544, 142), ('E2', 562, 607, 142)]
    screens = []
    for tag, left, right, y in runs:
        sign = -1 if y < rail['y'] else 1
        foot = 2
        site = box(left, min(y, y+sign*foot), right, max(y, y+sign*foot))
        assert any(panel.contains(site) for panel in plan.PANELS)
        assert all(site.distance(q) > 1 for q in
                   (platform, bed, plan.ROAD, plan.DECKS, plan.WATER, *plan.FOOT.values())), tag
        assert all(site.distance(LineString(t)) > 2 for t in plan.TRAILS)
        homes = sorted(i for i, q in near.items()
                       if left <= q.centroid.x <= right and sign*(q.centroid.y-y) > 0)
        assert homes, tag
        screens.append(dict(id='Q'+tag, x1=left, x2=right, y=y, length=right-left,
                            side='N' if sign < 0 else 'S', h=3, foot=foot, thickness=.25,
                            homes=homes))
    assert sorted(i for s in screens for i in s['homes']) == sorted(near)
    return screens


def mark(p, x, y, length):
    """Thin continuous line with printed panel joints, never separate posts."""
    p.rect(x, y-.84, length, 1.68, '#FFFEF8')
    p.rect(x, y-.59, length, 1.18, INK_SCREEN)
    for dx in range(5, length, 5):
        p.rect(x+dx-.16, y-.42, .32, .84, FOOT_COLOR)


def generate(path=None):
    """One optional full-size A4 sheet, independent of the main parts list."""
    import plan
    from drawing import Book, INK, MUTE, WHITE, TEAL
    screens = plan.DATA['noiseScreens']
    target = Path(path) if path is not None else plan.OUT/'pdf'/'Silverville-NoiseScreen.pdf'
    target.parent.mkdir(parents=True, exist_ok=True)
    p = Book(target, 'Silverville 1∶1200 T6 住宅侧声屏障')
    p.head('T6 城铁   /   住宅侧声屏障',
           '底图上的紫线已表示声屏障。想做立体效果时，用这张纸剪五条，沿虚线各折一次。',
           'RAIL', '1∶1200   /   原大单面   ·   单位 mm')
    p.section(48, '对照底图找紫线', '整图左上角为原点，X 向右，Y 向下')
    rows = []
    for s in screens:
        side = ('西板' if s['x1'] < plan.SEAM else '东板') + (' · 轨北' if s['side']=='N' else ' · 轨南')
        homes = '、'.join(s['homes'])
        rows.append([s['id'], side, f"{s['x1']} – {s['x2']}", s['y'], f"{s['length']} × {s['h']+s['foot']}", homes])
    p.table(53, [16, 28, 25, 14, 24, 79], ['段号', '位置', 'X 起止', 'Y', '展开尺寸', '附近住宅或联排段'], rows, fs=3)
    p.section(119, '沿黑框裁剪', '深紫面高 3 mm   /   浅紫粘脚宽 2 mm')
    for j, s in enumerate(screens):
        x, y = 39, 128+14*j
        w, h, foot = s['length'], s['h'], s['foot']
        p.text(12, y+3.7, s['id'], 3.6, 'num', INK_SCREEN)
        p.rect(x, y, w, h, INK_SCREEN)
        for dx in range(5, w, 5):
            p.rect(x+dx-.12, y+.25, .24, h-.5, FOOT_COLOR)
        p.rect(x, y+h, w, foot, FOOT_COLOR)
        p.line([(x, y+h), (x+w, y+h)], WHITE, .45)
        p.line([(x, y+h), (x+w, y+h)], INK, .21, [1.6, 1])
        p.rect(x, y, w, h+foot, None, INK, .17)
        p.text(x+w+5, y+3.7, f'{w} × {h+foot} mm', 3.05, 'num', MUTE)
    p.section(202, '沿长虚线折成直角，粘脚朝住宅', '断面示意   /   放大')
    p.rect(15, 233, 180, 1, '#C7C7BD')
    p.rect(73, 230, 64, 3, '#8B9293')
    for x in (88, 122):
        p.rect(x-2, 228, 4, 2, INK)
    p.text(105, 220, 'T6 轨道净空', 3.45, 'bold', INK, 'center')
    for x, sign, label in [(59, -1, '北侧住宅'), (151, 1, '南侧住宅')]:
        p.rect(x-1, 212, 2, 21, INK_SCREEN)
        p.rect(x if sign>0 else x-14, 231.6, 14, 1.4, FOOT_COLOR, INK_SCREEN, .16)
        p.text(x+sign*25, 221, label, 3.3, 'bold', TEAL, 'center')
        p.text(x+sign*10, 229, '粘脚', 2.8, 'cn', MUTE, 'center')
    p.text(105, 242, '只在有紫线的一侧贴。浅色短竖线是印刷分格，无需剪开。', 3.25, 'cn', INK, 'center')
    p.note(250, '先试摆，再点胶',
           '深紫面朝轨道，浅紫面朝下点胶，折边对准紫线。留空 T1 站台、道口和桥面，拆板时纸条留在各自岸上。也可直接描线，五段均不计入 267 件主体。', height=23)
    p.foot('按实际大小 100% 打印，先量 50 mm 校准尺。普通纸即可。', True)
    assert p.c.getPageNumber() == 2
    p.c.save()
    return 1


if __name__ == '__main__':
    print('NoiseScreen A4', generate())
