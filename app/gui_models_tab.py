from __future__ import annotations

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor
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
    validate_model_name,
)
from ai.summary_worker import is_default_ollama_endpoint, is_openai_compatible_endpoint
from domain.ai_models import (
    LEGACY_MODELS,
    LICENSE_SAFE_NOTE,
    RECOMMENDED_MODELS,
    is_non_commercial_model,
    recommend_model_for_hardware,
)
from system.logger import mask_sensitive
from .gui_icons import make_button_icon, make_icon
from .gui_theme import TOKENS
from .qt_threads import shutdown_qthread

_TIER_TITLES = {
    "저사양": "경량 · 8GB RAM (외장 GPU 불필요)",
    "표준": "표준 · 16GB RAM (권장)",
    "고급": "고급 · 외장 GPU 12GB 이상",
}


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
    """Tab page for local LLM engine setup, license-safe model catalog, and endpoint selection."""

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
        self._ollama_mode: bool = is_default_ollama_endpoint(getattr(controller.config, "summary_endpoint", ""))
        self._busy: bool = False
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)

        # Top Card: PC Hardware, active model, local endpoint & progress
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
        self.active_model_label.setStyleSheet(f"color: {TOKENS['primary']}; font-weight: 600; font-size: 12px;")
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

        # Local endpoint row (Ollama default or an OpenAI-compatible local server such as Amperite)
        endpoint_row = QHBoxLayout()
        endpoint_row.setSpacing(8)
        endpoint_label = QLabel("로컬 서버")
        endpoint_label.setObjectName("MutedLabel")
        self.endpoint_input = QLineEdit(str(getattr(self.controller.config, "summary_endpoint", "")))
        self.endpoint_input.setPlaceholderText(
            "http://127.0.0.1:11434/api/generate · http://127.0.0.1:18080/v1 · http://100.x.x.x:포트/v1"
        )
        self.endpoint_input.setToolTip(
            "Ollama 기본 주소 또는 OpenAI 호환 로컬/Tailscale 추론 서버 주소입니다.\n"
            "보안을 위해 127.0.0.1 / localhost 또는 Tailscale 사설 주소(100.64.0.0/10, *.ts.net)만 허용합니다."
        )
        self.endpoint_input.editingFinished.connect(self._save_endpoint)
        self.btn_save_endpoint = QPushButton("적용")
        self.btn_save_endpoint.setObjectName("TonalBtn")
        self.btn_save_endpoint.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save_endpoint.clicked.connect(self._save_endpoint)
        endpoint_row.addWidget(endpoint_label)
        endpoint_row.addWidget(self.endpoint_input, stretch=1)
        endpoint_row.addWidget(self.btn_save_endpoint)
        el.addLayout(endpoint_row)

        endpoint_hint = QLabel(
            "Ollama(11434) 외에 Amperite·llama.cpp 등 OpenAI 호환 서버(/v1)와 Tailscale 사설 주소(100.x.x.x, *.ts.net)도 연결할 수 있습니다. "
            "일반 LAN·공용 인터넷 주소는 차단됩니다."
        )
        endpoint_hint.setObjectName("MutedLabel")
        endpoint_hint.setWordWrap(True)
        el.addWidget(endpoint_hint)

        # License warning banner (shown only when a non-commercial model is active)
        self.license_banner = QFrame()
        self.license_banner.setObjectName("WarnBanner")
        lb_layout = QHBoxLayout(self.license_banner)
        lb_layout.setContentsMargins(12, 8, 12, 8)
        self.license_warning = QLabel()
        self.license_warning.setObjectName("WarnText")
        self.license_warning.setWordWrap(True)
        lb_layout.addWidget(self.license_warning)
        self.license_banner.setVisible(False)
        el.addWidget(self.license_banner)

        # Real-time % Progress Bar
        prog_row = QHBoxLayout()
        self.progress_status = QLabel("대기 중 · 원하는 모델을 선택해 다운로드하거나 최신 버전으로 업데이트할 수 있습니다.")
        self.progress_status.setObjectName("MutedLabel")
        self.progress_status.setWordWrap(True)
        self.progress_pct_label = QLabel("0%")
        self.progress_pct_label.setStyleSheet(
            f"color: {TOKENS['primary']}; font-family: 'Consolas', sans-serif; font-weight: 700; font-size: 12px;"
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
                background-color: {TOKENS["primary"]};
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
        l_title = QLabel("상업 안전 추천 모델 및 설치된 LLM")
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

        info_box = QFrame()
        info_box.setObjectName("InfoBanner")
        info_layout = QHBoxLayout(info_box)
        info_layout.setContentsMargins(12, 8, 12, 8)
        self.info_label = QLabel(LICENSE_SAFE_NOTE)
        self.info_label.setObjectName("InfoText")
        self.info_label.setWordWrap(True)
        info_layout.addWidget(self.info_label)
        ll.addWidget(info_box)

        self.model_list = QListWidget()
        self.model_list.setObjectName("SessionList")
        ll.addWidget(self.model_list, stretch=1)

        # Custom model bar (Ollama pull in default mode, or direct model selection for external local servers)
        custom_row = QHBoxLayout()
        custom_row.setSpacing(8)
        self.custom_label = QLabel("새 모델 직접 추가:")
        self.custom_label.setObjectName("MutedLabel")
        self.custom_input = QLineEdit()
        self.custom_input.setPlaceholderText("예: qwen3.5:4b, gemma4:e4b, llama3.2:latest (모델명 입력 후 다운로드)")
        self.btn_custom_pull = QPushButton("다운로드 / 업데이트")
        self.btn_custom_pull.setObjectName("PrimaryBtn")
        self.btn_custom_pull.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_custom_pull.clicked.connect(self._pull_custom)
        custom_row.addWidget(self.custom_label)
        custom_row.addWidget(self.custom_input, stretch=1)
        custom_row.addWidget(self.btn_custom_pull)
        ll.addLayout(custom_row)

        layout.addWidget(list_card, stretch=1)

    def _add_section_header(self, text: str) -> None:
        item = QListWidgetItem(text)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled)
        item.setData(Qt.ItemDataRole.UserRole, None)
        item.setForeground(QColor(TOKENS["text_secondary"]))
        self.model_list.addItem(item)

    def _add_model_item(self, spec, *, active: str, tags: list[str], installed: bool) -> None:
        badge = " · ".join(tags)
        text = (
            f"[{badge}]  {spec.display_name} ({spec.name}, ~{spec.size_gb:.1f} GB · {spec.license}) "
            f"— {spec.description}"
        )
        item = QListWidgetItem(text)
        item.setData(Qt.ItemDataRole.UserRole, spec.name)
        item.setToolTip(f"라이선스: {spec.license} · 예상 용량: ~{spec.size_gb:.1f} GB · 최소 VRAM: {spec.min_vram_gb} GB")
        self.model_list.addItem(item)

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

        endpoint = str(getattr(self.controller.config, "summary_endpoint", ""))
        self._ollama_mode = is_default_ollama_endpoint(endpoint)
        self._installed_map.clear()
        installed_ok = False
        if self._ollama_mode:
            installed_ok = is_ollama_installed()
            if installed_ok:
                try:
                    for m in list_installed_models():
                        self._installed_map[str(m.get("name", ""))] = m
                except Exception:
                    pass

        self.btn_install_ollama.setVisible(self._ollama_mode and not installed_ok)
        self.btn_install_recommended.setEnabled(self._ollama_mode and not self._busy)
        self.btn_pull.setEnabled(self._ollama_mode and not self._busy)
        self.btn_delete.setEnabled(self._ollama_mode and not self._busy)
        if self._ollama_mode:
            self.custom_label.setText("새 모델 직접 추가:")
            self.custom_input.setPlaceholderText("예: qwen3.5:4b, gemma4:e4b, llama3.2:latest (모델명 입력 후 다운로드)")
            self.btn_custom_pull.setText("다운로드 / 업데이트")
            self.info_label.setText(LICENSE_SAFE_NOTE + " 모든 추론은 127.0.0.1 로컬에서만 실행됩니다.")
        else:
            server_kind = "OpenAI 호환" if is_openai_compatible_endpoint(endpoint) else "사용자 지정"
            self.custom_label.setText(f"{server_kind} 서버 모델명:")
            self.custom_input.setPlaceholderText("서버에 로드된 모델 이름 (예: Qwen4-35B-A3B-FP8, qwen4)")
            self.btn_custom_pull.setText("이 모델 사용")
            self.info_label.setText(
                f"외부 추론 서버({endpoint})를 사용 중입니다. 모델명은 서버에 로드된 이름과 정확히 일치해야 하며, "
                "localhost·Tailscale 사설 주소 외에는 차단됩니다. Ollama 모델 다운로드·삭제는 기본 주소(11434)에서만 가능합니다."
            )

        self.model_list.clear()
        active = self.controller.config.ollama_model
        suffix = " · 외부/원격 서버" if not self._ollama_mode else ""
        self.active_model_label.setText(f"현재 요약 모델: {active}{suffix}")

        if is_non_commercial_model(active):
            self.license_warning.setText(
                f"주의: 현재 '{active}'는 비상업/별도 계약 라이선스 모델입니다. "
                "상업 배포용으로는 Apache-2.0 모델(Qwen 3.5)로 전환을 권장합니다."
            )
            self.license_banner.setVisible(True)
        else:
            self.license_banner.setVisible(False)

        seen: set[str] = set()
        tiers = list(dict.fromkeys(spec.tier for spec in RECOMMENDED_MODELS))
        for tier in tiers:
            self._add_section_header(_TIER_TITLES.get(tier, tier))
            for spec in RECOMMENDED_MODELS:
                if spec.tier != tier:
                    continue
                seen.add(spec.name)
                is_inst = spec.name in self._installed_map
                tags = []
                if spec.name == active:
                    tags.append("사용 중")
                if spec.name == self._recommended_name:
                    tags.append("내 PC 추천")
                if self._ollama_mode:
                    tags.append("설치됨" if is_inst else "미설치")
                self._add_model_item(spec, active=active, tags=tags, installed=is_inst)

        legacy_to_show = [
            spec for spec in LEGACY_MODELS
            if spec.name in self._installed_map or spec.name == active
        ]
        if legacy_to_show:
            self._add_section_header("구형 모델 (기존 설치 호환 · 라이선스 안전)")
            for spec in legacy_to_show:
                seen.add(spec.name)
                is_inst = spec.name in self._installed_map
                tags = []
                if spec.name == active:
                    tags.append("사용 중")
                if self._ollama_mode:
                    tags.append("설치됨" if is_inst else "미설치")
                self._add_model_item(spec, active=active, tags=tags, installed=is_inst)

        custom_installed = [(name, info) for name, info in sorted(self._installed_map.items()) if name not in seen]
        if custom_installed:
            self._add_section_header("사용자 추가 모델")
            for name, info in custom_installed:
                seen.add(name)
                gb = (info.get("size") or 0) / (1024 ** 3)
                prefix = "사용 중 · 설치됨" if name == active else "설치됨"
                item = QListWidgetItem(f"[{prefix}]  {name} ({gb:.1f} GB) — 사용자 추가 모델")
                item.setData(Qt.ItemDataRole.UserRole, name)
                self.model_list.addItem(item)

        if not self._ollama_mode and active not in seen:
            self._add_section_header("서버 지정 모델")
            item = QListWidgetItem(f"[사용 중]  {active} — 외부/원격 서버 모델")
            item.setData(Qt.ItemDataRole.UserRole, active)
            self.model_list.addItem(item)

    def _selected_model_name(self) -> str | None:
        item = self.model_list.currentItem()
        if item is None:
            return None
        data = item.data(Qt.ItemDataRole.UserRole)
        return str(data) if data else None

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        for btn in (
            self.btn_install_ollama,
            self.btn_install_recommended,
            self.btn_use,
            self.btn_pull,
            self.btn_delete,
            self.btn_custom_pull,
        ):
            btn.setEnabled(not busy)
        if not self._ollama_mode:
            self.btn_install_recommended.setEnabled(False)
            self.btn_pull.setEnabled(False)
            self.btn_delete.setEnabled(False)

    def _pull_recommended(self) -> None:
        if not self._ollama_mode:
            return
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
        if not self._ollama_mode:
            return
        self._start_worker("install_ollama")

    def _save_endpoint(self) -> None:
        raw = self.endpoint_input.text().strip()
        previous = str(self.controller.config.summary_endpoint)
        try:
            self.controller.set_summary_endpoint(raw)
        except ValueError:
            self.endpoint_input.setText(previous)
            QMessageBox.warning(
                self,
                "로컬 서버 주소 오류",
                "추론 서버 주소는 http://127.0.0.1:포트, http://localhost:포트 또는 Tailscale 사설 주소\n"
                "(http://100.x.x.x:포트/..., http://<기기>.ts.net/...)만 사용할 수 있습니다.\n"
                "일반 LAN·외부 네트워크 주소는 환자 데이터 보호를 위해 차단됩니다.",
            )
            return
        current = str(self.controller.config.summary_endpoint)
        self.endpoint_input.setText(current)
        if current != previous:
            self._on_log(f"로컬 요약 서버 변경: {current}")
        self.refresh_models()

    def _activate_model(self, name: str) -> None:
        self.controller.set_ollama_model(name)
        self.refresh_models()
        self.model_changed.emit(name)
        self._on_log(f"요약 모델 변경됨: {name}")

    def _use_selected(self) -> None:
        name = self._selected_model_name()
        if not name:
            return
        if not self._ollama_mode:
            self._activate_model(name)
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
        self._activate_model(name)

    def _pull_selected(self) -> None:
        if not self._ollama_mode:
            return
        name = self._selected_model_name()
        if name:
            self._start_worker("pull", name)

    def _pull_custom(self) -> None:
        raw = self.custom_input.text().strip()
        if not raw:
            hint = "다운로드할 모델 이름(예: qwen3.5:4b)을 입력해 주세요." if self._ollama_mode else "로컬 서버에 로드된 모델 이름을 입력해 주세요."
            QMessageBox.information(self, "모델명 입력", hint)
            return
        if not self._ollama_mode:
            try:
                name = validate_model_name(raw)
            except ValueError as exc:
                QMessageBox.warning(self, "모델명 오류", str(exc))
                return
            self.custom_input.clear()
            self._activate_model(name)
            return
        self.custom_input.clear()
        self._start_worker("pull", raw)

    def _delete_selected(self) -> None:
        if not self._ollama_mode:
            return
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
