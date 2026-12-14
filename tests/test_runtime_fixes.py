"""Application/Infrastructure 계층 결함 회귀 테스트 (neon_fix P1-4, P2-5~8)."""
from __future__ import annotations

import importlib
import sys
import threading
from types import SimpleNamespace


# ---------- P1-4 selftest av 선택 import ----------
def test_selftest_imports_and_reports_without_av(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "av", None)  # import av -> ImportError
    monkeypatch.delitem(sys.modules, "app.selftest", raising=False)
    monkeypatch.delitem(sys.modules, "recording.encoder", raising=False)
    selftest = importlib.import_module("app.selftest")
    report = tmp_path / "report.txt"
    code = selftest.run_selftest(report)
    text = report.read_text(encoding="utf-8")
    assert code == 1
    assert "FAIL pyav_opus" in text
    assert "av" in text
    monkeypatch.delitem(sys.modules, "app.selftest", raising=False)


# ---------- P2-5 shutdown 워커 자체 DB 커넥션 ----------
def test_shutdown_worker_opens_own_connection_in_thread(tmp_path, monkeypatch):
    from system import power_manager
    from system.database import Database

    db_path = tmp_path / "t.sqlite3"
    Database(db_path).close()
    closed: list[bool] = []
    orig_close = Database.close

    def spy_close(self):
        closed.append(True)
        orig_close(self)

    monkeypatch.setattr(Database, "close", spy_close)
    result: dict = {}

    def target():
        try:
            result["ok"] = power_manager.run_shutdown_countdown(
                db_path, seconds=1, shutdown=True, sleep=lambda _s: None,
                execute=lambda *a, **k: result.setdefault("exec", True),
            )
        except Exception as exc:  # pragma: no cover
            result["err"] = exc

    t = threading.Thread(target=target)
    t.start()
    t.join(5)
    assert "err" not in result
    assert result["ok"] is True and result["exec"] is True
    assert closed == [True]


# ---------- P2-6 QThread 안전 종료 ----------
def test_shutdown_qthread_stops_running_thread(qapp):
    from PySide6.QtCore import QThread
    from app.qt_threads import shutdown_qthread

    class Loop(QThread):
        def run(self):
            while not self.isInterruptionRequested():
                self.msleep(10)

    t = Loop()
    t.start()
    assert t.isRunning()
    shutdown_qthread(t, timeout_ms=2000)
    assert not t.isRunning()
    shutdown_qthread(None)  # None 안전


# ---------- P2-7 NAS 경로 예외 처리 ----------
def test_list_session_metadata_skips_unstatable(tmp_path, monkeypatch):
    from pathlib import Path
    from app import fs_safe

    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "metadata.json").write_text("{}")
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "metadata.json").write_text("{}")
    orig_stat = Path.stat

    def flaky_stat(self, *a, **k):
        if self.parent.name == "b" and self.name == "metadata.json":
            raise OSError("NAS gone")
        return orig_stat(self, *a, **k)

    monkeypatch.setattr(Path, "stat", flaky_stat)
    result = fs_safe.list_session_metadata(tmp_path)
    assert [p.parent.name for p in result] == ["a"]


def test_list_session_metadata_missing_root_returns_empty(tmp_path):
    from app import fs_safe

    assert fs_safe.list_session_metadata(tmp_path / "nope") == []


def test_read_text_safe_handles_decode_and_os_errors(tmp_path):
    from app import fs_safe

    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"\xff\xfe\xfa")
    assert fs_safe.read_text_safe(bad, "FALLBACK").startswith("(")
    assert fs_safe.read_text_safe(tmp_path / "missing.txt", "FALLBACK") == "FALLBACK"
    ok = tmp_path / "ok.txt"
    ok.write_text("안녕", encoding="utf-8")
    assert fs_safe.read_text_safe(ok, "FALLBACK") == "안녕"


# ---------- P2-8 Ollama 현재 모델 unload ----------
def test_safe_unload_ollama_passes_configured_model(monkeypatch):
    from app import controller as ctrl_mod

    calls: list[dict] = []
    monkeypatch.setattr(ctrl_mod, "unload_ollama", lambda **kw: calls.append(kw))
    obj = ctrl_mod.Controller.__new__(ctrl_mod.Controller)
    obj.config = SimpleNamespace(ollama_model="exaone3.5:7.8b")
    obj._safe_unload_ollama()
    assert calls == [{"model": "exaone3.5:7.8b"}]
