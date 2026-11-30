"""Sources of log lines: a live serial port or a saved log file."""

from __future__ import annotations

import time
from collections.abc import Iterator


def list_ports() -> list[tuple[str, str]]:
    """Serial ports on this computer as (device, description)."""
    from serial.tools import list_ports as lp

    return [(p.device, p.description) for p in lp.comports()]


def read_lines(port: str, baudrate: int = 115200) -> Iterator[str]:
    """Yield lines from a serial port until interrupted."""
    import serial

    with serial.Serial(port, baudrate, timeout=1) as ser:
        while True:
            raw = ser.readline()
            if raw:
                yield raw.decode("utf-8", errors="replace").strip()


def read_file(path: str, delay_s: float = 0.0) -> Iterator[str]:
    """Replay a saved log (for demos and tests without hardware)."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield line.strip()
            if delay_s:
                time.sleep(delay_s)
