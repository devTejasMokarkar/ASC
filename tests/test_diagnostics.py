import subprocess
import unittest
from unittest.mock import patch
from asc.backend import Settings
from asc.diagnostics import check_system


class DiagnosticTests(unittest.TestCase):
    def test_missing_engine_is_actionable_and_media_is_unknown(self):
        # 'linux' avoids find_engine()'s hardcoded Windows/macOS fallback
        # locations, which bypass the shutil.which mock below.
        with patch('asc.backend.shutil.which', return_value=None), patch('sys.platform', 'linux'):
            checks = check_system(Settings(compatibility_video=True))
        self.assertEqual(checks[0].state, 'action')
        self.assertEqual(checks[1].state, 'unknown')
        self.assertEqual(checks[-1].state, 'manual')

    def test_found_engine_does_not_imply_media_is_ready(self):
        with patch.object(Settings, 'executable', return_value='/usr/bin/uxplay'), \
             patch('asc.diagnostics.shutil.which', return_value='/usr/bin/gst-inspect-1.0'), \
             patch('asc.diagnostics.subprocess.run', side_effect=[subprocess.CompletedProcess([], 0),
                   subprocess.CompletedProcess([], 1), subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 0)]):
            checks = check_system(Settings(compatibility_video=True))
        self.assertEqual([c.state for c in checks], ['pass', 'pass', 'action', 'pass', 'pass', 'manual'])
        self.assertIn('avdec_h264', checks[2].detail)

    @patch('sys.platform', 'win32')
    def test_windows_checks_find_receiver_sibling_tools(self):
        with patch.object(Settings, 'executable', return_value='C:/msys64/ucrt64/bin/uxplay.exe'), \
             patch('asc.diagnostics.shutil.which', return_value=None), \
             patch('asc.diagnostics.Path.is_file', return_value=True), \
             patch('asc.diagnostics.subprocess.run', return_value=subprocess.CompletedProcess([],0)) as run:
            checks = check_system(Settings(compatibility_video=True))
        self.assertIn('gst-inspect-1.0.exe',str(run.call_args.args[0][0]))
        self.assertEqual(run.call_args.args[0][-1],'d3d11videosink')
        self.assertEqual(checks[-2].state,'pass')

    def test_timeout_does_not_claim_component_is_missing(self):
        with patch.object(Settings, 'executable', return_value='/usr/bin/uxplay'), \
             patch('asc.diagnostics.shutil.which', return_value='/usr/bin/gst-inspect-1.0'), \
             patch('asc.diagnostics.subprocess.run', side_effect=subprocess.TimeoutExpired('inspect', 3)):
            checks = check_system(Settings(compatibility_video=True))
        self.assertEqual([c.state for c in checks[1:4]], ['unknown'] * 3)


if __name__ == '__main__':
    unittest.main()
