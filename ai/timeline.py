from __future__ import annotations

from contextlib import ExitStack
from pathlib import Path
import wave


def concatenate_wav_segments(paths: list[str | Path], destination: str | Path) -> Path:
    """Concatenate compatible PCM WAV files into one continuous timeline."""
    if not paths:
        raise ValueError("at least one WAV segment is required")
    output = Path(destination)
    output.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        readers = [stack.enter_context(wave.open(str(path), "rb")) for path in paths]
        params = readers[0].getparams()
        if params.comptype != "NONE":
            raise ValueError("only uncompressed PCM WAV input is supported")
        for reader in readers[1:]:
            other = reader.getparams()
            if (other.nchannels, other.sampwidth, other.framerate, other.comptype) != (params.nchannels, params.sampwidth, params.framerate, params.comptype):
                raise ValueError("WAV segments must have matching audio formats")
        with wave.open(str(output), "wb") as writer:
            writer.setparams(params)
            for reader in readers:
                while block := reader.readframes(65536):
                    writer.writeframesraw(block)
    return output


def wav_duration(path: str | Path) -> float:
    with wave.open(str(path), "rb") as audio:
        return audio.getnframes() / audio.getframerate()
