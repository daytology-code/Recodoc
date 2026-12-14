from __future__ import annotations

import math
from pathlib import Path
import struct
import tempfile
import traceback
import wave

try:
    import av
    _AV_IMPORT_ERROR: Exception | None = None
except ImportError as _exc:  # PyAV 누락 시에도 셀프테스트 리포트는 생성되어야 함
    av = None
    _AV_IMPORT_ERROR = _exc


def _generate_sine_wav(path: Path, *, sample_rate: int = 16000, seconds: float = 1.0) -> None:
    frames = bytearray()
    for i in range(int(sample_rate * seconds)):
        sample = int(10000 * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))
        frames.extend(struct.pack("<h", sample))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))


def run_selftest(report_path: str | Path) -> int:
    """Run offline runtime checks for bundled encoder, AI libraries, and Qt SVG/Widgets."""
    target = Path(report_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    all_ok = True

    def _record(name: str, fn) -> None:
        nonlocal all_ok
        try:
            detail = fn()
            lines.append(f"OK   {name}: {detail}")
        except Exception as exc:
            all_ok = False
            lines.append(f"FAIL {name}: {exc}\n{traceback.format_exc()}")

    def _check_opus() -> str:
        if av is None:
            raise RuntimeError(f"PyAV(av) 모듈 누락: {_AV_IMPORT_ERROR}")
        from recording.encoder import encode_opus

        with tempfile.TemporaryDirectory(prefix="recodoc_selftest_") as td:
            td_path = Path(td)
            wav_p = td_path / "tone.wav"
            opus_p = td_path / "tone.opus"
            _generate_sine_wav(wav_p, seconds=1.0)
            encode_opus(wav_p, opus_p)
            with av.open(str(opus_p)) as container:
                stream = next(s for s in container.streams if s.type == "audio")
                total_samples = 0
                rate = 48000
                for frame in container.decode(audio=0):
                    total_samples += frame.samples
                    rate = frame.sample_rate
                duration = total_samples / float(rate)
            if stream.codec_context.name != "opus" or abs(duration - 1.0) > 0.2:
                raise RuntimeError(f"unexpected codec={stream.codec_context.name} duration={duration:.2f}s")
            return f"codec=opus duration={duration:.2f}s size={opus_p.stat().st_size}B"

    def _check_ai_libs() -> str:
        import ctranslate2
        import faster_whisper
        import onnxruntime
        return (
            f"faster_whisper={getattr(faster_whisper, '__version__', '?')} "
            f"ctranslate2={getattr(ctranslate2, '__version__', '?')} "
            f"onnxruntime={getattr(onnxruntime, '__version__', '?')}"
        )

    def _check_qt() -> str:
        from PySide6.QtSvg import QSvgRenderer
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        created = app is None
        if created:
            app = QApplication(["Recodoc"])
        renderer = QSvgRenderer(
            b'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><circle cx="8" cy="8" r="6"/></svg>'
        )
        valid = renderer.isValid()
        if created:
            app.quit()
        if not valid:
            raise RuntimeError("QSvgRenderer reported invalid SVG")
        return "QApplication + QSvgRenderer OK"

    _record("pyav_opus", _check_opus)
    _record("ai_imports", _check_ai_libs)
    _record("qt_gui_svg", _check_qt)

    status = 0 if all_ok else 1
    lines.append(f"RESULT: {'PASS' if all_ok else 'FAIL'} (exit={status})")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return status
