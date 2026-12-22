"""从仓库根目录执行 python -B -m unittest live.riverfront.test_noise。"""
import json
from math import dist, pi
from pathlib import Path
import unittest

from live.riverfront import noise


class Screens(unittest.TestCase):
    def test_rotated_wall_and_side(self):
        tracks = noise._Line([(0, 0), (200, 0)]).tracks()
        house = dict(x=70, y=110, w=18, d=8, a=0)
        far = noise._home(house, tracks)
        self.assertEqual((far['side'], far['distance_m'], far['selected']), (1, 103.9, False))
        near = noise._home(dict(house, a=pi/2, y=-110), tracks)
        self.assertEqual((near['side'], near['distance_m'], near['selected']), (-1, 98.9, True))
        self.assertEqual((near['s_m'], near['half_span_m']), (70., 4.))
        with self.assertRaisesRegex(ValueError, '压轨'):
            noise._home(dict(house, y=2), tracks)

    def test_plan_and_geometry(self):
        src = Path(__file__).resolve().parents[2]/'tmp/live/plan.json'
        if not src.exists():
            self.skipTest('先生成精细版 plan.json')
        plan = json.loads(src.read_bytes())
        report = noise.measure(plan)
        json.dumps(report, allow_nan=False)
        self.assertEqual((report['lots'], report['households']), (926, 600))
        self.assertEqual(len({h['address'] for h in report['homes']}), 306)
        self.assertEqual({i['side'] for i in report['intervals']}, {-1, 1})
        for i in report['intervals']:
            if i['mount'] != 'parapet':
                continue
            self.assertTrue(any(a <= i['start_m'] < i['end_m'] <= b
                                for a, b in report['supports_m']))
            for gap in report['gaps']:
                self.assertTrue(i['end_m'] <= gap['start_m'] or gap['end_m'] <= i['start_m'])

        boxes, panes = [], []

        class Mesh:
            def box(self, *args):
                boxes.append(args)

            def face(self, points, material):
                panes.append((points, material))

        palette = {k: k for k in ('dark', 'teal', 'roof', 'alloy', 'glazing', 'concrete')}
        built = noise.build_noise(Mesh(), palette, plan['rail'], plan['river'], plan)
        self.assertEqual(built, report)
        self.assertEqual(len(panes), sum(i['bays'] for i in report['intervals']))
        self.assertTrue(all(len(v) == 4 and m == 'glazing' for v, m in panes))
        self.assertAlmostEqual(min(z-h/2 for _, _, z, _, _, h, *_ in boxes), 16.13)
        self.assertLess(max(z+h/2 for _, _, z, _, _, h, *_ in boxes), 21.61)
        feet = [b for b in boxes if b[3:5] in ((.30, .34), (.20, .21))]
        self.assertEqual(len(feet), len(panes)+sum(i['mount'] != 'deck' for i in report['intervals']))
        self.assertEqual(len({b[:2] for b in feet}), len(feet))
        for _, _, z, w, _, h, *_ in feet:
            self.assertAlmostEqual(z-h/2, 17.64 if w == .20 else 16.94)

        web = noise.web_screens(json.loads(json.dumps(report)))
        self.assertEqual(web, noise.web_screens(built))
        posts = {(round(x, 4), round(y, 4)): round(z-h/2, 4) for x, y, z, _, _, h, *_ in feet}
        windows = iter(panes)
        for seg in web:
            self.assertEqual(set(seg), {'mount', 'side', 'points', 'base', 'tops'})
            self.assertEqual(len(seg['points']), len(seg['tops'])+1)
            for pt in seg['points']:
                self.assertEqual(posts[tuple(pt)], seg['base'])
            for a, b, top in zip(seg['points'], seg['points'][1:], seg['tops']):
                glass, _ = next(windows)
                self.assertAlmostEqual(max(v[2] for v in glass)+.075, top, places=4)
                # 每端预留半根 140 mm 立柱。两侧窗板绕序相反。
                for pt in (a, b):
                    self.assertAlmostEqual(min(dist(pt, v[:2]) for v in glass), .07, delta=.00008)
        self.assertIsNone(next(windows, None))

        # 两栋均保持原筛选值，屋心垂线必须切到真实窗板。
        for name, distance, y in (('D143', 70.5479, 237.92), ('D015', 68.1901, 242.525)):
            home = next(h for h in report['homes'] if h['address'] == name)
            self.assertEqual(home['distance_m'], distance)
            self.assertTrue(home['selected'] and home['screen_at_projection'])
            self.assertEqual(home['screen_mounts'], ['platform' if name == 'D143' else 'deck'])
            x = plan['lots'][home['index']]['x']
            self.assertTrue(any(v[0][0] < x < v[1][0] and abs(v[0][1]-y) < 1e-6
                                for v, _ in panes))

        # 站台南缘不得侵入原挡风板内侧、东梯落地平台、黄线或端部通道。
        for x, y, z, w, d, h, _, angle in boxes:
            if x < -111 and y < 247:
                self.assertAlmostEqual(angle, 0.)
                self.assertGreater(y-d/2, 237.8)
                self.assertLess(y+d/2, 247-8.9495)
                self.assertGreaterEqual(z-h/2, 17.64-1e-6)
                self.assertLess(z+h/2, 20.25)
                self.assertTrue(x-w/2 > -125.495 or x+w/2 < -131.75)
        curbs = [b for b in boxes if b[6] == 'concrete']
        self.assertEqual(sorted(round(b[1]-247,3) for b in curbs), [-4.475, 4.475])
        for curb in curbs:
            self.assertGreater(curb[0]-curb[3]/2, -111)
            self.assertAlmostEqual(curb[2]+curb[5]/2, 16.94)
            self.assertLess(abs(curb[1]-247)+curb[4]/2, 4.68)
        # A04 upper windows have a diagonal view past the west tip of the
        # old panel. Keep the end on the viaduct's landward parapet.
        east = next(i for i in report['intervals'] if i.get('bank_start') and i['side']==-1)
        self.assertGreater(east['start_xy'][0],128)
        self.assertLess(east['start_xy'][0],132.8)
        self.assertGreater(east['end_xy'][0],300)
        self.assertGreater(east['tops'][0],18.433)

    def test_no_screen_in_station_exits(self):
        line = noise._Line([(-300, 247), (50, 247)])
        _, gaps = noise._supports(line, [])
        intervals = []
        houses = [dict(selected=True, side=-1, s_m=x+300) for x in (-175, -128)]
        noise._station_screens(line, gaps, houses, intervals)
        self.assertEqual(intervals, [])
        houses.append(dict(selected=True, side=-1, s_m=147))
        noise._station_screens(line, gaps, houses, intervals)
        self.assertEqual(len(intervals), 1)
        self.assertEqual(intervals[0]['mount'], 'platform')
        self.assertGreater(intervals[0]['start_xy'][0], -171.45)
        self.assertLess(intervals[0]['end_xy'][0], -131.75)
