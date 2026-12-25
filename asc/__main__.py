# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
import argparse
import os
import sys
from .backend import load_settings
from .errors import report_crash


def main():
    # A windowed (console-free) frozen build has no stdout/stderr streams at
    # all (not just hidden) - print() would crash --check instead of just
    # going nowhere.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, 'w')
    if sys.stderr is None:
        sys.stderr = open(os.devnull, 'w')
    parser = argparse.ArgumentParser(description='ASC • iPhone & iPad desktop mirroring')
    parser.add_argument('--check', action='store_true', help='check the engine without opening the GUI')
    args = parser.parse_args()
    if args.check:
        settings, warning = load_settings()
        if warning:
            print(warning)
        try:
            print('UxPlay:', settings.executable())
            return 0
        except FileNotFoundError as exc:
            print(str(exc))
            return 1
    try:
        from .app import App
        App().mainloop()
    except Exception as exc:
        report_crash(exc, 'ASC could not open')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
