from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import queue
import time
import wave


@dataclass(frozen=True)
class SegmentInfo:
    sequence: int
    start_frame: int
    end_frame: int
    path: Path


class FrameSegmentWriter:
    """Write raw PCM blocks to exact-frame WAV segments without gaps."""
    def __init__(self, output_dir: str | Path, *, sample_rate: int = 16000, channels: int = 1,
                 sample_width: int = 2, segment_seconds: int = 60, flush_seconds: int = 5):
        if min(sample_rate, channels, sample_width, segment_seconds, flush_seconds) <= 0:
            raise ValueError("audio format and timing values must be positive")
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.sample_rate, self.channels, self.sample_width = sample_rate, channels, sample_width
        self.segment_frames = sample_rate * segment_seconds
        self.flush_frames = sample_rate * flush_seconds
        self.frame_bytes = channels * sample_width
        self.total_frames = 0
        self._sequence = 0
        self._file = None
        self._wave = None
        self._segment_start = 0
        self._buffer = bytearray()
        self._unflushed_frames = 0
        self.completed: list[SegmentInfo] = []

    def write(self, pcm: bytes) -> None:
        if len(pcm) % self.frame_bytes:
            raise ValueError("PCM block does not contain a whole number of frames")
        self._buffer.extend(pcm)
        while len(self._buffer) >= self.frame_bytes:
            frames_available = len(self._buffer) // self.frame_bytes
            frames_to_write = min(frames_available, self.segment_frames - (self.total_frames - self._segment_start))
            byte_count = frames_to_write * self.frame_bytes
            block = bytes(self._buffer[:byte_count])
            del self._buffer[:byte_count]
            self._ensure_open()
            self._wave.writeframesraw(block)
            self.total_frames += frames_to_write
            self._unflushed_frames += frames_to_write
            if self._unflushed_frames >= self.flush_frames:
                self._sync()
            if self.total_frames - self._segment_start == self.segment_frames:
                self._close_segment()

    def mark_patient(self, db, session_id: str, *, offset_seconds: float | None = None) -> None:
        offset = self.total_frames / self.sample_rate if offset_seconds is None else offset_seconds
        db.connection.execute("INSERT INTO patient_markers(session_id,offset_seconds,created_at) VALUES(?,?,?)",
                              (session_id, offset, __import__("datetime").datetime.now().astimezone().isoformat()))
        db.connection.commit()

    def close(self) -> list[SegmentInfo]:
        if self._buffer:
            # Audio callbacks are expected to provide complete samples; preserve any valid tail bytes.
            complete = len(self._buffer) - len(self._buffer) % self.frame_bytes
            if complete:
                block = bytes(self._buffer[:complete])
                self._ensure_open()
                self._wave.writeframesraw(block)
                self.total_frames += complete // self.frame_bytes
                self._buffer.clear()
        self._close_segment()
        return list(self.completed)

    def _ensure_open(self) -> None:
        if self._wave is not None:
            return
        self._segment_start = self.total_frames
        path = self.output_dir / f"segment_{self._sequence:04d}.wav"
        self._file = path.open("w+b", buffering=0)
        self._wave = wave.open(self._file, "wb")
        self._wave.setnchannels(self.channels)
        self._wave.setsampwidth(self.sample_width)
        self._wave.setframerate(self.sample_rate)

    def _sync(self) -> None:
        self._file.flush()
        os.fsync(self._file.fileno())
        self._unflushed_frames = 0

    def _close_segment(self) -> None:
        if self._wave is None:
            return
        self._sync()
        self._wave.close()
        path = self.output_dir / f"segment_{self._sequence:04d}.wav"
        end = self.total_frames
        self.completed.append(SegmentInfo(self._sequence, self._segment_start, end, path))
        self._file.close()
        self._wave = self._file = None
        self._sequence += 1


def recorder_process(output_dir: str, command_queue, event_queue, *, device_name: str = "", sample_rate: int = 16000,
                    segment_seconds: int = 1800, session_id: str = "", db_path: str = "") -> None:
    """Multiprocess recorder entrypoint. Callbacks only enqueue immutable PCM blocks."""
    writer = None
    marker_db = None
    try:
        import sounddevice as sd
        from .device import match_input_device
        from system.logger import mask_sensitive

        device = match_input_device(device_name).index if device_name else None
        writer = FrameSegmentWriter(output_dir, sample_rate=sample_rate, segment_seconds=segment_seconds)
        if session_id and db_path:
            from system.database import Database
            marker_db = Database(db_path)
        blocks: queue.Queue[bytes] = queue.Queue(maxsize=256)
        errors: queue.Queue[str] = queue.Queue()
        stopping = False
        started = time.monotonic()

        def callback(indata, frames, time_info, status):
            if status:
                errors.put(str(status))
            try:
                blocks.put_nowait(bytes(indata))
            except queue.Full:
                errors.put("Audio queue overflow; PCM block dropped")

        with sd.InputStream(device=device, samplerate=sample_rate, channels=1, dtype="int16", callback=callback):
            while not stopping:
                while not errors.empty():
                    event_queue.put({"type": "audio_error", "session_id": session_id, "message": mask_sensitive(errors.get())})
                while not command_queue.empty():
                    command = command_queue.get()
                    if command.get("action") == "stop":
                        stopping = True
                    elif command.get("action") == "next_patient" and marker_db is not None:
                        writer.mark_patient(marker_db, session_id)
                        event_queue.put({"type": "patient_marked", "session_id": session_id,
                                         "offset_seconds": writer.total_frames / writer.sample_rate})
                try:
                    writer.write(blocks.get(timeout=0.2))
                except queue.Empty:
                    pass
                if time.monotonic() - started > 5 * 60 * 60:
                    event_queue.put({"type": "session_overrun", "session_id": session_id, "seconds": time.monotonic() - started})
                    started = time.monotonic()  # Alert once per subsequent five-hour period.
        segments = writer.close()
        writer = None
        event_queue.put({"type": "stopped", "session_id": session_id, "frames": len(segments) and segments[-1].end_frame or 0,
                         "segments": [str(item.path) for item in segments]})
    except Exception as exc:
        from system.logger import mask_sensitive
        event_queue.put({"type": "error", "session_id": session_id, "message": mask_sensitive(exc)})
        raise
    finally:
        if writer is not None:
            try:
                writer.close()
            except Exception:
                pass
        if marker_db is not None:
            try:
                marker_db.close()
            except Exception:
                pass
