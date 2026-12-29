from __future__ import annotations

from datetime import datetime
from pathlib import Path
import importlib.util
import sys
import threading

from PySide6.QtCore import QRectF, QSize, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPainterPath, QPen, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSizeGrip,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from domain.updater import APP_VERSION, ReleaseInfo
from system.config import AppConfig, load_config, save_config
from system.logger import mask_sensitive
from system.power_manager import PowerManager, run_shutdown_countdown
from system.startup import is_startup_registered, register_startup, remove_startup
from system.updater import check_for_update, download_and_verify_installer, launch_installer
from tasks.task_manager import STAGES
from .controller import Controller
from .fs_safe import list_session_metadata, read_text_safe
from .gui_icons import make_button_icon, make_icon, make_pixmap
from .gui_models_tab import AIModelManagerPage
from .gui_theme import TOKENS, build_stylesheet
from .gui_widgets import RecordingDial, ToggleSwitch, WaveformStrip, install_hover_icon
from .qt_threads import shutdown_qthread

_STAGE_SHORT: dict[str, str] = {
    "FINALIZE_AUDIO": "1 오디오",
    "ENCODE_OPUS": "2 압축",
    "RUN_STT": "3 전사",
    "SUMMARIZE": "4 정리",
    "TRANSFER_OUTPUT": "5 전송",
    "VERIFY_OUTPUT": "6 검증",
    "CLEANUP_WAV": "7 정리",
}


class _UpdateCheckWorker(QThread):
    found = Signal(object)

    def __init__(self, manifest_url: str):
        super().__init__()
        self._manifest_url = manifest_url

    def run(self) -> None:
        try:
            release = check_for_update(self._manifest_url, current_version=APP_VERSION)
            if release is not None:
                self.found.emit(release)
        except Exception:
            pass


class _UpdateDownloadWorker(QThread):
    progress = Signal(int, str)
    ready = Signal(str)
    failed = Signal(str)

    def __init__(self, release: ReleaseInfo):
        super().__init__()
        self._release = release

    def run(self) -> None:
        try:
            path = download_and_verify_installer(
                self._release,
                on_progress=lambda pct, msg: self.progress.emit(pct, msg),
            )
            self.ready.emit(str(path))
        except Exception as exc:
            self.failed.emit(mask_sensitive(exc))


class ShutdownCountdownDialog(QDialog):
    def __init__(self, parent: QWidget, db, cancel_event: threading.Event, on_cancel):
        super().__init__(parent)
        self.db = db
        self.cancel_event = cancel_event
        self.on_cancel = on_cancel
        self.remaining = 30
        self.setWindowTitle("자동 PC 종료 카운트다운")
        self.setFixedSize(400, 170)
        self.setModal(True)
        self.setStyleSheet(
            f"QDialog {{ background-color: {TOKENS['surface_solid']}; color: {TOKENS['text_primary']}; }}"
            f"QLabel {{ color: {TOKENS['text_primary']}; font-size: 13px; }}"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        self.label = QLabel(
            "모든 후처리 및 무결성 검증이 완료되었습니다.\n30초 후 PC가 자동으로 종료됩니다."
        )
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.label)

        btn_cancel = QPushButton("종료 취소")
        btn_cancel.setObjectName("TonalBtn")
        btn_cancel.clicked.connect(self._cancel)
        layout.addWidget(btn_cancel, alignment=Qt.AlignmentFlag.AlignCenter)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step)
        self.timer.start(1000)

    def _step(self) -> None:
        if self.cancel_event.is_set():
            self.timer.stop()
            return
        self.remaining -= 1
        if self.remaining <= 0:
            self.timer.stop()
            self.accept()
            threading.Thread(
                target=run_shutdown_countdown,
                args=(self.db.path,),
                kwargs={"seconds": 1, "cancel_event": self.cancel_event, "shutdown": True},
                daemon=True,
            ).start()
            return
        self.label.setText(
            f"모든 후처리 및 무결성 검증이 완료되었습니다.\n{self.remaining}초 후 PC가 자동으로 종료됩니다."
        )

    def _cancel(self) -> None:
        self.timer.stop()
        self.cancel_event.set()
        self.on_cancel()
        self.reject()

    def closeEvent(self, event) -> None:
        if self.remaining > 0 and not self.cancel_event.is_set():
            self.timer.stop()
            self.cancel_event.set()
            self.on_cancel()
        super().closeEvent(event)


class _DraggableTabStrip(QFrame):
    """Frameless window top header strip supporting drag-to-move and double-click maximize."""

    def __init__(self, window: QMainWindow):
        super().__init__(window)
        self._window = window
        self._drag_offset = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self._window.frameGeometry().topLeft()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            if self._window.isMaximized():
                self._window.showNormal()
                self._drag_offset = event.position().toPoint()
            self._window.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if self._window.isMaximized():
                self._window.showNormal()
            else:
                self._window.showMaximized()
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)


