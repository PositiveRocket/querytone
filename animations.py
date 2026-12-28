"""The loading circle, and how it morphs into the album cover.

The circle is a line that spins. When its ends meet, that sets off one continuous
movement: liquid oozes in from the point where they met (see globs.py) while the circle
expands into a rounded square and slides to the left, and the cover fades in on top. Windows runs these
animations itself, so they stay smooth while Python is busy.
"""

from concurrent.futures import ThreadPoolExecutor

import window  # noqa: F401  (must come before the WinUI imports below)

from win32more.Microsoft.UI.Composition import (
    AnimationDelayBehavior,
    AnimationIterationBehavior,
    CompositionStrokeCap,
)
from win32more.Microsoft.UI.Xaml import ElementTheme
from win32more.Microsoft.UI.Xaml.Hosting import ElementCompositionPreview
from win32more.Windows.Foundation import TimeSpan
from win32more.Windows.Foundation.Numerics import Vector2, Vector3
from win32more.Windows.UI import Color
from win32more.Windows.UI.ViewManagement import UISettings

from globs import make_liquid
from settings import COVER_SIZE

# Sizes in pixels
CIRCLE_SIZE = 120
LINE_WIDTH = 10
CORNER_RADIUS = 24  # of the finished cover: higher is rounder

# Times in seconds
SPIN = 2  # one full cycle of the loading circle
CLOSE_CIRCLE = 0.6  # the ends of the spinning line run towards each other and meet
MORPH = 1.6  # from then on, the circle expands into the cover's shape
FILL_CIRCLE = 0.9  # the liquid fills it during this first part of MORPH
SHOW_COVER = 0.85  # the cover fades in during this last part of MORPH
SHOW_TEXT = 0.4  # the title and artist fade in
SHOW_TEXT_AFTER = CLOSE_CIRCLE + MORPH * 0.7
COVER_FINISHED = CLOSE_CIRCLE + MORPH

# How movements speed up and slow down, as two points on a curve
GENTLE = Vector2(0.45, 0), Vector2(0.55, 1)  # even start and finish
RUN_UP = Vector2(0.4, 0), Vector2(0.8, 0.8)  # soft start, still moving at the end
CARRY_ON = Vector2(0.3, 0.2), Vector2(0.5, 1)  # already moving at the start, soft finish
STEADY = Vector2(0, 0), Vector2(1, 1)  # the same speed throughout


class LoadingCircle:
    def __init__(self, whole, area, cover):
        """Draw in the area element, underneath the cover element. Whole contains both."""
        ElementCompositionPreview.SetIsTranslationEnabled(whole, True)
        self.whole = get_visual(whole)
        self.area = area
        self.cover = get_visual(cover)
        compositor = self.cover.Compositor

        # The line
        self.outline = compositor.CreateRoundedRectangleGeometry()
        self.brush = compositor.CreateColorBrush()
        self.line = compositor.CreateSpriteShapeWithGeometry(self.outline)
        self.line.StrokeBrush = self.brush
        self.line.StrokeThickness = LINE_WIDTH
        self.line.StrokeStartCap = CompositionStrokeCap.Round
        self.line.StrokeEndCap = CompositionStrokeCap.Round
        self.line.CenterPoint = square(COVER_SIZE / 2)
        self.canvas = compositor.CreateShapeVisual()
        self.canvas.Size = square(COVER_SIZE)
        self.canvas.Shapes.Append(self.line)

        # The shape that takes over from the line once its ends have met
        self.solid_shape = compositor.CreateRoundedRectangleGeometry()
        solid = compositor.CreateSpriteShapeWithGeometry(self.solid_shape)
        solid.FillBrush = self.brush
        self.solid = compositor.CreateShapeVisual()
        self.solid.Size = square(COVER_SIZE)
        self.solid.Shapes.Append(solid)

        # The liquid is a hole in that shape, which closes. The hole starts just under the
        # line, so that no gap shows. Its shapes take a second or two to make, so another
        # thread does that.
        self.hole = compositor.CreatePathGeometry()
        self.solid.Clip = compositor.CreateGeometricClipWithGeometry(self.hole)
        self.hole_shapes = ThreadPoolExecutor(1).submit(
            make_liquid, COVER_SIZE / 2, COVER_SIZE, CIRCLE_SIZE / 2 - LINE_WIDTH + 1
        )

        layers = compositor.CreateContainerVisual()
        for layer in [self.canvas, self.solid]:
            layers.Children.InsertAtTop(layer)
        ElementCompositionPreview.SetElementChildVisual(area, layers)

        # The cover is cut to the same shape as the solid one.
        self.cover_shape = compositor.CreateRoundedRectangleGeometry()
        self.cover.Clip = compositor.CreateGeometricClipWithGeometry(self.cover_shape)

    def start(self):
        """Hide the last cover and start spinning."""
        self.match_theme()
        set_value(self.cover, "Opacity", 0)
        set_value(self.solid, "Opacity", 0)
        self.whole.StopAnimation("Translation.X")
        self.whole.Properties.InsertVector3("Translation", Vector3(0, 0, 0))

        # Inside the line's width, so that the outer edge is CIRCLE_SIZE across
        size = CIRCLE_SIZE - LINE_WIDTH
        set_value(self.outline, "Offset", square((COVER_SIZE - size) / 2))
        set_value(self.outline, "Size", square(size))
        set_value(self.outline, "CornerRadius", square(size / 2))

        # The front of the line moves for half of the cycle, then the back catches up.
        repeat(self.outline, "TrimEnd", {0: 0, 0.5: 0.5, 1: 0.5}, SPIN)
        repeat(self.outline, "TrimStart", {0: 0, 0.5: 0, 1: 0.5}, SPIN)
        repeat(self.line, "RotationAngleInDegrees", {0: 0, 1: 540}, SPIN)

    def stop(self):
        for name in ["TrimStart", "TrimEnd"]:
            self.outline.StopAnimation(name)
        self.line.StopAnimation("RotationAngleInDegrees")

    def become_cover(self, moved):
        """Close the circle, then fill it and expand it into the cover, all in one go.

        Moved is how far to the left the details have just pushed it. It starts from where
        it was before that, and slides over while it expands.
        """
        # The line carries on from wherever it is, until its ends meet at the top.
        animate(self.outline, "TrimStart", None, 0, CLOSE_CIRCLE, curve=RUN_UP)
        animate(self.outline, "TrimEnd", None, 1, CLOSE_CIRCLE, curve=RUN_UP)
        upright = "Ceil(this.StartingValue / 360 + 0.25) * 360"
        animate(self.line, "RotationAngleInDegrees", None, upright, CLOSE_CIRCLE, curve=RUN_UP)

        # The line's round ends touch slightly early. That sets off the liquid and the
        # expanding shape together.
        meet = CLOSE_CIRCLE * 0.97
        animate(self.solid, "Opacity", 0, 1, 0.001, meet)
        play_shapes(self.hole, self.hole_shapes.result(), FILL_CIRCLE, meet)

        animate(self.whole, "Translation.X", moved, 0, MORPH, meet, CARRY_ON)

        # The cover has the same shape. The solid one ends 1 pixel smaller, so that no
        # edge shows around the finished cover.
        radius = CIRCLE_SIZE / 2
        resize(self.solid_shape, CIRCLE_SIZE, COVER_SIZE - 2, radius, CORNER_RADIUS - 1, MORPH, meet)
        resize(self.cover_shape, CIRCLE_SIZE, COVER_SIZE, radius, CORNER_RADIUS, MORPH, meet)
        animate(self.cover, "Opacity", 0, 1, SHOW_COVER, meet + MORPH - SHOW_COVER)

    def match_theme(self):
        """White in dark mode, black in light mode."""
        shade = 255 if self.area.ActualTheme == ElementTheme.Dark else 27
        self.brush.Color = Color(A=255, R=shade, G=shade, B=shade)


