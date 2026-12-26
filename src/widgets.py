"""Custom-drawn widgets: logo, segmented control and the preview player."""
import threading

from PySide6.QtCore import (
    QEasingCurve, QElapsedTimer, QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal,
)
from PySide6.QtGui import QColor, QFontDatabase, QImage, QImageReader, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (
    QAbstractButton, QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from . import logo, theme
from .i18n import t
from .logger import get_logger
from .video import sample

logger = get_logger(__name__)

STRIP_HEIGHT = 56
STRIP_CELLS = 10
MAX_FRAMES = 48  # Enough to feel like the video while staying light on memory


def text(role="", **kwargs):
    label = QLabel(**kwargs)
    label.setProperty("role", role)
    return label


def paint_logo(painter, rect, spread=0.0, opacity=1.0):
    """Paint the logo slices. `spread` pulls them apart: 0 is the finished logo."""
    painter.setPen(Qt.PenStyle.NoPen)
    for i, (color, points) in enumerate(logo.slices()):
        painter.setOpacity(opacity)
        painter.setBrush(QColor(color))
        shift = spread * i * 0.16
        painter.drawPolygon(QPolygonF([
            QPointF(rect.x() + (x + shift) * rect.width(), rect.y() + y * rect.height()) for x, y in points
        ]))
    painter.setOpacity(1.0)


class LogoTile(QWidget):
    def __init__(self, size):
        super().__init__()
        self.setFixedSize(size, size)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(logo.TILE_COLOR))
        radius = self.width() * 0.225
        painter.drawRoundedRect(self.rect(), radius, radius)
        paint_logo(painter, QRectF(self.rect()))


class SegmentedControl(QWidget):
    """A row of exclusive choices with a pill that slides to the selected one."""
    changed = Signal(str)

    def __init__(self, values, selected):
        super().__init__()
        self._pill = None
        self._track_color = self._pill_color = QColor()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(0)
        self._group = QButtonGroup(self)
        for value in values:
            button = QPushButton(value, checkable=True, checked=value == selected)
            button.setProperty("kind", "segment")
            button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self._group.addButton(button)
            layout.addWidget(button)
        self._slide = QVariantAnimation(self, duration=160, easingCurve=QEasingCurve.Type.OutCubic)
        self._slide.valueChanged.connect(self._move_pill)
        self._group.buttonClicked.connect(self._on_click)

    def value(self):
        return self._group.checkedButton().text()

    def set_colors(self, track, pill):
        self._track_color, self._pill_color = QColor(track), QColor(pill)
        self.update()

    def _on_click(self, button):
        self._slide.stop()
        self._slide.setStartValue(self._pill)
        self._slide.setEndValue(QRectF(button.geometry()))
        self._slide.start()
        self.changed.emit(button.text())

    def _move_pill(self, rect):
        self._pill = rect
        self.update()

    def resizeEvent(self, _event):
        self.layout().activate()
        self._slide.stop()
        self._pill = QRectF(self._group.checkedButton().geometry())

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._track_color)
        painter.drawRoundedRect(self.rect(), 10, 10)
        painter.setBrush(self._pill_color)
        painter.setOpacity(1.0 if self.isEnabled() else 0.5)
        painter.drawRoundedRect(self._pill, 7, 7)


