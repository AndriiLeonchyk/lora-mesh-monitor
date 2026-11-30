"""Parse the UART log of a lora-mesh-stm32 node.

The firmware (platform/stm32 in lora-mesh-stm32) prints one line per radio
event at 115200 8N1. The lines this monitor understands:

    Mesh node 1D20, first msg_id 4711
    RX DELIVER [enc]: from 3A7F #12 ttl 3, RSSI -71 SNR 9: msg 5
    RX DELIVER+FWD: from 3A7F #13 ttl 3, RSSI -70 SNR 9: msg 6
    RX FWD [enc]: from B044 #7 ttl 2, RSSI -98 SNR -3:
    DROP duplicate: from 3A7F #12 ttl 2, RSSI -95
    RX 9 B: not a mesh frame (error -3), RSSI -110
    RX: LoRa CRC error
    TX own #4712 ttl 3 [enc, 41 B on air]: msg 7
    TX fwd: from B044 #7 ttl 1
    NODE 1D20: sent 7, fwd 3, rx 40, delivered 30, dup 6, own echo 2, ...

Anything else (boot messages, debug output) is ignored.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime


def _now() -> datetime:
    return datetime.now()


@dataclass(frozen=True)
class RxEvent:
    """A valid mesh frame that was delivered and/or forwarded by the gateway."""

    action: str          # "DELIVER", "DELIVER+FWD" or "FWD"
    encrypted: bool
    src: int
    msg_id: int
    ttl: int
    rssi: int
    snr: int
    text: str
    at: datetime = field(default_factory=_now, compare=False)


@dataclass(frozen=True)
class DropEvent:
    """A valid frame the gateway dropped (duplicate, own echo, TTL, security)."""

    reason: str
    src: int
    msg_id: int
    ttl: int
    rssi: int
    at: datetime = field(default_factory=_now, compare=False)


@dataclass(frozen=True)
class InvalidEvent:
    """Bytes that are not a mesh frame (wrong format or mesh CRC)."""

    length: int
    error: int
    rssi: int
    at: datetime = field(default_factory=_now, compare=False)


@dataclass(frozen=True)
class CrcErrorEvent:
    """The radio itself reported a LoRa CRC error."""

    at: datetime = field(default_factory=_now, compare=False)


@dataclass(frozen=True)
class TxEvent:
    """The gateway transmitted its own message or forwarded someone else's."""

    kind: str            # "own" or "fwd"
    msg_id: int
    ttl: int
    src: int | None      # None for own messages
    at: datetime = field(default_factory=_now, compare=False)


@dataclass(frozen=True)
class NodeInfo:
    """Boot line with the gateway's own address."""

    addr: int
    first_msg_id: int
    at: datetime = field(default_factory=_now, compare=False)


@dataclass(frozen=True)
class NodeReport:
    """Once-a-minute counters of the gateway node."""

    addr: int
    counters: dict[str, int]
    at: datetime = field(default_factory=_now, compare=False)


Event = RxEvent | DropEvent | InvalidEvent | CrcErrorEvent | TxEvent | NodeInfo | NodeReport

_RX = re.compile(
    r"^RX (?P<action>DELIVER\+FWD|DELIVER|FWD)(?P<enc> \[enc\])?: "
    r"from (?P<src>[0-9A-Fa-f]{4}) #(?P<id>\d+) ttl (?P<ttl>\d+), "
    r"RSSI (?P<rssi>-?\d+) SNR (?P<snr>-?\d+):\s?(?P<text>.*)$"
)
_DROP = re.compile(
    r"^DROP (?P<reason>[^:]+): from (?P<src>[0-9A-Fa-f]{4}) #(?P<id>\d+) "
    r"ttl (?P<ttl>\d+), RSSI (?P<rssi>-?\d+)$"
)
_INVALID = re.compile(
    r"^RX (?P<len>\d+) B: not a mesh frame \(error (?P<err>-?\d+)\), RSSI (?P<rssi>-?\d+)$"
)
_CRC = re.compile(r"^RX: LoRa CRC error$")
_TX_OWN = re.compile(r"^TX own #(?P<id>\d+) ttl (?P<ttl>\d+)\b")
_TX_FWD = re.compile(r"^TX fwd: from (?P<src>[0-9A-Fa-f]{4}) #(?P<id>\d+) ttl (?P<ttl>\d+)$")
_NODE_INFO = re.compile(r"^Mesh node (?P<addr>[0-9A-Fa-f]{4}), first msg_id (?P<id>\d+)$")
_NODE_REPORT = re.compile(r"^NODE (?P<addr>[0-9A-Fa-f]{4}): (?P<body>.+)$")
_COUNTER = re.compile(r"(?P<name>[a-z][a-z ]*?) (?P<value>\d+)")


def parse_line(line: str, at: datetime | None = None) -> Event | None:
    """Turn one UART line into an event, or None if the line is not one we track."""
    line = line.strip()
    stamp = at or datetime.now()

    if m := _RX.match(line):
        return RxEvent(
            action=m["action"],
            encrypted=m["enc"] is not None,
            src=int(m["src"], 16),
            msg_id=int(m["id"]),
            ttl=int(m["ttl"]),
            rssi=int(m["rssi"]),
            snr=int(m["snr"]),
            text=m["text"].strip(),
            at=stamp,
        )
    if m := _DROP.match(line):
        return DropEvent(
            reason=m["reason"].strip(),
            src=int(m["src"], 16),
            msg_id=int(m["id"]),
            ttl=int(m["ttl"]),
            rssi=int(m["rssi"]),
            at=stamp,
        )
    if m := _INVALID.match(line):
        return InvalidEvent(length=int(m["len"]), error=int(m["err"]), rssi=int(m["rssi"]), at=stamp)
    if _CRC.match(line):
        return CrcErrorEvent(at=stamp)
    if m := _TX_FWD.match(line):
        return TxEvent(kind="fwd", msg_id=int(m["id"]), ttl=int(m["ttl"]), src=int(m["src"], 16), at=stamp)
    if m := _TX_OWN.match(line):
        return TxEvent(kind="own", msg_id=int(m["id"]), ttl=int(m["ttl"]), src=None, at=stamp)
    if m := _NODE_INFO.match(line):
        return NodeInfo(addr=int(m["addr"], 16), first_msg_id=int(m["id"]), at=stamp)
    if m := _NODE_REPORT.match(line):
        counters = {c["name"].strip(): int(c["value"]) for c in _COUNTER.finditer(m["body"])}
        return NodeReport(addr=int(m["addr"], 16), counters=counters, at=stamp)
    return None


def format_addr(addr: int) -> str:
    """Node addresses are printed the same way the firmware prints them."""
    return f"{addr:04X}"
