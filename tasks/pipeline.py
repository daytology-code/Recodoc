from __future__ import annotations

import json
import multiprocessing as mp
from pathlib import Path
import queue
import urllib.request

from datetime import datetime

from ai.segmenter import split_patients
from ai.stt_worker import start_stt_process
from ai.summary_worker import is_openai_compatible_endpoint, summarize, validate_ollama_endpoint
from ai.timeline import concatenate_wav_segments, wav_duration
from ai.transcript_formatter import detect_silence_intervals, format_transcript_with_timestamps
from app.launcher import ensure_runtime_path
from recording.encoder import encode_opus
from recording.recovery import recover_wav
from storage.output_storage import cleanup_local_wavs, transfer_session, verify_session
from system.config import (
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_STT_COMPUTE_TYPE,
    DEFAULT_STT_INITIAL_PROMPT,
    DEFAULT_STT_MODEL,
    DEFAULT_SUMMARY_ENDPOINT,
)
from system.database import Database
from system.logger import attach_file_handler, configure_logger, mask_sensitive
from .task_manager import TaskContext, TaskManager

_LOG = configure_logger("recodoc.pipeline")


def unload_ollama(endpoint: str = DEFAULT_SUMMARY_ENDPOINT, model: str = DEFAULT_OLLAMA_MODEL) -> None:
    safe_endpoint = validate_ollama_endpoint(endpoint)
    if is_openai_compatible_endpoint(safe_endpoint):
        # OpenAI-compatible local servers keep the model resident; nothing to unload.
        return
    request = urllib.request.Request(safe_endpoint, data=json.dumps({"model": model, "keep_alive": 0}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=10):
        pass


def run_pipeline(session_id: str, session_dir: str, db_path: str, output_dir: str, event_queue,
                 stop_event, *, model_name: str = DEFAULT_STT_MODEL, device: str = "cuda",
                 compute_type: str = DEFAULT_STT_COMPUTE_TYPE, ollama_model: str = DEFAULT_OLLAMA_MODEL,
                 ollama_endpoint: str = DEFAULT_SUMMARY_ENDPOINT,
                 stt_initial_prompt: str = DEFAULT_STT_INITIAL_PROMPT,
                 ai_summary_enabled: bool = False,
                 transcript_gap_seconds: float = 15.0) -> None:
    """Run the durable session pipeline in order, reporting stage changes to the UI."""
    ensure_runtime_path()
    folder = Path(session_dir)
    db = Database(db_path)
    attach_file_handler(_LOG, Path(db_path).parent / "recodoc.log")
    context = TaskContext(session_id, {"session_dir": folder, "output_dir": Path(output_dir)})

    def stage(name, function):
        def run(ctx):
            if stop_event.is_set():
                return None
            event_queue.put({"type": "pipeline_stage", "session_id": session_id, "stage": name})
            return function(ctx)
        return run

    def finalize(ctx):
        paths = sorted(p for p in ctx.values["session_dir"].glob("*.wav") if p.name != "timeline.wav")
        for path in paths:
            recover_wav(path)
        if not paths:
            raise FileNotFoundError("No WAV segments were produced")
        ctx.values["wav_files"] = paths
        return paths

    def encode(ctx):
        paths = [encode_opus(path, path.with_suffix(".opus")) for path in ctx.values["wav_files"]]
        ctx.values["opus_files"] = paths
        return paths

    def stt(ctx):
        timeline = concatenate_wav_segments(ctx.values["wav_files"], ctx.values["session_dir"] / "timeline.wav")
        child_events = mp.Queue()
        process = start_stt_process(session_id, str(timeline), db_path, child_events, stop_event,
                                    model_name=model_name, device=device, compute_type=compute_type,
                                    initial_prompt=stt_initial_prompt or DEFAULT_STT_INITIAL_PROMPT)
        last_stt_error = ""
        try:
            while process.is_alive():
                if stop_event.wait(0.25):
                    process.terminate()
                    process.join(timeout=5)
                    if process.is_alive():
                        process.kill()
                        process.join()
                    return None
                try:
                    child_event = child_events.get_nowait()
                    if child_event.get("type") == "stt_error":
                        last_stt_error = str(child_event.get("message", ""))
                    event_queue.put(child_event)
                except queue.Empty:
                    pass
            process.join()
            while not child_events.empty():
                child_event = child_events.get()
                if child_event.get("type") == "stt_error":
                    last_stt_error = str(child_event.get("message", ""))
                event_queue.put(child_event)
            if process.exitcode:
                detail = f": {last_stt_error}" if last_stt_error else ""
                raise RuntimeError(f"STT worker exited with code {process.exitcode}{detail}")
            return timeline
        finally:
            if process.is_alive():
                process.terminate()
                process.join(timeout=5)

    def summarize_stage(ctx):
        rows = db.get_checkpoints(session_id)
        duration = wav_duration(ctx.values["RUN_STT"])
        session_row = db.get_session(session_id)
        session_start = (
            datetime.fromisoformat(session_row["start_time_kst"])
            if session_row and session_row.get("start_time_kst")
            else None
        )
        markers = [row[0] for row in db.connection.execute(
            "SELECT offset_seconds FROM patient_markers WHERE session_id=? ORDER BY offset_seconds", (session_id,))]
        silences = detect_silence_intervals(rows, min_gap_seconds=120.0)
        patients = split_patients(duration, markers=markers, silence_intervals=silences)
        summaries = []
        transcripts = []
        for index, patient in enumerate(patients, 1):
            selected = [row for row in rows if row["end_seconds"] > patient.start_seconds and
                        row["start_seconds"] < patient.end_seconds]
            transcript = format_transcript_with_timestamps(
                selected,
                interval_seconds=300.0,
                gap_seconds=transcript_gap_seconds,
                session_start=session_start,
            )
            transcripts.append(f"[환자 구간 {index} · {patient.start_seconds:.0f}–{patient.end_seconds:.0f}초]\n{transcript}")
            if stop_event.is_set():
                return None
            if ai_summary_enabled:
                summaries.append(f"[환자 구간 {index}]\n" + summarize(transcript, model=ollama_model, endpoint=ollama_endpoint))
        transcript = "\n\n".join(transcripts)
        if ai_summary_enabled:
            text = "\n\n".join(summaries)
        else:
            text = (
                "[로컬 AI 요약 꺼짐 — 전사 전용 모드]\n"
                "우측 설정에서 '로컬 AI 요약 (화자·SOAP)'을 켜고 'AI 요약 · 모델' 탭에서 PC 사양에 맞는 로컬 LLM을 선택하면 "
                "외부 전송 없이 의사/환자 화자 구분과 SOAP 요약을 무료로 자동 생성할 수 있습니다."
            )
        (ctx.values["session_dir"] / "transcript.txt").write_text(transcript, encoding="utf-8")
        (ctx.values["session_dir"] / "summary.txt").write_text(text, encoding="utf-8")
        ctx.values["transcript"] = ctx.values["session_dir"] / "transcript.txt"
        ctx.values["summary"] = ctx.values["session_dir"] / "summary.txt"
        return text

    def transfer(ctx):
        files = [*ctx.values["opus_files"], ctx.values["transcript"], ctx.values["summary"]]
        rel = Path(__import__("datetime").datetime.now().strftime("%Y/%m/%d")) / f"session_{session_id}"
        directory = transfer_session(files, ctx.values["output_dir"], relative_dir=str(rel),
                                     metadata={"session_id": session_id, "label": session_id.rsplit("_", 1)[-1]})
        ctx.values["output_session"] = directory
        return directory

    def verify(ctx):
        return verify_session(ctx.values["output_session"])

    def cleanup(ctx):
        local_artifacts = [
            *ctx.values.get("wav_files", []),
            *ctx.values.get("opus_files", []),
            ctx.values["session_dir"] / "timeline.wav",
            ctx.values["session_dir"] / "transcript.txt",
            ctx.values["session_dir"] / "summary.txt",
        ]
        cleanup_local_wavs(local_artifacts, ctx.values["output_session"])

    handlers = {
        "FINALIZE_AUDIO": stage("FINALIZE_AUDIO", finalize),
        "ENCODE_OPUS": stage("ENCODE_OPUS", encode),
        "RUN_STT": stage("RUN_STT", stt),
        "SUMMARIZE": stage("SUMMARIZE", summarize_stage),
        "TRANSFER_OUTPUT": stage("TRANSFER_OUTPUT", transfer),
        "VERIFY_OUTPUT": stage("VERIFY_OUTPUT", verify),
        "CLEANUP_WAV": stage("CLEANUP_WAV", cleanup),
    }
    manager = TaskManager(db, handlers, sleep=lambda seconds: stop_event.wait(seconds))
    manager.ollama_unload = lambda: unload_ollama(ollama_endpoint, ollama_model)
    try:
        manager.run(session_id, context, stop_event=stop_event)
        status = db.connection.execute("SELECT status FROM sessions WHERE session_id=?", (session_id,)).fetchone()[0]
        event_queue.put({"type": "pipeline_stopped" if status == "PENDING" else "pipeline_complete",
                         "session_id": session_id, "status": status,
                         "output_dir": str(context.values.get("output_session", ""))})
    except Exception as exc:
        safe_msg = mask_sensitive(exc)
        _LOG.error("Pipeline failed for %s: %s", session_id, safe_msg)
        event_queue.put({"type": "pipeline_error", "session_id": session_id, "message": safe_msg})
    finally:
        db.close()