class RecordMedWindow(QMainWindow):
    def __init__(self, *, controller: Controller | None = None, config: AppConfig | None = None):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.config = config or load_config()
        self.controller = controller or Controller(self.config)
        self.power = PowerManager()
        self._shutdown_cancel: threading.Event | None = None
        self._current_stage_index: int = -1
        self._stage_completed_all: bool = False
        self._badge_state: tuple[str, str, str, str] | None = None
        self._pending_release: ReleaseInfo | None = None
        self._update_check_worker: _UpdateCheckWorker | None = None
        self._update_dl_worker: _UpdateDownloadWorker | None = None
        self.stage_pills: dict[str, QLabel] = {}
        self._stage_connectors: list[QFrame] = []
        self.time_inputs: dict[str, QLineEdit] = {}

        self.setWindowTitle("Recodoc")
        self.resize(1120, 690)
        self.setMinimumSize(980, 620)
        self.setStyleSheet(build_stylesheet())

        self._build_ui()
        self._bind_shortcuts()
        self._sync_controls()
        self._refresh_system_status()
        self._refresh_saved_records()
        self._refresh_error_logs()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(500)
        self._tick()
        QTimer.singleShot(2500, self._check_for_updates_async)

    def paintEvent(self, event) -> None:
        """Render restrained Warm White (#F5F5F3) surface with smooth rounded corners."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        radius = 0.0 if self.isMaximized() else 14.0
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        painter.setClipPath(path)
        painter.fillPath(path, QColor(TOKENS["bg_charcoal"]))
        painter.setClipping(False)
        if radius > 0:
            painter.setPen(QPen(QColor(TOKENS["border"]), 1.0))
            painter.drawPath(path)
        painter.end()

    def _build_ui(self) -> None:
        root = QWidget(self)
        root.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── 1. Homepage-Matched Top Frame Chrome (White, 40px) ────────────────
        chrome = _DraggableTabStrip(self)
        chrome.setObjectName("FrameChrome")
        chrome.setFixedHeight(40)
        chrome_layout = QHBoxLayout(chrome)
        chrome_layout.setContentsMargins(16, 0, 10, 0)
        chrome_layout.setSpacing(8)

        status_dot = QFrame()
        status_dot.setFixedSize(8, 8)
        status_dot.setStyleSheet(f"background-color: {TOKENS['primary']}; border-radius: 4px;")
        chrome_layout.addWidget(status_dot)

        chrome_title = QLabel("RECODOC.  —  진료실 워크스페이스")
        chrome_title.setObjectName("ChromeTitle")
        chrome_layout.addWidget(chrome_title)
        chrome_layout.addStretch(1)

        self.date_label = QLabel()
        self.date_label.setObjectName("DateText")
        self.clock_label = QLabel()
        self.clock_label.setObjectName("ClockText")
        chrome_layout.addWidget(self.date_label)
        chrome_layout.addWidget(self.clock_label)
        chrome_layout.addSpacing(6)

        btn_refresh = QPushButton()
        btn_refresh.setObjectName("IconBtn")
        btn_refresh.setIcon(make_icon("refresh", color=TOKENS["text_secondary"], size=13))
        btn_refresh.setToolTip("시스템 상태 및 저장 기록 새로고침")
        btn_refresh.setAccessibleName("시스템 상태 및 저장 기록 새로고침")
        btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_refresh.clicked.connect(self._on_refresh_clicked)
        chrome_layout.addWidget(btn_refresh)
        chrome_layout.addSpacing(4)

        btn_min = QPushButton()
        btn_min.setObjectName("WinCtrlBtn")
        btn_min.setIcon(make_icon("minimize", color=TOKENS["text_secondary"], size=12))
        btn_min.setToolTip("최소화")
        btn_min.setAccessibleName("최소화")
        btn_min.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_min.clicked.connect(self.showMinimized)
        chrome_layout.addWidget(btn_min)

        btn_max = QPushButton()
        btn_max.setObjectName("WinCtrlBtn")
        btn_max.setIcon(make_icon("maximize", color=TOKENS["text_secondary"], size=11))
        btn_max.setToolTip("최대화 / 복원")
        btn_max.setAccessibleName("최대화 / 복원")
        btn_max.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_max.clicked.connect(lambda: self.showNormal() if self.isMaximized() else self.showMaximized())
        chrome_layout.addWidget(btn_max)

        btn_close = QPushButton()
        btn_close.setObjectName("WinCloseBtn")
        install_hover_icon(
            btn_close,
            make_icon("close", color=TOKENS["text_primary"], size=13),
            make_icon("close", color="#FFFFFF", size=13),
        )
        btn_close.setToolTip("닫기")
        btn_close.setAccessibleName("닫기")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.close)
        chrome_layout.addWidget(btn_close)
        outer.addWidget(chrome)

        # ── 2. Auto-Update Banner (hidden until a newer release is detected) ──
        self.update_banner = QFrame()
        self.update_banner.setStyleSheet(
            "QFrame { background-color: rgba(100, 127, 168, 0.12); "
            "border-bottom: 1px solid rgba(100, 127, 168, 0.30); }"
        )
        ub_layout = QHBoxLayout(self.update_banner)
        ub_layout.setContentsMargins(16, 6, 16, 6)
        ub_layout.setSpacing(10)
        self.update_banner_label = QLabel()
        self.update_banner_label.setStyleSheet("color: #3D5578; font-size: 12px; font-weight: 600;")
        self.btn_apply_update = QPushButton("지금 업데이트")
        self.btn_apply_update.setObjectName("PrimaryBtn")
        self.btn_apply_update.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_apply_update.clicked.connect(self._start_update_download)
        ub_layout.addWidget(self.update_banner_label, stretch=1)
        ub_layout.addWidget(self.btn_apply_update)
        self.update_banner.setVisible(False)
        outer.addWidget(self.update_banner)

        # ── 3. Homepage 3-Column Linear Body: Left Sidebar (204px) + Stack ────
        body_row = QHBoxLayout()
        body_row.setContentsMargins(0, 0, 0, 0)
        body_row.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(204)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(12, 16, 12, 14)
        side_layout.setSpacing(4)

        self.tab_record = QPushButton("  진료 녹음")
        self.tab_record.setObjectName("SideNavActive")
        self.tab_record.setFixedHeight(44)
        self.tab_record.setIcon(make_icon("mic", color=TOKENS["primary"], size=14))
        self.tab_record.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tab_record.clicked.connect(lambda: self.switch_tab(0))
        side_layout.addWidget(self.tab_record)

        self.tab_records = QPushButton("  저장된 기록")
        self.tab_records.setObjectName("SideNavInactive")
        self.tab_records.setFixedHeight(44)
        self.tab_records.setIcon(make_icon("file_text", color=TOKENS["text_secondary"], size=14))
        self.tab_records.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tab_records.clicked.connect(lambda: self.switch_tab(1))
        side_layout.addWidget(self.tab_records)

        self.tab_models = QPushButton("  AI 요약 · 모델")
        self.tab_models.setObjectName("SideNavInactive")
        self.tab_models.setFixedHeight(44)
        self.tab_models.setIcon(make_icon("cpu", color=TOKENS["text_secondary"], size=14))
        self.tab_models.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tab_models.clicked.connect(lambda: self.switch_tab(2))
        side_layout.addWidget(self.tab_models)

        self.tab_logs = QPushButton("  시스템 로그")
        self.tab_logs.setObjectName("SideNavInactive")
        self.tab_logs.setFixedHeight(44)
        self.tab_logs.setIcon(make_icon("alert_triangle", color=TOKENS["text_secondary"], size=14))
        self.tab_logs.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tab_logs.clicked.connect(lambda: self.switch_tab(3))
        side_layout.addWidget(self.tab_logs)

        side_layout.addStretch(1)

        # Bottom Local Storage Card (mirrors homepage .dash-meta-box)
        storage_box = QFrame()
        storage_box.setObjectName("StorageBox")
        st_layout = QVBoxLayout(storage_box)
        st_layout.setContentsMargins(11, 11, 11, 10)
        st_layout.setSpacing(5)

        st_head = QHBoxLayout()
        st_head.setSpacing(6)
        lock_lbl = QLabel()
        lock_lbl.setPixmap(make_pixmap("lock", color=TOKENS["primary"], size=12))
        st_head.addWidget(lock_lbl)
        st_title = QLabel("로컬 저장소")
        st_title.setObjectName("StorageTitle")
        st_head.addWidget(st_title)
        st_head.addStretch(1)
        btn_copy = QPushButton()
        btn_copy.setObjectName("IconBtn")
        btn_copy.setIcon(make_icon("copy", color=TOKENS["text_secondary"], size=12))
        btn_copy.setToolTip("저장 경로 복사")
        btn_copy.setAccessibleName("저장 경로 복사")
        btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy.clicked.connect(self._copy_path)
        st_head.addWidget(btn_copy)
        st_layout.addLayout(st_head)

        self.path_label = QLabel(str(Path(self.config.output_save_dir).resolve()))
        self.path_label.setObjectName("OmniboxPath")
        self.path_label.setWordWrap(True)
        self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        st_layout.addWidget(self.path_label)

        ver_lbl = QLabel("SHA-256 무결성 검증")
        ver_lbl.setObjectName("StorageVerified")
        st_layout.addWidget(ver_lbl)

        st_btns = QHBoxLayout()
        st_btns.setSpacing(6)
        self.btn_open_dir = QPushButton("열기")
        self.btn_open_dir.setObjectName("MiniBtn")
        self.btn_open_dir.setIcon(make_icon("folder_open", color=TOKENS["primary"], size=12))
        self.btn_open_dir.setIconSize(QSize(12, 12))
        self.btn_open_dir.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_dir.clicked.connect(self.open_folder)
        st_btns.addWidget(self.btn_open_dir, stretch=1)

        self.btn_change_dir = QPushButton("변경")
        self.btn_change_dir.setObjectName("MiniBtn")
        self.btn_change_dir.setIcon(make_icon("folder_edit", color=TOKENS["text_secondary"], size=12))
        self.btn_change_dir.setIconSize(QSize(12, 12))
        self.btn_change_dir.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_change_dir.clicked.connect(self.choose_folder)
        st_btns.addWidget(self.btn_change_dir, stretch=1)
        st_layout.addLayout(st_btns)

        side_layout.addWidget(storage_box)
        body_row.addWidget(sidebar)

        self.stack = QStackedWidget()
        self.stack.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.stack.addWidget(self._build_record_page())
        self.stack.addWidget(self._build_records_page())
        self.models_page = AIModelManagerPage(self.controller, on_log=self.append_log)
        self.models_page.model_changed.connect(lambda _m: self._refresh_system_status())
        self.model_progress_bar = self.models_page.progress_bar
        self.stack.addWidget(self.models_page)
        self.stack.addWidget(self._build_error_log_page())
        body_row.addWidget(self.stack, stretch=1)
        outer.addLayout(body_row, stretch=1)

        # ── 4. Bottom System Status Bar ───────────────────────────────────────
        status_bar = QFrame()
        status_bar.setObjectName("StatusBar")
        status_bar.setFixedHeight(28)
        sb_layout = QHBoxLayout(status_bar)
        sb_layout.setContentsMargins(16, 0, 16, 0)
        sb_layout.setSpacing(16)

        self.sb_ai = QLabel("AI 엔진 확인 중")
        self.sb_ai.setObjectName("StatusBarText")
        self.sb_encoder = QLabel("오디오 인코더 확인 중")
        self.sb_encoder.setObjectName("StatusBarText")
        self.sb_next = QLabel("다음 스케줄 확인 중")
        self.sb_next.setObjectName("StatusBarText")

        sb_layout.addWidget(self.sb_ai)
        sb_layout.addWidget(self.sb_encoder)
        sb_layout.addStretch(1)
        sb_layout.addWidget(self.sb_next)
        sb_layout.addWidget(QSizeGrip(self))
        outer.addWidget(status_bar)

    def _build_record_page(self) -> QWidget:
        workspace = QWidget()
        workspace.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        ws_layout = QHBoxLayout(workspace)
        ws_layout.setContentsMargins(0, 0, 0, 0)
        ws_layout.setSpacing(0)

        # Center Stage (mirrors homepage .dash-main — stretch 135)
        work_panel = QFrame()
        work_panel.setObjectName("CenterStage")
        wp_layout = QVBoxLayout(work_panel)
        wp_layout.setContentsMargins(24, 22, 24, 20)
        wp_layout.setSpacing(16)

        # Top Recording Header (mirrors .dash-rec-head: meta + large 32px timer | compact dial + badge)
        rec_head = QHBoxLayout()
        rec_head.setSpacing(14)

        timer_col = QVBoxLayout()
        timer_col.setSpacing(3)
        meta_row = QHBoxLayout()
        meta_row.setSpacing(6)
        self.size_label = QLabel("0.0 MB")
        self.size_label.setObjectName("HeroMeta")
        meta_dot = QLabel("·")
        meta_dot.setObjectName("HeroMeta")
        self.meta_detail_label = QLabel("구간 0개 · 마커 0회 · 30분 단위 저장")
        self.meta_detail_label.setObjectName("HeroMeta")
        meta_row.addWidget(self.size_label)
        meta_row.addWidget(meta_dot)
        meta_row.addWidget(self.meta_detail_label)
        meta_row.addStretch(1)
        timer_col.addLayout(meta_row)

        self.elapsed_label = QLabel("00:00:00")
        self.elapsed_label.setObjectName("HeroTimer")
        timer_col.addWidget(self.elapsed_label)
        rec_head.addLayout(timer_col, stretch=1)

        right_head = QVBoxLayout()
        right_head.setSpacing(6)
        right_head.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.status_badge = QLabel("대기 중")
        self.status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._set_badge("대기 중", "rgba(23,23,23,0.05)", TOKENS["text_secondary"], TOKENS["primary"])
        right_head.addWidget(self.status_badge, alignment=Qt.AlignmentFlag.AlignRight)
        rec_head.addLayout(right_head)

        self.dial = RecordingDial()
        self.dial.setToolTip("클릭하여 녹음 시작 / 종료")
        self.dial.clicked.connect(lambda: self.stop(scheduled=False) if self.controller.recording else self.start("MANUAL"))
        rec_head.addWidget(self.dial)
        wp_layout.addLayout(rec_head)

        # Framed Waveform Box (mirrors homepage .dash-wave-box)
        wave_box = QFrame()
        wave_box.setObjectName("WaveBox")
        wb_layout = QVBoxLayout(wave_box)
        wb_layout.setContentsMargins(14, 10, 14, 10)
        self.waveform = WaveformStrip()
        wb_layout.addWidget(self.waveform)
        wp_layout.addWidget(wave_box)

        # Action Controls Row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_start = QPushButton("녹음 시작")
        self.btn_start.setObjectName("PrimaryBtn")
        self.btn_start.setIcon(make_button_icon("mic", color="#FFFFFF", disabled_color=TOKENS["text_secondary"], size=13))
        self.btn_start.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_start.clicked.connect(lambda: self.start("MANUAL"))
        btn_row.addWidget(self.btn_start)

        self.btn_stop = QPushButton("녹음 종료")
        self.btn_stop.setObjectName("DangerBtn")
        self.btn_stop.setIcon(make_icon("stop", color=TOKENS["danger_ink"], size=13))
        self.btn_stop.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_stop.clicked.connect(lambda: self.stop(scheduled=False))
        btn_row.addWidget(self.btn_stop)

        self.btn_marker = QPushButton("다음 환자 (F9)")
        self.btn_marker.setObjectName("TonalBtn")
        self.btn_marker.setIcon(make_icon("user_plus", color=TOKENS["text_primary"], size=13))
        self.btn_marker.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_marker.clicked.connect(self.mark_patient)
        btn_row.addWidget(self.btn_marker)

        self.btn_extend = QPushButton("+15분 연장")
        self.btn_extend.setObjectName("TonalBtn")
        self.btn_extend.setIcon(make_icon("clock_plus", color=TOKENS["text_primary"], size=13))
        self.btn_extend.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_extend.clicked.connect(self.extend_session)
        btn_row.addWidget(self.btn_extend)
        btn_row.addStretch(1)
        wp_layout.addLayout(btn_row)

        # 7-Stage Pipeline Stepper
        step_head = QHBoxLayout()
        step_title = QLabel("후처리 파이프라인")
        step_title.setObjectName("PanelHeading")
        self.stage_status_label = QLabel("대기 중")
        self.stage_status_label.setObjectName("MutedLabel")
        step_head.addWidget(step_title)
        step_head.addStretch(1)
        step_head.addWidget(self.stage_status_label)
        wp_layout.addLayout(step_head)

        stepper_row = QHBoxLayout()
        stepper_row.setSpacing(0)
        for idx, stage_key in enumerate(STAGES):
            pill = QLabel(_STAGE_SHORT[stage_key])
            pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pill.setFixedHeight(26)
            self.stage_pills[stage_key] = pill
            stepper_row.addWidget(pill, stretch=1)
            if idx < len(STAGES) - 1:
                conn = QFrame()
                conn.setFixedSize(8, 2)
                conn.setStyleSheet(f"background-color: {TOKENS['border_subtle']};")
                self._stage_connectors.append(conn)
                stepper_row.addWidget(conn)
        wp_layout.addLayout(stepper_row)
        self._refresh_stepper()

        # Live Activity & Transcript Status Box (mirrors homepage .dash-transcript)
        self.log_view = QPlainTextEdit()
        self.log_view.setObjectName("LogView")
        self.log_view.setReadOnly(True)
        self.log_view.setPlaceholderText("녹음, 스케줄, 전사 및 SHA-256 무결성 검증 기록이 여기에 표시됩니다. (개인정보 자동 마스킹)")
        wp_layout.addWidget(self.log_view, stretch=1)

        ws_layout.addWidget(work_panel, stretch=135)

        # Right Rail Panel (mirrors homepage .dash-summary — stretch 100)
        rail_panel = QFrame()
        rail_panel.setObjectName("RightRail")
        rp_layout = QVBoxLayout(rail_panel)
        rp_layout.setContentsMargins(20, 22, 20, 18)
        rp_layout.setSpacing(10)

        sched_head = QHBoxLayout()
        sched_title = QLabel("진료 자동 스케줄")
        sched_title.setObjectName("PanelHeading")
        sched_head.addWidget(sched_title)
        sched_head.addStretch(1)
        self.chk_auto = ToggleSwitch(checked=self.config.schedule.enabled)
        self.chk_auto.toggled.connect(self.save_schedule)
        sched_head.addWidget(self.chk_auto)
        rp_layout.addLayout(sched_head)

        sub_hint = QLabel("KST 기준 · 일요일 자동 휴무")
        sub_hint.setObjectName("MutedLabel")
        rp_layout.addWidget(sub_hint)

        table_rows = (
            ("월~금 오전", "am_start", "am_end"),
            ("월~금 오후", "pm_start", "pm_end"),
            ("토요일 오전", "saturday_am_start", "saturday_am_end"),
        )
        for label_text, start_key, end_key in table_rows:
            row_box = QFrame()
            row_box.setObjectName("ScheduleRow")
            r_layout = QHBoxLayout(row_box)
            r_layout.setContentsMargins(12, 6, 10, 6)
            r_layout.setSpacing(6)
            lbl = QLabel(label_text)
            lbl.setStyleSheet(f"color: {TOKENS['text_primary']}; font-weight: 600; font-size: 12px;")
            r_layout.addWidget(lbl)
            r_layout.addStretch(1)
            r_layout.addWidget(self._make_time_input(start_key))
            dash = QLabel("~")
            dash.setObjectName("MutedLabel")
            r_layout.addWidget(dash)
            r_layout.addWidget(self._make_time_input(end_key))
            rp_layout.addWidget(row_box)

        pause_box = QFrame()
        pause_box.setObjectName("ScheduleRow")
        p_layout = QHBoxLayout(pause_box)
        p_layout.setContentsMargins(12, 6, 10, 6)
        p_layout.setSpacing(6)
        p_lbl = QLabel("점심 후처리 중단")
        p_lbl.setStyleSheet(f"color: {TOKENS['text_secondary']}; font-weight: 600; font-size: 12px;")
        p_layout.addWidget(p_lbl)
        p_layout.addStretch(1)
        p_layout.addWidget(self._make_time_input("lunch_pause"))
        rp_layout.addWidget(pause_box)

        rp_layout.addLayout(self._make_toggle_row("토요일 오전 운영 (후처리 후 종료)", self.config.schedule.saturday_enabled, "chk_sat", self.save_schedule))

        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet(f"background-color: {TOKENS['border_subtle']};")
        rp_layout.addWidget(div)

        sys_title = QLabel("전원 및 시작 설정")
        sys_title.setObjectName("PanelHeading")
        rp_layout.addWidget(sys_title)

        rp_layout.addLayout(self._make_toggle_row("오늘 마지막 세션 (완료 후 PC 종료)", False, "chk_last", None))
        rp_layout.addLayout(self._make_toggle_row("Windows 시작 시 자동 실행", self._safe_check_startup(), "chk_startup", self.toggle_startup))

        ai_row = QFrame()
        ai_row.setObjectName("ScheduleRow")
        ai_row.setToolTip(
            "100% 로컬 LLM(Ollama 또는 OpenAI 호환 로컬 서버)으로 의사/환자 화자 구분 및 SOAP 요약을 무료로 생성합니다.\n"
            "좌측 'AI 요약 · 모델' 탭에서 PC 사양에 맞는 모델을 추천·설치하고 로컬 서버 주소를 바꿀 수 있습니다."
        )
        ai_layout = QHBoxLayout(ai_row)
        ai_layout.setContentsMargins(12, 7, 10, 7)
        ai_layout.setSpacing(6)
        ai_ic = QLabel()
        ai_ic.setPixmap(make_pixmap("cpu", color=TOKENS["primary"], size=13))
        ai_layout.addWidget(ai_ic)
        ai_lbl = QLabel("로컬 AI 요약 (화자·SOAP)")
        ai_lbl.setStyleSheet(f"color: {TOKENS['text_primary']}; font-weight: 600; font-size: 12px;")
        ai_layout.addWidget(ai_lbl)
        ai_tag = QLabel("무료 · 로컬")
        ai_tag.setStyleSheet(
            f"color: {TOKENS['primary_hover']}; background: rgba(100, 127, 168, 0.12); "
            "border: 1px solid rgba(100, 127, 168, 0.30); border-radius: 6px; "
            "padding: 1px 6px; font-size: 10px; font-weight: 700;"
        )
        ai_layout.addWidget(ai_tag)
        ai_layout.addStretch(1)
        self.chk_ai_summary = ToggleSwitch(checked=self.config.ai_summary_enabled)
        self.chk_ai_summary.toggled.connect(self.toggle_ai_summary)
        ai_layout.addWidget(self.chk_ai_summary)
        rp_layout.addWidget(ai_row)

        rp_layout.addStretch(1)

        shortcut_note = QLabel("단축키: F9 다음 환자 · Ctrl+R 녹음 토글 · Ctrl+O 폴더 열기")
        shortcut_note.setObjectName("MutedLabel")
        shortcut_note.setWordWrap(True)
        rp_layout.addWidget(shortcut_note)

        ws_layout.addWidget(rail_panel, stretch=100)
        return workspace

    def _build_records_page(self) -> QWidget:
        page = QWidget()
        page.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        layout = QHBoxLayout(page)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(16)

        list_panel = QFrame()
        list_panel.setObjectName("RailPanel")
        lp = QVBoxLayout(list_panel)
        lp.setContentsMargins(16, 16, 16, 16)
        lp.setSpacing(10)

        head = QHBoxLayout()
        title = QLabel("저장된 세션 목록")
        title.setObjectName("PanelHeading")
        head.addWidget(title)
        head.addStretch(1)
        btn_reload = QPushButton("새로고침")
        btn_reload.setObjectName("TonalBtn")
        btn_reload.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reload.clicked.connect(self._refresh_saved_records)
        head.addWidget(btn_reload)
        lp.addLayout(head)

        self.session_list = QListWidget()
        self.session_list.setObjectName("SessionList")
        self.session_list.currentItemChanged.connect(self._on_session_selected)
        lp.addWidget(self.session_list, stretch=1)
        layout.addWidget(list_panel, stretch=8)

        preview_panel = QFrame()
        preview_panel.setObjectName("WorkPanel")
        pp = QVBoxLayout(preview_panel)
        pp.setContentsMargins(18, 16, 18, 16)
        pp.setSpacing(10)

        self.preview_title = QLabel("세션을 선택하면 요약 및 전사문이 표시됩니다")
        self.preview_title.setObjectName("PanelHeading")
        pp.addWidget(self.preview_title)

        self.summary_preview = QPlainTextEdit()
        self.summary_preview.setObjectName("LogView")
        self.summary_preview.setReadOnly(True)
        self.summary_preview.setPlaceholderText("진료 요약(summary.txt) 미리보기")
        pp.addWidget(self.summary_preview, stretch=5)

        t_lbl = QLabel("타임스탬프 전사문 (transcript.txt)")
        t_lbl.setObjectName("MutedLabel")
        pp.addWidget(t_lbl)

        self.transcript_preview = QPlainTextEdit()
        self.transcript_preview.setObjectName("LogView")
        self.transcript_preview.setReadOnly(True)
        self.transcript_preview.setPlaceholderText("전사문 미리보기")
        pp.addWidget(self.transcript_preview, stretch=4)

        layout.addWidget(preview_panel, stretch=14)
        return page

    def _build_error_log_page(self) -> QWidget:
        page = QWidget()
        page.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)

        err_panel = QFrame()
        err_panel.setObjectName("WorkPanel")
        ep = QVBoxLayout(err_panel)
        ep.setContentsMargins(18, 16, 18, 16)
        ep.setSpacing(10)

        err_head = QHBoxLayout()
        err_title = QLabel("실패 / 오류 세션 내역 (DB 기록)")
        err_title.setObjectName("PanelHeading")
        err_head.addWidget(err_title)
        err_head.addStretch(1)

        btn_retry = QPushButton("실패 세션 재처리")
        btn_retry.setObjectName("PrimaryBtn")
        btn_retry.setIcon(make_button_icon("refresh", color=TOKENS["on_primary"], disabled_color=TOKENS["text_secondary"], size=14))
        btn_retry.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_retry.clicked.connect(self._retry_failed_sessions)
        err_head.addWidget(btn_retry)

        btn_err_reload = QPushButton("새로고침")
        btn_err_reload.setObjectName("TonalBtn")
        btn_err_reload.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_err_reload.clicked.connect(self._refresh_error_logs)
        err_head.addWidget(btn_err_reload)
        ep.addLayout(err_head)

        self.error_list = QListWidget()
        self.error_list.setObjectName("SessionList")
        self.error_list.setMaximumHeight(160)
        ep.addWidget(self.error_list)
        layout.addWidget(err_panel)

        file_panel = QFrame()
        file_panel.setObjectName("WorkPanel")
        fp = QVBoxLayout(file_panel)
        fp.setContentsMargins(18, 16, 18, 16)
        fp.setSpacing(8)

        f_head = QHBoxLayout()
        f_title = QLabel(f"상세 시스템 로그 ({self.controller.log_file_path.name})")
        f_title.setObjectName("PanelHeading")
        f_head.addWidget(f_title)
        f_head.addStretch(1)

        btn_copy_log = QPushButton("로그 복사")
        btn_copy_log.setObjectName("TonalBtn")
        btn_copy_log.setIcon(make_icon("copy", color=TOKENS["text_primary"], size=14))
        btn_copy_log.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy_log.clicked.connect(self._copy_system_log)
        f_head.addWidget(btn_copy_log)
        fp.addLayout(f_head)

        self.system_log_view = QPlainTextEdit()
        self.system_log_view.setObjectName("LogView")
        self.system_log_view.setReadOnly(True)
        self.system_log_view.setPlaceholderText("기록된 상세 오류 및 시스템 로그가 여기에 표시됩니다.")
        fp.addWidget(self.system_log_view, stretch=1)
        layout.addWidget(file_panel, stretch=1)
        return page

    def _make_toggle_row(self, text: str, initial: bool, attr_name: str, callback) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(2, 2, 2, 2)
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color: {TOKENS['text_primary']}; font-size: 12px;")
        toggle = ToggleSwitch(checked=initial)
        if callback is not None:
            toggle.toggled.connect(callback)
        setattr(self, attr_name, toggle)
        row.addWidget(lbl)
        row.addStretch(1)
        row.addWidget(toggle)
        return row

    def _make_time_input(self, key: str) -> QLineEdit:
        edit = QLineEdit(getattr(self.config.schedule, key))
        edit.setFixedWidth(58)
        edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        edit.editingFinished.connect(self.save_schedule)
        self.time_inputs[key] = edit
        return edit

    def switch_tab(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        tabs = (
            (0, self.tab_record, "mic"),
            (1, self.tab_records, "file_text"),
            (2, self.tab_models, "cpu"),
            (3, self.tab_logs, "alert_triangle"),
        )
        for tab_idx, btn, icon_name in tabs:
            is_active = tab_idx == index
            btn.setObjectName("SideNavActive" if is_active else "SideNavInactive")
            btn.setIcon(make_icon(icon_name, color=(TOKENS["primary"] if is_active else TOKENS["text_secondary"]), size=14))
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if index == 1:
            self._refresh_saved_records()
        elif index == 2:
            self.models_page.refresh_models()
        elif index == 3:
            self._refresh_error_logs()

    def _refresh_saved_records(self) -> None:
        self.session_list.clear()
        out_root = Path(self.config.output_save_dir)
        sessions = list_session_metadata(out_root)
        for meta in sessions[:50]:
            session_dir = meta.parent
            try:
                verified = " [검증완료]" if (session_dir / ".verified").is_file() else ""
                rel = session_dir.relative_to(out_root)
            except (OSError, ValueError):
                continue
            item = QListWidgetItem(f"{rel}{verified}")
            item.setData(Qt.ItemDataRole.UserRole, str(session_dir))
            self.session_list.addItem(item)

    def _refresh_error_logs(self) -> None:
        self.error_list.clear()
        for row in self.controller.db.get_task_errors():
            summary = f"[{row['updated_at']}] {row['session_id']} · {row['stage']} (재시도 {row['retry_count']}회) — {mask_sensitive(row['error'])}"
            self.error_list.addItem(QListWidgetItem(summary))

        log_path = self.controller.log_file_path
        try:
            if log_path.is_file():
                text = log_path.read_text(encoding="utf-8", errors="replace")
                self.system_log_view.setPlainText("\n".join(text.splitlines()[-300:]))
            else:
                self.system_log_view.setPlainText("(아직 저장된 시스템 로그 파일이 없습니다)")
        except OSError:
            self.system_log_view.setPlainText("(시스템 로그 파일을 읽을 수 없습니다)")

    def _retry_failed_sessions(self) -> None:
        retried = self.controller.retry_failed_sessions()
        if retried:
            self.append_log(f"실패 세션 {len(retried)}건 재처리 시작: {', '.join(retried)}")
            self.switch_tab(0)
        else:
            self.append_log("재처리할 실패 세션이 없습니다.")
        self._refresh_error_logs()

    def _copy_system_log(self) -> None:
        QApplication.clipboard().setText(self.system_log_view.toPlainText())
        self.append_log("상세 시스템 로그가 클립보드에 복사되었습니다.")

    def _on_session_selected(self, current: QListWidgetItem | None, _previous=None) -> None:
        if current is None:
            return
        session_dir = Path(current.data(Qt.ItemDataRole.UserRole))
        self.preview_title.setText(f"세션: {session_dir.name}")
        sum_path = session_dir / "summary.txt"
        tr_path = session_dir / "transcript.txt"
        self.summary_preview.setPlainText(read_text_safe(sum_path, "(요약 파일 없음)"))
        self.transcript_preview.setPlainText(read_text_safe(tr_path, "(전사 파일 없음)"))

    def _refresh_system_status(self) -> None:
        encoder_ok = importlib.util.find_spec("av") is not None
        self.sb_encoder.setText("오디오 인코더: 내장(Opus)" if encoder_ok else "오디오 인코더: 미감지")
        if self.config.ai_summary_enabled:
            self.sb_ai.setText(
                f"Recodoc v{APP_VERSION} · 로컬 AI 요약 ({self.config.ollama_model}) · {self.config.stt_model}"
            )
        else:
            self.sb_ai.setText(
                f"Recodoc v{APP_VERSION} · 로컬 전사 전용 ({self.config.stt_model}) · 로컬 AI 요약 꺼짐"
            )
        sched = self.config.schedule
        if sched.enabled:
            self.sb_next.setText(f"자동 스케줄 활성 (월~금 {sched.am_start}–{sched.am_end} / {sched.pm_start}–{sched.pm_end})")
        else:
            self.sb_next.setText("자동 스케줄 꺼짐 (수동 모드)")

    def _check_for_updates_async(self) -> None:
        url = (self.config.update_manifest_url or "").strip()
        if not url:
            return
        self._update_check_worker = _UpdateCheckWorker(url)
        self._update_check_worker.found.connect(self._on_update_found)
        self._update_check_worker.start()

    def _on_update_found(self, release: ReleaseInfo) -> None:
        self._pending_release = release
        note = f" — {release.notes}" if release.notes else ""
        self.update_banner_label.setText(f"새 버전 Recodoc v{release.version} 사용 가능 (현재 v{APP_VERSION}){note}")
        self.update_banner.setVisible(True)
        self.append_log(f"새 업데이트 감지됨: v{release.version}")

    def _start_update_download(self) -> None:
        if not self._pending_release:
            return
        if self.controller.recording or self.controller.processing:
            QMessageBox.information(
                self,
                "업데이트 대기",
                "현재 녹음 또는 후처리가 진행 중입니다.\n완료된 후 다시 [지금 업데이트]를 눌러 주세요.",
            )
            return
        self.btn_apply_update.setEnabled(False)
        self._update_dl_worker = _UpdateDownloadWorker(self._pending_release)
        self._update_dl_worker.progress.connect(lambda pct, msg: self.update_banner_label.setText(msg))
        self._update_dl_worker.ready.connect(self._on_update_ready)
        self._update_dl_worker.failed.connect(self._on_update_failed)
        self._update_dl_worker.start()

    def _on_update_ready(self, installer_path: str) -> None:
        self.append_log(f"업데이트 검증 완료 → 설치 프로그램 실행: {installer_path}")
        launch_installer(installer_path)
        self.close()

    def _on_update_failed(self, error: str) -> None:
        self.btn_apply_update.setEnabled(True)
        self.update_banner_label.setText(f"업데이트 실패: {error}")
        self.append_log(f"업데이트 실패: {error}")
        QMessageBox.warning(self, "업데이트 실패", error)

    def _on_refresh_clicked(self) -> None:
        self._refresh_system_status()
        self._refresh_saved_records()
        self._refresh_error_logs()
        self.append_log("시스템 상태, 저장 기록 및 오류 로그를 새로고침했습니다.")

    def _copy_path(self) -> None:
        QApplication.clipboard().setText(self.path_label.text())
        self.append_log("저장 폴더 경로가 클립보드에 복사되었습니다.")

    def _bind_shortcuts(self) -> None:
        QShortcut(QKeySequence("F9"), self, activated=self.mark_patient)
        QShortcut(
            QKeySequence("Ctrl+R"),
            self,
            activated=lambda: self.stop(scheduled=False) if self.controller.recording else self.start("MANUAL"),
        )
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self.open_folder)

    def _refresh_stepper(self) -> None:
        for idx, stage_key in enumerate(STAGES):
            pill = self.stage_pills[stage_key]
            done = self._stage_completed_all or (self._current_stage_index > idx)
            active = (not self._stage_completed_all) and (self._current_stage_index == idx)
            if done:
                pill.setStyleSheet(
                    f"background-color: {TOKENS['success_soft']}; color: {TOKENS['success']}; "
                    "border: 1px solid rgba(70,167,88,0.35); border-radius: 10px; font-size: 11px; font-weight: 600;"
                )
            elif active:
                pill.setStyleSheet(
                    "background-color: rgba(100, 127, 168, 0.14); color: #3D5578; "
                    f"border: 1px solid {TOKENS['primary']}; border-radius: 10px; font-size: 11px; font-weight: 700;"
                )
            else:
                pill.setStyleSheet(
                    "background-color: rgba(23, 23, 23, 0.04); "
                    f"color: {TOKENS['text_secondary']}; border: 1px solid rgba(23,23,23,0.08); "
                    "border-radius: 10px; font-size: 11px; font-weight: 500;"
                )
            if idx < len(self._stage_connectors):
                color = TOKENS["success"] if done else TOKENS["border_subtle"]
                self._stage_connectors[idx].setStyleSheet(f"background-color: {color};")

    def _set_badge(self, text: str, bg: str, fg: str, tab_color: str) -> None:
        state = (text, bg, fg, tab_color)
        if self._badge_state == state:
            return
        self._badge_state = state
        self.status_badge.setText(text)
        self.status_badge.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border: 1px solid rgba(23,23,23,0.10); "
            "border-radius: 12px; padding: 4px 12px; font-size: 11px; font-weight: 600;"
        )
        if not hasattr(self, "stack") or self.stack.currentIndex() == 0:
            self.tab_record.setIcon(make_icon("mic", color=tab_color, size=14))

    def _sync_controls(self) -> None:
        rec = self.controller.recording
        self.btn_start.setEnabled(not rec)
        self.btn_stop.setEnabled(rec)
        self.btn_marker.setEnabled(rec)
        self.btn_extend.setEnabled(rec)

    def append_log(self, message: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        safe = mask_sensitive(message)
        self.log_view.appendPlainText(f"[{stamp}] {safe}")
        try:
            with self.controller.log_file_path.open("a", encoding="utf-8") as fh:
                fh.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} [UI] {safe}\n")
        except OSError:
            pass

    @staticmethod
    def _safe_check_startup() -> bool:
        try:
            return is_startup_registered()
        except Exception:
            return False

    def toggle_startup(self, checked: bool) -> None:
        try:
            if checked:
                register_startup()
                self.append_log("Windows 시작 시 자동 실행이 등록되었습니다.")
            else:
                remove_startup()
                self.append_log("Windows 시작 시 자동 실행이 해제되었습니다.")
        except Exception as exc:
            self.chk_startup.blockSignals(True)
            self.chk_startup.setChecked(self._safe_check_startup())
            self.chk_startup.blockSignals(False)
            QMessageBox.critical(self, "자동 실행 설정 실패", mask_sensitive(exc))

    def toggle_ai_summary(self, checked: bool) -> None:
        self.config.ai_summary_enabled = bool(checked)
        save_config(self.config, self.controller.config_path)
        self._refresh_system_status()
        if checked:
            self.append_log(
                f"로컬 AI 요약(화자 구분 + SOAP)이 켜졌습니다. (모델: {self.config.ollama_model})"
            )
        else:
            self.append_log("로컬 AI 요약이 꺼졌습니다. (전사 전용 모드)")

    def start(self, label: str = "MANUAL", *, scheduled: bool = False, is_last_session: bool | None = None) -> None:
        try:
            if is_last_session is not None:
                self.chk_last.setChecked(is_last_session)
            elif label == "PM" and not self.chk_last.isChecked():
                self.chk_last.setChecked(True)
            sid = self.controller.start_recording(
                label,
                is_last_session=self.chk_last.isChecked(),
                shutdown_after=self.chk_last.isChecked(),
                scheduled=scheduled,
            )
            self.power.start()
            self._current_stage_index = -1
            self._stage_completed_all = False
            self._refresh_stepper()
            self._set_badge("REC 녹음 중", TOKENS["danger_soft"], TOKENS["danger_ink"], TOKENS["danger"])
            self.append_log(f"녹음 시작 ({sid})")
            self._sync_controls()
        except Exception as exc:
            safe_err = mask_sensitive(exc)
            self.append_log(f"녹음 시작 실패: {safe_err}")
            QMessageBox.critical(self, "녹음 시작 실패", safe_err)

    def stop(self, *, scheduled: bool = False) -> None:
        if self.controller.recording:
            self.controller.stop_recording(scheduled=scheduled)
            self.append_log("녹음 종료 요청됨" + (" (자동 스케줄)" if scheduled else ""))

    def mark_patient(self) -> None:
        if self.controller.mark_patient():
            self.append_log("다음 환자 마커 기록 요청")

    def extend_session(self) -> None:
        try:
            self.controller.extend_schedule(15)
            self.append_log("현재 세션 종료 시각 +15분 연장됨")
        except Exception as exc:
            self.append_log(f"연장 실패: {mask_sensitive(exc)}")

    def open_folder(self) -> None:
        try:
            resolved = self.controller.open_output_dir()
            self.path_label.setText(str(resolved))
            self.append_log(f"저장 폴더 열기: {resolved}")
        except Exception as exc:
            QMessageBox.critical(self, "폴더 열기 실패", mask_sensitive(exc))

    def choose_folder(self) -> None:
        selected = QFileDialog.getExistingDirectory(self, "최종 저장 폴더 선택", self.config.output_save_dir)
        if selected:
            try:
                self.controller.set_output_dir(selected)
                self.path_label.setText(self.config.output_save_dir)
                self._refresh_saved_records()
                self.append_log(f"저장 폴더 변경: {self.config.output_save_dir}")
            except Exception as exc:
                QMessageBox.critical(self, "폴더 변경 실패", mask_sensitive(exc))

    def save_schedule(self) -> None:
        try:
            self.controller.update_schedule(
                enabled=self.chk_auto.isChecked(),
                am_start=self.time_inputs["am_start"].text(),
                am_end=self.time_inputs["am_end"].text(),
                pm_start=self.time_inputs["pm_start"].text(),
                pm_end=self.time_inputs["pm_end"].text(),
                lunch_pause=self.time_inputs["lunch_pause"].text(),
                saturday_enabled=self.chk_sat.isChecked(),
                saturday_am_start=self.time_inputs["saturday_am_start"].text(),
                saturday_am_end=self.time_inputs["saturday_am_end"].text(),
            )
            self._refresh_system_status()
        except ValueError as exc:
            QMessageBox.warning(self, "시간 설정 오류", str(exc))
            for key, widget in self.time_inputs.items():
                widget.blockSignals(True)
                widget.setText(getattr(self.config.schedule, key))
                widget.blockSignals(False)
            self.chk_auto.blockSignals(True)
            self.chk_auto.setChecked(self.config.schedule.enabled)
            self.chk_auto.blockSignals(False)
            self.chk_sat.blockSignals(True)
            self.chk_sat.setChecked(self.config.schedule.saturday_enabled)
            self.chk_sat.blockSignals(False)

    def _prompt_shutdown_countdown(self, session_id: str) -> None:
        if not self.controller.should_trigger_shutdown(session_id):
            return
        self._shutdown_cancel = threading.Event()
        dlg = ShutdownCountdownDialog(
            self,
            self.controller.db,
            self._shutdown_cancel,
            lambda: self.append_log("사용자가 자동 PC 종료를 취소했습니다."),
        )
        dlg.open()

    def _tick(self) -> None:
        now = datetime.now(self.controller.scheduler.timezone)
        self.clock_label.setText(now.strftime("%H:%M:%S"))
        self.date_label.setText(now.strftime("%Y-%m-%d (%a) · KST"))

        for event in self.controller.poll_events():
            etype = event.get("type")
            if etype == "error":
                msg = mask_sensitive(event.get("message", ""))
                self._set_badge("녹음 오류", TOKENS["warning_soft"], TOKENS["warning_ink"], TOKENS["warning"])
                self.append_log(f"오류: {msg}")
            elif etype == "audio_error":
                self.append_log(f"오디오 경고: {mask_sensitive(event.get('message', ''))}")
            elif etype == "session_overrun":
                self.append_log("주의: 단일 녹음 세션이 5시간을 초과했습니다.")
            elif etype == "patient_marked":
                self.append_log(f"환자 마커 #{self.controller.marker_count} 기록 완료")
            elif etype == "stopped":
                self._current_stage_index = 0
                self._stage_completed_all = False
                self._refresh_stepper()
                self.stage_status_label.setText("후처리 시작")
                self._set_badge("후처리 중", TOKENS["primary_soft"], TOKENS["primary_hover"], TOKENS["primary"])
                self.append_log("녹음 종료 → 후처리 파이프라인 시작")
            elif etype == "pipeline_stage":
                stage = event.get("stage", "")
                if stage in STAGES:
                    self._current_stage_index = STAGES.index(stage)
                    self._stage_completed_all = False
                    self._refresh_stepper()
                    self.stage_status_label.setText(f"진행 중 · {_STAGE_SHORT[stage]}")
                if not self.controller.recording:
                    self._set_badge("후처리 중", TOKENS["primary_soft"], TOKENS["primary_hover"], TOKENS["primary"])
            elif etype == "pipeline_complete":
                self._stage_completed_all = True
                self._refresh_stepper()
                self.stage_status_label.setText("검증 및 정리 완료")
                if not self.controller.recording:
                    self._set_badge("저장 검증 완료", TOKENS["success_soft"], TOKENS["success_ink"], TOKENS["success"])
                    self.power.stop()
                sid = event.get("session_id", "")
                self._refresh_saved_records()
                self.append_log(f"후처리 완료 및 검증 통과 ({sid})")
                if sid:
                    self._prompt_shutdown_countdown(sid)
            elif etype in ("pipeline_error", "pipeline_stopped"):
                if etype == "pipeline_stopped":
                    self.stage_status_label.setText("일시 중단 (재개 대기)")
                    self.append_log("후처리가 안전하게 일시 중단되었습니다.")
                else:
                    msg = mask_sensitive(event.get("message", ""))
                    self.stage_status_label.setText("후처리 오류")
                    self._set_badge("후처리 오류", TOKENS["warning_soft"], TOKENS["warning_ink"], TOKENS["warning"])
                    self.append_log(f"후처리 오류: {msg}")
                    self._refresh_error_logs()
                if not self.controller.recording:
                    self.power.stop()

        for sched_event in self.controller.scheduler.tick(now):
            if sched_event.action == "start" and not self.controller.recording:
                self.start(sched_event.label, scheduled=True, is_last_session=sched_event.is_last_session)
            elif sched_event.action == "stop" and self.controller.recording:
                self.stop(scheduled=True)
            elif sched_event.action == "pause_pipeline":
                self.controller.pause_pipeline()
                self.append_log("점심 후처리 일시중단 시각 도달 → 오후 진료 종료 후 자동 재개")

        recording = self.controller.recording
        elapsed = self.controller.recording_elapsed_seconds if recording else 0
        hrs, rem = divmod(elapsed, 3600)
        mins, secs = divmod(rem, 60)
        self.elapsed_label.setText(f"{hrs:02d}:{mins:02d}:{secs:02d}")
        if recording:
            self.size_label.setText(f"{self.controller.current_session_size_mb:.1f} MB")
            self.meta_detail_label.setText(f"구간 {self.controller.current_segment_count}개 · 마커 {self.controller.marker_count}회")
        else:
            self.meta_detail_label.setText(f"구간 0개 · 마커 {self.controller.marker_count}회")

        self.dial.set_recording(recording, elapsed)
        self.waveform.set_active(recording)

        if recording:
            self._set_badge("REC 녹음 중", TOKENS["danger_soft"], TOKENS["danger_ink"], TOKENS["danger"])
        elif not self.controller.processing and self.status_badge.text() == "REC 녹음 중":
            self._set_badge("대기 중", "rgba(23,23,23,0.05)", TOKENS["text_secondary"], TOKENS["primary"])

        self._sync_controls()

    def closeEvent(self, event) -> None:
        if self.controller.recording:
            reply = QMessageBox.question(
                self,
                "녹음 중 종료 확인",
                "현재 진료 녹음이 진행 중입니다.\n녹음을 중단하고 프로그램을 종료하시겠습니까?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        self._timer.stop()
        if self._shutdown_cancel:
            self._shutdown_cancel.set()
        shutdown_qthread(self._update_check_worker)
        shutdown_qthread(self._update_dl_worker)
        self.models_page.shutdown_workers()
        self.power.stop()
        self.controller.close()
        event.accept()


def main() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    window = RecordMedWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
