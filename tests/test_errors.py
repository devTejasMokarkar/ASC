from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from asc.errors import report_crash


class ErrorReportingTests(unittest.TestCase):
    def test_report_crash_never_raises_and_logs_even_with_no_display(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp)/'asc-config'
            with patch('asc.errors.config_directory', return_value=log_dir), \
                 patch('asc.errors._show_dialog', return_value=False):
                try:
                    raise ValueError('boom')
                except ValueError as exc:
                    report_crash(exc, 'ASC could not open')
            self.assertIn('boom', (log_dir/'crash.log').read_text(encoding='utf-8'))

    def test_report_crash_survives_a_broken_log_directory_too(self):
        with patch('asc.errors.config_directory', side_effect=OSError('no home dir')), \
             patch('asc.errors._show_dialog', return_value=True) as dialog:
            try:
                raise RuntimeError('kaboom')
            except RuntimeError as exc:
                report_crash(exc)
            self.assertTrue(dialog.called)
            self.assertIn('kaboom', dialog.call_args[0][1])


if __name__ == '__main__':
    unittest.main()
