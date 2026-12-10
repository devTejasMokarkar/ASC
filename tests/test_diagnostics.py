import subprocess
import unittest
from unittest.mock import patch
from asc.backend import Settings
from asc.diagnostics import check_system


class DiagnosticTests(unittest.TestCase):
    def test_missing_engine_is_actionable_and_media_is_unknown(self):
        with patch('asc.backend.shutil.which', return_value=None):
            checks = check_system(Settings())
        self.assertEqual(checks[0].state, 'action')
        self.assertEqual(checks[1].state, 'unknown')
        self.assertEqual(checks[-1].state, 'manual')

    def test_found_engine_does_not_imply_media_is_ready(self):
        with patch.object(Settings, 'executable', return_value='/usr/bin/uxplay'), \
             patch('asc.diagnostics.shutil.which', return_value='/usr/bin/gst-inspect-1.0'), \
             patch('asc.diagnostics.subprocess.run', side_effect=[subprocess.CompletedProcess([], 0),
                   subprocess.CompletedProcess([], 1), subprocess.CompletedProcess([], 0)]):
            checks = check_system(Settings())
        self.assertEqual([c.state for c in checks], ['pass', 'pass', 'action', 'pass', 'manual'])
        self.assertIn('avdec_h264', checks[2].detail)

    def test_timeout_does_not_claim_component_is_missing(self):
        with patch.object(Settings, 'executable', return_value='/usr/bin/uxplay'), \
             patch('asc.diagnostics.shutil.which', return_value='/usr/bin/gst-inspect-1.0'), \
             patch('asc.diagnostics.subprocess.run', side_effect=subprocess.TimeoutExpired('inspect', 3)):
            checks = check_system(Settings())
        self.assertEqual([c.state for c in checks[1:4]], ['unknown'] * 3)


if __name__ == '__main__':
    unittest.main()
