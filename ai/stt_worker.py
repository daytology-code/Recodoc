from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
import multiprocessing as mp
import os
from pathlib import Path
import sys
import wave

from system.config import DEFAULT_STT_COMPUTE_TYPE, DEFAULT_STT_INITIAL_PROMPT, DEFAULT_STT_MODEL
from system.database import Database
from system.logger import mask_sensitive

@dataclass(frozen=True)
class Transcript:
    start: float
    end: float
    text: str


def persist_transcripts(session_id: str, db: Database, transcribe: Callable[[float], Iterable[Transcript]],
                        *, stop_event=None) -> float:
    """Call an injected transcriber from the last committed offset and checkpoint each sentence."""
    checkpoints = db.get_checkpoints(session_id)
    offset = max((float(row["end_seconds"]) for row in checkpoints), default=0.0)
    for item in transcribe(offset):
        if stop_event is not None and stop_event.is_set():
            break
        if item.end <= offset:
            continue
        start = max(offset, item.start)
        db.connection.execute(
            "INSERT OR IGNORE INTO stt_checkpoints(session_id,start_seconds,end_seconds,text) VALUES(?,?,?,?)",
            (session_id, start, item.end, item.text),
        )
        db.connection.commit()
        offset = item.end
    return offset


def _ensure_stdio() -> None:
    """Prevent crashes in PyInstaller --windowed child processes where stdout/stderr can be None."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _register_cuda_dll_dirs() -> None:
    """Discover local NVIDIA cuBLAS/cuDNN DLL directories so frozen builds can use CUDA when present."""
    if os.name != "nt":
        return
    candidates: list[Path] = []
    cuda_env = os.environ.get("CUDA_PATH")
    if cuda_env:
        candidates.append(Path(cuda_env) / "bin")
    cuda_root = Path(r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA")
    if cuda_root.is_dir():
        for ver_dir in sorted(cuda_root.glob("v12*"), reverse=True):
            candidates.append(ver_dir / "bin")
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        candidates.append(Path(local_app) / "Recodoc" / "cuda_libs")
    for py_root in (Path(r"C:\Python313"), Path(r"C:\Python312"), Path(r"C:\Python311")):
        site = py_root / "Lib" / "site-packages"
        candidates.extend([
            site / "torch" / "lib",
            site / "nvidia" / "cublas" / "bin",
            site / "nvidia" / "cudnn" / "bin",
        ])

    existing_path = os.environ.get("PATH", "")
    additions: list[str] = []
    for folder in candidates:
        if folder.is_dir():
            text = str(folder)
            if hasattr(os, "add_dll_directory"):
                try:
                    os.add_dll_directory(text)
                except OSError:
                    pass
            if text.lower() not in existing_path.lower():
                additions.append(text)
    if additions:
        os.environ["PATH"] = os.pathsep.join(additions) + (os.pathsep + existing_path if existing_path else "")


def _load_wav_audio(wav_path: str):
    """Load 16kHz mono 16-bit PCM WAV directly to float32 ndarray, minimizing peak RAM."""
    import numpy as np

    with wave.open(wav_path, "rb") as wf:
        if wf.getnchannels() == 1 and wf.getsampwidth() == 2 and wf.getframerate() == 16000 and wf.getcomptype() == "NONE":
            pcm = wf.readframes(wf.getnframes())
            audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32)
            del pcm
            audio /= 32768.0
            return audio
    return wav_path


def _faster_whisper_transcriber(wav_path: str, model_name: str, device: str, compute_type: str, initial_prompt: str, offset: float):
    _register_cuda_dll_dirs()
    from faster_whisper import WhisperModel

    audio_input = _load_wav_audio(wav_path)

    def _run(target_device: str, target_compute: str):
        model = WhisperModel(model_name, device=target_device, compute_type=target_compute)
        segments, _ = model.transcribe(
            audio_input,
            language="ko",
            condition_on_previous_text=False,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
            initial_prompt=initial_prompt,
            word_timestamps=False,
            clip_timestamps=f"{offset}",
        )
        for segment in segments:
            yield Transcript(float(segment.start), float(segment.end), segment.text.strip())

    if device == "cuda":
        try:
            yield from _run("cuda", compute_type)
            return
        except Exception:
            # Automatically fall back to CPU int8 if CUDA/cuBLAS/cuDNN DLLs are unavailable.
            yield from _run("cpu", "int8")
            return
    yield from _run(device, compute_type)


def stt_process(session_id: str, wav_path: str, db_path: str, event_queue,
                stop_event=None, *, model_name: str = DEFAULT_STT_MODEL, device: str = "cuda",
                compute_type: str = DEFAULT_STT_COMPUTE_TYPE,
                initial_prompt: str = DEFAULT_STT_INITIAL_PROMPT) -> None:
    """Standalone process entrypoint; model/GPU context is released when process exits."""
    _ensure_stdio()
    db = Database(db_path)
    try:
        end = persist_transcripts(session_id, db,
            lambda offset: _faster_whisper_transcriber(wav_path, model_name, device, compute_type, initial_prompt, offset),
            stop_event=stop_event)
        event_queue.put({"type": "stt_stopped" if stop_event is not None and stop_event.is_set() else "stt_complete",
                         "session_id": session_id, "offset_seconds": end})
    except Exception as exc:
        event_queue.put({"type": "stt_error", "session_id": session_id, "message": mask_sensitive(exc)})
        raise
    finally:
        db.close()


def start_stt_process(*args, **kwargs) -> mp.Process:
    process = mp.Process(target=stt_process, args=args, kwargs=kwargs, name=f"stt-{args[0]}")
    process.start()
    return process
