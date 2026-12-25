# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 ASC contributors
"""Regenerate packaging/assets/icon.{ico,png} from ASC's own in-app mark.

Not imported by the app itself (Pillow is a build-time-only tool, not a
runtime dependency) - a one-off script, run by hand after changing the mark
in asc/app.py's App.mark() to keep this icon in sync with it.
"""
from pathlib import Path
from PIL import Image, ImageDraw

ACCENT = (91, 127, 255, 255)   # asc.theme.ACCENT
WHITE = (255, 255, 255, 255)
SIZE = 256
U = SIZE / 40


def xy(*values):
    return [v * U for v in values]


def main():
    image = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    width = max(2, round(SIZE / 12))
    for points in [(8, 25, 8, 9, 25, 9), (15, 31, 32, 31, 32, 15)]:
        draw.line(xy(*points), fill=ACCENT, width=width, joint='curve')
        r = width / 2
        for i in (0, 2, 4):
            x, y = xy(points[i], points[i + 1])
            draw.ellipse([x - r, y - r, x + r, y + r], fill=ACCENT)
    draw.polygon(xy(16, 18, 22, 16, 24, 22, 18, 24), fill=ACCENT)
    tick_width = max(1, round(SIZE / 35))
    draw.line(xy(19, 22, 22, 19), fill=WHITE, width=tick_width, joint='curve')

    assets = Path(__file__).resolve().parent / 'assets'
    assets.mkdir(exist_ok=True)
    image.save(assets / 'icon.png')
    image.save(assets / 'icon.ico', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(f'Wrote {assets / "icon.png"} and {assets / "icon.ico"}')


if __name__ == '__main__':
    main()
