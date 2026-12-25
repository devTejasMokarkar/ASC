# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""A crash should always be visible to the user, never a silent exit or a
bare traceback - a windowed/console-free build has no stream for one to
land on anyway. report_crash() shows a short dialog and saves the full
traceback next to ASC's settings, instead of printing it nowhere."""
import sys
import traceback
from .platforms import config_directory


def _show_dialog(title, message):
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(title, message, parent=root)
        root.destroy()
        return True
    except Exception:
        pass
    if sys.platform == 'win32':
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
            return True
        except Exception:
            pass
    return False


def report_crash(exc, context='ASC ran into a problem'):
    """Show a short error dialog and save the full traceback to a log file.

    Never raises - this runs from the deepest failure paths (startup,
    Tk's own callback-exception hook), where raising again would just
    produce the silent/invisible crash this exists to prevent.
    """
    detail = ''.join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    log_path = None
    try:
        log_dir = config_directory()
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir/'crash.log'
        log_path.write_text(detail, encoding='utf-8')
    except OSError:
        pass
    message = f'{context}:\n\n{exc}'
    message += f'\n\nDetails saved to {log_path}' if log_path else f'\n\n{detail}'
    if not _show_dialog('ASC', message):
        try:
            print(f'ASC: {context}: {exc}', file=sys.stderr)
        except Exception:
            pass
