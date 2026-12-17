"""只读验收精细版地面。python -B live/riverfront/approaches/test_mouths.py [生成目录]"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT/'tmp/live'
sys.path[:0] = [str(ROOT/'tmp/live-py'), str(ROOT/'live')]
import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box

import plan


class Mouths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((DATA/'plan.json').read_bytes())
        cls.ground = json.loads((DATA/'ground.json').read_bytes())
        cls.layout = cls.data['riverfront']['approaches']
        if cls.layout != plan.approaches:
            raise ValueError('plan.json 与当前引道布局不一致，请先重新生成平面和地面')

    def test_mesh(self):
        for layer in ('asphalt', 'kerb', 'pavement', 'plaza', 'yard', 'promenade'):
            for digits in (4, 3):  # 地面 JSON 与网页毫米网格
                with self.subTest(layer=layer, digits=digits):
                    faces = np.round(self.ground[layer], digits)
                    a, b, c = faces.transpose(1, 0, 2)
                    u, v = b-a, c-a
                    self.assertTrue(np.all(u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0] > 0))
                    self.assertTrue(sh.coverage_is_valid(sh.polygons(faces)))

    def test_connections(self):
        codes = {'T2W', 'T2E', 'T5W', 'T5E'}
        self.assertEqual(set(self.layout['arms']), codes)
        self.assertEqual(set(self.layout['turns']), codes)
        roads = {r['name']: r for r in self.data['roads']}
        for digits in (4, 3):
            def surface(name):
                return sh.coverage_union_all(sh.polygons(np.round(self.ground[name], digits)))
            road = surface('asphalt')
            barriers = [surface(k) for k in ('pavement', 'kerb', 'plaza', 'yard', 'promenade')]
            barriers += [sh.multilinestrings([LineString(np.round(r, digits)) for r in self.ground[k]])
                         for k in ('side', 'edge')]
            for code, arm in self.layout['arms'].items():
                line = arm['line']
                flat = [v for v in line if v[0] >= line[-1][0]-12]
                throat = LineString([v[1:3] for v in flat]).buffer(6, cap_style='flat')
                with self.subTest(code=code, digits=digits):
                    self.assertTrue(all(abs(v[3]-.07) < .001 for v in flat))
                    self.assertTrue(road.covers(throat))
                    self.assertTrue(all(throat.disjoint(g) for g in barriers))
                turns = self.layout['turns'][code]
                self.assertEqual(set(turns), {'inLeft', 'inRight', 'outLeft', 'outRight'})
                for name, turn in turns.items():
                    with self.subTest(code=code, turn=name, digits=digits):
                        self.assertEqual(turn['receiver'], arm['road'])
                        street = roads[arm['road']]
                        path = LineString(turn['xy'])
                        start, end = path.coords[0], path.coords[-1]
                        if name.startswith('in'):
                            start, end = end, start
                        self.assertTrue(throat.buffer(1).contains(Point(start)))
                        self.assertLess(Point(end).distance(LineString(street['points']))+1.42, street['w']/2)
                        self.assertTrue(road.covers(path.buffer(1.42)))
                        self.assertGreater(min(path.distance(g) for g in barriers), 1.42)

    def test_land_use(self):
        rf = self.data['riverfront']
        e3 = rf['nuclear']
        restricted = [plan.station, plan.riverSpace, plan.banksTrail, *plan.parks,
                      LineString(self.data['walkEnds']).buffer(6),
                      LineString(self.layout['walk751']).buffer(1.2),
                      LineString([plan.pos(e3, v=-e3['d']/2), e3['entrance']]).buffer(e3['driveWidth']/2),
                      *(Polygon(f['points']) for f in rf['farms'])]
        restricted.extend(plan.obb(*(l[k] for k in 'xyawd')) for l in [*self.data['lots'], e3])
        road = sh.coverage_union_all(sh.polygons(self.ground['asphalt']))
        # 东岸路本来下穿铁路。预留带内只允许现状路面及其 35 mm 简化公差。
        rail = plan.railLine.buffer(8.8).difference(plan.roadbed.buffer(.035))
        for code, arm in self.layout['arms'].items():
            local = road.intersection(Point(arm['line'][-1][1:3]).buffer(20))
            self.assertEqual(local.geom_type, 'Polygon', code)
            self.assertTrue(box(-730.8, -466.2, 730.8, 559.8).contains(local), code)
            self.assertTrue(local.disjoint(rail), code)
            self.assertGreater(min(local.distance(g) for g in restricted), 0, code)


if __name__ == '__main__':
    if len(sys.argv) > 1 and not sys.argv[1].startswith('-'):
        DATA = Path(sys.argv.pop(1))
    unittest.main()