def fade_in(element, delay=0):
    animate(get_visual(element), "Opacity", 0, 1, SHOW_TEXT, delay)


# =============================================================================
# Helpers
# =============================================================================


def get_visual(element):
    return ElementCompositionPreview.GetElementVisual(element)


def set_value(target, name, value):
    """Change a property straight away, ending any animation of it."""
    target.StopAnimation(name)
    setattr(target, name, value)


def resize(shape, start_size, end_size, start_radius, end_radius, duration, delay):
    """Change a rounded square's size and corners, keeping it centered."""
    start_edge, end_edge = (COVER_SIZE - start_size) / 2, (COVER_SIZE - end_size) / 2
    animate(shape, "Offset", square(start_edge), square(end_edge), duration, delay, CARRY_ON)
    animate(shape, "Size", square(start_size), square(end_size), duration, delay, CARRY_ON)
    animate(shape, "CornerRadius", square(start_radius), square(end_radius), duration, delay, CARRY_ON)


def animate(target, name, start, end, duration, delay=0, curve=GENTLE):
    """Change one property smoothly from start to end.

    If start is None, it carries on from the current value. If end is text, it is a
    formula for Windows to work out.
    """
    compositor = target.Compositor
    ease = compositor.CreateCubicBezierEasingFunction(*curve)
    if isinstance(end, Vector2):
        animation = compositor.CreateVector2KeyFrameAnimation()
    else:
        animation = compositor.CreateScalarKeyFrameAnimation()
    if start is not None:
        animation.InsertKeyFrame(0, start)
    if isinstance(end, str):
        animation.InsertExpressionKeyFrameWithEasingFunction(1, end, ease)
    else:
        animation.InsertKeyFrameWithEasingFunction(1, end, ease)
    play(target, name, animation, duration, delay)


def make_steps(compositor, values, curve=GENTLE):
    """Make an animation that goes through values, given as {progress from 0 to 1: value}."""
    if isinstance(next(iter(values.values())), Vector2):
        animation = compositor.CreateVector2KeyFrameAnimation()
    else:
        animation = compositor.CreateScalarKeyFrameAnimation()
    ease = compositor.CreateCubicBezierEasingFunction(*curve)
    for progress, value in values.items():
        animation.InsertKeyFrameWithEasingFunction(progress, value, ease)
    return animation


def play_shapes(target, shapes, duration, delay):
    """Morph through a list of freeform shapes."""
    animation = target.Compositor.CreatePathKeyFrameAnimation()
    steady = target.Compositor.CreateLinearEasingFunction()
    for number, shape in enumerate(shapes):
        animation.InsertKeyFrameWithEasingFunction(number / (len(shapes) - 1), shape, steady)
    play(target, "Path", animation, duration, delay)


def play(target, name, animation, duration, delay):
    if not UISettings().AnimationsEnabled:  # turned off in Windows' accessibility settings
        duration, delay = 0.001, 0
    animation.Duration = seconds(duration)
    animation.DelayTime = seconds(delay)
    animation.DelayBehavior = AnimationDelayBehavior.SetInitialValueBeforeDelay
    target.StartAnimation(name, animation)


def repeat(target, name, values, duration):
    """Loop a property through values, given as {progress from 0 to 1: value}."""
    animation = make_steps(target.Compositor, values, STEADY)
    animation.Duration = seconds(duration)
    animation.IterationBehavior = AnimationIterationBehavior.Forever
    target.StartAnimation(name, animation)


def square(value):
    """The same value across and down."""
    return Vector2(value, value)


def seconds(value):
    return TimeSpan(round(value * 10_000_000))
