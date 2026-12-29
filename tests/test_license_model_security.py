"""License-safe model catalog, local endpoint routing, and update/security hardening tests."""
from __future__ import annotations

import json

import pytest


# ---------- License-safe model catalog ----------
def test_recommended_catalog_excludes_non_commercial_models():
    from domain.ai_models import RECOMMENDED_MODELS, is_non_commercial_model

    names = [spec.name for spec in RECOMMENDED_MODELS]
    assert names
    assert all("exaone" not in name.lower() for name in names)
    assert all(spec.commercial_ok for spec in RECOMMENDED_MODELS)
    assert all(spec.license for spec in RECOMMENDED_MODELS)
    assert is_non_commercial_model("exaone3.5:7.8b")
    assert is_non_commercial_model("hf.co/LGAI-EXAONE/EXAONE-4.0-32B")
    assert not is_non_commercial_model("qwen3.5:4b")


def test_recommend_model_for_hardware_returns_catalog_entries():
    from domain.ai_models import RECOMMENDED_MODELS, recommend_model_for_hardware

    names = {spec.name for spec in RECOMMENDED_MODELS}
    assert recommend_model_for_hardware(vram_gb=12.0, ram_gb=32.0) == "qwen3.5:9b"
    assert recommend_model_for_hardware(vram_gb=8.0, ram_gb=16.0) == "qwen3.5:4b"
    assert recommend_model_for_hardware(vram_gb=None, ram_gb=8.0) == "qwen3.5:2b"
    assert recommend_model_for_hardware(vram_gb=0.0, ram_gb=16.0) == "qwen3.5:4b"
    for vram, ram in ((12.0, 32.0), (8.0, 16.0), (None, 8.0), (None, 32.0)):
        assert recommend_model_for_hardware(vram_gb=vram, ram_gb=ram) in names


# ---------- Defaults: Whisper turbo + license-safe local LLM ----------
def test_config_defaults_use_turbo_stt_and_license_safe_llm():
    from system.config import AppConfig, DEFAULT_OLLAMA_MODEL, DEFAULT_STT_MODEL, DEFAULT_SUMMARY_ENDPOINT

    config = AppConfig()
    assert config.stt_model == "large-v3-turbo" == DEFAULT_STT_MODEL
    assert config.ollama_model == "qwen3.5:4b" == DEFAULT_OLLAMA_MODEL
    assert config.summary_endpoint == DEFAULT_SUMMARY_ENDPOINT
    assert config.stt_initial_prompt
    assert "localhost" in DEFAULT_SUMMARY_ENDPOINT or "127.0.0.1" in DEFAULT_SUMMARY_ENDPOINT


def test_summary_defaults_match_config():
    import inspect

    from ai import stt_worker, summary_worker
    from tasks import pipeline

    assert inspect.signature(stt_worker.stt_process).parameters["model_name"].default == "large-v3-turbo"
    assert inspect.signature(pipeline.run_pipeline).parameters["model_name"].default == "large-v3-turbo"
    assert inspect.signature(pipeline.run_pipeline).parameters["ollama_model"].default == "qwen3.5:4b"
    assert inspect.signature(pipeline.unload_ollama).parameters["model"].default == "qwen3.5:4b"
    assert inspect.signature(summary_worker.summarize).parameters["model"].default == "qwen3.5:4b"


