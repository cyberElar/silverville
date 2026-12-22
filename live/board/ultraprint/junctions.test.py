"""Geometry checks for the ground artwork, without rendering or exporting."""
import math
import unittest

import shapely as sh
from shapely import Point, Polygon

from junctions import SNAP, STOP, plan
from landscape import BUILDINGS, CARS, FRAME, PATHS, PAVEMENT, RAIL, WATER
from layout import ARMS, points


class GroundJunctions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = plan(PATHS)
        cls.nodes = cls.result['nodes']
        cls.arms = [a for n in cls.nodes for a in n['arms']]

    def test_topology(self):
        result = self.result
        self.assertEqual(plan(reversed(PATHS))['nodes'], self.nodes)
        self.assertTrue(result['mask'].is_valid)
        self.assertEqual(result['stats']['exact'], 88)
        self.assertEqual(result['stats']['snapped'], 38)
        self.assertEqual({i for n in self.nodes for i in n['roads']}, {p[3] for p in PATHS})
        # Independently verify all uncropped road ends, including near misses.
        for line, _, _, road in PATHS:
            points_on_road = [Point(p) for n in self.nodes if road in n['roads'] for p in n['points']]
            for xy in (line.coords[0], line.coords[-1]):
                end = Point(xy)
                if end.distance(FRAME.boundary) > SNAP:
                    self.assertLess(min(end.distance(p) for p in points_on_road), SNAP)
        reached = {0}
        while True:
            before = len(reached)
            for link in result['links']:
                self.assertGreater(link['free_mm'], 0)
                pair = {link['source'], link['target']}
                if reached.intersection(pair):
                    reached.update(pair)
            if len(reached) == before:
                break
        self.assertEqual(len(reached), len(self.nodes))

    def test_bridge_levels(self):
        lower = {n['lower']:n for n in self.nodes if n.get('lower')}
        ramps = {code:n for n in self.nodes for code in n['ramps']}
        self.assertEqual(set(ARMS), set(lower))
        self.assertEqual(set(ARMS), set(ramps))
        for code, host in {'T2W':4, 'T2E':1, 'T5W':4, 'T5E':5}.items():
            landing, bank = ramps[code], lower[code]
            self.assertEqual(landing['roads'], [host])
            self.assertEqual((landing['x'], landing['y']), points(ARMS[code]['sections'])[-1])
            self.assertEqual(bank['roads'], [int(code.endswith('E')), 2 if code[:2]=='T2' else 3])
            self.assertEqual(len(bank['arms']), 4)
            self.assertEqual(len(landing['arms']), 2)

    def test_priority_and_spacing(self):
        station = {tuple(n['roads']): n for n in self.nodes}
        self.assertEqual(station[4,15]['primary'], 4)
        self.assertEqual(station[2,18]['primary'], 2)
        self.assertEqual({a['control'] for a in station[2,4,18]['arms']}, {'signal'})
        self.assertFalse(any(n['unmarked']for n in self.nodes))
        self.assertEqual(self.result['stats']['crossings'],343)
        for a in self.arms:
            self.assertAlmostEqual(math.hypot(a['dx'], a['dy']), 1)
            self.assertAlmostEqual(a['stop_x'], a['x'] + STOP*a['dx'])
            self.assertAlmostEqual(a['stop_y'], a['y'] + STOP*a['dy'])
            if a['shared']:
                mate, = [b for b in self.nodes[a['neighbour']]['arms']
                         if b['road'] == a['road'] and math.hypot(a['x']-b['x'],a['y']-b['y']) < .01]
                self.assertNotEqual(a['crossing'], mate['crossing'])

    def test_paint(self):
        # Conservative rectangular envelopes for landscape.paint_arm,
        # including the outside signal heads and the short centre lead-ins.
        marks = []
        for a in self.arms:
            w, x, y, dx, dy = (a[k] for k in ('w','x','y','dx','dy'))
            def rect(l,t,r,b):
                return Polygon([(x+dx*u-dy*v,y+dy*u+dx*v) for u,v in [(l,t),(r,t),(r,b),(l,b)]])
            regions = []
            if a['crossing']:
                regions.append(rect(-.65,-w/2+.18,.65,w/2-.18))
            if a['control'] != 'through':
                regions.extend([rect(.91,-w/2+.18,1.27,.02),rect(1.01,-.06,1.69,.1)])
            if a['control'] == 'signal':
                regions.append(rect(-.63,-w/2-.54,.63,-w/2-.06))
            if regions:
                marks.append(sh.union_all(regions))
        tree = sh.STRtree(marks)
        self.assertEqual(len(tree.query(marks, predicate='intersects')[0]), len(marks))
        paint = sh.union_all(marks)
        self.assertTrue(FRAME.contains(paint))
        self.assertTrue(PAVEMENT.covers(paint))
        from elevated import contact_shapes
        self.assertTrue(paint.disjoint(sh.union_all([BUILDINGS, WATER, *contact_shapes().values()])))
        self.assertTrue(self.result['mask'].covers(paint.intersection(CARS)))


if __name__ == '__main__':
    unittest.main()
