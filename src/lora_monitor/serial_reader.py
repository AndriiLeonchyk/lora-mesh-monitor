"""Read text lines from the gateway node's UART."""

from __future__ import annotations

from collections.abc import Iterator

import serial


def read_lines(port: str, baudrate: int = 115200) -> Iterator[str]:
    """Yield decoded lines from a serial port forever."""
    with serial.Serial(port, baudrate, timeout=1) as ser:
        while True:
            raw = ser.readline()
            if raw:
                yield raw.decode("utf-8", errors="replace").strip()


def read_file(path: str) -> Iterator[str]:
    """Replay lines from a saved log (handy without hardware)."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield line.strip()
