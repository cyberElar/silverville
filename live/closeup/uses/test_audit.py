"""Exercise the failure paths without altering any source, asset or output file."""
import io
from contextlib import redirect_stdout
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import rebuild
from geometry import Batch, encode
import numpy as np


class AuditTests(unittest.TestCase):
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
