"""Exercise the failure paths without altering any source, asset or output file."""
from collections import Counter
import io
import json
import subprocess
from contextlib import redirect_stdout
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import rebuild
from geometry import Batch, encode
import numpy as np


class AuditTests(unittest.TestCase):
    def test_industry_without_biogas(self):
        rebuild.checked_sources(rebuild.ROOT)
        cmd = ['node', str(rebuild.HERE/'civic.mjs')]
        original = json.loads(subprocess.check_output(cmd + ['--industry'], cwd=rebuild.ROOT))['industry']
        current = json.loads(subprocess.check_output(cmd, cwd=rebuild.ROOT))['industry']
        keep = np.asarray(original['sites']) != 'retired'
        self.assertEqual((len(keep), int(keep.sum())), (4448, 2852))
        for key in ('points', 'sites'):
            self.assertEqual(current[key], [x for x, good in zip(original[key], keep) if good])
        self.assertEqual(set(current['sites']), {None, 'B3', 'E4'})

    def test_station_local_frame_and_protected_faces(self):
        # Rotate 90° so either a sign error or a stale industry transform fails.
        site = dict(id='E3', x=123., y=-423., a=np.pi/2, w=30, d=43, h=15)
        vertices, faces, paints = rebuild.nuclear.shell()
        x,y,z = np.asarray(vertices).T
        np.testing.assert_allclose(np.ptp(vertices, axis=0), [30,43,15])
        web = np.column_stack((site['x']-y, z+rebuild.nuclear.BASE, -site['y']-x))
        materials = dict(plaza=3, ivory=7, blue=12, gold=12, pane=22)
        batch = Batch(rebuild.nuclear.NAME, np.rint(web*1000).astype(np.int32),
                      np.zeros((len(vertices),4)), np.asarray(faces),
                      np.array([materials[k] for k in paints]))
        codes = {'E3':0}
        labels = rebuild.station(batch, site, codes)
        np.testing.assert_array_equal(labels == 0, np.isin(batch.finish, [7,12]))
        runs = encode(batch, labels, ['E3'])['runs']
        self.assertEqual({tag for _,_,tag in runs}, {'E3'})
        self.assertEqual((len(labels), sum(n for _,n,_ in runs)), (1412, 1376))
        with self.assertRaisesRegex(ValueError, 'position changed'):
            rebuild.station(batch, dict(site, x=site['x']+.01), codes)
        batch.finish[0] = 7
        with self.assertRaisesRegex(ValueError, 'finish'):
            rebuild.station(batch, site, codes)

    def test_riverfront_layout(self):
        sources = rebuild.checked_sources(rebuild.ROOT)
        assets = rebuild.inputs(rebuild.ROOT)
        rebuild.check_hashes(assets)
        model = json.loads(assets['routes'])
        rebuild.check_layout(model, sources)
        plant = model['riverfront']['nuclear']
        angle = plant['a']
        plant['a'] = model['lots'][7]['a']
        with self.assertRaisesRegex(ValueError, 'riverfront sites'):
            rebuild.check_layout(model, sources)
        plant['a'] = angle
        source = next(s for s in model['study']['grid']['sources'] if s['id'] == 'E3')
        source['y'] = model['lots'][7]['y']
        with self.assertRaisesRegex(ValueError, 'E3: grid source'):
            rebuild.check_layout(model, sources)
        source['y'] = round(plant['y'], 3)
        marker = next(s for s in model['study']['sites'] if s['id'] == 'E3')
        current = marker['y']
        marker['y'] = model['lots'][7]['y']
        with self.assertRaisesRegex(ValueError, 'E3: study marker'):
            rebuild.check_layout(model, sources)
        marker['y'] = current
        # Same type and totals, but an outline would appear at the wrong address.
        homes = model['study']['homes']
        a, b = [h for h in homes if h['id'] in ('D001', 'D002')]
        a['index'], b['index'] = b['index'], a['index']
        with self.assertRaisesRegex(ValueError, 'address mismatch'):
            rebuild.check_layout(model, sources)
        a['index'], b['index'] = b['index'], a['index']
        a['units'], b['units'] = 0, 2
        with self.assertRaisesRegex(ValueError, 'unit count'):
            rebuild.check_layout(model, sources)
        a['units'], b['units'] = 1, 1
        model['lots'][a['index']]['x'] += .001
        with self.assertRaisesRegex(ValueError, 'frontage mismatch'):
            rebuild.check_layout(model, sources)

    def test_grounded_approaches_and_relocated_lots(self):
        sources = rebuild.checked_sources(rebuild.ROOT)
        assets = rebuild.inputs(rebuild.ROOT)
        rebuild.check_hashes(assets)
        model = json.loads(assets['routes'])
        arms = model['riverfront']['approaches']['arms']
        self.assertEqual({k: v['road'] for k,v in arms.items()}, {
            'T2W': 'market street', 'T2E': 'east bank', 'T5W': 'market street', 'T5E': 'university street',
        })
        for code, arm in arms.items():
            self.assertEqual((arm['line'][0][3], arm['line'][-1][3]), (7.03, .07), code)
        removed = arms.pop('T5W')
        with self.assertRaisesRegex(ValueError, 'riverfront sites'):
            rebuild.check_layout(model, sources)
        arms['T5W'] = removed
        lane = model['roads'][23]['points']
        point = lane.pop()
        with self.assertRaisesRegex(ValueError, 'lane 23'):
            rebuild.check_layout(model, sources)
        lane.append(point)
        for i in (351, 390, 392, 437, 518, 571, 702, 816, 526, 589, 653, 746,
                  19, 116, 117, 118, 175, 194, 195, 212, 226, 244, 251, 253, 272, 274, 281, 285, 287, 292, 320, 474, 547, 578, 591, 672, 719):
            with self.subTest(lot=i):
                lot = model['lots'][i]
                x = lot['x']
                lot['x'] += .001
                with self.assertRaisesRegex(ValueError, f'frontage mismatch at lot {i}'):
                    rebuild.check_layout(model, sources)
                lot['x'] = x
        rebuild.check_layout(model, sources)

    def test_repeated_frontage_and_duplicate_vehicle(self):
        sources = rebuild.checked_sources(rebuild.ROOT)
        assets = rebuild.inputs(rebuild.ROOT)
        rebuild.check_hashes(assets)
        model = json.loads(assets['routes'])
        key = 'live/riverfront/frontages.json'
        rows = json.loads(sources[key])
        rows[-1] = rows[0]
        with self.assertRaisesRegex(ValueError, '421 distinct'):
            rebuild.check_layout(model, {**sources, key: json.dumps(rows)})
        model['motion']['actors'].append({'kind': 'road'})
        with self.assertRaisesRegex(ValueError, 'actor counts'):
            rebuild.check_layout(model, sources)

    def test_screen_halves_and_bridge(self):
        sources = rebuild.checked_sources(rebuild.ROOT)
        assets = rebuild.inputs(rebuild.ROOT)
        rebuild.check_hashes(assets)
        model = json.loads(assets['routes'])
        model['railScreens'][0]['tops'][0] += .1
        with self.assertRaisesRegex(ValueError, 'noise screens'):
            rebuild.check_layout(model, sources)
        groups = rebuild.baseline.PROTECTED.copy()
        self.assertTrue(any(k.startswith('Silverville | Silver Creek crossings') for k in groups))
        self.assertIn('Trackside | Noise screens/opaque', groups)
        del groups['Trackside | Noise screens/glass']
        with self.assertRaisesRegex(ValueError, 'geometry mismatch'):
            for _ in rebuild.batches(assets['district'], groups):
                pass

    def test_riverfront_roofs(self):
        sources = rebuild.checked_sources(rebuild.ROOT)
        assets = rebuild.inputs(rebuild.ROOT)
        rebuild.check_hashes(assets)
        model = json.loads(assets['routes'])
        homes = {h['index'] for h in model['study']['homes']}
        _, (_, expected) = rebuild.replay(sources, model, homes)
        # classify() separately matches exported faces to this replay, lot by lot.
        roofs = Counter((model['lots'][i]['type'], int(expected[i])) for i in homes)
        self.assertEqual(roofs, {
            ('detached', 12): 74, ('detached', 24): 87, ('detached', 26): 39,
            ('row', 24): 67, ('row', 26): 33, ('apartment', 38): 6,
        })

    def test_source_change_stops_before_geometry(self):
        original = Path.read_text

        def shifted(path, **kwargs):
            text = original(path, **kwargs)
            return '\n' + text if path.name == 'civic.js' else text

        with patch.object(Path, 'read_text', shifted), patch.object(rebuild, 'inputs') as read:
            with self.assertRaisesRegex(ValueError, 'line selectors'):
                rebuild.build()
            read.assert_not_called()

    def test_asset_change_cannot_replace_output(self):
        with patch.object(sys, 'argv', ['rebuild.py']), redirect_stdout(io.StringIO()), \
                patch.object(rebuild, 'inputs', return_value={'district': b'changed'}), \
                patch.object(rebuild, 'write_table') as write:
            with self.assertRaisesRegex(ValueError, 'Unreviewed asset'):
                rebuild.main()
            write.assert_not_called()

    def test_output_change_cannot_replace_output(self):
        with patch.object(sys, 'argv', ['rebuild.py']), redirect_stdout(io.StringIO()), \
                patch.object(rebuild.baseline, 'OUTPUT', 'changed'), \
                patch.object(rebuild, 'write_table') as write:
            with self.assertRaisesRegex(ValueError, 'Output changed'):
                rebuild.main()
            write.assert_not_called()

    def test_protected_faces(self):
        batch = Batch('test', np.zeros((4,3)), np.zeros((4,4)),
                      np.array([[0,1,2],[0,2,3]]), np.array([7,7]))
        with self.assertRaisesRegex(ValueError, 'Shared vertex'):
            encode(batch, np.array([0,-1]), ['C1'])
        batch.finish[0] = 1
        with self.assertRaisesRegex(ValueError, 'Ground'):
            encode(batch, np.array([0,0]), ['C1'])
        batch.finish[:] = 19
        with self.assertRaisesRegex(ValueError, 'Grass'):
            encode(batch, np.array([0,0]), ['E3'])
        batch.finish[:] = 22
        with self.assertRaisesRegex(ValueError, 'glazing'):
            encode(batch, np.array([0,0]), ['A06'])

    def test_default_destination_and_check_mode(self):
        with patch.object(rebuild, 'build', return_value=b'test'), redirect_stdout(io.StringIO()), \
                patch.object(rebuild, 'write_table') as write:
            with patch.object(sys, 'argv', ['rebuild.py','--check']):
                rebuild.main()
            write.assert_not_called()
            with patch.object(sys, 'argv', ['rebuild.py']):
                rebuild.main()
            write.assert_called_once_with(rebuild.ROOT/'tmp/live/closeup/face-runs.json', b'test')

    def test_atomic_write_failure(self):
        destination = rebuild.OUTPUT
        with patch.object(Path, 'mkdir'), patch.object(rebuild, 'NamedTemporaryFile') as temp, \
                patch.object(Path, 'replace') as replace, patch.object(Path, 'unlink') as unlink:
            temp.return_value.name = 'mock-temp'
            temp.return_value.write.side_effect = OSError('disk full')
            with self.assertRaisesRegex(OSError, 'disk full'):
                rebuild.write_table(destination, b'new table')
            replace.assert_not_called()
            unlink.assert_called_once_with(missing_ok=True)


if __name__ == '__main__':
    unittest.main()
