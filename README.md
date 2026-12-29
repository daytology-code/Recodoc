# Recodoc

Local-first clinical recording for Windows. Recodoc records scheduled AM/PM clinic sessions, splits audio into exact-frame segments, recovers crashed WAV headers, encodes Opus with built-in PyAV, transcribes locally with Whisper, and (optionally) writes speaker-separated SOAP summaries with a local LLM. Nothing is uploaded to a cloud service.

## Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[audio,ai,test,windows-credentials]"
pytest
```

Launch the desktop UI with `python Recodoc.pyw`. The app creates `config.json`, `recodoc.sqlite3`, and `recodoc.log` on first launch (existing `record_med.*` data is migrated automatically). Review the save directory and obtain the required patient consent before recording.

## Local AI

- **STT:** `faster-whisper` with `large-v3-turbo` default, VAD filtering, a Korean clinical-terminology `initial_prompt`, CUDA `float16` with automatic CPU `int8` fallback.
- **Summary LLM catalog:** commercially safe models only — Qwen 3.5 2B/4B/9B (Apache-2.0) and Gemma 4 E4B (Gemma Terms of Use). Non-commercial / separately contracted families such as EXAONE are intentionally excluded from recommendations. Legacy Qwen 2.5 / Gemma 3 entries stay selectable for existing installs.
- **Thinking off:** Qwen 3.x / Gemma 4 requests pin non-thinking mode so small clinic PCs answer SOAP prompts quickly.
- **Engines:** Ollama (`http://127.0.0.1:11434/api/generate`), any OpenAI-compatible local server (`http://127.0.0.1:<port>/v1`, e.g. Amperite/llama.cpp), or a model server on your own Tailscale tailnet (`http://100.x.x.x:<port>/v1`, `https://<machine>.ts.net/v1`). Configure it in the **AI 요약 · 모델** tab.
- Hardware detection (`nvidia-smi` VRAM/RAM/CPU) recommends the best tier and installs it with one click.

## Security

- Summary endpoints are restricted to loopback (`127.0.0.1` / `localhost` / `::1`) or Tailscale private addresses (`100.64.0.0/10`, `fd7a:115c:a1e0::/48`, `*.ts.net`), without embedded credentials. Plain LAN hosts, public hosts, and non-HTTP schemes are rejected.
- Auto-update manifests and installers must be HTTPS (or localhost for tests); downloads are streamed to a temporary file and verified with SHA-256 before launch. Manifest size is capped.
- The Ollama installer is downloaded over HTTPS from an allow-listed host, checked for Authenticode signature validity, and only then executed silently.
- Diagnostic logs pass through automatic masking of patient names, resident/business numbers, phone numbers, and email addresses. URLs are validated before logging.
- Credentials are stored separately through Windows Credential Manager (`keyring`).
- The uninstaller offers program-only removal or complete deletion of local settings, database, logs, and recordings.

## Tests

```powershell
pytest
```

Tests use generated PCM and mock network/GPU calls; no microphone, GPU, or Ollama daemon is required.
