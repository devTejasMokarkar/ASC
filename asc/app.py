# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""ASC: a quiet, task-focused interface using Python's standard desktop toolkit."""
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
import queue
import time
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser
from . import __version__
from .backend import Receiver, Settings, load_settings, save_settings
from .diagnostics import check_system
from .widgets import SoftButton, Switch
from .usb import UsbAssistant, UsbState

BG = '#f5f7f8'
SURFACE = '#ffffff'
TEXT = '#1c2c33'
MUTED = '#65747b'
BORDER = '#e2e7e9'
ACCENT = '#167660'
SOFT = '#eaf4ef'
INSTALL = 'sudo apt install uxplay gstreamer1.0-tools gstreamer1.0-libav gstreamer1.0-plugins-bad gstreamer1.0-plugins-good'


class App(tk.Tk):
    def __init__(self):
        try:
            super().__init__(className='ASC')
        except tk.TclError as exc:
            raise RuntimeError('No desktop display is available. Run ASC from your desktop terminal.') from exc
        self.title('ASC · Screen mirroring, simply')
        self.geometry('1040x780')
        self.minsize(760, 600)
        self.configure(bg=BG)
        self.settings, warning = load_settings()
        self.vars = {k: (tk.BooleanVar(value=v) if isinstance(v, bool) else tk.StringVar(value=v))
                     for k, v in asdict(self.settings).items()}
        self.receiver = Receiver()
        self.diagnostic_events = queue.Queue()
        self.diagnostics = []
        self.checking = False
        self.closing = False
        self.page = 'Connect'
        self.nav = {}
        self.log_lines = []
        self.error = ''
        self.connection_method = 'wifi'
        self.guide_step = 0
        self.usb_assistant = None
        self.usb_busy = False
        self.usb_generation = 0
        self.usb_next_scan = 0
        self.usb_events = queue.Queue()
        self.usb_state = UsbState('idle', 'Set up trust with a cable', 'Connect and unlock your iPhone to begin.')
        self.advanced_open = False
        self.toast_job = None
        self.status = tk.StringVar(value='Not sharing')
        self.feedback = tk.StringVar()
        self.configure_styles()
        self.build_shell()
        self.show('Connect')
        self.log(f'ASC {__version__} · Screen mirroring, simply.')
        if warning:
            self.log(warning)
        self.after(100, self.poll)
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.bind('<Control-Return>', lambda _: self.toggle())
        self.bind('<Control-s>', lambda _: self.save())
        if self.settings.auto_prepare:
            self.after(350, self.prepare_on_launch)

    def motion(self):
        return not self.vars['reduced_motion'].get()

    def configure_styles(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('TCombobox', fieldbackground=SURFACE, background=SURFACE,
                        foreground=TEXT, arrowcolor=MUTED, bordercolor=BORDER, padding=7)
        style.map('TCombobox', fieldbackground=[('readonly', SURFACE)], foreground=[('readonly', TEXT)])
        style.configure('Vertical.TScrollbar', background=BORDER, troughcolor=BG,
                        borderwidth=0, arrowsize=11)
        self.option_add('*TCombobox*Listbox.background', SURFACE)
        self.option_add('*TCombobox*Listbox.foreground', TEXT)

    def label(self, parent, text='', size=10, color=TEXT, bold=False, **kw):
        return tk.Label(parent, text=text, bg=parent.cget('bg'), fg=color,
                        font=('DejaVu Sans', size, 'bold' if bold else 'normal'), anchor='w', **kw)

    def button(self, parent, text, command, primary=False):
        return SoftButton(parent, text=text, command=command, motion=self.motion,
                          base=ACCENT if primary else '#edf1f2', hover='#105d4c' if primary else '#e1e8ea',
                          fg='white' if primary else TEXT, activeforeground='white' if primary else TEXT,
                          font=('DejaVu Sans', 10, 'bold'))

    def link(self, parent, text, command):
        return self.text_link(parent, text, command)

    def text_link(self, parent, text, command):
        btn = tk.Button(parent, text=text, command=command, bg=parent.cget('bg'), fg=ACCENT,
                        activebackground=SOFT, activeforeground=ACCENT, relief='flat', bd=0,
                        highlightthickness=1, highlightbackground=parent.cget('bg'), highlightcolor=ACCENT,
                        font=('DejaVu Sans', 10), cursor='hand2', padx=8, pady=6)
        return btn

    def mark(self, parent, size=36, bg=None):
        c = tk.Canvas(parent, width=size, height=size, bg=bg or parent.cget('bg'), highlightthickness=0)
        u = size / 40
        # Two open screen corners meeting at a single connection point.
        for points in [(8, 25, 8, 9, 25, 9), (15, 31, 32, 31, 32, 15)]:
            c.create_line(*(p*u for p in points), fill=ACCENT, width=max(2, size/12),
                          capstyle='round', joinstyle='round')
        c.create_oval(17*u, 17*u, 23*u, 23*u, fill=ACCENT, outline=ACCENT)
        return c

    def build_shell(self):
        header = tk.Frame(self, bg=SURFACE)
        header.pack(fill='x')
        brand = tk.Frame(header, bg=SURFACE)
        brand.pack(side='left', padx=28, pady=15)
        self.mark(brand, 35).pack(side='left', padx=(0, 7))
        self.label(brand, 'ASC', 20, bold=True).pack(side='left')
        for title in ['Connect', 'Preferences', 'Help']:
            btn = self.text_link(header, title, lambda p=title: self.show(p))
            btn.pack(side='left', padx=(18 if title == 'Connect' else 4, 0), pady=18)
            self.nav[title] = btn
        self.label(header, 'Screen mirroring, simply.', 9, MUTED).pack(side='right', padx=28)
        tk.Frame(self, bg=BORDER, height=1).pack(fill='x')
        footer = tk.Frame(self, bg=BG)
        footer.pack(side='bottom', fill='x', padx=32, pady=(8, 16))
        self.label(footer, 'Free & open source', 9, MUTED).pack(side='left')
        self.label(footer, textvariable=self.feedback, size=9, color=ACCENT).pack(side='left', padx=18)
        self.label(footer, textvariable=self.status, size=9, color=MUTED).pack(side='right')
        viewport = tk.Frame(self, bg=BG)
        viewport.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(viewport, bg=BG, highlightthickness=0)
        self.scroll = ttk.Scrollbar(viewport, command=self.canvas.yview)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.configure(yscrollcommand=self.update_scroll)
        self.body = tk.Frame(self.canvas, bg=BG)
        self.body_window = self.canvas.create_window(0, 0, anchor='nw', window=self.body)
        self.canvas.bind('<Configure>', self.layout_body)
        self.body.bind('<Configure>', self.layout_body)
        self.bind('<MouseWheel>', self.wheel)
        self.bind('<Button-4>', lambda e: self.wheel(e, -3))
        self.bind('<Button-5>', lambda e: self.wheel(e, 3))

    def layout_body(self, _=None):
        width = min(1080, self.canvas.winfo_width())
        self.canvas.itemconfigure(self.body_window, width=width)
        self.canvas.coords(self.body_window, max(0, (self.canvas.winfo_width()-width)/2), 0)
        self.canvas.configure(scrollregion=(0, 0, self.canvas.winfo_width(),
                                           max(self.body.winfo_reqheight(), self.canvas.winfo_height())))

    def update_scroll(self, first, last):
        self.scroll.set(first, last)
        needed = float(first) > .001 or float(last) < .999
        if needed and not self.scroll.winfo_manager():
            self.scroll.pack(side='right', fill='y', before=self.canvas)
        elif not needed and self.scroll.winfo_manager():
            self.scroll.pack_forget()

    def wheel(self, event, units=None):
        if isinstance(event.widget, (tk.Text, ttk.Combobox)):
            return
        if self.body.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(units if units is not None else int(-event.delta/120), 'units')

    def show(self, page):
        if page != 'Connect' and self.usb_assistant:
            self.pause_usb()
        self.page = page
        self.feedback.set('')
        for child in self.body.winfo_children():
            child.destroy()
        for title, btn in self.nav.items():
            btn.configure(fg=TEXT if title == page else MUTED,
                          font=('DejaVu Sans', 10, 'bold' if title == page else 'normal'))
        self.content = tk.Frame(self.body, bg=BG)
        self.content.pack(fill='x', padx=38, pady=(20, 16))
        {'Connect': self.connect, 'Preferences': self.preferences, 'Help': self.help,
         'Console': self.console}[page]()
        self.canvas.yview_moveto(0)

    def heading(self, title, subtitle):
        self.label(self.content, title, 20, bold=True).pack(anchor='w')
        self.label(self.content, subtitle, 10, MUTED, wraplength=650,
                   justify='left').pack(anchor='w', pady=(7, 16))

    def card(self, parent):
        return tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)

    def engine_available(self):
        try:
            self.snapshot().executable()
            return True
        except (OSError, ValueError):
            return False

    def connect(self):
        self.heading('Let’s connect your screen.', 'Choose a connection guide. ASC takes care of the receiver.')
        methods = tk.Frame(self.content, bg=BG)
        methods.pack(fill='x', pady=(0, 16))
        for key, title in [('wifi', 'Wi-Fi mirroring'), ('usb', 'USB trust setup')]:
            button = self.button(methods, title, lambda method=key: self.choose_method(method),
                                 primary=self.connection_method == key)
            button.pack(side='left', padx=(0, 9))
        if self.connection_method == 'usb':
            self.usb_guide()
            return
        active = self.receiver.process is not None
        found = self.engine_available()
        card = self.card(self.content)
        card.pack(fill='x')
        summary = tk.Frame(card, bg=SURFACE)
        summary.pack(fill='x', padx=24, pady=(17, 12))
        self.label(summary, 'WI-FI MIRRORING', 9, ACCENT, bold=True).pack(side='left')
        badge = 'Stopping' if self.receiver.stopping else 'Receiver ready' if active else 'Ready to start' if found else 'Setup needed'
        self.label(summary, badge, 9, MUTED).pack(side='right')
        stage = min(self.guide_step, 2) if active else 0
        if self.receiver.stopping:
            title, detail, action = 'Finishing your session', 'Closing the receiver safely.', 'Stopping…'
        elif self.error:
            title, detail, action = 'Let’s fix the connection', self.error, 'Check setup'
        elif not found and not active:
            title, detail, action = 'Get ASC ready', 'Install the mirroring component once, then come back here.', 'Set up mirroring'
        elif not active:
            title, detail, action = 'Start on the same Wi-Fi', 'Connect your phone and this computer to the same local network.', 'Start & guide me'
        else:
            steps = [
                ('Open Control Center', 'On an iPhone with Face ID, swipe down from the top-right corner. On an iPhone with a Home button, swipe up from the bottom.', 'Next: Screen Mirroring'),
                ('Tap Screen Mirroring', 'Look for the two overlapping rectangles in Control Center.', 'Next: Choose ASC'),
                ('Choose your receiver', f'Select “{self.active_name}”. If asked for a code, open Pairing PIN below. Video will open in a separate window.', 'Show pairing PIN'),
            ]
            title, detail, action = steps[stage]
        visual = tk.Frame(card, bg=SURFACE)
        visual.pack(fill='x', padx=24)
        self.phone_preview(visual, stage if active else -1).pack(side='left', padx=(4, 28), pady=(2, 12))
        words = tk.Frame(visual, bg=SURFACE)
        words.pack(side='left', fill='both', expand=True, pady=(14, 8))
        self.label(words, f'STEP {stage+2} OF 4' if active else 'STEP 1 OF 4', 9, ACCENT, bold=True).pack(anchor='w')
        self.label(words, title, 17, bold=True, wraplength=480, justify='left').pack(anchor='w', pady=(8, 8))
        self.label(words, detail, 10, MUTED, wraplength=470, justify='left').pack(anchor='w')
        visual.bind('<Configure>', lambda event: [child.configure(wraplength=max(200, event.width-175))
                    for child in words.winfo_children() if isinstance(child, tk.Label)])
        self.start_button = self.button(words, action, self.home_action, primary=True)
        self.start_button.pack(anchor='w', pady=(17, 4))
        self.start_button.configure(state='disabled' if self.receiver.stopping else 'normal')
        if active:
            actions = tk.Frame(words, bg=SURFACE)
            actions.pack(anchor='w')
            if stage > 0:
                self.link(actions, 'Back', lambda: self.move_guide(-1)).pack(side='left')
            self.link(actions, 'Stop receiver', self.toggle).pack(side='left')
        bottom = tk.Frame(card, bg=SURFACE)
        bottom.pack(fill='x', padx=24, pady=(4, 12))
        tk.Frame(bottom, bg=BORDER, height=1).pack(fill='x', pady=(0, 10))
        self.label(bottom, 'Receiver', 9, MUTED).pack(side='left')
        self.label(bottom, self.active_name if active else self.vars['name'].get(), 10, bold=True).pack(side='left', padx=10)
        self.link(bottom, 'Change', lambda: self.show('Preferences')).pack(side='right')
        progress = tk.Frame(self.content, bg=BG)
        progress.pack(fill='x', pady=(18, 6))
        current = stage+1 if active else 0
        for i, title in enumerate(['Same Wi-Fi', 'Control Center', 'Screen Mirroring', 'Choose ASC']):
            progress.columnconfigure(i, weight=1, uniform='progress')
            cell = tk.Frame(progress, bg=BG)
            cell.grid(row=0, column=i, sticky='ew', padx=(0, 12))
            self.label(cell, f'{i+1}  {title}', 9, ACCENT if i <= current else MUTED,
                       bold=i == current).pack(anchor='w')
            tk.Frame(cell, height=3, bg=ACCENT if i <= current else BORDER).pack(fill='x', pady=(8, 0))
        self.label(self.content, 'The guide tracks your steps; it cannot verify a live stream.', 9, MUTED).pack(anchor='w', pady=(10, 0))
        self.link(self.content, 'Can’t see ASC on your phone?', lambda: self.show('Help')).pack(anchor='w', pady=(6, 0))

    def phone_preview(self, parent, step):
        canvas = tk.Canvas(parent, width=132, height=198, bg=SURFACE, highlightthickness=0)
        canvas.create_rectangle(19, 3, 115, 191, fill='#f0f4f5', outline='#b8c7ca', width=2)
        canvas.create_line(53, 13, 80, 13, fill='#b8c7ca', width=3, capstyle='round')
        if step == -1:
            canvas.create_arc(43, 68, 93, 112, start=25, extent=130, style='arc', outline=ACCENT, width=3)
            canvas.create_arc(52, 80, 84, 112, start=25, extent=130, style='arc', outline=ACCENT, width=3)
            canvas.create_oval(65, 107, 71, 113, fill=ACCENT, outline=ACCENT)
        else:
            for x, y in [(30, 41), (73, 41), (30, 84), (73, 84)]:
                canvas.create_rectangle(x, y, x+31, y+31, fill='#e2eae9', outline='')
            canvas.create_rectangle(36, 91, 54, 104, outline=ACCENT, width=2)
            canvas.create_rectangle(41, 96, 59, 109, outline=ACCENT, width=2)
            if step == 0:
                canvas.create_line(106, 25, 85, 57, arrow='last', fill=ACCENT, width=3)
            elif step == 1:
                canvas.create_rectangle(26, 80, 66, 119, outline=ACCENT, width=2)
            else:
                canvas.create_rectangle(28, 128, 106, 166, fill=SURFACE, outline=BORDER)
                canvas.create_text(67, 147, text=self.active_name[:10], fill=ACCENT, font=('DejaVu Sans', 10, 'bold'))
        canvas.create_line(53, 181, 80, 181, fill='#b8c7ca', width=3, capstyle='round')
        return canvas

    def move_guide(self, delta):
        self.guide_step = max(0, min(2, self.guide_step+delta))
        self.show('Connect')

    def choose_method(self, method):
        if method != self.connection_method and self.usb_assistant:
            self.pause_usb()
        self.connection_method = method
        self.show('Connect')

    def home_action(self):
        if self.receiver.stopping:
            return
        if self.receiver.process is not None:
            if self.guide_step < 2:
                self.move_guide(1)
            else:
                self.show('Console')
        elif self.error or not self.engine_available():
            self.show('Help')
            self.run_checks()
        else:
            self.toggle()

    def usb_guide(self):
        panel = self.card(self.content)
        panel.pack(fill='x')
        self.label(panel, 'USB TRUST ASSISTANT', 9, ACCENT, bold=True).pack(anchor='w', padx=24, pady=(20, 12))
        self.label(panel, self.usb_state.title, 17, bold=True, wraplength=600,
                   justify='left').pack(anchor='w', padx=24)
        self.label(panel, self.usb_state.detail, 10, MUTED, wraplength=640,
                   justify='left').pack(anchor='w', padx=24, pady=(10, 18))
        actions = tk.Frame(panel, bg=SURFACE)
        actions.pack(anchor='w', padx=22, pady=(0, 15))
        if self.usb_assistant is None:
            self.button(actions, 'Detect iPhone & request trust', self.begin_usb, True).pack(side='left')
        elif self.usb_state.code in ('denied', 'waiting', 'failed'):
            self.button(actions, 'Try again', self.retry_usb, True).pack(side='left')
        if self.usb_assistant:
            self.link(actions, 'Stop checking', self.stop_usb).pack(side='left', padx=8)
        if self.usb_state.code == 'unavailable':
            self.link(panel, 'Copy USB install command', self.copy_usb_install).pack(anchor='w', padx=17, pady=(0, 10))
        if self.usb_state.code == 'paired':
            self.button(panel, 'Continue with Wi-Fi mirroring', self.continue_wifi, True).pack(anchor='w', padx=24, pady=(0, 16))
        tk.Frame(panel, bg=BORDER, height=1).pack(fill='x', padx=24)
        self.label(panel, 'Cable trust does not enable USB video in this release.\nYou must approve Trust on the phone. Mirroring uses Wi-Fi and iOS Screen Mirroring.',
                   9, MUTED, wraplength=650, justify='left').pack(anchor='w', padx=24, pady=16)
        self.label(self.content, '1  Connect a data cable     2  Unlock your iPhone     3  Tap Trust on the phone',
                   10, TEXT, wraplength=650, justify='left').pack(anchor='w', pady=(20, 8))
        self.label(self.content, 'ASC checks every few seconds while this assistant is active.\nIt pauses when you leave USB setup and stops requesting pairing if you decline trust.',
                   9, MUTED, wraplength=650, justify='left').pack(anchor='w')

    def begin_usb(self):
        self.usb_generation += 1
        self.usb_assistant = UsbAssistant()
        self.usb_state = UsbState('scanning', 'Looking for your iPhone…', 'Connect a data cable and unlock the phone. Trust approval stays on your iPhone.')
        self.usb_next_scan = 0
        self.show('Connect')

    def pause_usb(self):
        if self.usb_assistant:
            self.usb_assistant.cancel()
        self.usb_assistant = None
        self.usb_generation += 1

    def stop_usb(self):
        self.pause_usb()
        self.usb_state = UsbState('idle', 'USB assistant paused', 'Choose Detect when you want to resume setup.')
        self.show('Connect')

    def retry_usb(self):
        if self.usb_busy:
            self.toast('Wait for the current check to finish')
            return
        self.usb_assistant.retry()
        self.usb_next_scan = 0
        self.usb_state = UsbState('scanning', 'Checking trust again…', 'Keep your iPhone unlocked.')
        self.show('Connect')

    def continue_wifi(self):
        self.choose_method('wifi')
        if self.receiver.process is None and self.engine_available():
            self.toggle()

    def copy_usb_install(self):
        self.clipboard_clear()
        self.clipboard_append('sudo apt install libimobiledevice-utils usbmuxd')
        self.toast('USB install command copied')

    def prepare_on_launch(self):
        if not self.closing and self.receiver.process is None:
            self.toggle()

    def entry(self, parent, key):
        return tk.Entry(parent, textvariable=self.vars[key], bg=SURFACE, fg=TEXT,
                        insertbackground=ACCENT, relief='flat', font=('DejaVu Sans', 11),
                        highlightthickness=1, highlightbackground='#cbd5d9', highlightcolor=ACCENT)

    def switch_row(self, parent, title, subtitle, key):
        row = tk.Frame(parent, bg=parent.cget('bg'))
        row.pack(fill='x', padx=20, pady=13)
        words = tk.Frame(row, bg=row.cget('bg'))
        words.pack(side='left', fill='x', expand=True)
        self.label(words, title, 10, bold=True).pack(anchor='w')
        self.label(words, subtitle, 9, MUTED, wraplength=460, justify='left').pack(anchor='w', pady=(4, 0))
        Switch(row, self.vars[key], self.motion, row.cget('bg')).pack(side='right', padx=(18, 0))

    def preferences(self):
        self.heading('Make it yours.', 'A few useful choices. Changes apply the next time you start mirroring.')
        panel = self.card(self.content)
        panel.pack(fill='x')
        self.label(panel, 'Receiver name', 10, bold=True).pack(anchor='w', padx=20, pady=(18, 6))
        self.entry(panel, 'name').pack(fill='x', padx=20, ipady=7)
        self.label(panel, 'This appears in your device’s Screen Mirroring list.', 9, MUTED).pack(anchor='w', padx=20, pady=(6, 15))
        tk.Frame(panel, bg=BORDER, height=1).pack(fill='x', padx=20)
        self.switch_row(panel, 'Device audio', 'Play your device’s sound through this computer.', 'audio')
        self.switch_row(panel, 'Pairing PIN', 'Ask new devices for the PIN shown in session details.', 'pin')
        self.switch_row(panel, 'Prepare receiver automatically', 'On launch or after USB trust. Choose ASC on your phone to mirror.', 'auto_prepare')
        self.switch_row(panel, 'Reduce motion', 'Use instant transitions for buttons and switches.', 'reduced_motion')
        self.link(self.content, ('Hide advanced options' if self.advanced_open else 'Advanced options'), self.toggle_advanced).pack(anchor='w', pady=(12, 8))
        if self.advanced_open:
            advanced = self.card(self.content)
            advanced.pack(fill='x')
            quality = tk.Frame(advanced, bg=SURFACE)
            quality.pack(fill='x', padx=20, pady=18)
            for key, label, values in [('resolution', 'Resolution', ('1280x720', '1920x1080')),
                                       ('fps', 'Frame rate', ('30', '60'))]:
                field = tk.Frame(quality, bg=SURFACE)
                field.pack(side='left', padx=(0, 25))
                self.label(field, label, 9, MUTED).pack(anchor='w', pady=(0, 6))
                ttk.Combobox(field, textvariable=self.vars[key], values=values, state='readonly', width=15).pack()
            self.switch_row(advanced, 'Lower video latency', 'May affect audio and video synchronization.', 'low_latency')
            self.label(advanced, 'Mirroring component location (optional)', 10, bold=True).pack(anchor='w', padx=20, pady=(8, 7))
            self.entry(advanced, 'engine').pack(fill='x', padx=20, ipady=7)
            self.link(advanced, 'Choose executable…', self.browse).pack(anchor='w', padx=14, pady=(5, 13))
        self.button(self.content, 'Save preferences', self.save, primary=True).pack(anchor='w', pady=(12, 0))

    def toggle_advanced(self):
        self.advanced_open = not self.advanced_open
        self.show('Preferences')

    def snapshot(self):
        settings = Settings(**{key: value.get() for key, value in self.vars.items()})
        settings.validate()
        return settings

    def save(self):
        try:
            self.settings = self.snapshot()
            save_settings(self.settings)
            self.log('Preferences saved. They apply to the next session.')
            self.toast('Preferences saved')
        except (OSError, ValueError) as exc:
            messagebox.showerror('Could not save preferences', str(exc), parent=self)

    def toast(self, text):
        if self.toast_job:
            self.after_cancel(self.toast_job)
        self.feedback.set(text)
        self.toast_job = self.after(3500, self.clear_toast)

    def clear_toast(self):
        self.toast_job = None
        self.feedback.set('')

    def help(self):
        self.heading('Let’s make it work.', 'Check your setup before changing anything on your computer.')
        panel = self.card(self.content)
        panel.pack(fill='x')
        top = tk.Frame(panel, bg=SURFACE)
        top.pack(fill='x', padx=20, pady=(14, 6))
        self.label(top, 'Connection check', 12, bold=True).pack(side='left')
        self.check_button = self.button(top, 'Checking…' if self.checking else 'Check now', self.run_checks)
        self.check_button.pack(side='right')
        self.check_button.configure(state='disabled' if self.checking else 'normal')
        if self.diagnostics:
            for result in self.diagnostics:
                row = tk.Frame(panel, bg=SURFACE)
                row.pack(fill='x', padx=20, pady=8)
                state = {'pass': 'Ready', 'action': 'Needs attention', 'unknown': 'Not checked', 'manual': 'Check on device'}[result.state]
                self.label(row, f'{result.title} · {state}', 10,
                           ACCENT if result.state == 'pass' else TEXT, bold=True).pack(anchor='w')
                self.label(row, result.detail, 9, MUTED, wraplength=620,
                           justify='left').pack(anchor='w', pady=(3, 0))
        else:
            self.label(panel, 'A quick check of the mirroring component and media support.',
                       10, MUTED).pack(anchor='w', padx=20, pady=(6, 18))
        self.label(panel, 'These checks cannot confirm Wi-Fi discovery or a live video stream.', 9,
                   MUTED, wraplength=620, justify='left').pack(anchor='w', padx=20, pady=(8, 16))
        self.label(self.content, 'Advanced setup / source builds', 11, bold=True).pack(anchor='w', pady=(21, 9))
        self.label(self.content, 'The ASC installer handles these components. Use this command only for a source build or repair.',
                   9, MUTED, wraplength=650, justify='left').pack(anchor='w')
        command = tk.Text(self.content, height=3, bg='#eaf0f2', fg=TEXT, relief='flat',
                          font=('DejaVu Sans Mono', 9), wrap='word', padx=12, pady=12)
        command.insert('1.0', INSTALL)
        command.configure(state='disabled')
        command.pack(fill='x', pady=(9, 4))
        actions = tk.Frame(self.content, bg=BG)
        actions.pack(fill='x')
        self.link(actions, 'Copy install command', self.copy_install).pack(side='left')
        self.link(actions, 'Session details', lambda: self.show('Console')).pack(side='left', padx=10)
        self.link(actions, 'More help ↗', lambda: webbrowser.open('https://github.com/FDH2/UxPlay#readme')).pack(side='left')
        self.label(self.content, 'About ASC', 11, bold=True).pack(anchor='w', pady=(24, 8))
        self.label(self.content, f'ASC {__version__} · Free software under the GNU GPLv3 license.\nNo account, ads, subscriptions, or app telemetry. Mirroring stays on your local network.\nFor iPhone and iPad. Linux preview; Windows and macOS are not yet verified.\nScreen and audio only; remote touch control is not included.',
                   9, MUTED, wraplength=650, justify='left').pack(anchor='w')

    def copy_install(self):
        self.clipboard_clear()
        self.clipboard_append(INSTALL)
        self.toast('Install command copied')

    def run_checks(self):
        if self.checking:
            return
        try:
            settings = self.snapshot()
        except ValueError as exc:
            self.toast(str(exc))
            return
        self.checking = True
        if self.page == 'Help':
            self.check_button.configure(text='Checking…', state='disabled')
        def worker():
            try:
                self.diagnostic_events.put(('checks', check_system(settings)))
            except Exception as exc:
                self.diagnostic_events.put(('error', str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def browse(self):
        path = filedialog.askopenfilename(parent=self, title='Choose the UxPlay executable')
        if path:
            self.vars['engine'].set(path)

    def toggle(self):
        if self.receiver.process is not None:
            self.receiver.stop()
            self.status.set('Stopping receiver…')
            if self.page == 'Connect' and self.connection_method == 'wifi':
                self.start_button.configure(text='Stopping…', state='disabled')
            return
        try:
            settings = self.snapshot()
            self.receiver.start(settings)
            self.active_name = settings.name.strip()
            self.guide_step = 0
            self.error = ''
            self.log(f'Receiver started as “{self.active_name}”. Select it in Screen Mirroring.')
            self.status.set('Receiver running')
            if self.page == 'Connect':
                self.show('Connect')
        except (OSError, ValueError, RuntimeError) as exc:
            self.error = str(exc)
            self.status.set('Setup needs attention')
            self.log(str(exc))
            if self.page == 'Connect':
                self.show('Connect')

    def console(self):
        self.heading('Session details', 'Pairing PINs and messages from the mirroring component appear here.')
        controls = tk.Frame(self.content, bg=BG)
        controls.pack(fill='x', pady=(0, 12))
        self.button(controls, 'Export log', self.export).pack(side='left')
        self.link(controls, 'Clear', self.clear_log).pack(side='left', padx=10)
        self.link(controls, 'Back to Connect', lambda: self.show('Connect')).pack(side='right')
        panel = self.card(self.content)
        panel.pack(fill='x')
        self.log_widget = tk.Text(panel, bg=SURFACE, fg=TEXT, relief='flat', height=18,
                                  font=('DejaVu Sans Mono', 9), wrap='word', padx=14, pady=14)
        scrollbar = ttk.Scrollbar(panel, command=self.log_widget.yview)
        scrollbar.pack(side='right', fill='y')
        self.log_widget.configure(yscrollcommand=scrollbar.set)
        self.log_widget.pack(fill='x')
        self.log_widget.insert('end', '\n'.join(self.log_lines) + '\n')
        self.log_widget.configure(state='disabled')
        self.label(self.content, 'Logs can include pairing PINs and device details. Review them before sharing.',
                   9, MUTED, wraplength=650).pack(anchor='w', pady=12)

    def log(self, message):
        line = f'{datetime.now():%H:%M:%S}  {message}'
        self.log_lines.append(line)
        self.log_lines = self.log_lines[-1500:]
        if self.page == 'Console' and hasattr(self, 'log_widget') and self.log_widget.winfo_exists():
            self.log_widget.configure(state='normal')
            self.log_widget.insert('end', line + '\n')
            if int(self.log_widget.index('end-1c').split('.')[0]) > 1501:
                self.log_widget.delete('1.0', '2.0')
            self.log_widget.see('end')
            self.log_widget.configure(state='disabled')

    def clear_log(self):
        self.log_lines.clear()
        self.show('Console')

    def export(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension='.log', initialfile='asc-session.log')
        if path:
            try:
                Path(path).write_text('\n'.join(self.log_lines) + '\n')
                self.toast('Log exported')
            except OSError as exc:
                messagebox.showerror('Could not export log', str(exc), parent=self)

    def poll(self):
        self.poll_usb()
        for _ in range(200):
            try:
                kind, value = self.receiver.events.get_nowait()
            except queue.Empty:
                break
            if kind == 'log':
                self.log(value)
            elif kind == 'status':
                self.status.set(value)
            elif kind == 'exit':
                stopped = self.receiver.stopping
                self.receiver.acknowledge_exit()
                self.status.set('Not sharing')
                self.error = '' if stopped or value == 0 else 'The receiver stopped unexpectedly. Run a check or view session details.'
                self.log(f'Receiver exited with code {value}.')
                if self.page == 'Connect' and not self.closing:
                    self.show('Connect')
        try:
            kind, result = self.diagnostic_events.get_nowait()
            self.checking = False
            if kind == 'checks':
                self.diagnostics = result
                if all(c.state != 'action' for c in result):
                    self.error = ''
                if self.page == 'Help':
                    position = self.canvas.yview()[0]
                    self.show('Help')
                    self.update_idletasks()
                    self.canvas.yview_moveto(position)
            else:
                if self.page == 'Help':
                    self.show('Help')
                self.toast(f'Check failed: {result}')
        except queue.Empty:
            pass
        if self.closing and self.receiver.process is None:
            self.destroy()
            return
        self.after(100, self.poll)

    def poll_usb(self):
        try:
            generation, state = self.usb_events.get_nowait()
            self.usb_busy = False
            if generation == self.usb_generation and self.usb_assistant:
                changed = state != self.usb_state
                previous = self.usb_state.code
                self.usb_state = state
                if (state.code == 'paired' and previous != 'paired' and self.vars['auto_prepare'].get()
                        and self.receiver.process is None and self.engine_available()):
                    self.toggle()
                if changed and self.page == 'Connect' and self.connection_method == 'usb':
                    self.show('Connect')
        except queue.Empty:
            pass
        if (self.usb_assistant and not self.usb_busy and not self.closing
                and self.page == 'Connect' and self.connection_method == 'usb'
                and time.monotonic() >= self.usb_next_scan):
            self.usb_busy = True
            self.usb_next_scan = time.monotonic()+4
            assistant, generation = self.usb_assistant, self.usb_generation
            def worker():
                try:
                    state = assistant.scan()
                except Exception:
                    state = UsbState('error', 'USB check could not finish', 'Check your cable and USB support, then try again.')
                self.usb_events.put((generation, state))
            threading.Thread(target=worker, daemon=True).start()

    def close(self):
        self.closing = True
        self.pause_usb()
        if self.receiver.process is not None:
            self.receiver.stop()
            self.status.set('Stopping receiver…')
        else:
            self.destroy()
