import hashlib
import io
import queue
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from asc.diagnostics import Check
from asc.dependencies import (
    InstallStep, detect_manager, fetch_runtime_bundle, plan_steps, run_steps,
)


class FakeResponse:
    """Minimal stand-in for the object urllib.request.urlopen returns."""
    def __init__(self, data):
        self._data = data
        self._pos = 0
        self.headers = {'Content-Length': str(len(data))}

    def read(self, size=-1):
        if size < 0:
            size = len(self._data) - self._pos
        chunk = self._data[self._pos:self._pos + size]
        self._pos += len(chunk)
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def make_zip(entries):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return buffer.getvalue()


ACTIONABLE = [Check('Mirroring engine', 'action', 'UxPlay was not found.')]
ALL_CLEAR = [Check('Mirroring engine', 'pass', 'ok')]


class DetectManagerTests(unittest.TestCase):
    def test_macos_reports_brew_when_present(self):
        with patch('sys.platform', 'darwin'), patch('asc.dependencies.shutil.which', return_value='/opt/homebrew/bin/brew'):
            self.assertEqual(detect_manager(), ('brew', '/opt/homebrew/bin/brew'))

    def test_macos_reports_nothing_without_brew(self):
        with patch('sys.platform', 'darwin'), patch('asc.dependencies.shutil.which', return_value=None):
            self.assertEqual(detect_manager(), (None, None))

    def test_linux_reports_apt_when_present(self):
        with patch('sys.platform', 'linux'), patch('asc.dependencies.shutil.which', return_value='/usr/bin/apt-get'):
            self.assertEqual(detect_manager(), ('apt-get', '/usr/bin/apt-get'))

    def test_windows_has_no_package_manager(self):
        with patch('sys.platform', 'win32'):
            self.assertEqual(detect_manager(), (None, None))


class PlanStepsTests(unittest.TestCase):
    def test_nothing_needed_means_no_steps(self):
        with patch('sys.platform', 'linux'):
            self.assertEqual(plan_steps(ALL_CLEAR), [])

    def test_linux_offers_apt_step_only_with_pkexec(self):
        with patch('sys.platform', 'linux'), \
             patch('asc.dependencies.shutil.which', side_effect=lambda name: '/usr/bin/'+name if name in ('apt-get', 'pkexec') else None), \
             patch('asc.dependencies._bundle_entry', return_value=None):
            steps = plan_steps(ACTIONABLE)
        self.assertEqual(len(steps), 1)
        self.assertIn('apt', steps[0].description)

    def test_linux_without_pkexec_offers_nothing_automatic(self):
        with patch('sys.platform', 'linux'), \
             patch('asc.dependencies.shutil.which', side_effect=lambda name: '/usr/bin/apt-get' if name == 'apt-get' else None), \
             patch('asc.dependencies._bundle_entry', return_value=None):
            self.assertEqual(plan_steps(ACTIONABLE), [])

    def test_macos_offers_brew_and_bundle_steps(self):
        bundle = {'url': 'https://example.invalid/runtime-macos.zip', 'sha256': 'abc'}
        with patch('sys.platform', 'darwin'), \
             patch('asc.dependencies.shutil.which', return_value='/opt/homebrew/bin/brew'), \
             patch('asc.dependencies._bundle_entry', return_value=bundle):
            steps = plan_steps(ACTIONABLE)
        self.assertEqual(len(steps), 2)
        self.assertIn('Homebrew', steps[0].description)
        self.assertIn('mirroring engine', steps[1].description)

    def test_windows_offers_only_the_bundle_step_when_published(self):
        with patch('sys.platform', 'win32'), patch('asc.dependencies._bundle_entry', return_value=None):
            self.assertEqual(plan_steps(ACTIONABLE), [])
        bundle = {'url': 'https://example.invalid/runtime-windows.zip', 'sha256': 'abc'}
        with patch('sys.platform', 'win32'), patch('asc.dependencies._bundle_entry', return_value=bundle):
            steps = plan_steps(ACTIONABLE)
        self.assertEqual(len(steps), 1)


