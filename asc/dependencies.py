# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""Automatic install of ASC's mirroring dependencies, where a real path exists.

Debian/Ubuntu-family Linux installs through apt (pkexec: a graphical polkit
prompt, no terminal needed). macOS installs USB trust tools through
Homebrew. UxPlay/GStreamer have no Homebrew formula, so on macOS they -- and
everything on Windows, where no package manager carries any of this -- come
from an ASC-published runtime bundle fetched into ``runtime_root()``.

Nothing here runs without an explicit call from the UI; there is no
background or silent install. Other Linux package managers (dnf, pacman,
...) are not covered yet: callers keep the existing manual copy-command
path for those, same as before this module existed.
"""
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import Callable
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

from .platforms import runtime_root

# Shared with packaging/build_deb.py so the .deb's Depends list and this
# in-app installer never drift apart.
APT_PACKAGES = (
    'uxplay', 'gstreamer1.0-tools', 'gstreamer1.0-libav',
    'gstreamer1.0-plugins-base', 'gstreamer1.0-plugins-good', 'gstreamer1.0-plugins-bad',
    'avahi-daemon', 'libimobiledevice-utils', 'usbmuxd',
)
BREW_PACKAGES = ('libimobiledevice', 'usbmuxd')


@dataclass(frozen=True)
class InstallStep:
    description: str
    run: Callable[[Callable[[str], None]], None]


def detect_manager():
    """Return (manager, path): the package manager this OS can automate, or (None, None).

    Only managers ASC knows real, verified package names for are reported as
    usable; other Linux distributions still use the manual command.
    """
    if sys.platform == 'darwin':
        found = shutil.which('brew')
        return ('brew', found) if found else (None, None)
    if sys.platform.startswith('linux'):
        found = shutil.which('apt-get')
        return ('apt-get', found) if found else (None, None)
    return (None, None)


def runtime_manifest():
    path = Path(__file__).resolve().parent / 'runtime_manifest.json'
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def _bundle_entry():
    key = 'windows' if sys.platform == 'win32' else 'macos' if sys.platform == 'darwin' else None
    entry = runtime_manifest().get(key) if key else None
    return entry if entry and entry.get('url') and entry.get('sha256') else None


def _run_logged(args, on_output):
    on_output(f'$ {" ".join(args)}')
    process = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, text=True, errors='replace', check=False,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    for line in (process.stdout or '').splitlines():
        on_output(line)
    if process.returncode != 0:
        raise RuntimeError(f'{args[0]} exited with code {process.returncode}.')


def fetch_runtime_bundle(url, sha256, destination, on_output=lambda _line: None):
    """Download a sha256-verified ASC runtime bundle and extract it into ``destination``."""
    if not url.startswith('https://'):
        raise ValueError('Runtime bundle URLs must be https.')
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(delete=False, suffix='.zip')
    temp_path = Path(handle.name)
    handle.close()
    try:
        on_output(f'Downloading {url}')
        digest = hashlib.sha256()
        with urllib.request.urlopen(url, timeout=30) as response, open(temp_path, 'wb') as out:
            total = int(response.headers.get('Content-Length', 0) or 0)
            read = 0
            last_percent = -1
            while True:
                chunk = response.read(262144)
                if not chunk:
                    break
                out.write(chunk)
                digest.update(chunk)
                read += len(chunk)
                if total:
                    percent = read * 100 // total
                    if percent != last_percent:
                        on_output(f'Downloaded {percent}%')
                        last_percent = percent
        if digest.hexdigest() != sha256:
            raise RuntimeError('Downloaded file did not match its expected checksum.')
        on_output('Extracting runtime files…')
        with zipfile.ZipFile(temp_path) as archive:
            for member in archive.namelist():
                if member.startswith('/') or '..' in Path(member).parts or PureWindowsPath(member).is_absolute():
                    raise RuntimeError('Runtime bundle contained an unsafe path.')
            archive.extractall(destination)
    finally:
        temp_path.unlink(missing_ok=True)


def plan_steps(checks):
    """Ordered automatic-install steps for this OS, from diagnostics.check_system()'s result.

    Returns an empty list when nothing needs attention or no automatic path
    exists for this platform; the UI's manual copy-command link stays
    available either way.
    """
    if all(check.state != 'action' for check in checks):
        return []
    steps = []
    manager, manager_path = detect_manager()
    if manager == 'apt-get' and manager_path:
        pkexec = shutil.which('pkexec')
        if pkexec:
            steps.append(InstallStep(
                'Install mirroring components with apt',
                lambda on_output: _run_logged([pkexec, manager_path, 'install', '-y', *APT_PACKAGES], on_output),
            ))
    elif manager == 'brew' and manager_path:
        steps.append(InstallStep(
            'Install USB trust tools with Homebrew',
            lambda on_output: _run_logged([manager_path, 'install', *BREW_PACKAGES], on_output),
        ))
    bundle = _bundle_entry()
    if bundle:
        steps.append(InstallStep(
            'Download ASC’s mirroring engine',
            lambda on_output: fetch_runtime_bundle(bundle['url'], bundle['sha256'], runtime_root(), on_output),
        ))
    return steps


def run_steps(steps, events):
    """Run ``steps`` in order, pushing progress to the ``events`` queue.

    Events are ('progress', 'Step i of n: description'), ('log', line), and
    a final ('done', None) or ('error', message). Call this as a
    threading.Thread target so the caller's UI loop stays responsive.
    """
    try:
        for index, step in enumerate(steps, start=1):
            events.put(('progress', f'Step {index} of {len(steps)}: {step.description}'))
            step.run(lambda line: events.put(('log', line)))
        events.put(('done', None))
    except Exception as exc:  # noqa: BLE001 - any failure must still reach the UI queue
        events.put(('error', str(exc) or exc.__class__.__name__))
