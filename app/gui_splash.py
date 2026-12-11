from __future__ import annotations

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from .gui_icons import make_pixmap
from .gui_theme import TOKENS


class BootWorker(QThread):
    status_changed = Signal(str)
    finished_boot = Signal()

    def __init__(self, *, ensure_path_fn, ensure_ollama_fn, start_ollama: bool = False):
        super().__init__()
        self._ensure_path_fn = ensure_path_fn
        self._ensure_ollama_fn = ensure_ollama_fn
        self._start_ollama = start_ollama

    def run(self) -> None:
        self.status_changed.emit("실행 환경(오디오 엔진 · 경로) 확인 중...")
        self._ensure_path_fn()
        if self._start_ollama:
            self.status_changed.emit("로컬 AI 엔진(Ollama) 준비 중...")
            self._ensure_ollama_fn(wait_seconds=8.0)
        self.status_changed.emit("워크스페이스 불러오는 중...")
        self.finished_boot.emit()


class _GradientCard(QFrame):
    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#111318"))
        painter.setPen(QColor("#2A2F3A"))
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 14, 14)
        painter.end()


class SplashScreen(QWidget):
    """Frameless Dark Dusk splash screen matching the reference aesthetic."""

    def __init__(self):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.SplashScreen,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(410, 196)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)

        card = _GradientCard()
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 110))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        head = QHBoxLayout()
        head.setSpacing(12)

        icon_box = QLabel()
        icon_box.setFixedSize(44, 44)
        icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        from app.launcher import get_asset_path
        from PySide6.QtGui import QPixmap

        png_path = get_asset_path("recodoc.png")
        if png_path.is_file():
            icon_box.setStyleSheet("background: transparent; border: none;")
            pm = QPixmap(str(png_path)).scaled(
                88, 88, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            pm.setDevicePixelRatio(2.0)
            icon_box.setPixmap(pm)
        else:
            icon_box.setStyleSheet(
                "background-color: rgba(110, 231, 183, 0.14); "
                "border: 1px solid rgba(110, 231, 183, 0.35); border-radius: 22px;"
            )
            icon_box.setPixmap(make_pixmap("mic", color=TOKENS["mint"], size=20))
        head.addWidget(icon_box)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("Recodoc")
        title.setStyleSheet(
            f"color: {TOKENS['text_primary']}; font-family: 'Pretendard', 'Segoe UI', 'Malgun Gothic'; "
            "font-size: 18px; font-weight: 600; background: transparent; border: none;"
        )
        subtitle = QLabel("임상 진료 녹음 · 로컬 AI 자동화")
        subtitle.setStyleSheet(
            f"color: {TOKENS['text_secondary']}; font-family: 'Pretendard', 'Segoe UI', 'Malgun Gothic'; "
            "font-size: 11px; background: transparent; border: none;"
        )
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        head.addLayout(title_col)
        head.addStretch(1)
        layout.addLayout(head)

        layout.addStretch(1)

        self.status_label = QLabel("시작하는 중...")
        self.status_label.setStyleSheet(
            f"color: {TOKENS['mint']}; font-family: 'Malgun Gothic'; "
            "font-size: 12px; background: transparent; border: none;"
        )
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(3)
        self.progress_bar.setStyleSheet(
            f"""
            QProgressBar {{
                background-color: rgba(255, 255, 255, 0.14);
                border: none;
                border-radius: 1px;
            }}
            QProgressBar::chunk {{
                background-color: {TOKENS["mint"]};
                border-radius: 1px;
            }}
            """
        )
        layout.addWidget(self.progress_bar)
        outer.addWidget(card)

    def set_status(self, text: str) -> None:
        self.status_label.setText(text)
