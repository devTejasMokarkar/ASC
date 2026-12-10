# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""Small interaction-only animations; no animation loop runs while idle."""
import time
import tkinter as tk


def blend(start, end, fraction):
    a = tuple(int(start[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(end[i:i + 2], 16) for i in (1, 3, 5))
    return '#' + ''.join(f'{round(x + (y-x)*fraction):02x}' for x, y in zip(a, b))


class SoftButton(tk.Button):
    def __init__(self, parent, *, motion, base, hover, **kwargs):
        super().__init__(parent, bg=base, activebackground=hover, relief='flat', bd=0,
                         highlightthickness=2, highlightbackground=parent.cget('bg'),
                         highlightcolor='#167660', cursor='hand2', padx=19, pady=10, **kwargs)
        self.motion, self.base, self.hover = motion, base, hover
        self.job = None
        self.bind('<Enter>', lambda _: self.fade(self.hover))
        self.bind('<Leave>', lambda _: self.fade(self.base))
        self.bind('<Destroy>', self.cancel, add='+')

    def cancel(self, _=None):
        if self.job:
            self.after_cancel(self.job)
            self.job = None

    def fade(self, target):
        self.cancel()
        start = self.cget('bg')
        began = time.monotonic()
        def step():
            self.job = None
            t = min(1, (time.monotonic() - began) / .12) if self.motion() else 1
            self.configure(bg=blend(start, target, 1-(1-t)**3))
            if t < 1:
                self.job = self.after(16, step)
        step()


class Switch(tk.Canvas):
    def __init__(self, parent, variable, motion, bg):
        super().__init__(parent, width=42, height=26, bg=bg, highlightthickness=0,
                         takefocus=True, cursor='hand2')
        self.variable, self.motion = variable, motion
        self.position = float(variable.get())
        self.job = None
        self.trace = variable.trace_add('write', self.animate)
        self.bind('<Button-1>', self.toggle)
        self.bind('<space>', self.toggle)
        self.bind('<Return>', self.toggle)
        self.bind('<FocusIn>', lambda _: self.draw())
        self.bind('<FocusOut>', lambda _: self.draw())
        self.bind('<Destroy>', self.cleanup)
        self.draw()

    def toggle(self, _=None):
        self.focus_set()
        self.variable.set(not self.variable.get())
        return 'break'

    def draw(self):
        self.delete('all')
        color = blend('#d9dfe2', '#167660', self.position)
        self.create_line(13, 13, 29, 13, width=22, fill=color, capstyle='round')
        x = 5 + 16 * self.position
        self.create_oval(x, 5, x+16, 21, fill='white', outline='white')
        if self.focus_get() == self:
            self.create_rectangle(1, 1, 41, 25, outline='#167660')

    def animate(self, *_):
        if self.job:
            self.after_cancel(self.job)
        start, target, began = self.position, float(self.variable.get()), time.monotonic()
        def step():
            self.job = None
            t = min(1, (time.monotonic()-began)/.16) if self.motion() else 1
            self.position = start + (target-start) * (1-(1-t)**3)
            self.draw()
            if t < 1:
                self.job = self.after(16, step)
        step()

    def cleanup(self, _=None):
        if self.job:
            self.after_cancel(self.job)
        self.variable.trace_remove('write', self.trace)
