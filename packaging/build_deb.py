#!/usr/bin/env python3
"""Build ASC's Ubuntu/Debian installer without root or network access."""
import argparse
import ast
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'asc-screenmirror'
DEPENDENCIES = (
    'python3 (>= 3.10)', 'python3-tk', 'uxplay', 'gstreamer1.0-tools',
    'gstreamer1.0-libav', 'gstreamer1.0-plugins-base', 'gstreamer1.0-plugins-good',
    'gstreamer1.0-plugins-bad', 'avahi-daemon', 'libimobiledevice-utils', 'usbmuxd',
)


def version():
    tree = ast.parse((ROOT / 'asc' / '__init__.py').read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '__version__' for t in node.targets):
            return ast.literal_eval(node.value)
    raise RuntimeError('ASC version not found')


def build(output):
    if not shutil.which('dpkg-deb'):
        raise RuntimeError('dpkg-deb is required to build this installer.')
    output.mkdir(parents=True, exist_ok=True)
    release = version()
    destination = output / f'{PACKAGE}_{release}_all.deb'
    with tempfile.TemporaryDirectory(prefix='asc-deb-') as temporary:
        stage = Path(temporary)
        share = stage / 'usr/share' / PACKAGE
        shutil.copytree(ROOT / 'asc', share / 'asc', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        icons = stage / 'usr/share/icons/hicolor/scalable/apps'
        icons.mkdir(parents=True)
        shutil.copyfile(ROOT / 'assets/brand/asc-mark.svg', icons / f'{PACKAGE}.svg')
        docs = stage / 'usr/share/doc' / PACKAGE
        docs.mkdir(parents=True)
        shutil.copyfile(ROOT / 'LICENSE', docs / 'copyright')
        shutil.copyfile(ROOT / 'LICENSE', docs / 'LICENSE')
        shutil.copytree(ROOT / 'docs', docs / 'docs')
        shutil.copytree(ROOT / 'assets/brand', docs / 'assets/brand')
        shutil.copytree(ROOT / 'screenshots', docs / 'screenshots')
        (docs / 'packaging').mkdir()
        shutil.copyfile(ROOT / 'packaging/INSTALL.md', docs / 'packaging/INSTALL.md')
        shutil.copyfile(ROOT / 'README.md', docs / 'README.md')
        shutil.copyfile(ROOT / 'packaging/INSTALL.md', docs / 'INSTALL.md')
        launcher = stage / 'usr/bin' / PACKAGE
        launcher.parent.mkdir(parents=True)
        launcher.write_text('#!/bin/sh\nset -eu\ncd /usr/share/asc-screenmirror\nexec /usr/bin/python3 -m asc "$@"\n')
        launcher.chmod(0o755)
        desktop = stage / 'usr/share/applications' / f'{PACKAGE}.desktop'
        desktop.parent.mkdir(parents=True)
        desktop.write_text('''[Desktop Entry]
Type=Application
Name=ASC
GenericName=Screen Mirroring
Comment=Mirror your iPhone or iPad. Free and open source.
Exec=asc-screenmirror
Icon=asc-screenmirror
Terminal=false
Categories=AudioVideo;Video;Utility;
Keywords=AirPlay;iPhone;iPad;Mirror;Screen;
StartupNotify=true
StartupWMClass=ASC
''')
        control = stage / 'DEBIAN'
        control.mkdir()
        installed_kib = (sum(p.stat().st_size for p in stage.rglob('*') if p.is_file()) + 1023)//1024
        (control / 'control').write_text(f'''Package: {PACKAGE}
Version: {release}
Section: video
Priority: optional
Architecture: all
Maintainer: ASC contributors
Depends: {', '.join(DEPENDENCIES)}
Installed-Size: {installed_kib}
Description: Free iPhone and iPad screen mirroring companion
 ASC provides guided AirPlay setup, receiver controls, and optional USB
 trust assistance. Required system components are installed by the package
 manager. USB trust setup does not provide USB video mirroring.
''')
        # Normalize permissions: build output does not depend on the caller's umask.
        for path in stage.rglob('*'):
            path.chmod(0o755 if path.is_dir() or path == launcher else 0o644)
        environment = dict(os.environ)
        environment.setdefault('SOURCE_DATE_EPOCH', '1796860800')
        subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(stage), str(destination)],
                       check=True, env=environment)
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    args = parser.parse_args()
    print(build(args.output.resolve()))
