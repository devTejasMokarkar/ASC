# SPDX-License-Identifier: GPL-3.0-only
"""Platform paths and receiver runtime discovery without changing the host."""
import os
from pathlib import Path
import shutil
import sys


def platform_name():
    return 'Windows' if sys.platform == 'win32' else 'macOS' if sys.platform == 'darwin' else 'Linux'


def config_directory():
    if os.environ.get('ASC_CONFIG_DIR'):
        return Path(os.environ['ASC_CONFIG_DIR'])
    if sys.platform == 'win32':
        return Path(os.environ.get('APPDATA', Path.home()/'AppData'/'Roaming'))/'ASC'
    if sys.platform == 'darwin':
        return Path.home()/'Library'/'Application Support'/'ASC'
    return Path(os.environ.get('XDG_CONFIG_HOME', Path.home()/'.config'))/'asc'


def runtime_root():
    return Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))/'runtime'


def icon_path(suffix):
    """Path to packaging/assets/icon.<suffix>, from source or a frozen build."""
    base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
    return base/'packaging'/'assets'/f'icon.{suffix}'


def find_engine(custom=''):
    override = custom.strip() or os.environ.get('ASC_ENGINE', '').strip()
    if override:
        found = shutil.which(override)
        if found:
            return found
        if Path(override).is_file():
            raise FileNotFoundError('The selected UxPlay file exists but is not executable. Run chmod +x on it, then try again.')
        raise FileNotFoundError('The selected UxPlay file was not found. Choose its location in Settings.')
    executable = 'uxplay.exe' if sys.platform == 'win32' else 'uxplay'
    bundled = runtime_root()/'bin'/executable
    if bundled.is_file() and (sys.platform == 'win32' or os.access(bundled, os.X_OK)):
        return str(bundled)
    found = shutil.which(executable)
    if found:
        return found
    locations = []
    if sys.platform == 'darwin':
        locations = ['/opt/homebrew/bin/uxplay', '/usr/local/bin/uxplay', '/opt/local/bin/uxplay']
    elif sys.platform == 'win32':
        drive = os.environ.get('SystemDrive', 'C:')
        locations = [f'{drive}/msys64/{prefix}/bin/uxplay.exe' for prefix in ('ucrt64', 'mingw64', 'clangarm64')]
    for candidate in locations:
        if Path(candidate).is_file() and (sys.platform == 'win32' or os.access(candidate, os.X_OK)):
            return candidate
    raise FileNotFoundError('UxPlay was not found. Open Help for your platform’s setup guide, or choose its location in Settings.')


def receiver_environment(engine):
    environment = dict(os.environ)
    environment['PATH'] = str(Path(engine).parent)+os.pathsep+environment.get('PATH', '')
    root = runtime_root()
    if Path(engine).parent == root/'bin':
        plugins = root/'lib'/'gstreamer-1.0'
        if plugins.is_dir():
            environment['GST_PLUGIN_SYSTEM_PATH'] = str(plugins)
        scanner = root/'libexec'/'gstreamer-1.0'/('gst-plugin-scanner.exe' if sys.platform == 'win32' else 'gst-plugin-scanner')
        if scanner.is_file():
            environment['GST_PLUGIN_SCANNER'] = str(scanner)
    return environment


def video_arguments(compatibility):
    if not compatibility:
        return []
    if sys.platform == 'win32':
        sink = 'd3d11videosink'
    elif sys.platform == 'darwin':
        sink = 'osxvideosink'
    else:
        sink = 'waylandsink' if os.environ.get('WAYLAND_DISPLAY') and not os.environ.get('DISPLAY') else 'ximagesink'
    return ['-avdec', '-vs', sink]


def setup_command():
    if sys.platform == 'darwin':
        return 'https://github.com/FDH2/UxPlay#building-uxplay-on-macos-intel-x86_64-and-apple-silicon-macs'
    if sys.platform == 'win32':
        return 'https://github.com/FDH2/UxPlay#building-uxplay-on-microsoft-windows'
    return 'sudo apt install uxplay gstreamer1.0-tools gstreamer1.0-libav gstreamer1.0-plugins-bad gstreamer1.0-plugins-good'


def usb_setup_command():
    if sys.platform == 'darwin':
        return 'brew install libimobiledevice'
    if sys.platform == 'win32':
        return 'https://libimobiledevice.org/'
    return 'sudo apt install libimobiledevice-utils usbmuxd'
