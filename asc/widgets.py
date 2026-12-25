# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""Small interaction-only animations; no animation loop runs while idle."""
import time
import tkinter as tk

from .theme import ACCENT, DISABLED_FILL, DISABLED_TEXT, SWITCH_OFF


def blend(start, end, fraction):
    a = tuple(int(start[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(end[i:i + 2], 16) for i in (1, 3, 5))
    return '#' + ''.join(f'{round(x + (y-x)*fraction):02x}' for x, y in zip(a, b))


class SoftButton(tk.Canvas):
    """Consistent rounded control with keyboard access and finite hover animation."""
    def __init__(self, parent, *, motion, base, hover, text='', command=None,
                 fg='#17223a', activeforeground=None, font=('DejaVu Sans', 10, 'bold'), padx=18, pady=8):
        super().__init__(parent, bg=parent.cget('bg'), highlightthickness=0, takefocus=True, cursor='hand2')
        self.motion, self.base, self.hover = motion, base, hover
        self.text, self.command, self.foreground = text, command, fg
        self.font_spec, self.padx, self.pady = font, padx, pady
        self.face, self.state, self.pressed = base, 'normal', False
        self.job = self.confirm_job = None
        self.original_label = None
        self.bind('<Enter>', lambda _: self.fade(self.hover))
        self.bind('<Leave>', self.leave)
        self.bind('<ButtonPress-1>', self.press)
        self.bind('<ButtonRelease-1>', self.release)
        self.bind('<space>', lambda _: self.invoke())
        self.bind('<Return>', lambda _: self.invoke())
        self.bind('<FocusIn>', lambda _: self.draw())
        self.bind('<FocusOut>', lambda _: self.draw())
        self.bind('<Configure>', lambda _: self.draw())
        self.bind('<Destroy>', self.cleanup)
        self.resize()

    def resize(self):
        item = self.create_text(0, 0, text=self.text or ' ', font=self.font_spec)
        box = self.bbox(item)
        self.delete(item)
        super().configure(width=box[2]-box[0]+2*self.padx+6, height=box[3]-box[1]+2*self.pady+6)
        self.draw()

    def configure(self, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        resize = False
        for key, attr in [('text', 'text'), ('font', 'font_spec'), ('fg', 'foreground'), ('state', 'state')]:
            if key in kw:
                if key == 'text' and self.confirm_job:
                    self.after_cancel(self.confirm_job)
                    self.confirm_job = None
                    self.original_label = None
                setattr(self, attr, kw.pop(key))
                resize |= key in ('text', 'font')
        if 'bg' in kw:
            self.base = self.face = kw.pop('bg')
        kw.pop('activeforeground', None)
        result = super().configure(**kw) if kw else None
        self.resize() if resize else self.draw()
        return result

    config = configure

    def cget(self, key):
        return {'text': self.text, 'font': self.font_spec, 'fg': self.foreground, 'state': self.state}.get(key) if key in ('text','font','fg','state') else super().cget(key)

    def draw(self):
        self.delete('all')
        w, h = int(super().cget('width')), int(super().cget('height'))
        r, x, y, right, bottom = 9, 3, 3, w-3, h-3
        self.create_polygon(x+r,y,right-r,y,right,y,right,y+r,right,bottom-r,right,bottom,
                            right-r,bottom,x+r,bottom,x,bottom,x,bottom-r,x,y+r,x,y,
                            smooth=True, splinesteps=18,
                            fill=(self.base if self.base == super().cget('bg') else DISABLED_FILL) if self.state == 'disabled' else self.face,
                            outline=ACCENT if self.focus_get() == self else '', width=2)
        self.create_text(w/2, h/2+int(self.pressed), text=self.text, font=self.font_spec,
                         fill=DISABLED_TEXT if self.state == 'disabled' else self.foreground)

    def press(self, _):
        if self.state != 'disabled':
            self.focus_set()
            self.pressed = True
            self.draw()

    def release(self, event):
        pressed, self.pressed = self.pressed, False
        self.draw()
        if pressed and 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height():
            self.invoke()

    def leave(self, _):
        self.pressed = False
        self.fade(self.base)

    def invoke(self):
        if self.state != 'disabled' and self.command:
            self.command()
        return 'break'

    def cancel(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None

    def cleanup(self, _=None):
        self.cancel()
        if self.confirm_job:
            self.after_cancel(self.confirm_job)
            self.confirm_job = None

    def confirm(self, label, duration=1400):
        original = self.original_label if self.original_label is not None else self.text
        width = super().cget('width')
        self.configure(text=label)
        self.original_label = original
        super().configure(width=width)
        self.draw()
        def restore():
            self.confirm_job = None
            self.original_label = None
            self.configure(text=original)
            super(SoftButton, self).configure(width=width)
            self.draw()
        self.confirm_job = self.after(duration, restore)

    def fade(self, target):
        self.cancel()
        start, began = self.face, time.monotonic()
        def step():
            self.job = None
            t = min(1, (time.monotonic()-began)/.12) if self.motion() else 1
            self.face = blend(start, target, 1-(1-t)**3)
            self.draw()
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
        color = blend(SWITCH_OFF, ACCENT, self.position)
        self.create_line(13, 13, 29, 13, width=22, fill=color, capstyle='round')
        x = 5 + 16 * self.position
        self.create_oval(x, 5, x+16, 21, fill='white', outline='white')
        if self.focus_get() == self:
            self.create_rectangle(1, 1, 41, 25, outline=ACCENT)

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
