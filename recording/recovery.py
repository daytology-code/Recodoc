from __future__ import annotations

from pathlib import Path
import struct
import wave


def recover_wav(path: str | Path) -> int:
    """Repair a PCM WAV RIFF/data size header using actual file length; return frame count."""
    wav_path = Path(path)
    with wav_path.open("r+b") as file:
        header = file.read(44)
        if len(header) < 44 or header[:4] != b"RIFF" or header[8:12] != b"WAVE" or header[12:16] != b"fmt ":
            raise ValueError(f"Unsupported or incomplete PCM WAV header: {wav_path}")
        if header[36:40] != b"data":
            raise ValueError("Only canonical 44-byte PCM WAV headers are supported")
        file.seek(0, 2)
        file_size = file.tell()
        data_size = file_size - 44
        channels = struct.unpack_from("<H", header, 22)[0]
        sample_width = struct.unpack_from("<H", header, 34)[0] // 8
        frame_bytes = channels * sample_width
        if frame_bytes <= 0:
            raise ValueError("Invalid WAV channel or sample-width fields")
        data_size -= data_size % frame_bytes
        file.truncate(44 + data_size)
        file.seek(4)
        file.write(struct.pack("<I", 36 + data_size))
        file.seek(40)
        file.write(struct.pack("<I", data_size))
    with wave.open(str(wav_path), "rb") as audio:
        return audio.getnframes()
