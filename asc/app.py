# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""ASC: a quiet, task-focused interface using Python's standard desktop toolkit."""
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
import queue
import sys
import time
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser
from . import __version__
from .backend import Receiver, Settings, load_settings, save_settings
from .dependencies import plan_steps, run_steps
from .diagnostics import Check, check_system
from .errors import report_crash
from .widgets import SoftButton, Switch, blend
from .usb import UsbAssistant, UsbState
from .platforms import find_engine, icon_path, platform_name, setup_command, usb_setup_command
from .profiles import PROFILES, find_profile, profile_for
from .theme import (BG, SURFACE, SURFACE_RAISED, TEXT, MUTED, BORDER, ACCENT, ACCENT_HOVER,
                     SOFT, SECONDARY_FILL, SECONDARY_HOVER, CODE_BG, ENTRY_BORDER)

INSTALL = setup_command()


class App(tk.Tk):
    def __init__(self):
        try:
            super().__init__(className='ASC')
        except tk.TclError as exc:
            raise RuntimeError('No desktop display is available. Run ASC from your desktop terminal.') from exc
        self.title('ASC — Apple Screen Capture')
        self.geometry('1000x760')
        self.minsize(760, 600)
        self.configure(bg=BG)
        self.set_window_icon()
        self.settings, warning = load_settings()
        self.vars = {k: (tk.BooleanVar(value=v) if isinstance(v, bool) else tk.StringVar(value=v))
                     for k, v in asdict(self.settings).items()}
        self.receiver = Receiver()
        self.diagnostic_events = queue.Queue()
        self.diagnostics = []
        self.checking = False
        self.install_events = queue.Queue()
        self.installing = False
        self.install_progress = ''
        self.closing = False
        self.page = 'Connect'
        self.nav = {}
        self.log_lines = []
        self.error = ''
        self.connection_method = 'wifi'
        self.usb_assistant = None
        self.usb_busy = False
        self.usb_generation = 0
        self.usb_next_scan = 0
        self.usb_events = queue.Queue()
        self.usb_state = UsbState('idle', 'Set up trust with a cable', 'Connect and unlock your iPhone to begin.')
        self.advanced_open = False
        self.toast_job = None
        self.status = tk.StringVar(value='Not connected')
        self.transition_job = None
        self.transition_offset = 0
        self.outgoing_body = None
        self.outgoing_window = None
        self.has_shown_page = False
        self.step_job = None
        self.progress_value = 0.0
        self.connect_card = None
        self.feedback = tk.StringVar()
        self.profile_value = tk.StringVar(value=profile_for(self.settings))
        self.profile_description = tk.StringVar()
        for key in ('resolution', 'fps', 'low_latency'):
            self.vars[key].trace_add('write', self.update_profile_label)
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
                          base=ACCENT if primary else SECONDARY_FILL, hover=ACCENT_HOVER if primary else SECONDARY_HOVER,
                          fg='white' if primary else TEXT, activeforeground='white' if primary else TEXT,
                          font=('DejaVu Sans', 10, 'bold'))

    def link(self, parent, text, command):
        return self.text_link(parent, text, command)

    def text_link(self, parent, text, command):
        return SoftButton(parent, text=text, command=command, motion=self.motion,
                          base=parent.cget('bg'), hover=SOFT, fg=ACCENT,
                          font=('DejaVu Sans', 10), padx=9, pady=6)

    def set_window_icon(self):
        try:
            if sys.platform == 'win32':
                self.iconbitmap(default=str(icon_path('ico')))
            else:
                self._icon_image = tk.PhotoImage(file=str(icon_path('png')))
                self.iconphoto(True, self._icon_image)
        except (tk.TclError, OSError):
            pass

    def mark(self, parent, size=36, bg=None):
        c = tk.Canvas(parent, width=size, height=size, bg=bg or parent.cget('bg'), highlightthickness=0)
        u = size / 40
        # Two open screen corners meeting at a single connection point.
        for points in [(8, 25, 8, 9, 25, 9), (15, 31, 32, 31, 32, 15)]:
            c.create_line(*(p*u for p in points), fill=ACCENT, width=max(2, size/12),
                          capstyle='round', joinstyle='round')
        c.create_polygon(16*u, 18*u, 22*u, 16*u, 24*u, 22*u, 18*u, 24*u, fill=ACCENT, outline=ACCENT)
        c.create_line(19*u, 22*u, 22*u, 19*u, fill='white', width=max(1, size/35), capstyle='round')
        return c

    def build_shell(self):
        header = tk.Frame(self, bg=SURFACE)
        header.pack(fill='x')
        brand = tk.Frame(header, bg=SURFACE)
        brand.pack(side='left', padx=28, pady=15)
        self.mark(brand, 35).pack(side='left', padx=(0, 7))
        self.label(brand, 'ASC', 20, bold=True).pack(side='left')
        self.label(brand, 'Apple Screen Capture', 10, MUTED).pack(side='left', padx=(8, 0), pady=(6, 0))
        for title in ['Connect', 'Preferences', 'Help']:
            btn = self.text_link(header, 'Settings' if title == 'Preferences' else title, lambda p=title: self.show(p))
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
        available = self.canvas.winfo_width()
        width = min(1440 if self.page == 'Connect' else 1080, available)
        self.canvas.itemconfigure(self.body_window, width=width)
        self.canvas.coords(self.body_window, max(0, (available-width)/2), self.transition_offset)
        if self.page == 'Connect' and self.connection_method == 'wifi' and self.connect_card and self.connect_card.winfo_exists():
            # Grow the working area on larger displays; keep laptop controls in reach.
            height = max(350, min(540, self.canvas.winfo_height()-250))
            if int(self.connect_card.cget('height')) != height:
                self.connect_card.configure(height=height)
        self.canvas.configure(scrollregion=(0, 0, available,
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

    def clear_outgoing(self):
        if self.outgoing_window is not None:
            self.canvas.delete(self.outgoing_window)
        if self.outgoing_body is not None:
            self.outgoing_body.destroy()
        self.outgoing_window = self.outgoing_body = None

    def show(self, page, animate=True, direction=None, preserve_scroll=False):
        position = self.canvas.yview()[0] if preserve_scroll else 0
        self.cancel_motion()
        if page != 'Connect' and self.usb_assistant:
            self.pause_usb()
        self.page = page
        self.feedback.set('')
        self.connect_card = None
        for child in self.body.winfo_children():
            child.destroy()
        selected = {'Pairing': 'Connect', 'Console': 'Help'}.get(page, page)
        for title, btn in self.nav.items():
            btn.configure(fg=TEXT if title == selected else MUTED,
                          font=('DejaVu Sans', 10, 'bold' if title == selected else 'normal'))
            btn.configure(width=106 if title != 'Help' else 72)
        self.content = tk.Frame(self.body, bg=BG)
        self.content.pack(fill='x', padx=32, pady=(22, 18))
        {'Connect': self.connect, 'Preferences': self.preferences, 'Help': self.help,
         'Pairing': self.pairing, 'Console': self.console}[page]()
        self.canvas.yview_moveto(position)
        if animate and self.has_shown_page and self.motion():
            self.animate_page()
        else:
            self.layout_body()
        self.has_shown_page = True

    def cancel_motion(self):
        for attr in ('transition_job', 'step_job'):
            job = getattr(self, attr, None)
            if job:
                self.after_cancel(job)
                setattr(self, attr, None)
        self.transition_offset = 0
        self.clear_outgoing()

    def animate_page(self):
        # Short vertical settle, independent of window width. No duplicated pages,
        # giant horizontal travel, nested update loop, or animation while idle.
        began = time.monotonic()
        def frame():
            self.transition_job = None
            t = min(1, (time.monotonic()-began)/.14) if self.motion() else 1
            self.transition_offset = round(6*(1-t)**3)
            self.layout_body()
            if t < 1:
                self.transition_job = self.after(16, frame)
        frame()

    def pairing(self):
        self.heading('Pairing code', 'Enter this code on your iPhone when it asks for an AirPlay code.')
        panel = self.card(self.content)
        panel.pack(fill='x')
        code = self.receiver.pairing_pin if self.receiver.running else None
        self.label(panel, 'YOUR CONNECTION CODE', 9, ACCENT, bold=True).pack(pady=(30, 8))
        self.label(panel, code or '— — — —', 40, bold=True).pack(pady=10)
        detail = 'Keep this code private. It changes when you start a new session.' if code else ('Pairing codes are off in Settings.' if self.receiver.running else 'Start mirroring to get a new code.')
        self.label(panel, detail, 10, MUTED, wraplength=550).pack(pady=(4, 18))
        self.copy_code_button = self.button(panel, 'Copy code', self.copy_code, True)
        self.copy_code_button.pack(pady=(0, 26))
        self.copy_code_button.configure(state='normal' if code else 'disabled')
        self.link(self.content, 'Back', lambda: self.show('Connect')).pack(side='left', pady=16)
        self.link(self.content, 'Connection log', lambda: self.show('Console')).pack(side='right', pady=16)

    def copy_code(self):
        if self.receiver.running and self.receiver.pairing_pin:
            self.clipboard_clear()
            self.clipboard_append(self.receiver.pairing_pin)
            self.copy_code_button.confirm('Copied')

    def heading(self, title, subtitle):
        self.label(self.content, title, 20, bold=True).pack(anchor='w')
        self.label(self.content, subtitle, 10, MUTED, wraplength=650,
                   justify='left').pack(anchor='w', pady=(7, 16))

    def card(self, parent):
        return tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)

    def engine_available(self):
        # Checks only the engine path itself, bypassing full Settings.validate()
        # so an unrelated bad field elsewhere in the form (e.g. a cleared
        # Receiver name, not yet saved) can't be misreported as a missing engine.
        try:
            find_engine(self.vars['engine'].get())
            return True
        except OSError:
            return False

    def connect(self):
        top = tk.Frame(self.content, bg=BG)
        top.pack(fill='x', pady=(0, 20))
        title = tk.Frame(top, bg=BG)
        title.pack(side='left')
        self.label(title, 'Connect your iPhone', 20, bold=True).pack(anchor='w')
        self.label(title, 'Follow the steps below to share your screen.', 10, MUTED).pack(anchor='w', pady=(5, 0))
        methods = tk.Frame(top, bg=BG)
        methods.pack(side='right', anchor='center')
        for key, name in [('wifi', 'Wi-Fi'), ('usb', 'USB setup')]:
            self.button(methods, name, lambda method=key: self.choose_method(method),
                        primary=self.connection_method == key).pack(side='left', padx=(5, 0))
        if self.connection_method == 'usb':
            self.usb_guide()
            return
        card = self.connect_card = self.card(self.content)
        card.configure(height=350)
        card.pack(fill='x')
        card.pack_propagate(False)
        # A stable split surface: only the illustration and instruction text change.
        self.preview = tk.Canvas(card, bg=SURFACE_RAISED, highlightthickness=0)
        self.preview.place(relx=.60, rely=0, relwidth=.40, relheight=1)
        self.preview.bind('<Configure>', lambda _: self.draw_phone())
        words = tk.Frame(card, bg=SURFACE)
        words.place(relx=0, rely=0, relwidth=.60, relheight=1)
        identity = tk.Frame(words, bg=SURFACE)
        identity.pack(side='bottom', fill='x', padx=26, pady=(0, 20))
        tk.Frame(identity, height=1, bg=BORDER).pack(fill='x', pady=(0, 14))
        self.label(identity, 'Receiver', 9, MUTED).pack(side='left')
        self.label(identity, self.active_name if self.receiver.process else self.vars['name'].get(), 10, bold=True).pack(side='left', padx=10)
        self.link(identity, 'Change', lambda: self.show('Preferences')).pack(side='right')
        instruction_area = tk.Frame(words, bg=SURFACE)
        instruction_area.pack(fill='both', expand=True, padx=26, pady=(16, 8))
        instruction = tk.Frame(instruction_area, bg=SURFACE)
        instruction.place(relx=0, rely=.5, anchor='w', relwidth=1, height=260)
        self.stage_badge = self.label(instruction, '', 9, ACCENT, bold=True)
        self.stage_badge.pack(anchor='w')
        self.stage_title = self.label(instruction, '', 19, bold=True, justify='left', height=2)
        self.stage_title.pack(anchor='w', fill='x', pady=(12, 6))
        self.stage_detail = self.label(instruction, '', 10, MUTED, justify='left', height=3)
        self.stage_detail.pack(anchor='w', fill='x')
        instruction.bind('<Configure>', lambda e: [label.configure(wraplength=max(160, e.width)) for label in (self.stage_title, self.stage_detail)])
        actions = tk.Frame(instruction, bg=SURFACE)
        actions.pack(anchor='w', pady=(18, 0))
        self.start_button = self.button(actions, 'Start', self.home_action, primary=True)
        self.start_button.configure(width=150)
        self.start_button.pack(side='left', padx=(0, 8))
        self.stop_button = self.link(actions, 'Stop', self.toggle)
        self.stop_button.pack(side='left')
        guide = tk.Frame(self.content, bg=BG)
        guide.pack(fill='x', pady=(20, 0))
        self.step_labels = []
        for i, name in enumerate(['Get ready', 'Choose ASC']):
            guide.columnconfigure(i, weight=1, uniform='guide')
            cell = tk.Frame(guide, bg=BG)
            cell.grid(row=0, column=i, sticky='ew', padx=(0, 12))
            label = self.label(cell, f'{i+1:02d}   {name}', 9)
            label.pack(anchor='w')
            self.step_labels.append(label)
        self.progress = tk.Canvas(self.content, bg=BORDER, height=3, highlightthickness=0)
        self.progress.pack(fill='x', pady=(14, 0))
        self.progress.bind('<Configure>', lambda _: self.draw_progress())
        foot = tk.Frame(self.content, bg=BG)
        foot.pack(fill='x', pady=(12, 0))
        self.label(foot, 'Your screen opens in a separate window.', 9, MUTED).pack(side='left')
        self.link(foot, 'Need help?', lambda: self.show('Help')).pack(side='right')
        self.refresh_step(animate=False)

    def connection_copy(self):
        active = self.receiver.process is not None
        stage = 0 if active else -1
        if self.receiver.stopping:
            return stage, 'FINISHING', 'Wrapping up…', 'Your connection is closing safely.', 'Stopping…'
        if self.error:
            return stage, 'CONNECTION HELP', 'Let’s reconnect.', self.error, 'Get help'
        if not active:
            if not self.engine_available():
                return -1, 'GET STARTED', 'One quick setup.', 'Set up the mirroring component once, then you’re ready to share.', 'Set up'
            return -1, 'STEP 1 OF 2', 'Get ready.', 'Connect your iPhone and this computer to the same Wi-Fi, then open Control Center.', 'Start'
        return 0, 'STEP 2 OF 2', 'Choose your receiver.', \
            f'Tap the two overlapping rectangles in Control Center, then choose “{self.active_name}”. If asked for an AirPlay code, select Show code.', \
            'Show code'

    def refresh_step(self, animate=True):
        if self.step_job:
            self.after_cancel(self.step_job)
            self.step_job = None
        stage, badge, title, detail, action = self.connection_copy()
        self.stage_badge.configure(text=badge)
        self.stage_title.configure(text=title)
        self.stage_detail.configure(text=detail)
        self.start_button.configure(text=action, state='disabled' if self.receiver.stopping else 'normal')
        self.start_button.configure(width=150)
        self.stop_button.configure(state='normal' if stage >= 0 and not self.receiver.stopping else 'disabled')
        if stage < 0:
            self.stop_button.pack_forget()
        else:
            self.stop_button.pack(side='left')
        target = (stage+2)/2 if stage >= 0 else .5
        for i, label in enumerate(self.step_labels):
            label.configure(fg=ACCENT if i <= stage+1 else MUTED)
        self.draw_phone()
        start, began = self.progress_value, time.monotonic()
        moving = animate and self.motion()
        def frame():
            self.step_job = None
            t = min(1, (time.monotonic()-began)/.16) if moving and self.motion() else 1
            eased = 1-(1-t)**3
            self.progress_value = start+(target-start)*eased
            # Fade only the two changing lines; surrounding layout never moves.
            self.stage_title.configure(fg=blend(SURFACE, TEXT, .65+.35*eased))
            self.stage_detail.configure(fg=blend(SURFACE, MUTED, .65+.35*eased))
            self.draw_progress()
            if t < 1:
                self.step_job = self.after(16, frame)
        frame()

    def draw_progress(self):
        if hasattr(self, 'progress') and self.progress.winfo_exists():
            self.progress.delete('all')
            self.progress.create_rectangle(0, 0, self.progress.winfo_width()*self.progress_value, 3, fill=ACCENT, outline='')

    def draw_phone(self):
        c = self.preview
        if not c.winfo_exists():
            return
        c.delete('all')
        w, h = c.winfo_width(), c.winfo_height()
        scale = min(w/340, h/410)
        ox, oy = (w-340*scale)/2, (h-410*scale)/2
        def xy(*values):
            return [v*scale+(ox if i%2 == 0 else oy) for i,v in enumerate(values)]
        def rect(x,y,right,bottom,r,fill,outline=''):
            c.create_polygon(*xy(x+r,y,right-r,y,right,y,right,y+r,right,bottom-r,right,bottom,right-r,bottom,x+r,bottom,x,bottom,x,bottom-r,x,y+r,x,y), smooth=True, splinesteps=24, fill=fill, outline=outline, width=1)
        def text(x,y,value,size=10,fill='white',bold=False):
            c.create_text(*xy(x,y),text=value,fill=fill,font=('DejaVu Sans',max(7,round(size*scale)),'bold' if bold else 'normal'))
        c.create_oval(*xy(-10,40,350,400),outline='#293b61')
        c.create_oval(*xy(25,75,315,365),outline='#293b61')
        rect(96,44,244,344,24,'#080e1c','#5a6f9b')
        rect(103,52,237,336,18,'#354fbb')
        for i in range(220):
            c.create_line(*xy(105,75+i,235,75+i),fill=blend('#4669df','#8778d8',i/219),width=max(1,scale*1.5))
        rect(145,58,195,71,7,'#080e1c')
        active = self.receiver.process is not None
        if not active:
            text(170,121,'9:41',29,bold=True)
            text(170,148,'Ready to share',9)
            for x in (116,153,190):
                rect(x,249,x+30,279,7,'#c4d2ff')
        else:
            for x,y in ((117,105),(174,105),(117,165),(174,165)):
                rect(x,y,x+47,y+45,10,'#c4d2ff')
            c.create_rectangle(*xy(128,178,148,193),outline='#28408f',width=2)
            c.create_rectangle(*xy(134,184,154,199),outline='#28408f',width=2)
            rect(113,237,227,292,10,'#f1f4ff')
            text(170,256,self.active_name[:12],11,'#28408f',True)
            text(170,277,'Tap to connect',8,'#596b9a')
        c.create_line(*xy(148,324,192,324),fill='white',width=3,capstyle='round')
        text(170,378,'iPhone & iPad',10,'#c3d0f0')

    def choose_method(self, method):
        if method != self.connection_method and self.usb_assistant:
            self.pause_usb()
        self.connection_method = method
        self.show('Connect')

    def home_action(self):
        if self.receiver.stopping:
            return
        if self.receiver.process is not None:
            self.show('Pairing')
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
            self.button(actions, 'Find iPhone', self.begin_usb, True).pack(side='left')
        elif self.usb_state.code in ('denied', 'waiting', 'failed'):
            self.button(actions, 'Try again', self.retry_usb, True).pack(side='left')
        if self.usb_assistant:
            self.link(actions, 'Stop search', self.stop_usb).pack(side='left', padx=8)
        if self.usb_state.code == 'unavailable':
            usb_steps = plan_steps([Check('USB trust tools', 'action', '')])
            if usb_steps or self.installing:
                install_row = tk.Frame(panel, bg=SURFACE)
                install_row.pack(anchor='w', padx=20, pady=(0, 6))
                install_button = self.button(
                    install_row, 'Installing…' if self.installing else 'Install now',
                    lambda: self.install_dependencies([Check('USB trust tools', 'action', '')]), primary=True)
                install_button.pack(side='left')
                install_button.configure(state='disabled' if self.installing else 'normal')
                if self.installing:
                    self.label(install_row, self.install_progress, 9, MUTED).pack(side='left', padx=12)
            self.link(panel, 'Copy USB install command', self.copy_usb_install).pack(anchor='w', padx=17, pady=(0, 10))
        if self.usb_state.code == 'paired':
            self.button(panel, 'Use Wi-Fi', self.continue_wifi, True).pack(anchor='w', padx=24, pady=(0, 16))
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
        self.clipboard_append(usb_setup_command())
        self.toast('USB install command copied')

    def prepare_on_launch(self):
        if not self.closing and self.receiver.process is None:
            self.toggle()

    def entry(self, parent, key):
        return tk.Entry(parent, textvariable=self.vars[key], bg=SURFACE, fg=TEXT,
                        insertbackground=ACCENT, relief='flat', font=('DejaVu Sans', 11),
                        highlightthickness=1, highlightbackground=ENTRY_BORDER, highlightcolor=ACCENT)

    def switch_row(self, parent, title, subtitle, key):
        row = tk.Frame(parent, bg=parent.cget('bg'))
        row.pack(fill='x', padx=20, pady=13)
        words = tk.Frame(row, bg=row.cget('bg'))
        words.pack(side='left', fill='x', expand=True)
        self.label(words, title, 10, bold=True).pack(anchor='w')
        self.label(words, subtitle, 9, MUTED, wraplength=460, justify='left').pack(anchor='w', pady=(4, 0))
        Switch(row, self.vars[key], self.motion, row.cget('bg')).pack(side='right', padx=(18, 0))

    def update_profile_label(self, *_):
        # Matching reads only quality fields; unfinished edits to the name must
        # not break a quality selector callback.
        from types import SimpleNamespace
        values = SimpleNamespace(**{key: self.vars[key].get() for key in ('resolution', 'fps', 'low_latency')})
        name = profile_for(values)
        self.profile_value.set(name)
        detail = find_profile(name).description if name != 'Custom' else 'Custom quality settings. Actual frame rate and delay depend on your device and connection.'
        self.profile_description.set(detail)

    def select_profile(self, _=None):
        name = self.profile_value.get()
        if name == 'Custom':
            self.update_profile_label()
            return
        # Keep all other in-progress edits unchanged, including a partially
        # typed receiver name. Full validation happens when the user saves.
        requested = find_profile(name)
        for key in ('resolution', 'fps', 'low_latency'):
            self.vars[key].set(getattr(requested, key))
        self.update_profile_label()
        self.toast('Preset selected. Save, then restart the receiver to apply it.')

    def preferences(self):
        self.heading('Make it yours.', 'A few useful choices. Changes apply the next time you start mirroring.')
        presets = self.card(self.content)
        presets.pack(fill='x', pady=(0, 14))
        row = tk.Frame(presets, bg=SURFACE)
        row.pack(fill='x', padx=20, pady=(16, 8))
        self.label(row, 'Use it for', 10, bold=True).pack(side='left')
        self.profile_picker = ttk.Combobox(row, textvariable=self.profile_value,
                                          values=[p.name for p in PROFILES]+['Custom'],
                                          state='readonly', width=15)
        self.profile_picker.pack(side='right')
        self.profile_picker.bind('<<ComboboxSelected>>', self.select_profile)
        self.update_profile_label()
        self.label(presets, textvariable=self.profile_description, size=9, color=MUTED,
                   wraplength=660, justify='left').pack(anchor='w', padx=20, pady=(0, 16))
        panel = self.card(self.content)
        panel.pack(fill='x')
        self.label(panel, 'Receiver name', 10, bold=True).pack(anchor='w', padx=20, pady=(18, 6))
        self.entry(panel, 'name').pack(fill='x', padx=20, ipady=7)
        self.label(panel, 'This appears in your device’s Screen Mirroring list.', 9, MUTED).pack(anchor='w', padx=20, pady=(6, 15))
        tk.Frame(panel, bg=BORDER, height=1).pack(fill='x', padx=20)
        self.switch_row(panel, 'Sound', 'Play your device’s sound through this computer.', 'audio')
        self.switch_row(panel, 'Pairing code', 'Ask new devices for the code shown in ASC.', 'pin')
        self.switch_row(panel, 'Start automatically', 'On launch or after USB trust. Choose ASC on your phone to mirror.', 'auto_prepare')
        self.switch_row(panel, 'Reduce motion', 'Use instant transitions for buttons and switches.', 'reduced_motion')
        self.link(self.content, ('Hide extra settings' if self.advanced_open else 'More settings'), self.toggle_advanced).pack(anchor='w', pady=(12, 8))
        if self.advanced_open:
            advanced = self.card(self.content)
            advanced.pack(fill='x')
            quality = tk.Frame(advanced, bg=SURFACE)
            quality.pack(fill='x', padx=20, pady=18)
            for key, label, values in [('resolution', 'Resolution', ('960x540', '1280x720', '1920x1080')),
                                       ('fps', 'Frame rate', ('30', '60'))]:
                field = tk.Frame(quality, bg=SURFACE)
                field.pack(side='left', padx=(0, 25))
                self.label(field, label, 9, MUTED).pack(anchor='w', pady=(0, 6))
                ttk.Combobox(field, textvariable=self.vars[key], values=values, state='readonly', width=15).pack()
            self.switch_row(advanced, 'Compatibility video', 'Use software decoding and a video output for your operating system.', 'compatibility_video')
            self.switch_row(advanced, 'Lower video latency', 'May affect audio and video synchronization.', 'low_latency')
            self.label(advanced, 'Mirroring component location (optional)', 10, bold=True).pack(anchor='w', padx=20, pady=(8, 7))
            self.entry(advanced, 'engine').pack(fill='x', padx=20, ipady=7)
            self.link(advanced, 'Choose file', self.browse).pack(anchor='w', padx=14, pady=(5, 13))
        self.save_button = self.button(self.content, 'Save', self.save, primary=True)
        self.save_button.pack(anchor='w', pady=(12, 0))

    def toggle_advanced(self):
        self.advanced_open = not self.advanced_open
        self.show('Preferences', animate=False, preserve_scroll=True)

    def snapshot(self):
        settings = Settings(**{key: value.get() for key, value in self.vars.items()})
        settings.validate()
        return settings

    def save(self):
        try:
            self.settings = self.snapshot()
            save_settings(self.settings)
            self.log('Preferences saved. They apply to the next session.')
            self.toast('Settings saved')
            if self.page == 'Preferences':
                self.save_button.confirm('Saved')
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
        self.label(self.content, 'The Linux .deb installs its required packages. Windows and macOS source previews need UxPlay set up separately.',
                   9, MUTED, wraplength=650, justify='left').pack(anchor='w')
        command = tk.Text(self.content, height=3, bg=CODE_BG, fg=TEXT, relief='flat',
                          font=('DejaVu Sans Mono', 9), wrap='word', padx=12, pady=12)
        command.insert('1.0', INSTALL)
        command.configure(state='disabled')
        command.pack(fill='x', pady=(9, 4))
        install_steps = plan_steps(self.diagnostics)
        if install_steps or self.installing:
            install_row = tk.Frame(self.content, bg=BG)
            install_row.pack(fill='x', pady=(4, 0))
            install_button = self.button(install_row, 'Installing…' if self.installing else 'Install now',
                                         lambda: self.install_dependencies(self.diagnostics), primary=True)
            install_button.pack(side='left')
            install_button.configure(state='disabled' if self.installing else 'normal')
            if self.installing:
                self.label(install_row, self.install_progress, 9, MUTED).pack(side='left', padx=12)
        actions = tk.Frame(self.content, bg=BG)
        actions.pack(fill='x', pady=(10, 0))
        self.link(actions, 'Copy command', self.copy_install).pack(side='left')
        self.link(actions, 'Connection log', lambda: self.show('Console')).pack(side='left', padx=10)
        self.link(actions, 'More help ↗', lambda: webbrowser.open('https://github.com/FDH2/UxPlay#readme')).pack(side='left')
        self.label(self.content, 'About ASC', 11, bold=True).pack(anchor='w', pady=(24, 8))
        self.label(self.content, f'ASC {__version__} · Free software under the GNU GPLv3 license.\nNo account, ads, subscriptions, or app telemetry. Mirroring stays on your local network.\nFor iPhone and iPad. Linux preview; Windows and macOS source support is experimental.\nScreen and audio only; remote touch control is not included.',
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

    def install_dependencies(self, checks):
        if self.installing:
            self.toast('Already installing — please wait')
            return
        steps = plan_steps(checks)
        if not steps:
            self.toast('No automatic install available here')
            return
        self.installing = True
        self.install_progress = f'Step 1 of {len(steps)}: {steps[0].description}'
        self.show(self.page, animate=False)
        threading.Thread(target=run_steps, args=(steps, self.install_events), daemon=True).start()

    def browse(self):
        path = filedialog.askopenfilename(parent=self, title='Choose the UxPlay executable')
        if path:
            self.vars['engine'].set(path)

    def toggle(self):
        if self.receiver.process is not None:
            self.receiver.stop()
            self.status.set('Stopping receiver…')
            if self.page == 'Connect' and self.connection_method == 'wifi':
                self.refresh_step()
            return
        try:
            settings = self.snapshot()
            self.receiver.start(settings)
            self.active_name = settings.name.strip()
            self.error = ''
            self.log(f'Receiver started as “{self.active_name}”. Select it in Screen Mirroring.')
            self.status.set('Waiting for device')
            if self.page == 'Connect' and self.connection_method == 'wifi':
                self.refresh_step()
        except (OSError, ValueError, RuntimeError) as exc:
            self.error = str(exc)
            self.status.set('Setup needs attention')
            self.log(str(exc))
            if self.page == 'Connect' and self.connection_method == 'wifi':
                self.refresh_step()

    def console(self):
        self.heading('Connection log', 'Pairing codes and messages from the mirroring component appear here.')
        controls = tk.Frame(self.content, bg=BG)
        controls.pack(fill='x', pady=(0, 12))
        self.button(controls, 'Save log', self.export).pack(side='left')
        self.link(controls, 'Clear', self.clear_log).pack(side='left', padx=10)
        self.link(controls, 'Back', lambda: self.show('Connect')).pack(side='right')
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
                if 'Begin streaming to GStreamer video pipeline' in value:
                    self.status.set('Video received')
                elif 'connection request from' in value.lower():
                    self.status.set('Device connected')
            elif kind == 'status':
                self.status.set(value)
            elif kind == 'exit':
                stopped = self.receiver.stopping
                self.receiver.acknowledge_exit()
                self.status.set('Not connected')
                self.error = '' if stopped or value == 0 else 'The receiver stopped unexpectedly. Run a check or view session details.'
                self.log(f'Receiver exited with code {value}.')
                if self.page in ('Connect', 'Pairing') and not self.closing:
                    if self.page == 'Connect' and self.connection_method == 'wifi':
                        self.refresh_step()
                    else:
                        self.show(self.page, animate=False)
        try:
            kind, result = self.diagnostic_events.get_nowait()
            self.checking = False
            if kind == 'checks':
                self.diagnostics = result
                if all(c.state != 'action' for c in result):
                    self.error = ''
                if self.page == 'Help':
                    position = self.canvas.yview()[0]
                    self.show('Help', animate=False)
                    self.update_idletasks()
                    self.canvas.yview_moveto(position)
            else:
                if self.page == 'Help':
                    self.show('Help', animate=False)
                self.toast(f'Check failed: {result}')
        except queue.Empty:
            pass
        for _ in range(200):
            try:
                kind, value = self.install_events.get_nowait()
            except queue.Empty:
                break
            if kind == 'progress':
                self.install_progress = value
                self.log(value)
            elif kind == 'log':
                self.log(value)
            elif kind == 'done':
                self.installing = False
                self.install_progress = ''
                self.toast('Install finished')
                self.run_checks()
                self.show(self.page, animate=False)
            elif kind == 'error':
                self.installing = False
                self.install_progress = ''
                self.toast(f'Install failed: {value}')
                self.show(self.page, animate=False)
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
                    self.show('Connect', animate=False)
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

    def on_callback_exception(self, exc_type, exc_value, exc_tb):
        # Tkinter's default hook just prints to stderr, which a windowed
        # frozen build has none of - any button/timer callback that raises
        # would otherwise fail completely silently.
        report_crash(exc_value, 'ASC ran into a problem')

    def close(self):
        self.closing = True
        self.cancel_motion()
        self.pause_usb()
        if self.installing:
            messagebox.showinfo(
                'Install still running',
                'An install is still running in the background — it will keep going after ASC closes.',
                parent=self)
        if self.receiver.process is not None:
            self.receiver.stop()
            self.status.set('Stopping receiver…')
        else:
            self.destroy()