# ---------- Endpoint validation (localhost only, no credentials) ----------
@pytest.mark.parametrize(
    "endpoint",
    [
        "http://192.168.0.10:11434/api/generate",
        "https://example.com/v1",
        "http://user:pass@127.0.0.1:11434/api/generate",
        "ftp://127.0.0.1:11434/api/generate",
        "file:///etc/passwd",
        "http://100.63.255.255:11434/api/generate",
        "http://100.128.0.1:11434/api/generate",
        "http://qwen4-server.taileac300.ts.net.evil.com/v1",
        "http://evil-ts.net/v1",
    ],
)
def test_config_rejects_remote_or_credentialed_endpoint(endpoint):
    from system.config import AppConfig

    with pytest.raises(ValueError):
        AppConfig(summary_endpoint=endpoint)


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://100.64.0.1:11434/api/generate",
        "http://100.97.61.97:35741/v1",
        "http://100.127.255.254:11434/api/generate",
        "https://qwen4-server.taileac300.ts.net/v1",
        "http://[fd7a:115c:a1e0::1]:11434/api/generate",
    ],
)
def test_config_accepts_tailscale_private_endpoints(endpoint):
    from system.config import AppConfig

    assert AppConfig(summary_endpoint=endpoint).summary_endpoint == endpoint


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://127.0.0.1:11434/api/generate",
        "http://localhost:11434/api/generate",
        "http://127.0.0.1:18080/v1",
        "http://[::1]:18080/v1",
    ],
)
def test_config_accepts_local_endpoints(endpoint):
    from system.config import AppConfig

    assert AppConfig(summary_endpoint=endpoint).summary_endpoint == endpoint


def test_validate_ollama_endpoint_blocks_remote_hosts():
    from ai.summary_worker import validate_ollama_endpoint

    with pytest.raises(ValueError):
        validate_ollama_endpoint("http://10.0.0.5:11434/api/generate")
    with pytest.raises(ValueError):
        validate_ollama_endpoint("http://token@127.0.0.1:11434/api/generate")
    assert validate_ollama_endpoint(" http://127.0.0.1:18080/v1 ") == "http://127.0.0.1:18080/v1"
    assert validate_ollama_endpoint("http://100.97.61.97:35741/v1") == "http://100.97.61.97:35741/v1"
    assert (
        validate_ollama_endpoint("https://qwen4-server.taileac300.ts.net/v1")
        == "https://qwen4-server.taileac300.ts.net/v1"
    )
    with pytest.raises(ValueError):
        validate_ollama_endpoint("http://100.63.0.1:11434/api/generate")
    with pytest.raises(ValueError):
        validate_ollama_endpoint("http://user:pass@100.97.61.97:11434/api/generate")


# ---------- Thinking OFF & OpenAI-compatible local server (e.g. Amperite) ----------
def test_thinking_toggle_is_disabled_for_modern_models():
    from ai.summary_worker import ollama_payload, openai_chat_payload, supports_thinking_toggle

    assert supports_thinking_toggle("qwen3.5:4b")
    assert supports_thinking_toggle("gemma4:e4b")
    assert supports_thinking_toggle("qwen4")
    assert supports_thinking_toggle("Qwen4-35B-A3B-FP8")
    assert ollama_payload("qwen3.5:4b", "prompt")["think"] is False
    assert ollama_payload("qwen4", "prompt")["think"] is False
    assert ollama_payload("qwen2.5:7b-instruct-q4_K_M", "prompt").get("think") is None
    assert openai_chat_payload("gemma4:e4b", "prompt")["chat_template_kwargs"] == {"enable_thinking": False}
    assert "think" in ollama_payload("qwen3.5:4b", "prompt")


def test_openai_compatible_endpoint_detection_and_url():
    from ai.summary_worker import (
        is_default_ollama_endpoint,
        is_openai_compatible_endpoint,
        openai_chat_url,
    )

    assert is_openai_compatible_endpoint("http://127.0.0.1:18080/v1")
    assert is_openai_compatible_endpoint("http://127.0.0.1:18080/v1/chat/completions")
    assert not is_openai_compatible_endpoint("http://127.0.0.1:11434/api/generate")
    assert is_default_ollama_endpoint("http://127.0.0.1:11434/api/generate")
    assert not is_default_ollama_endpoint("http://127.0.0.1:18080/v1")
    assert openai_chat_url("http://127.0.0.1:18080/v1") == "http://127.0.0.1:18080/v1/chat/completions"


