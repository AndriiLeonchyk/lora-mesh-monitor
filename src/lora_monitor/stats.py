"""Network statistics built from parsed events."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from lora_monitor.parser import (
    CrcErrorEvent,
    DropEvent,
    Event,
    InvalidEvent,
    NodeInfo,
    NodeReport,
    RxEvent,
    TxEvent,
)

MSG_ID_MODULO = 1 << 16       # msg_id is a uint16_t in the firmware and wraps around
DEFAULT_TTL = 3               # MESH_APP_DEFAULT_TTL in the firmware


@dataclass
class NodeStats:
    """What the gateway knows about one remote node."""

    addr: int
    packets: int = 0                 # frames accepted from this node (RSSI/SNR come from these)
    duplicates: int = 0
    last_rssi: int = 0
    min_rssi: int = 0
    max_rssi: int = 0
    rssi_sum: int = 0
    last_snr: int = 0
    snr_sum: int = 0
    snr_count: int = 0
    last_hops: int = 0
    min_hops: int | None = None
    last_seen: datetime | None = None
    _first_id: int | None = None
    _offsets: set[int] = field(default_factory=set)
    _max_offset: int = 0

    def on_dropped_copy(self, msg_id: int, at: datetime) -> None:
        """A copy the gateway dropped. It usually came through a relay, so its RSSI says
        nothing about this node's own link: count it, but keep it out of the RSSI/SNR stats."""
        self.last_seen = at
        self._track_id(msg_id)

    def on_frame(self, msg_id: int, rssi: int, snr: int | None, hops: int, at: datetime) -> None:
        self.packets += 1
        if self.packets == 1:
            self.min_rssi = self.max_rssi = rssi
        self.last_rssi = rssi
        self.min_rssi = min(self.min_rssi, rssi)
        self.max_rssi = max(self.max_rssi, rssi)
        self.rssi_sum += rssi
        if snr is not None:
            self.last_snr = snr
            self.snr_sum += snr
            self.snr_count += 1
        self.last_hops = hops
        self.min_hops = hops if self.min_hops is None else min(self.min_hops, hops)
        self.last_seen = at
        self._track_id(msg_id)

    def _track_id(self, msg_id: int) -> None:
        # Offsets from the first id seen, modulo 2^16, so a wrap 65535 -> 0 still counts right.
        if self._first_id is None:
            self._first_id = msg_id
        offset = (msg_id - self._first_id) % MSG_ID_MODULO
        self._offsets.add(offset)
        self._max_offset = max(self._max_offset, offset)

    @property
    def avg_rssi(self) -> float:
        return self.rssi_sum / self.packets if self.packets else 0.0

    @property
    def avg_snr(self) -> float:
        return self.snr_sum / self.snr_count if self.snr_count else 0.0

    @property
    def unique_messages(self) -> int:
        return len(self._offsets)

    @property
    def pdr(self) -> float:
        """Packet delivery ratio: messages heard / messages the node sent since we first heard it."""
        if not self._offsets:
            return 0.0
        return len(self._offsets) / (self._max_offset + 1)

    @property
    def route(self) -> str:
        if self.min_hops is None:
            return "-"
        return "direct" if self.min_hops == 0 else f"{self.min_hops} relay" + ("s" if self.min_hops > 1 else "")


@dataclass
class NetworkStats:
    """Everything the monitor shows: per-node stats plus gateway-wide counters."""

    default_ttl: int = DEFAULT_TTL
    gateway: int | None = None
    nodes: dict[int, NodeStats] = field(default_factory=dict)
    delivered: int = 0
    forwarded_rx: int = 0            # frames the gateway decided to relay
    drops: dict[str, int] = field(default_factory=dict)
    invalid: int = 0
    crc_errors: int = 0
    tx_own: int = 0
    tx_fwd: int = 0
    gateway_counters: dict[str, int] = field(default_factory=dict)
    started: datetime = field(default_factory=datetime.now)

    def hops(self, ttl: int) -> int:
        """Relays a frame passed: each relay lowers the TTL by one."""
        return max(self.default_ttl - ttl, 0)

    def node(self, addr: int) -> NodeStats:
        return self.nodes.setdefault(addr, NodeStats(addr=addr))

    def add(self, ev: Event) -> None:
        if isinstance(ev, RxEvent):
            self.node(ev.src).on_frame(ev.msg_id, ev.rssi, ev.snr, self.hops(ev.ttl), ev.at)
            if "DELIVER" in ev.action:
                self.delivered += 1
            if "FWD" in ev.action:
                self.forwarded_rx += 1
        elif isinstance(ev, DropEvent):
            self.drops[ev.reason] = self.drops.get(ev.reason, 0) + 1
            if ev.reason == "own echo":
                if self.gateway is None:
                    self.gateway = ev.src  # started after boot: our own echo tells us who we are
                return                   # our own message came back, not a remote node
            if ev.src == self.gateway:
                return
            n = self.node(ev.src)
            n.on_dropped_copy(ev.msg_id, ev.at)
            if ev.reason == "duplicate":
                n.duplicates += 1
        elif isinstance(ev, InvalidEvent):
            self.invalid += 1
        elif isinstance(ev, CrcErrorEvent):
            self.crc_errors += 1
        elif isinstance(ev, TxEvent):
            if ev.kind == "own":
                self.tx_own += 1
            else:
                self.tx_fwd += 1
        elif isinstance(ev, NodeInfo):
            self.gateway = ev.addr
        elif isinstance(ev, NodeReport):
            self.gateway = ev.addr
            self.gateway_counters = dict(ev.counters)

    @property
    def total_drops(self) -> int:
        return sum(self.drops.values())
