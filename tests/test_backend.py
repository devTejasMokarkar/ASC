from pathlib import Path
import queue
import shutil
import subprocess
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from asc.backend import Receiver, Settings, load_settings, save_settings


class SettingsTests(unittest.TestCase):
    @patch('asc.backend.shutil.which', return_value='/usr/bin/uxplay')
    @patch('sys.platform', 'linux')
    def test_default_command(self, _):
        self.assertEqual(Settings().command(), ['/usr/bin/uxplay', '-n', 'ASC', '-s',
                                               '1920x1080', '-fps', '60', '-pin', '-avdec', '-vs', 'ximagesink'])

    @patch('asc.backend.shutil.which', return_value='/usr/bin/uxplay')
    def test_fixed_code_validation(self, _):
        command = Settings().command(pairing_pin='1234')
        self.assertEqual(command[command.index('-pin')+1], '1234')
        for value in ('0000', '12', 'abcd', '12345', 1234):
            with self.assertRaises(ValueError):
                Settings().command(pairing_pin=value)
        self.assertNotIn('-pin', Settings(pin=False).command())

    @patch('asc.backend.shutil.which', return_value='/tmp/engine with spaces')
    def test_no_shell_splitting_and_switches(self, _):
        cmd = Settings(name='Studio; echo hello', audio=False, pin=False, low_latency=True).command()
        self.assertEqual(cmd[2], 'Studio; echo hello')
        self.assertIn('-as', cmd)
        self.assertEqual(cmd[-2:], ['-vsync', 'no'])
        self.assertNotIn('-pin', cmd)

    @patch('asc.backend.shutil.which', return_value=None)
    @patch('sys.platform', 'linux')
    def test_missing_engine(self, _):
        # Forced to 'linux' so find_engine()'s hardcoded Windows/macOS fallback
        # locations (which bypass this mock) can't find a real engine some dev
        # machine happens to have installed at one of those exact paths.
        with self.assertRaises(FileNotFoundError):
            Settings().command()

    def test_invalid_preferences(self):
        for settings in (Settings(name=''), Settings(name='bad\nname'), Settings(fps='999'),
                         Settings(resolution='4K'), Settings(audio='false'), Settings(auto_prepare='true')):
            with self.assertRaises(ValueError):
                settings.validate()

    def test_save_load_and_corrupt_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'settings.json'
            wanted = Settings(name='My iPad', fps='30')
            save_settings(wanted, path)
            self.assertEqual(load_settings(path), (wanted, ''))
            for invalid in ('{broken', 'null', '{"engine": 42}'):
                path.write_text(invalid)
                result, warning = load_settings(path)
                self.assertEqual(result, Settings())
                self.assertIn('defaults restored', warning)


class ProcessTests(unittest.TestCase):
    def events_until_exit(self, receiver):
        result = []
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            try:
                event = receiver.events.get(timeout=.1)
                result.append(event)
                if event[0] == 'exit':
                    return result
            except queue.Empty:
                pass
        self.fail('engine did not exit')

    def test_output_failure_restart_and_duplicate_guard(self):
        receiver = Receiver()
        with patch.object(Settings, 'command', return_value=[sys.executable, '-u', '-c',
                         'import time; print("test engine ready"); time.sleep(.15); raise SystemExit(7)']):
            receiver.start(Settings())
            with self.assertRaises(RuntimeError):
                receiver.start(Settings())
            events = self.events_until_exit(receiver)
            self.assertIn(('log', 'test engine ready'), events)
            self.assertIn(('exit', 7), events)
            receiver.acknowledge_exit()
            self.assertIsNone(receiver.process)
            receiver.start(Settings())
            self.events_until_exit(receiver)
            receiver.acknowledge_exit()

    def test_stop_terminates_child(self):
        receiver = Receiver()
        with patch.object(Settings, 'command', return_value=[sys.executable, '-u', '-c',
                         'import time; print("ready"); time.sleep(30)']):
            receiver.start(Settings())
            self.assertTrue(receiver.running)
            receiver.stop()
            self.assertTrue(receiver.stopping)
            self.events_until_exit(receiver)
            receiver.acknowledge_exit()
            self.assertFalse(receiver.running)

    @unittest.skipUnless(os.name == 'posix' and shutil.which('cc'), 'Requires POSIX and C compiler')
    def test_native_output_arrives_before_process_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, binary = Path(tmp)/'receiver.c', Path(tmp)/'receiver'
            source.write_text('#include <stdio.h>\n#include <unistd.h>\nint main(){printf("native ready\\n"); sleep(15); return 0;}')
            subprocess.run(['cc', str(source), '-o', str(binary)], check=True)
            receiver = Receiver()
            try:
                with patch.object(Settings, 'command', return_value=[str(binary)]):
                    receiver.start(Settings())
                deadline = time.monotonic()+3
                found = False
                while time.monotonic() < deadline:
                    event = receiver.events.get(timeout=3)
                    if event == ('log', 'native ready'):
                        found = True
                        break
                self.assertTrue(found)
                self.assertTrue(receiver.running)
                self.assertRegex(receiver.pairing_pin, r'^[0-9]{4}$')
            finally:
                receiver.stop()
                self.events_until_exit(receiver)
                receiver.acknowledge_exit()
                self.assertIsNone(receiver.pairing_pin)

    def test_spawn_error_leaves_receiver_idle(self):
        receiver = Receiver()
        with patch.object(Settings, 'command', return_value=['/nonexistent/asc-test-engine']):
            with self.assertRaises(FileNotFoundError):
                receiver.start(Settings())
            self.assertIsNone(receiver.process)


if __name__ == '__main__':
    unittest.main()
