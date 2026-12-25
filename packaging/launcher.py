# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""PyInstaller entry point: imports asc as a real package (not a loose
__main__.py) so its `from .backend import ...`-style relative imports work
in a frozen build.

Wrapped in its own minimal, dependency-free crash dialog: a windowed build
has no console for a traceback to land on, and this runs before asc.errors
(or anything else in the asc package) is known to be importable, so it
can't rely on that module either.
"""
import sys
import traceback


def _fatal(detail):
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror('ASC', f'ASC could not start:\n\n{detail}')
        root.destroy()
        return
    except Exception:
        pass
    if sys.platform == 'win32':
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f'ASC could not start:\n\n{detail}', 'ASC', 0x10)
        except Exception:
            pass


if __name__ == '__main__':
    try:
        from asc.__main__ import main
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        _fatal(traceback.format_exc())
        raise SystemExit(1)
