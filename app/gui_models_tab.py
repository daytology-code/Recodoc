from __future__ import annotations

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ai.model_manager import (
    delete_model,
    detect_hardware_profile,
    install_ollama_silent,
    is_ollama_installed,
    list_installed_models,
    pull_model,
)
from domain.ai_models import RECOMMENDED_MODELS, recommend_model_for_hardware
from system.logger import mask_sensitive
from .gui_icons import make_button_icon, make_icon
from .gui_theme import TOKENS
from .qt_threads import shutdown_qthread


class _ModelActionWorker(QThread):
    progress = Signal(int, str)
    succeeded = Signal(str)
    failed = Signal(str)

    def __init__(self, action: str, model_name: str = ""):
        super().__init__()
        self.action = action
        self.model_name = model_name

    def run(self) -> None:
        try:
            if self.action == "install_ollama":
                install_ollama_silent(on_progress=lambda p, m: self.progress.emit(p, m))
                self.succeeded.emit("Ollama 설치 및 서버 준비가 완료되었습니다.")
            elif self.action == "pull":
                pull_model(self.model_name, on_progress=lambda p, m: self.progress.emit(p, m))
                self.succeeded.emit(f"모델 '{self.model_name}' 다운로드/업데이트가 완료되었습니다.")
            elif self.action == "delete":
                delete_model(self.model_name)
                self.succeeded.emit(f"모델 '{self.model_name}' 삭제가 완료되었습니다.")
        except Exception as exc:
            self.failed.emit(mask_sensitive(exc))