class Screen(QWidget):
    """Shows the current photo, or an invitation to choose a folder."""
    clicked = Signal()

    def __init__(self):
        super().__init__()
        self.setMinimumSize(480, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.image = None
        self.title = self.hint = ""
        self.dropping = False
        # On launch the slices close up into the logo, the way a timelapse closes up time
        self._intro = QVariantAnimation(self, duration=900, startValue=1.0, endValue=0.0,
                                        easingCurve=QEasingCurve.Type.OutExpo)
        self._intro.valueChanged.connect(lambda _v: self.update())
        self._intro.start()

    def mousePressEvent(self, _event):
        self.clicked.emit()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        area = QRectF(self.rect())
        shape = QPainterPath()
        shape.addRoundedRect(area, 8, 8)
        painter.setClipPath(shape)
        painter.fillRect(area, QColor(theme.SCREEN))

        if self.image and not self.dropping:
            size = QSize(self.image.size()).scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
            target = QRectF(0, 0, size.width(), size.height())
            target.moveCenter(area.center())
            painter.drawImage(target, self.image)
            return

        middle = area.center()
        if self.title or self.dropping:
            size = min(area.height() * 0.5, 210)
            spread = self._intro.currentValue()
            box = QRectF(middle.x() - size / 2 - spread * size * 0.24, middle.y() - size * 0.86, size, size)
            paint_logo(painter, box, spread, 1.0 - spread * 0.7)
            middle.setY(middle.y() + size * 0.28)
        title, hint = (t("drop_hint"), "") if self.dropping else (self.title, self.hint)
        for string, color, pixels, bold, offset in (
            (title, theme.PLAYER_INK, 19, True, 0),
            (hint, theme.PLAYER_MUTED, 13, False, 30 if title else 0),
        ):
            font = self.font()
            font.setPixelSize(pixels)
            font.setWeight(font.Weight.DemiBold if bold else font.Weight.Normal)
            painter.setFont(font)
            painter.setPen(QColor(color))
            painter.drawText(QRectF(16, middle.y() + offset - 14, area.width() - 32, 28),
                             Qt.AlignmentFlag.AlignCenter, string)
        if self.dropping:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(theme.SUN), 2))
            painter.drawRoundedRect(area.adjusted(1, 1, -1, -1), 8, 8)


class FilmStrip(QWidget):
    """Photos in order. Lit up to the current position: a scrubber and a progress bar in one."""
    scrubbed = Signal(float)

    def __init__(self):
        super().__init__()
        self.setFixedHeight(STRIP_HEIGHT)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.thumbs = [None] * STRIP_CELLS
        self.position = None

    def _scrub(self, event):
        self.scrubbed.emit(event.position().x() / self.width())

    mousePressEvent = _scrub
    mouseMoveEvent = _scrub

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        area = QRectF(self.rect())
        shape = QPainterPath()
        shape.addRoundedRect(area, 6, 6)
        painter.setClipPath(shape)
        painter.fillRect(area, QColor(theme.STRIP))
        cell = area.width() / STRIP_CELLS
        for i, thumb in enumerate(self.thumbs):
            if thumb:
                target = QRectF(i * cell, 0, cell, area.height())
                visible = QRectF(QPointF(), target.size().scaled(QRectF(thumb.rect()).size(),
                                                                 Qt.AspectRatioMode.KeepAspectRatio))
                visible.moveCenter(QRectF(thumb.rect()).center())
                painter.drawImage(target, thumb, visible)
        painter.setPen(QPen(QColor(theme.SCREEN), 1))
        for i in range(1, STRIP_CELLS):
            painter.drawLine(QPointF(i * cell, 0), QPointF(i * cell, area.height()))
        if self.position is None:
            return
        x = self.position * area.width()
        shade = QColor(theme.SCREEN)
        shade.setAlphaF(0.7)
        painter.fillRect(QRectF(x, 0, area.width() - x, area.height()), shade)
        x = min(max(x, 1.5), area.width() - 1.5)
        painter.fillRect(QRectF(x - 1.5, 0, 3, area.height()), QColor(theme.SUN))


class PlayButton(QAbstractButton):
    def __init__(self):
        super().__init__()
        self.setFixedSize(32, 32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.playing = False

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.hasFocus():
            painter.setPen(QPen(QColor(theme.DARK["focus"]), 2))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 8, 8)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.PLAYER_INK if self.isEnabled() else theme.PLAYER_DISABLED))
        if self.playing:
            painter.drawRoundedRect(QRectF(9, 8, 5, 16), 1, 1)
            painter.drawRoundedRect(QRectF(18, 8, 5, 16), 1, 1)
        else:
            painter.drawPolygon(QPolygonF([QPointF(10, 7), QPointF(25, 16), QPointF(10, 25)]))


