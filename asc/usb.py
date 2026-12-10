# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""Optional USB trust assistant. Pairing is distinct from AirPlay mirroring."""
from dataclasses import dataclass
import re
import shutil
import subprocess
import threading


@dataclass(frozen=True)
class UsbState:
    code: str
    title: str
    detail: str


class UsbAssistant:
    """One bounded scan at a time; the UI schedules scans while the user opts in."""
    def __init__(self):
        self.cancelled = threading.Event()
        self.device = None
        self.attempts = 0
        self.denied = False

    def cancel(self):
        self.cancelled.set()

    def retry(self):
        self.attempts = 0
        self.denied = False

    def run(self, args):
        if self.cancelled.is_set():
            raise InterruptedError()
        return subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, errors='replace', timeout=4, check=False)

    def scan(self):
        try:
            return self._scan()
        except InterruptedError:
            return UsbState('cancelled', 'USB assistant paused', 'No further pairing requests will be sent.')
        except subprocess.TimeoutExpired:
            return UsbState('error', 'The device took too long to respond', 'Unlock your iPhone and check the cable. ASC will check again.')
        except OSError:
            return UsbState('error', 'USB tools could not run', 'Check that libimobiledevice-utils and usbmuxd are installed.')

    def _scan(self):
        listing, pairing = shutil.which('idevice_id'), shutil.which('idevicepair')
        if not listing or not pairing:
            return UsbState('unavailable', 'Install USB support',
                            'USB detection needs libimobiledevice-utils and usbmuxd. Wi-Fi mirroring works without these.')
        result = self.run([listing, '-l'])
        if result.returncode != 0:
            return UsbState('error', 'Cannot read USB devices', 'Check usbmuxd, unlock the phone, and reconnect a data cable.')
        devices = [s.strip() for s in result.stdout.splitlines() if re.fullmatch(r'[0-9a-fA-F-]{16,64}', s.strip())]
        if not devices:
            self.device, self.attempts, self.denied = None, 0, False
            return UsbState('absent', 'Connect and unlock your iPhone', 'Use a data cable. ASC will detect it here automatically.')
        if len(devices) > 1:
            return UsbState('multiple', 'More than one device is connected', 'Keep only the iPhone you want to set up connected. ASC will not choose for you.')
        device = devices[0]
        if device != self.device:
            self.device, self.attempts, self.denied = device, 0, False
        # Already trusted devices never receive a new pairing request.
        validation = self.run([pairing, '-u', device, 'validate'])
        if validation.returncode == 0:
            return UsbState('paired', 'Your iPhone trusts this computer',
                            'USB trust is ready. To mirror in this release, use Wi-Fi and choose ASC in Screen Mirroring.')
        text = validation.stdout.lower()
        if 'passcode' in text or 'password protected' in text:
            return UsbState('unlock', 'Unlock your iPhone', 'Enter its passcode on the phone. ASC will check again automatically.')
        if self.denied:
            return UsbState('denied', 'Trust was declined', 'ASC has paused pairing requests. Select Try again when you want to retry.')
        if self.attempts >= 6:
            return UsbState('waiting', 'Still waiting for trust approval', 'Tap Trust on your iPhone, then select Try again. No more pairing requests are being sent.')
        # Pair requests can surface iOS's Trust dialog, but only iOS can approve it.
        paired = self.run([pairing, '-u', device, 'pair'])
        self.attempts += 1
        text = paired.stdout.lower()
        if paired.returncode == 0:
            return UsbState('paired', 'Your iPhone trusts this computer',
                            'USB trust is ready. Mirroring still uses Wi-Fi; choose ASC in Screen Mirroring.')
        if 'denied' in text:
            self.denied = True
            return UsbState('denied', 'Trust was declined', 'ASC has paused pairing requests. Select Try again when you want to retry.')
        if 'passcode' in text or 'password protected' in text:
            return UsbState('unlock', 'Unlock your iPhone', 'Enter its passcode on the phone. ASC will check again automatically.')
        if 'pending' in text or 'trust dialog' in text or 'trust' in text:
            return UsbState('trust', 'Tap Trust on your iPhone', 'If asked, enter your iPhone passcode. ASC will check approval automatically.')
        return UsbState('failed', 'Pairing could not finish', 'Unlock your iPhone and reconnect the cable. You can continue with Wi-Fi mirroring without USB pairing.')
