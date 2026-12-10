# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""Read-only dependency checks. Results do not imply a working network or stream."""
from dataclasses import dataclass
import shutil
import subprocess


@dataclass(frozen=True)
class Check:
    title: str
    state: str
    detail: str


def check_system(settings):
    checks = []
    try:
        engine = settings.executable()
        checks.append(Check('Mirroring engine', 'pass', engine))
    except (OSError, ValueError) as exc:
        checks.append(Check('Mirroring engine', 'action', str(exc)))
    inspector = shutil.which('gst-inspect-1.0')
    if not inspector:
        checks.append(Check('Media components', 'unknown',
                            'GStreamer inspection tools are unavailable. Install gstreamer1.0-tools to check codecs.'))
    else:
        for plugin, title in [('h264parse', 'Video parser'), ('avdec_h264', 'Software video decoder'),
                              ('avdec_aac', 'Audio decoder')]:
            try:
                result = subprocess.run([inspector, plugin], stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, timeout=3, check=False)
                checks.append(Check(title, 'pass' if result.returncode == 0 else 'action',
                                    f'{plugin} is available.' if result.returncode == 0 else
                                    f'{plugin} is missing. See the installation command below.'))
            except (OSError, subprocess.TimeoutExpired):
                checks.append(Check(title, 'unknown', f'Could not inspect {plugin}.'))
    checks.append(Check('Network discovery', 'manual',
                        'Use the same local network. Guest Wi-Fi or network isolation can hide the receiver.'))
    return checks
