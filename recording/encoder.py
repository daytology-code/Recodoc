from __future__ import annotations

from pathlib import Path
import av


def encode_opus(wav_path: str | Path, opus_path: str | Path, *, bitrate: int = 32000) -> Path:
    """Encode a WAV file to Ogg/Opus using the bundled PyAV (libopus) library."""
    source, destination = Path(wav_path).resolve(), Path(opus_path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    try:
        with av.open(str(source)) as inp, av.open(str(temporary), mode="w", format="ogg") as out:
            out_stream = out.add_stream("libopus", rate=48000, layout="mono")
            out_stream.bit_rate = bitrate
            resampler = av.AudioResampler(format="s16", layout="mono", rate=48000)
            for frame in inp.decode(audio=0):
                for resampled in resampler.resample(frame):
                    for packet in out_stream.encode(resampled):
                        out.mux(packet)
            for resampled in resampler.resample(None):
                for packet in out_stream.encode(resampled):
                    out.mux(packet)
            for packet in out_stream.encode(None):
                out.mux(packet)
    except Exception as exc:
        temporary.unlink(missing_ok=True)
        raise RuntimeError(f"Opus conversion failed: {exc}") from exc
    temporary.replace(destination)
    return destination
