import subprocess
import unittest
from unittest.mock import patch
from asc.usb import UsbAssistant

DEVICE = '00008030-000A112233445566'


def result(code=0, text=''):
    return subprocess.CompletedProcess([], code, text)


class UsbTests(unittest.TestCase):
    def setUp(self):
        self.tools = patch('asc.usb.shutil.which', side_effect=lambda name: '/usr/bin/'+name)
        self.tools.start()
        self.addCleanup(self.tools.stop)
        self.assistant = UsbAssistant()

    @patch('asc.usb.subprocess.run')
    def test_no_device_never_requests_trust(self, run):
        run.return_value = result()
        self.assertEqual(self.assistant.scan().code, 'absent')
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0][-1], '-l')

    @patch('asc.usb.subprocess.run')
    def test_trusted_device_is_not_paired_again(self, run):
        run.side_effect = [result(text=DEVICE), result()]
        self.assertEqual(self.assistant.scan().code, 'paired')
        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args.args[0][-1], 'validate')

    @patch('asc.usb.subprocess.run')
    def test_pending_trust_then_approval(self, run):
        run.side_effect = [result(text=DEVICE), result(1, 'not paired'),
                           result(1, 'Please accept the trust dialog'),
                           result(text=DEVICE), result(1, 'not paired'), result()]
        self.assertEqual(self.assistant.scan().code, 'trust')
        self.assertEqual(self.assistant.scan().code, 'paired')
        self.assertEqual(run.call_args.args[0], ['/usr/bin/idevicepair', '-u', DEVICE, 'pair'])

    @patch('asc.usb.subprocess.run')
    def test_denial_stops_pairing_requests_until_retry(self, run):
        run.side_effect = [result(text=DEVICE), result(1), result(1, 'User denied the trust dialog'),
                           result(text=DEVICE), result(1)]
        self.assertEqual(self.assistant.scan().code, 'denied')
        self.assertEqual(self.assistant.scan().code, 'denied')
        self.assertEqual(sum(call.args[0][-1] == 'pair' for call in run.call_args_list), 1)
        self.assistant.retry()
        self.assertFalse(self.assistant.denied)

    @patch('asc.usb.subprocess.run')
    def test_locked_device_does_not_request_pairing(self, run):
        run.side_effect = [result(text=DEVICE), result(1, 'Please enter the passcode')]
        self.assertEqual(self.assistant.scan().code, 'unlock')
        self.assertEqual(run.call_count, 2)

    @patch('asc.usb.subprocess.run')
    def test_multiple_devices_never_selects_first(self, run):
        run.return_value = result(text=DEVICE+'\n'+'a'*40)
        self.assertEqual(self.assistant.scan().code, 'multiple')
        self.assertEqual(run.call_count, 1)

    @patch('asc.usb.subprocess.run')
    def test_cancellation_prevents_commands(self, run):
        self.assistant.cancel()
        self.assertEqual(self.assistant.scan().code, 'cancelled')
        run.assert_not_called()

    @patch('asc.usb.subprocess.run')
    def test_missing_tools_and_timeout_are_actionable(self, run):
        with patch('asc.usb.shutil.which', return_value=None):
            self.assertEqual(self.assistant.scan().code, 'unavailable')
        run.assert_not_called()
        run.side_effect = subprocess.TimeoutExpired('idevice_id', 4)
        self.assertEqual(self.assistant.scan().code, 'error')

    @patch('asc.usb.subprocess.run')
    def test_pairing_retries_are_bounded(self, run):
        self.assistant.device = DEVICE
        self.assistant.attempts = 6
        run.side_effect = [result(text=DEVICE), result(1, 'not paired')]
        self.assertEqual(self.assistant.scan().code, 'waiting')
        self.assertEqual(run.call_count, 2)

    @patch('asc.usb.subprocess.run')
    def test_disconnect_resets_attempts(self, run):
        self.assistant.device = DEVICE
        self.assistant.attempts = 5
        self.assistant.denied = True
        run.return_value = result()
        self.assertEqual(self.assistant.scan().code, 'absent')
        self.assertFalse(self.assistant.denied)
        self.assertIsNone(self.assistant.device)


if __name__ == '__main__':
    unittest.main()