def format_time(seconds):
    tenths = round(seconds * 10)
    return f"{tenths // 600}:{tenths // 10 % 60:02d}.{tenths % 10}"


class Player(QFrame):
    """Preview screen, film strip and transport controls."""
    browse = Signal()
    _frame_ready = Signal(int, int, QImage)  # load id, frame index, photo
    _load_finished = Signal(int)

    def __init__(self):
        super().__init__(objectName="player")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._total = 0
        self._fps = 30
        self._position = 0.0
        self._frames = []
        self._load_id = 0     # Bumped on every load, so stale workers stop
        self._playing = False
        self._locked = False  # True while the video is being created
        self._message = ("preview_empty_title", "preview_empty_hint")

        self.screen_view = Screen()
        self.strip = FilmStrip()
        self.play_button = PlayButton()
        self._time = QLabel(objectName="time")
        mono = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self._time.setStyleSheet(f"font-family: '{mono.family()}'")
        self._count = QLabel(alignment=Qt.AlignmentFlag.AlignRight)

        transport = QHBoxLayout()
        transport.setSpacing(8)
        transport.addWidget(self.play_button)
        transport.addWidget(self._time)
        transport.addWidget(self._count, 1, Qt.AlignmentFlag.AlignVCenter)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 8)
        layout.setSpacing(8)
        layout.addWidget(self.screen_view, 1)
        layout.addWidget(self.strip)
        layout.addLayout(transport)

        self._clock = QElapsedTimer()
        self._timer = QTimer(self, interval=16)
        self._timer.timeout.connect(self._tick)
        self._glide = QVariantAnimation(self, duration=450)
        self._glide.valueChanged.connect(self.seek)

        self.screen_view.clicked.connect(self._on_screen_click)
        self.play_button.clicked.connect(self.toggle)
        self.strip.scrubbed.connect(self._on_scrub)
        self._frame_ready.connect(self._on_frame)
        self._load_finished.connect(self._on_loaded)
        self.refresh_text()

    # --- Public API -----------------------------------------------------

    def load(self, image_paths):
        """Show a new set of photos."""
        self._load_id += 1
        self._set_playing(False)
        self._total = len(image_paths)
        picks = sample(image_paths, MAX_FRAMES)
        self._frames = [None] * len(picks)
        self.strip.thumbs = [None] * STRIP_CELLS
        self.screen_view.image = None
        self._message = ("", "") if picks else ("no_images_title", "no_images_hint")
        self.seek(0)
        self.refresh_text()
        if picks:
            size = self.screen_view.size() * self.devicePixelRatioF()
            threading.Thread(target=self._load_worker, args=(self._load_id, picks, size), daemon=True).start()

    def set_fps(self, fps):
        self._fps = fps
        self.seek(self._position)

    def set_locked(self, locked):
        """While locked, the film strip shows progress and ignores the user."""
        self._locked = locked
        self._set_playing(False)
        self._glide.stop()
        self.seek(0 if locked else self._position)  # Also updates the play button

    def glide_to(self, position):
        """Move smoothly to a position, used for encoding progress."""
        self._glide.stop()
        self._glide.setStartValue(self._position)
        self._glide.setEndValue(float(position))
        self._glide.start()

    def seek(self, position):
        self._position = min(max(float(position), 0.0), 1.0)
        self._show_position()

    def step(self, delta):
        if self._can_play():
            self._set_playing(False)
            self.seek(self._position + delta / self._total)

    def toggle(self):
        if not self._can_play():
            return
        if not self._playing:
            if self._position >= 1:
                self.seek(0)
            self._start_at = self._position
            self._clock.start()
        self._set_playing(not self._playing)

    def set_dropping(self, dropping):
        self.screen_view.dropping = dropping
        self.screen_view.update()

    def refresh_text(self):
        title, hint = self._message
        self.screen_view.title = t(title) if title else ""
        self.screen_view.hint = t(hint) if hint else ""
        self.screen_view.setCursor(Qt.CursorShape.ArrowCursor if self._total else Qt.CursorShape.PointingHandCursor)
        self.play_button.setAccessibleName(t("play_pause"))
        self.play_button.setToolTip(t("play_pause"))
        self.screen_view.update()
        self._show_position()

    # --- Loading --------------------------------------------------------

    def _load_worker(self, load_id, paths, size):
        """Decode photos at screen size, starting with the ones on the film strip."""
        order = dict.fromkeys(self._strip_indexes(len(paths)))
        order.update(dict.fromkeys(range(len(paths))))
        for index in order:
            if load_id != self._load_id:
                return
            reader = QImageReader(paths[index])
            reader.setAutoTransform(True)
            full = reader.size()
            # The scaled size applies before rotation, so fit a square to stay sharp either way
            side = max(size.width(), size.height())
            if full.isValid() and (full.width() > side or full.height() > side):
                reader.setScaledSize(full.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio))
            image = reader.read()
            if image.isNull():
                logger.warning("Could not preview %s: %s", paths[index], reader.errorString())
                continue
            image = image.scaled(size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation) \
                if image.width() > size.width() or image.height() > size.height() else image
            self._emit(self._frame_ready, load_id, index, image)
        self._emit(self._load_finished, load_id)

    @staticmethod
    def _emit(signal, *args):
        try:
            signal.emit(*args)
        except RuntimeError:
            pass  # Window already closed

    @staticmethod
    def _strip_indexes(count):
        return [i * count // STRIP_CELLS for i in range(STRIP_CELLS)]

    def _on_frame(self, load_id, index, image):
        if load_id != self._load_id:
            return
        self._frames[index] = image
        thumb = None
        for cell, frame in enumerate(self._strip_indexes(len(self._frames))):
            if frame == index:
                thumb = thumb or image.scaledToHeight(
                    int(STRIP_HEIGHT * 2 * self.devicePixelRatioF()), Qt.TransformationMode.SmoothTransformation)
                self.strip.thumbs[cell] = thumb
        self._show_position()

    def _on_loaded(self, load_id):
        if load_id != self._load_id:
            return
        if not any(self._frames):
            self._message = ("", "preview_failed")
            self.refresh_text()
        elif not self._playing and not self._locked and self._position == 0:
            self.toggle()  # Play once, so the result is the first thing you see

    # --- Playback -------------------------------------------------------

    def _duration(self):
        return self._total / self._fps

    def _can_play(self):
        return any(self._frames) and not self._locked

    def _set_playing(self, playing):
        self._playing = playing
        self.play_button.playing = playing
        self.play_button.update()
        self._timer.start() if playing else self._timer.stop()

    def _tick(self):
        self.seek(self._start_at + self._clock.elapsed() / 1000 / self._duration())
        if self._position >= 1:
            self._set_playing(False)

    def _on_scrub(self, position):
        if self._can_play():
            self._set_playing(False)
            self.seek(position)

    def _on_screen_click(self):
        if self._can_play():
            self.toggle()
        elif not self._total and not self._locked:
            self.browse.emit()

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key.Key_Space:
            self.toggle()
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            self.step(-1 if key == Qt.Key.Key_Left else 1)
        else:
            super().keyPressEvent(event)

    def _show_position(self):
        """Update everything that depends on the current position."""
        self.play_button.setEnabled(self._can_play())
        self.strip.position = self._position if self._total else None
        self.strip.update()
        if not self._total:
            self._time.setText("")
            self._count.setText("")
            return
        duration = self._duration()
        self._time.setText(f"{format_time(self._position * duration)} / {format_time(duration)}")
        current = min(int(self._position * self._total) + 1, self._total)
        self._count.setText(t("frame_of", current=current, total=self._total))
        # Until every photo is decoded, show the closest one before this position
        index = min(int(self._position * len(self._frames)), len(self._frames) - 1)
        while index > 0 and self._frames[index] is None:
            index -= 1
        if self.screen_view.image is not self._frames[index]:
            self.screen_view.image = self._frames[index]
            self.screen_view.update()
