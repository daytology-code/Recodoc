from __future__ import annotations

import math

from PySide6.QtCore import Property, QEasingCurve, QEvent, QObject, QPointF, QPropertyAnimation, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QWidget

from .gui_icons import make_pixmap
from .gui_theme import TOKENS


def waveform_envelope(x: float, head_x: float, width: float) -> float:
    """Gaussian envelope around the play head; safe when width <= 0 (no ZeroDivisionError)."""
    spread = width * 0.35
    if spread <= 0:
        return 1.0
    return 0.35 + 0.65 * math.exp(-((x - head_x) / spread) ** 2)


class _HoverIconFilter(QObject):
    """Swaps a button icon on hover (Qt's QIcon.Active mode is focus-based, not hover-based)."""

    def __init__(self, button: QAbstractButton, normal: QIcon, hover: QIcon):
        super().__init__(button)
        self._normal = normal
        self._hover = hover

    def eventFilter(self, obj, event) -> bool:
        etype = event.type()
        if etype == QEvent.Type.Enter:
            obj.setIcon(self._hover)
        elif etype == QEvent.Type.Leave:
            obj.setIcon(self._normal)
        return False


def install_hover_icon(button: QAbstractButton, normal: QIcon, hover: QIcon) -> None:
    button.setIcon(normal)
    button.installEventFilter(_HoverIconFilter(button, normal, hover))


class ToggleSwitch(QAbstractButton):
    """Restrained pill toggle switch (light track + Muted Blue active), matching the web palette."""

    def __init__(self, parent: QWidget | None = None, *, checked: bool = False):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(36, 20)
        self._knob_pos = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"knob_pos", self)
        self._anim.setDuration(130)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._animate_toggle)

    def _get_knob_pos(self) -> float:
        return self._knob_pos

    def _set_knob_pos(self, value: float) -> None:
        self._knob_pos = value
        self.update()

    knob_pos = Property(float, _get_knob_pos, _set_knob_pos)

    def _animate_toggle(self, checked: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._knob_pos)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def setChecked(self, checked: bool) -> None:
        super().setChecked(checked)
        self._knob_pos = 1.0 if checked else 0.0
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(36, 20)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w, h = self.width(), self.height()

        if self.isChecked():
            track_color = QColor(TOKENS["primary"] if self.isEnabled() else "#B9C4D6")
            border_color = track_color
            knob_color = QColor("#FFFFFF")
        else:
            track_color = QColor("#E4E4DF")
            border_color = QColor("#D4D4CE")
            knob_color = QColor("#FFFFFF")

        track_rect = QRectF(1.0, 1.0, w - 2.0, h - 2.0)
        painter.setPen(QPen(border_color, 1.0))
        painter.setBrush(track_color)
        painter.drawRoundedRect(track_rect, (h - 2.0) / 2.0, (h - 2.0) / 2.0)

        margin = 3.0
        diameter = h - 2 * margin
        x = margin + self._knob_pos * (w - 2 * margin - diameter)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(knob_color)
        painter.drawEllipse(QRectF(x, margin, diameter, diameter))
        painter.end()


class RecordingDial(QWidget):
    """Minimalist precision recording dial in Warm White + Muted Blue (red when active)."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(76, 76)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._recording = False
        self._angle_deg = 210.0

    def set_recording(self, recording: bool, elapsed_seconds: int = 0) -> None:
        self._recording = recording
        if recording:
            self._angle_deg = float((elapsed_seconds % 60) * 6)
        else:
            self._angle_deg = 210.0
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        outer_r = min(cx, cy) - 3.0
        ring_r = outer_r - 7.0

        # 36 subtle precision ticks
        painter.setPen(QPen(QColor("#D8D8D2"), 1.0))
        for i in range(36):
            rad = math.radians(i * (360.0 / 36.0))
            p1 = QPointF(cx + (outer_r - 3.0) * math.cos(rad), cy + (outer_r - 3.0) * math.sin(rad))
            p2 = QPointF(cx + outer_r * math.cos(rad), cy + outer_r * math.sin(rad))
            painter.drawLine(p1, p2)

        # Base hairline ring
        painter.setPen(QPen(QColor("#D4D4CE"), 1.6))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        arc_rect = QRectF(cx - ring_r, cy - ring_r, ring_r * 2.0, ring_r * 2.0)
        painter.drawEllipse(arc_rect)

        # Restrained Muted Blue (or Red when recording) progress arc
        accent = QColor(TOKENS["danger"]) if self._recording else QColor(TOKENS["primary"])
        arc_pen = QPen(accent, 2.2)
        arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(arc_pen)
        span = max(24.0, self._angle_deg) if self._recording else 210.0
        painter.drawArc(arc_rect, int(115 * 16), int(-span * 16))

        # Crisp Near-Black indicator knob
        tip_rad = math.radians(-(115.0 - span))
        kx = cx + ring_r * math.cos(tip_rad)
        ky = cy + ring_r * math.sin(tip_rad)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(TOKENS["text_primary"]))
        painter.drawEllipse(QPointF(kx, ky), 3.4, 3.4)

        # Center Microphone SVG
        mic_color = TOKENS["danger"] if self._recording else TOKENS["text_primary"]
        pm = make_pixmap("mic", color=mic_color, size=24)
        painter.drawPixmap(int(cx - 12), int(cy - 12), pm)
        painter.end()


class WaveformStrip(QWidget):
    """Light-theme audio waveform: Near-Black history + Muted Blue live input."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedHeight(46)
        self._active = False
        self._phase = 0.0

    def set_active(self, active: bool) -> None:
        self._active = active
        if active:
            self._phase += 0.55
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        cy = h / 2.0
        head_x = w * 0.58

        painter.setPen(QPen(QColor("#E4E4DF"), 1.0))
        painter.drawLine(QPointF(6, cy), QPointF(w - 6, cy))

        bars = max(48, w // 6)
        step = (w - 16) / bars
        painter.setPen(Qt.PenStyle.NoPen)

        for i in range(bars):
            x = 8.0 + i * step
            if abs(x - head_x) < 4.5:
                continue
            is_right = x > head_x
            if self._active:
                wave = abs(math.sin(self._phase + i * 0.37) * math.cos(self._phase * 0.5 + i * 0.19))
                envelope = waveform_envelope(x, head_x, w)
                bar_h = max(3.0, wave * envelope * (h - 10.0))
            else:
                wave = abs(math.sin(i * 0.31) * math.cos(i * 0.13))
                bar_h = max(2.0, wave * 11.0)

            color = QColor(TOKENS["primary"]) if is_right else QColor(23, 23, 23, 200)
            painter.setBrush(color)
            painter.drawRoundedRect(QRectF(x - 1.1, cy - bar_h / 2.0, 2.2, bar_h), 1.1, 1.1)

        painter.setBrush(QColor(TOKENS["primary"]))
        painter.drawRoundedRect(QRectF(head_x - 1.8, 5.0, 3.6, h - 10.0), 1.8, 1.8)
        painter.end()
