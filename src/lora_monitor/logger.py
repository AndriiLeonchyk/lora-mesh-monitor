"""Append packets to a CSV file."""

from __future__ import annotations

import csv
from pathlib import Path

from lora_monitor.parser import Packet

HEADER = ["received_at", "src", "dst", "hops", "rssi", "snr", "len"]


class CsvLogger:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        new_file = not self.path.exists()
        self._file = self.path.open("a", newline="", encoding="utf-8")
        self._writer = csv.writer(self._file)
        if new_file:
            self._writer.writerow(HEADER)

    def write(self, p: Packet) -> None:
        self._writer.writerow(
            [p.received_at.isoformat(timespec="seconds"), p.src, p.dst, p.hops, p.rssi, p.snr, p.length]
        )
        self._file.flush()

    def close(self) -> None:
        self._file.close()
