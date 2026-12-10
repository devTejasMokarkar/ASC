# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""ASC's validated UxPlay adapter and asynchronous process lifecycle."""
from dataclasses import asdict, dataclass
from pathlib import Path
import json
import os
import queue
import shutil
import subprocess
import threading


@dataclass
class Settings:
    name: str = 'ASC'
    resolution: str = '1920x1080'
    fps: str = '60'
    audio: bool = True
    pin: bool = True
    low_latency: bool = False
    engine: str = ''
    reduced_motion: bool = False
    auto_prepare: bool = False

    def validate(self):
        if not isinstance(self.name, str) or not self.name.strip() or len(self.name) > 48 or any(ord(c) < 32 for c in self.name):
            raise ValueError('Receiver name must contain 1–48 printable characters.')
        if self.resolution not in ('1280x720', '1920x1080'):
            raise ValueError('Choose 720p or 1080p.')
        if self.fps not in ('30', '60'):
            raise ValueError('Choose 30 or 60 fps.')
        for field in ('audio', 'pin', 'low_latency', 'reduced_motion', 'auto_prepare'):
            if type(getattr(self, field)) is not bool:
                raise ValueError(f'{field} must be a boolean.')
        if not isinstance(self.engine, str):
            raise ValueError('Choose a valid engine path.')

    def executable(self):
        target = self.engine.strip() or 'uxplay'
        found = shutil.which(target)
        if not found:
            raise FileNotFoundError('UxPlay was not found. Open Help to install it, or choose its location in Preferences.')
        return found

    def command(self):
        self.validate()
        result = [self.executable(), '-n', self.name.strip(), '-s', self.resolution, '-fps', self.fps]
        if self.pin:
            result += ['-pin']
        if not self.audio:
            result += ['-as', '0']
        if self.low_latency:
            result += ['-vsync', 'no']
        return result


def config_path():
    root = os.environ.get('ASC_CONFIG_DIR')
    if not root:
        root = str(Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'asc')
    return Path(root) / 'settings.json'


def load_settings(path=None):
    path = Path(path) if path else config_path()
    try:
        value = json.loads(path.read_text())
        settings = Settings(**{k: v for k, v in value.items() if k in Settings.__dataclass_fields__})
        settings.validate()
        if not isinstance(settings.engine, str):
            raise ValueError('Invalid engine path')
        return settings, ''
    except FileNotFoundError:
        return Settings(), ''
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        return Settings(), f'Settings could not be loaded; defaults restored: {exc}'


def save_settings(settings, path=None):
    settings.validate()
    path = Path(path) if path else config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(asdict(settings), indent=2) + '\n')
    temporary.replace(path)


class Receiver:
    """Worker threads only publish events; UI changes happen on the Tk thread."""
    def __init__(self):
        self.events = queue.Queue()
        self.process = None
        self.stopping = False

    @property
    def running(self):
        return self.process is not None and self.process.poll() is None

    def start(self, settings):
        if self.process is not None:
            raise RuntimeError('A receiver is already running or finishing. Wait for it to stop.')
        command = settings.command()
        self.stopping = False
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   stdin=subprocess.DEVNULL, text=True, errors='replace', bufsize=1)
        self.process = process
        self.events.put(('status', 'Receiver running'))
        threading.Thread(target=self._read, args=(process,), daemon=True).start()

    def _read(self, process):
        try:
            for line in process.stdout:
                self.events.put(('log', line.rstrip()))
        finally:
            process.stdout.close()
            code = process.wait()
            self.events.put(('exit', code))

    def acknowledge_exit(self):
        self.process = None
        self.stopping = False

    def stop(self):
        if self.running and not self.stopping:
            self.stopping = True
            process = self.process
            process.terminate()
            threading.Thread(target=self._reap, args=(process,), daemon=True).start()

    @staticmethod
    def _reap(process):
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
