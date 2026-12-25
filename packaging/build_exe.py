# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""Build a standalone, double-click ASC.exe for Windows with PyInstaller.

Usage:
    py -3 packaging/build_exe.py

Produces dist/ASC.exe: a single file, no Python install required to run it,
with ASC's own icon (packaging/assets/icon.ico) instead of Python's. UxPlay
itself is still resolved/installed at runtime via asc.dependencies, same as
a from-source install - this just packages the Tkinter app and its stdlib
dependencies.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    icon = ROOT/'packaging'/'assets'/'icon.ico'
    entry = ROOT/'packaging'/'launcher.py'
    args = [
        sys.executable, '-m', 'PyInstaller',
        '--name', 'ASC',
        '--onefile',
        '--windowed',
        '--icon', str(icon),
        '--paths', str(ROOT),
        '--add-data', f'{icon}{";" if sys.platform == "win32" else ":"}packaging/assets',
        '--distpath', str(ROOT/'dist'),
        '--workpath', str(ROOT/'build'),
        '--specpath', str(ROOT/'build'),
        '--noconfirm',
        str(entry),
    ]
    subprocess.run(args, cwd=ROOT, check=True)
    print(f'\nBuilt {ROOT/"dist"/("ASC.exe" if sys.platform == "win32" else "ASC")}')


if __name__ == '__main__':
    main()
