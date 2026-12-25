# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""ASC's validated UxPlay adapter and asynchronous process lifecycle."""
from dataclasses import asdict, dataclass, field
from pathlib import Path
import errno
import re
import secrets
import sys
import json
import os
import queue
import shutil
import subprocess
import threading
from .platforms import config_directory, find_engine, receiver_environment, video_arguments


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
    auto_prepare: bool = True
    compatibility_video: bool = field(default_factory=lambda: sys.platform.startswith('linux'))

    def validate(self):
        if not isinstance(self.name, str) or not self.name.strip() or len(self.name) > 48 or any(ord(c) < 32 for c in self.name):
            raise ValueError('Receiver name must contain 1–48 printable characters.')
        if self.resolution not in ('960x540', '1280x720', '1920x1080'):
            raise ValueError('Choose 540p, 720p, or 1080p.')
        if self.fps not in ('30', '60'):
            raise ValueError('Choose 30 or 60 fps.')
        for field in ('audio', 'pin', 'low_latency', 'reduced_motion', 'auto_prepare', 'compatibility_video'):
            if type(getattr(self, field)) is not bool:
                raise ValueError(f'{field} must be a boolean.')
        if not isinstance(self.engine, str):
            raise ValueError('Choose a valid engine path.')

    def executable(self):
        return find_engine(self.engine)

    def command(self, pairing_pin=None):
        self.validate()
        result = [self.executable(), '-n', self.name.strip(), '-s', self.resolution, '-fps', self.fps]
        if pairing_pin is not None and (not isinstance(pairing_pin, str) or not re.fullmatch(r'[0-9]{4}', pairing_pin) or pairing_pin == '0000'):
            raise ValueError('Pairing code must contain four digits, excluding 0000.')
        if self.pin:
            result += ['-pin'] + ([pairing_pin] if pairing_pin is not None else [])
        result += video_arguments(self.compatibility_video)
        if not self.audio:
            result += ['-as', '0']
        if self.low_latency:
            result += ['-vsync', 'no']
        return result


def config_path():
    return config_directory() / 'settings.json'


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
        self.pairing_pin = None

    @property
    def running(self):
        return self.process is not None and self.process.poll() is None

    def start(self, settings):
        if self.process is not None:
            raise RuntimeError('A receiver is already running or finishing. Wait for it to stop.')
        pin = f'{secrets.randbelow(9999)+1:04d}' if settings.pin else None
        command = settings.command(pairing_pin=pin)
        self.stopping = False
        environment = receiver_environment(command[0])
        if os.name == 'posix':
            master, slave = os.openpty()
            try:
                process = subprocess.Popen(command, stdout=slave, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=environment)
            except BaseException:
                os.close(master)
                raise
            finally:
                os.close(slave)
            stream = os.fdopen(master, 'r', encoding='utf-8', errors='replace', buffering=1)
        else:
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       stdin=subprocess.DEVNULL, text=True, errors='replace', bufsize=1,
                                       env=environment, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            stream = process.stdout
        self.process = process
        self.pairing_pin = pin
        self.events.put(('status', 'Waiting for device'))
        threading.Thread(target=self._read, args=(process, stream), daemon=True).start()

    def _read(self, process, stream):
        try:
            for line in stream:
                self.events.put(('log', line.rstrip()))
        except OSError as exc:
            if exc.errno != errno.EIO:
                self.events.put(('log', f'Receiver output: {exc}'))
        finally:
            stream.close()
            code = process.wait()
            self.events.put(('exit', code))

    def acknowledge_exit(self):
        self.process = None
        self.stopping = False
        self.pairing_pin = None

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
