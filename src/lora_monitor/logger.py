"""Write received frames to a CSV file for later analysis (Excel, pandas)."""

from __future__ import annotations

import csv
from pathlib import Path

from lora_monitor.parser import DropEvent, Event, RxEvent, format_addr

HEADER = ["time", "event", "src", "msg_id", "ttl", "hops", "rssi_dbm", "snr_db", "detail"]


class CsvLogger:
    def __init__(self, path: str | Path, default_ttl: int) -> None:
        self.path = Path(path)
        self.default_ttl = default_ttl
        new_file = not self.path.exists() or self.path.stat().st_size == 0
        self._file = self.path.open("a", newline="", encoding="utf-8")
        self._writer = csv.writer(self._file)
        if new_file:
            self._writer.writerow(HEADER)

    def write(self, ev: Event) -> None:
        """Logs RX and DROP events; other events are only counted on screen."""
        if isinstance(ev, RxEvent):
            row = ["rx", ev.src, ev.msg_id, ev.ttl, ev.rssi, ev.snr,
                   ev.action + (" enc" if ev.encrypted else "")]
        elif isinstance(ev, DropEvent):
            row = ["drop", ev.src, ev.msg_id, ev.ttl, ev.rssi, "", ev.reason]
        else:
            return
        kind, src, msg_id, ttl, rssi, snr, detail = row
        hops = max(self.default_ttl - ttl, 0)
        self._writer.writerow(
            [ev.at.isoformat(timespec="seconds"), kind, format_addr(src), msg_id, ttl, hops, rssi, snr, detail]
        )
        self._file.flush()

    def close(self) -> None:
        self._file.close()