def test_summarize_routes_openai_compatible_local_server():
    from ai.summary_worker import summarize

    captured: dict = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps(
                {"choices": [{"message": {"content": "  S: 테스트  "}}]}
            ).encode("utf-8")

    def fake_opener(req, timeout=None):
        captured["url"] = req.full_url
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return FakeResponse()

    result = summarize(
        "환자: 두통이 있어요",
        model="Qwen4-35B-A3B-FP8",
        endpoint="http://127.0.0.1:18080/v1",
        opener=fake_opener,
    )
    assert result == "S: 테스트"
    assert captured["url"] == "http://127.0.0.1:18080/v1/chat/completions"
    assert captured["body"]["model"] == "Qwen4-35B-A3B-FP8"
    assert captured["body"]["stream"] is False


def test_clean_summary_text_strips_leaked_reasoning_preamble():
    from ai.summary_worker import clean_summary_text

    raw = (
        "The transcript is short. Let me organize faithfully.\n"
        "Let me write.[화자 구분 대화 정리]\n"
        "- 의사: 어디가 불편하세요?\n\n[SOAP 진료 요약]\n- S: 목 통증"
    )
    cleaned = clean_summary_text(raw)
    assert cleaned.startswith("[화자 구분 대화 정리]")
    assert "Let me organize" not in cleaned
    already_clean = "[화자 구분 대화 정리]\n- 의사: 안녕하세요"
    assert clean_summary_text(already_clean) == already_clean
    assert clean_summary_text("") == ""
    assert clean_summary_text("  plain summary  ") == "plain summary"


def test_summarize_openai_compatible_strips_reasoning_and_allows_tailscale():
    from ai.summary_worker import summarize

    captured: dict = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps(
                {
                    "choices": [
                        {
                            "message": {
                                "content": "Let me think...\nFinal: [화자 구분 대화 정리]\n- 의사: 테스트"
                            }
                        }
                    ]
                }
            ).encode("utf-8")

    def fake_opener(req, timeout=None):
        captured["url"] = req.full_url
        captured["host"] = req.get_header("Host")
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return FakeResponse()

    result = summarize(
        "환자: 두통이 있어요",
        model="Qwen4-35B-A3B-FP8",
        endpoint="http://100.97.61.97:35741/v1",
        opener=fake_opener,
    )
    assert result == "[화자 구분 대화 정리]\n- 의사: 테스트"
    assert captured["url"] == "http://100.97.61.97:35741/v1/chat/completions"
    assert captured["body"]["model"] == "Qwen4-35B-A3B-FP8"
    assert captured["body"]["chat_template_kwargs"] == {"enable_thinking": False}
    assert captured["body"]["stream"] is False


# ---------- Updater hardening ----------
class _FakeHttpResponse:
    def __init__(self, payload: dict):
        self._raw = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def geturl(self):
        return "https://daytology-code.github.io/Recodoc/latest.json"

    def read(self, n=-1):
        return self._raw if n < 0 else self._raw[:n]


def test_updater_rejects_non_https_manifest_and_relative_download():
    from system.updater import check_for_update

    def opener(_req, timeout=None):
        raise AssertionError("opener must not be called for insecure URLs")

    with pytest.raises(ValueError):
        check_for_update("http://example.com/latest.json", opener=opener)
    with pytest.raises(ValueError):
        check_for_update("http://user:pass@example.com/latest.json", opener=opener)

    manifest = {
        "version": "9.9.9",
        "released_at": "2026-12-19",
        "download_url": "./downloads/Recodoc_Setup_v9.9.9.exe",
        "sha256": "a" * 64,
        "notes": "bad relative download",
    }
    with pytest.raises(ValueError):
        check_for_update(
            "https://daytology-code.github.io/Recodoc/latest.json",
            opener=lambda _req, timeout=None: _FakeHttpResponse(manifest),
        )


