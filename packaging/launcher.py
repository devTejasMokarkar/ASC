# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""PyInstaller entry point: imports asc as a real package (not a loose
__main__.py) so its `from .backend import ...`-style relative imports work
in a frozen build.
"""
from asc.__main__ import main

if __name__ == '__main__':
    raise SystemExit(main())
