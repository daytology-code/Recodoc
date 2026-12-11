from __future__ import annotations

from dataclasses import dataclass
import sounddevice as sd


@dataclass(frozen=True)
class InputDevice:
    index: int
    name: str
    host_api: str
    channels: int


def list_wasapi_inputs() -> list[InputDevice]:
    """Return available Windows WASAPI input devices."""
    devices = sd.query_devices()
    hosts = sd.query_hostapis()
    return [InputDevice(i, device["name"], hosts[device["hostapi"]]["name"], int(device["max_input_channels"]))
            for i, device in enumerate(devices)
            if int(device["max_input_channels"]) > 0 and "WASAPI" in hosts[device["hostapi"]]["name"].upper()]


def match_input_device(name: str) -> InputDevice:
    matches = [device for device in list_wasapi_inputs() if name.casefold() in device.name.casefold()]
    if not matches:
        raise LookupError(f"No WASAPI input device matches {name!r}")
    return matches[0]
