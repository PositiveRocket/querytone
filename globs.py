"""The liquid that oozes into the loading circle.

It is drawn as a list of shapes, each solid with a hole in the middle. Playing them in
order makes the liquid flow in, starting from the top, where the line's ends meet. The globs are bulges in one continuous edge, so
they always stay connected to each other and to the circle.
"""

from math import cos, exp, pi, sin
from random import sample, uniform

import window  # noqa: F401  (must come before the WinUI imports below)

from win32more.Microsoft.Graphics.Canvas import CanvasDevice
from win32more.Microsoft.Graphics.Canvas.Geometry import (
    CanvasFigureLoop,
    CanvasFilledRegionDetermination,
    CanvasGeometry,
    CanvasPathBuilder,
)
from win32more.Microsoft.UI.Composition import CompositionPath
from win32more.Windows.Foundation.Numerics import Vector2

COUNT = 6  # how many globs
LENGTH = 0.7  # how far they stick out: 0 = not at all, 1 = to the middle
WIDTH = 0.36  # higher is fatter, and blends more into the globs next to it
UNEVENNESS = 0.3  # how much their timing differs: 0 = all together
GROWTH = 0.6  # the part of the filling time that each glob grows for

STEPS = 28  # shapes in the animation; Windows blends between them
POINTS = 48  # points around the hole


class Glob:
    def __init__(self, number, turn):
        """The number sets where it is, and the turn sets when it starts."""
        nudge = uniform(-0.3, 0.3) if number else 0
        self.angle = 2 * pi * (number + nudge) / COUNT - pi / 2  # number 0 is at the top
        self.drift = uniform(-0.25, 0.25)  # slides sideways a little as it grows
        self.length = LENGTH * uniform(0.65, 1.25)
        self.width = WIDTH * uniform(0.75, 1.3)
        self.start = UNEVENNESS * turn / COUNT

    def bulge(self, angle, time):
        """How far the glob sticks out at this angle and time."""
        grown = surge((time - self.start) / GROWTH)
        away = angle - self.angle - self.drift * grown
        away = (away + pi) % (2 * pi) - pi  # the short way around the circle
        return self.length * grown * exp(-((abs(away) / self.width) ** 2.4))


def make_liquid(center, radius, hole_radius):
    """Return the shapes in order, from an open hole to completely solid."""
    turns = [0] + sample(range(1, COUNT), COUNT - 1)  # the top one goes first
    globs = [Glob(number, turn) for number, turn in enumerate(turns)]
    shapes = []
    for step in range(STEPS + 1):
        time = step / STEPS
        hole = [distance * hole_radius for distance in make_hole(globs, time)]
        shapes.append(draw_shape(center, [radius] * 24, hole))
    return shapes


def make_hole(globs, time):
    """Return the hole's edge all the way around, at this time."""
    edges = [hole_edge(globs, angle, time) for angle in angles(POINTS)]
    # As it closes, the dips between the globs fill in, so that the hole gets rounder.
    rounding = 0.9 * smooth((time - 0.35) / 0.5)
    round_edge = (min(edges) + sum(edges) / POINTS) / 2
    return [edge + (round_edge - edge) * rounding for edge in edges]


def hole_edge(globs, angle, time):
    """How far the hole reaches at this angle: 1 = still empty, 0 = filled."""
    edge = 1 - time**2.3  # the liquid behind the globs rises too, but later
    for glob in globs:
        edge *= 1 - min(glob.bulge(angle, time), 0.95)  # blends the globs together
    return edge


def smooth(value):
    """Go from 0 to 1 with a soft start and finish."""
    value = min(max(value, 0), 1)
    return value * value * (3 - 2 * value)


def surge(value):
    """Go from 0 to 1, moving straight away and finishing softly."""
    value = min(max(value, 0), 1)
    return 0.5 * smooth(value) + 0.5 * value * (2 - value)


def draw_shape(center, *outlines):
    """Draw smooth closed outlines, each a list of distances from the center."""
    builder = CanvasPathBuilder(CanvasDevice.GetSharedDevice())
    builder.SetFilledRegionDetermination(CanvasFilledRegionDetermination.Alternate)  # leaves the hole empty
    for distances in outlines:
        count = len(distances)
        points = [
            (center + distance * cos(angle), center + distance * sin(angle))
            for angle, distance in zip(angles(count), distances)
        ]
        builder.BeginFigure(Vector2(*points[0]))
        for i in range(count):
            before, start = points[i - 1], points[i]
            end, after = points[(i + 1) % count], points[(i + 2) % count]
            # A curve from start to end that lines up with the points on either side
            builder.AddCubicBezier(
                Vector2(start[0] + (end[0] - before[0]) / 6, start[1] + (end[1] - before[1]) / 6),
                Vector2(end[0] - (after[0] - start[0]) / 6, end[1] - (after[1] - start[1]) / 6),
                Vector2(*end),
            )
        builder.EndFigure(CanvasFigureLoop.Closed)
    return CompositionPath(CanvasGeometry.CreatePath(builder))


def angles(count):
    return [2 * pi * i / count for i in range(count)]
