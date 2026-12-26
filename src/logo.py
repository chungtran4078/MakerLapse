"""Logo geometry, shared by the app and tools/make_icons.py.

A play triangle cut into slices that get thinner from left to right: each slice
is a photo (or a printed layer), squeezed together as time speeds up.
"""

# Slice colors run from midday sun to blue hour.
SLICE_COLORS = ("#FFC53D", "#FFDF94", "#A9DDF0", "#5AA9E6")
TILE_COLOR = "#17213A"

_LEFT, _RIGHT = 0.240, 0.835
_HALF_HEIGHT = 0.340
_WIDTHS = (0.200, 0.140, 0.098, 0.088)
_GAP = 0.023


def slices():
    """Return [(color, [(x, y), ...])] in a unit square, y pointing down."""
    def half_height(x):
        return _HALF_HEIGHT * (_RIGHT - x) / (_RIGHT - _LEFT)

    result = []
    x = _LEFT
    for color, width in zip(SLICE_COLORS, _WIDTHS):
        end = min(x + width, _RIGHT)
        a, b = half_height(x), half_height(end)
        points = [(x, 0.5 - a), (end, 0.5 - b), (end, 0.5 + b), (x, 0.5 + a)]
        result.append((color, points))
        x = end + _GAP
    return result