class RunStepsTests(unittest.TestCase):
    def test_steps_run_in_order_and_report_done(self):
        calls = []
        steps = [
            InstallStep('first', lambda on_output: (calls.append('first'), on_output('log one'))),
            InstallStep('second', lambda on_output: calls.append('second')),
        ]
        events = queue.Queue()
        run_steps(steps, events)
        self.assertEqual(calls, ['first', 'second'])
        collected = []
        while True:
            try:
                collected.append(events.get_nowait())
            except queue.Empty:
                break
        kinds = [kind for kind, _ in collected]
        self.assertEqual(kinds, ['progress', 'log', 'progress', 'done'])

    def test_a_failing_step_reports_error_and_stops(self):
        calls = []

        def boom(_on_output):
            raise RuntimeError('apt-get exited with code 1.')

        steps = [InstallStep('bad', boom), InstallStep('never', lambda _: calls.append('never'))]
        events = queue.Queue()
        run_steps(steps, events)
        self.assertEqual(calls, [])
        kinds_and_values = []
        while True:
            try:
                kinds_and_values.append(events.get_nowait())
            except queue.Empty:
                break
        self.assertEqual(kinds_and_values[-1], ('error', 'apt-get exited with code 1.'))

    def test_an_unanticipated_exception_type_still_reports_error(self):
        # Regression: run_steps used to only catch (RuntimeError, OSError,
        # ValueError), so any other exception (e.g. zipfile.BadZipFile from a
        # real install step) killed the thread without ever reaching the
        # events queue, leaving the UI's "Installing…" button stuck forever.
        def boom(_on_output):
            raise zipfile.BadZipFile('not a zip file')

        events = queue.Queue()
        run_steps([InstallStep('bad', boom)], events)
        collected = []
        while True:
            try:
                collected.append(events.get_nowait())
            except queue.Empty:
                break
        self.assertEqual(collected[-1], ('error', 'not a zip file'))


class FetchRuntimeBundleTests(unittest.TestCase):
    def test_downloads_verifies_and_extracts(self):
        data = make_zip({'bin/uxplay': b'fake-binary-contents'})
        digest = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / 'runtime'
            with patch('asc.dependencies.urllib.request.urlopen', return_value=FakeResponse(data)):
                fetch_runtime_bundle('https://example.invalid/bundle.zip', digest, destination)
            self.assertEqual((destination / 'bin' / 'uxplay').read_bytes(), b'fake-binary-contents')

    def test_rejects_checksum_mismatch(self):
        data = make_zip({'bin/uxplay': b'contents'})
        with tempfile.TemporaryDirectory() as tmp:
            with patch('asc.dependencies.urllib.request.urlopen', return_value=FakeResponse(data)):
                with self.assertRaises(RuntimeError):
                    fetch_runtime_bundle('https://example.invalid/bundle.zip', 'wrong', Path(tmp))

    def test_rejects_non_https_url(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                fetch_runtime_bundle('http://example.invalid/bundle.zip', 'anything', Path(tmp))

    def test_rejects_path_traversal_entries(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr('../evil', b'nope')
        data = buffer.getvalue()
        digest = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            with patch('asc.dependencies.urllib.request.urlopen', return_value=FakeResponse(data)):
                with self.assertRaises(RuntimeError):
                    fetch_runtime_bundle('https://example.invalid/bundle.zip', digest, Path(tmp))

    def test_rejects_windows_absolute_path_entries(self):
        # Regression: the zip-slip guard only rejected '..' segments and a
        # leading '/', not a Windows drive-letter absolute path.
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr('C:/evil', b'nope')
        data = buffer.getvalue()
        digest = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            with patch('asc.dependencies.urllib.request.urlopen', return_value=FakeResponse(data)):
                with self.assertRaises(RuntimeError):
                    fetch_runtime_bundle('https://example.invalid/bundle.zip', digest, Path(tmp))


if __name__ == '__main__':
    unittest.main()
