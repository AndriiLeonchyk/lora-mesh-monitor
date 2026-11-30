"""Per-node statistics built from received packets."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from lora_monitor.parser import Packet


@dataclass
class NodeStats:
    node_id: int
    packets: int = 0
    last_rssi: int = 0
    last_snr: float = 0.0
    rssi_sum: int = 0
    last_seen: datetime | None = None

    @property
    def avg_rssi(self) -> float:
        return self.rssi_sum / self.packets if self.packets else 0.0


@dataclass
class NetworkStats:
    nodes: dict[int, NodeStats] = field(default_factory=dict)
    bad_lines: int = 0

    def add(self, p: Packet) -> None:
        n = self.nodes.setdefault(p.src, NodeStats(node_id=p.src))
        n.packets += 1
        n.last_rssi = p.rssi
        n.last_snr = p.snr
        n.rssi_sum += p.rssi
        n.last_seen = p.received_at