def test_updater_parses_valid_https_manifest_and_verifies_sha256(tmp_path):
    from domain.updater import ReleaseInfo
    from system.updater import check_for_update, download_and_verify_installer

    manifest = {
        "version": "9.9.9",
        "released_at": "2026-12-19",
        "size_mb": 1.0,
        "download_url": "https://github.com/daytology-code/Recodoc/releases/download/v9.9.9/Recodoc_Setup_v9.9.9.exe",
        "sha256": "a" * 64,
        "notes": "valid manifest",
    }
    release = check_for_update(
        "https://daytology-code.github.io/Recodoc/latest.json",
        current_version="1.0.0",
        opener=lambda _req, timeout=None: _FakeHttpResponse(manifest),
    )
    assert release.version == "9.9.9"
    assert release.sha256 == "a" * 64

    payload = b"installer-bytes"
    import hashlib

    digest = hashlib.sha256(payload).hexdigest()

    class InstallerResponse:
        headers = {"Content-Length": str(len(payload))}

        def __init__(self):
            self._sent = False

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def geturl(self):
            return release.download_url

        def read(self, n=-1):
            if self._sent:
                return b""
            self._sent = True
            return payload

    bad_release = ReleaseInfo(
        version="9.9.9",
        released_at="2026-12-19",
        download_url=release.download_url,
        sha256="b" * 64,
    )
    with pytest.raises(ValueError):
        download_and_verify_installer(
            bad_release,
            dest_dir=tmp_path,
            opener=lambda _req, timeout=None: InstallerResponse(),
        )
    assert not (tmp_path / "Recodoc_Setup_v9.9.9.exe").exists()

    good_release = ReleaseInfo(
        version="9.9.9",
        released_at="2026-12-19",
        download_url=release.download_url,
        sha256=digest,
    )
    path = download_and_verify_installer(
        good_release,
        dest_dir=tmp_path,
        opener=lambda _req, timeout=None: InstallerResponse(),
    )
    assert path.read_bytes() == payload


def test_updater_manifest_size_limit():
    from system.updater import _MAX_MANIFEST_BYTES, check_for_update

    class HugeResponse(_FakeHttpResponse):
        def __init__(self):
            self._raw = b" " * (_MAX_MANIFEST_BYTES + 1)

    with pytest.raises(ValueError):
        check_for_update(
            "https://daytology-code.github.io/Recodoc/latest.json",
            opener=lambda _req, timeout=None: HugeResponse(),
        )


# ---------- Model name validation & legacy file migration ----------
def test_validate_model_name_allows_local_server_ids_and_rejects_injection():
    from ai.model_manager import validate_model_name

    assert validate_model_name("Qwen4-35B-A3B-FP8") == "Qwen4-35B-A3B-FP8"
    assert validate_model_name("qwen3.5:4b") == "qwen3.5:4b"
    assert validate_model_name("hf.co/user/repo:Q4_K_M") == "hf.co/user/repo:Q4_K_M"
    for bad in ("", "   ", "bad model", "../evil", "a;b", "x" * 200):
        with pytest.raises(ValueError):
            validate_model_name(bad)


def test_legacy_database_and_log_are_migrated_once(tmp_path):
    from system.database import migrate_legacy_database
    from system.logger import migrate_legacy_log

    legacy_db = tmp_path / "record_med.sqlite3"
    legacy_db.write_bytes(b"db")
    legacy_log = tmp_path / "record_med.log"
    legacy_log.write_text("log", encoding="utf-8")

    assert migrate_legacy_database(tmp_path) == tmp_path / "recodoc.sqlite3"
    assert migrate_legacy_log(tmp_path) == tmp_path / "recodoc.log"
    assert (tmp_path / "recodoc.sqlite3").read_bytes() == b"db"
    assert (tmp_path / "recodoc.log").read_text(encoding="utf-8") == "log"
    assert not legacy_db.exists() and not legacy_log.exists()
    # Idempotent on second launch
    assert migrate_legacy_database(tmp_path) is None
    assert migrate_legacy_log(tmp_path) is None
