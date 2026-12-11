# Recodoc (Record Med)

Local-first foundation for scheduled AM/PM clinical recording sessions. Current implementation includes configuration, SQLite persistence, the KST scheduler, save-path validation, privacy-conscious logging, Windows Credential Manager integration, exact-frame WAV segmentation, crash header recovery, WASAPI input selection, and built-in PyAV Opus encoding.

## Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[audio,ai,test,windows-credentials]"
pytest
```

Opus conversion uses the bundled `av` (PyAV) library directly without requiring external FFmpeg. The application creates `config.json` and its local database on first launch. Review the save directory and obtain the required patient consent before recording. Credentials are stored separately through Windows Credential Manager.

Launch the desktop UI with `python Recodoc.pyw`. Enable the schedule and check each configured start/end time before relying on unattended operation. `system.startup.register_startup()` can register a Windows logon entry when called explicitly.

Audio input currently expects a Windows WASAPI device. Tests use generated PCM and do not require a microphone or GPU.