class AIModelManagerPage(QWidget):
    """Tab page for installing Ollama, downloading/updating LLMs with % progress, and selecting active model."""

    model_changed = Signal(str)

    def __init__(self, controller, *, on_log):
        super().__init__()
        self.controller = controller
        self._on_log = on_log
        self._worker: _ModelActionWorker | None = None
        self._installed_map: dict[str, dict] = {}
        self._hw_detected = False
        self._gpu_name: str = "감지 대기"
        self._vram_gb: float | None = None
        self._ram_gb: float | None = None
        self._cpu_cores: int = 1
        self._recommended_name: str = recommend_model_for_hardware(vram_gb=None, ram_gb=None)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)

        # Top Card: PC Hardware & Ollama Status + Install Progress Bar (%)
        env_card = QFrame()
        env_card.setObjectName("WorkPanel")
        el = QVBoxLayout(env_card)
        el.setContentsMargins(18, 16, 18, 16)
        el.setSpacing(10)

        head = QHBoxLayout()
        title = QLabel("로컬 AI 엔진 및 모델 관리")
        title.setObjectName("PanelHeading")
        head.addWidget(title)
        head.addStretch(1)

        vram_text = f"{self._gpu_name} ({self._vram_gb:.1f} GB VRAM)" if self._vram_gb else self._gpu_name
        self.hw_label = QLabel(f"하드웨어: {vram_text}")
        self.hw_label.setObjectName("MutedLabel")
        head.addWidget(self.hw_label)
        el.addLayout(head)

        status_row = QHBoxLayout()
        status_row.setSpacing(10)
        self.active_model_label = QLabel(f"현재 요약 모델: {self.controller.config.ollama_model}")
        self.active_model_label.setStyleSheet(f"color: {TOKENS['mint']}; font-weight: 600; font-size: 12px;")
        status_row.addWidget(self.active_model_label)
        status_row.addStretch(1)

        self.btn_install_ollama = QPushButton("Ollama 자동 설치")
        self.btn_install_ollama.setObjectName("PrimaryBtn")
        self.btn_install_ollama.setIcon(make_button_icon("download", color="#FFFFFF", disabled_color=TOKENS["text_secondary"], size=14))
        self.btn_install_ollama.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_install_ollama.clicked.connect(self._install_ollama)
        status_row.addWidget(self.btn_install_ollama)

        self.btn_install_recommended = QPushButton("내 PC 추천 모델 설치")
        self.btn_install_recommended.setObjectName("PrimaryBtn")
        self.btn_install_recommended.setIcon(make_button_icon("download", color="#FFFFFF", disabled_color=TOKENS["text_secondary"], size=13))
        self.btn_install_recommended.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_install_recommended.clicked.connect(self._pull_recommended)
        status_row.addWidget(self.btn_install_recommended)

        btn_refresh = QPushButton("사양·목록 새로고침")
        btn_refresh.setObjectName("TonalBtn")
        btn_refresh.setIcon(make_icon("refresh", color=TOKENS["text_primary"], size=14))
        btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_refresh.clicked.connect(self.refresh_models)
        status_row.addWidget(btn_refresh)
        el.addLayout(status_row)

        # Real-time % Progress Bar
        prog_row = QHBoxLayout()
        self.progress_status = QLabel("대기 중 · 원하는 모델을 선택해 다운로드하거나 최신 버전으로 업데이트할 수 있습니다.")
        self.progress_status.setObjectName("MutedLabel")
        self.progress_pct_label = QLabel("0%")
        self.progress_pct_label.setStyleSheet(
            f"color: {TOKENS['mint']}; font-family: 'Consolas', sans-serif; font-weight: 700; font-size: 12px;"
        )
        prog_row.addWidget(self.progress_status, stretch=1)
        prog_row.addWidget(self.progress_pct_label)
        el.addLayout(prog_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setStyleSheet(
            f"""
            QProgressBar {{
                background-color: rgba(23, 23, 23, 0.08);
                border: none;
                border-radius: 3px;
            }}
            QProgressBar::chunk {{
                background-color: {TOKENS["mint"]};
                border-radius: 3px;
            }}
            """
        )
        el.addWidget(self.progress_bar)
        layout.addWidget(env_card)

        # Bottom Card: Model Catalog + Custom Model Input
        list_card = QFrame()
        list_card.setObjectName("WorkPanel")
        ll = QVBoxLayout(list_card)
        ll.setContentsMargins(18, 16, 18, 16)
        ll.setSpacing(10)

        l_head = QHBoxLayout()
        l_title = QLabel("추천 및 설치된 LLM 모델")
        l_title.setObjectName("PanelHeading")
        l_head.addWidget(l_title)
        l_head.addStretch(1)

        self.btn_use = QPushButton("이 모델 사용")
        self.btn_use.setObjectName("PrimaryBtn")
        self.btn_use.setIcon(make_button_icon("check", color=TOKENS["on_primary"], disabled_color=TOKENS["text_secondary"], size=14))
        self.btn_use.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_use.clicked.connect(self._use_selected)
        l_head.addWidget(self.btn_use)

        self.btn_pull = QPushButton("다운로드 / 업데이트")
        self.btn_pull.setObjectName("TonalBtn")
        self.btn_pull.setIcon(make_icon("download", color=TOKENS["text_primary"], size=14))
        self.btn_pull.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pull.clicked.connect(self._pull_selected)
        l_head.addWidget(self.btn_pull)

        self.btn_delete = QPushButton("삭제")
        self.btn_delete.setObjectName("DangerBtn")
        self.btn_delete.setIcon(make_icon("trash", color=TOKENS["danger_ink"], size=14))
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.clicked.connect(self._delete_selected)
        l_head.addWidget(self.btn_delete)
        ll.addLayout(l_head)

        self.model_list = QListWidget()
        self.model_list.setObjectName("SessionList")
        ll.addWidget(self.model_list, stretch=1)

        # Custom new model bar (Future-proof for qwen3, gemma4, etc.)
        custom_row = QHBoxLayout()
        custom_row.setSpacing(8)
        c_lbl = QLabel("새 모델 직접 추가:")
        c_lbl.setObjectName("MutedLabel")
        self.custom_input = QLineEdit()
        self.custom_input.setPlaceholderText("예: qwen3:8b, gemma3:12b, llama3.2:latest (모델명 입력 후 다운로드)")
        self.btn_custom_pull = QPushButton("다운로드 / 업데이트")
        self.btn_custom_pull.setObjectName("PrimaryBtn")
        self.btn_custom_pull.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_custom_pull.clicked.connect(self._pull_custom)
        custom_row.addWidget(c_lbl)
        custom_row.addWidget(self.custom_input, stretch=1)
        custom_row.addWidget(self.btn_custom_pull)
        ll.addLayout(custom_row)

        layout.addWidget(list_card, stretch=1)

    def refresh_models(self) -> None:
        if not self._hw_detected:
            prof = detect_hardware_profile()
            self._gpu_name = prof.gpu_name
            self._vram_gb = prof.vram_gb
            self._ram_gb = prof.ram_gb
            self._cpu_cores = prof.cpu_cores
            self._recommended_name = recommend_model_for_hardware(vram_gb=prof.vram_gb, ram_gb=prof.ram_gb)
            gpu_part = f"{self._gpu_name} ({self._vram_gb:.1f} GB VRAM)" if self._vram_gb else self._gpu_name
            ram_part = f" · RAM {self._ram_gb:.0f} GB" if self._ram_gb else ""
            self.hw_label.setText(f"내 PC 사양: {gpu_part}{ram_part} · {self._cpu_cores}코어  |  추천: {self._recommended_name}")
            self.btn_install_recommended.setText(f"추천 모델 설치 ({self._recommended_name.split(':')[0]})")
            self._hw_detected = True
        installed_ok = is_ollama_installed()
        self.btn_install_ollama.setVisible(not installed_ok)
        self._installed_map.clear()
        if installed_ok:
            try:
                for m in list_installed_models():
                    self._installed_map[str(m.get("name", ""))] = m
            except Exception:
                pass

        self.model_list.clear()
        active = self.controller.config.ollama_model
        self.active_model_label.setText(f"현재 요약 모델: {active}")

        seen: set[str] = set()
        for spec in RECOMMENDED_MODELS:
            seen.add(spec.name)
            is_inst = spec.name in self._installed_map
            tags = []
            if spec.name == active:
                tags.append("사용 중")
            if spec.name == self._recommended_name:
                tags.append("내 PC 추천")
            tags.append("설치됨" if is_inst else "미설치")
            badge = " · ".join(tags)
            text = f"[{badge}]  {spec.display_name} ({spec.name}, ~{spec.size_gb:.1f} GB) — {spec.description}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, spec.name)
            self.model_list.addItem(item)

        # Also list any custom installed models not in catalog
        for name, info in sorted(self._installed_map.items()):
            if name in seen:
                continue
            gb = (info.get("size") or 0) / (1024 ** 3)
            prefix = "사용 중 · 설치됨" if name == active else "설치됨"
            item = QListWidgetItem(f"[{prefix}]  {name} ({gb:.1f} GB) — 사용자 추가 모델")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.model_list.addItem(item)

    def _selected_model_name(self) -> str | None:
        item = self.model_list.currentItem()
        return str(item.data(Qt.ItemDataRole.UserRole)) if item is not None else None

    def _set_busy(self, busy: bool) -> None:
        for btn in (
            self.btn_install_ollama,
            self.btn_install_recommended,
            self.btn_use,
            self.btn_pull,
            self.btn_delete,
            self.btn_custom_pull,
        ):
            btn.setEnabled(not busy)

    def _pull_recommended(self) -> None:
        if not is_ollama_installed():
            self._install_ollama()
            return
        self._start_worker("pull", self._recommended_name)

    def _start_worker(self, action: str, model_name: str = "") -> None:
        if self._worker and self._worker.isRunning():
            return
        self._set_busy(True)
        self.progress_bar.setValue(0)
        self.progress_pct_label.setText("0%")
        self._worker = _ModelActionWorker(action, model_name)
        self._worker.progress.connect(self._on_progress)
        self._worker.succeeded.connect(self._on_success)
        self._worker.failed.connect(self._on_fail)
        self._worker.start()

    def shutdown_workers(self) -> None:
        """Called from the main window closeEvent so no QThread outlives the window."""
        shutdown_qthread(self._worker, timeout_ms=2000)

    def _on_progress(self, pct: int, message: str) -> None:
        self.progress_bar.setValue(pct)
        self.progress_pct_label.setText(f"{pct}%")
        self.progress_status.setText(message)

    def _on_success(self, message: str) -> None:
        self._set_busy(False)
        self.progress_bar.setValue(100)
        self.progress_pct_label.setText("100%")
        self.progress_status.setText(message)
        self._on_log(message)
        self.refresh_models()

    def _on_fail(self, error: str) -> None:
        self._set_busy(False)
        self.progress_status.setText(f"오류: {error}")
        self._on_log(f"AI 모델 작업 오류: {error}")
        QMessageBox.warning(self, "AI 모델 작업 실패", error)

    def _install_ollama(self) -> None:
        self._start_worker("install_ollama")

    def _use_selected(self) -> None:
        name = self._selected_model_name()
        if not name:
            return
        if name not in self._installed_map:
            reply = QMessageBox.question(
                self,
                "모델 미설치",
                f"'{name}' 모델이 아직 설치되지 않았습니다.\n지금 다운로드하시겠습니까?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._start_worker("pull", name)
            return
        self.controller.set_ollama_model(name)
        self.refresh_models()
        self.model_changed.emit(name)
        self._on_log(f"요약 모델 변경됨: {name}")

    def _pull_selected(self) -> None:
        name = self._selected_model_name()
        if name:
            self._start_worker("pull", name)

    def _pull_custom(self) -> None:
        name = self.custom_input.text().strip()
        if not name:
            QMessageBox.information(self, "모델명 입력", "다운로드할 모델 이름(예: qwen3:8b)을 입력해 주세요.")
            return
        self.custom_input.clear()
        self._start_worker("pull", name)

    def _delete_selected(self) -> None:
        name = self._selected_model_name()
        if not name or name not in self._installed_map:
            return
        reply = QMessageBox.question(
            self,
            "모델 삭제 확인",
            f"'{name}' 모델을 이 PC에서 삭제하시겠습니까?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._start_worker("delete", name)
