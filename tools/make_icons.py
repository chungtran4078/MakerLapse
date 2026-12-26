#!/usr/bin/env python3
"""Regenerate every logo file in src/resources from src/logo.py.

Usage:  uv run --with pillow tools/make_icons.py
"""
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.logo import TILE_COLOR, slices  # noqa: E402

OUT = os.path.join(ROOT, "src", "resources")
SUPERSAMPLE = 4
CORNER = 0.225  # tile corner radius, as a share of the tile size


def render(size, margin):
    """Draw the tile at `size` px, inset by `margin` (share of the size)."""
    big = size * SUPERSAMPLE
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    inset = big * margin
    tile = big - 2 * inset
    draw.rounded_rectangle((inset, inset, big - inset - 1, big - inset - 1), tile * CORNER, fill=TILE_COLOR)
    for color, points in slices():
        draw.polygon([(inset + x * tile, inset + y * tile) for x, y in points], fill=color)
    return image.resize((size, size), Image.LANCZOS)


def svg():
    shapes = "\n".join(
        '  <polygon fill="{}" points="{}"/>'.format(
            color, " ".join(f"{x * 512:.1f},{y * 512:.1f}" for x, y in points))
        for color, points in slices()
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="MakerLapse">\n'
        f'  <rect width="512" height="512" rx="{512 * CORNER:.1f}" fill="{TILE_COLOR}"/>\n{shapes}\n</svg>\n'
    )


def main():
    render(512, 0.02).save(os.path.join(OUT, "icon.png"))
    render(64, 0).save(os.path.join(OUT, "icon_64.png"))

    sizes = [16, 24, 32, 48, 64, 128, 256]
    images = [render(s, 0) for s in sizes]
    images[-1].save(os.path.join(OUT, "icon.ico"), sizes=[(s, s) for s in sizes], append_images=images[:-1])

    # macOS icons keep a transparent margin so they line up with other Dock icons.
    render(1024, 0.098).save(
        os.path.join(OUT, "icon.icns"),
        append_images=[render(s, 0.098) for s in (32, 64, 128, 256, 512)],
    )
    with open(os.path.join(OUT, "logo.svg"), "w", encoding="utf-8") as f:
        f.write(svg())
    print(f"Icons written to {OUT}")


if __name__ == "__main__":
    main()
