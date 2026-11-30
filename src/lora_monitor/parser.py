"""Parse packet lines printed by the STM32 gateway node over UART.

Line format:
    PKT,src=2,dst=1,hops=1,rssi=-87,snr=7.5,len=12
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

PREFIX = "PKT"
REQUIRED = ("src", "dst", "hops", "rssi", "snr", "len")


class ParseError(ValueError):
    """Raised when a line is not a valid packet line."""


@dataclass(frozen=True)
class Packet:
    src: int
    dst: int
    hops: int
    rssi: int
    snr: float
    length: int
    received_at: datetime


def parse_line(line: str, received_at: datetime | None = None) -> Packet:
    """Turn one UART line into a Packet. Raises ParseError on bad input."""
    parts = line.strip().split(",")
    if not parts or parts[0] != PREFIX:
        raise ParseError(f"not a packet line: {line!r}")

    fields: dict[str, str] = {}
    for part in parts[1:]:
        key, sep, value = part.partition("=")
        if not sep or not key:
            raise ParseError(f"bad field {part!r} in {line!r}")
        fields[key.strip()] = value.strip()

    missing = [k for k in REQUIRED if k not in fields]
    if missing:
        raise ParseError(f"missing fields {missing} in {line!r}")

    try:
        return Packet(
            src=int(fields["src"]),
            dst=int(fields["dst"]),
            hops=int(fields["hops"]),
            rssi=int(fields["rssi"]),
            snr=float(fields["snr"]),
            length=int(fields["len"]),
            received_at=received_at or datetime.now(),
        )
    except ValueError as exc:
        raise ParseError(f"bad number in {line!r}: {exc}") from exc
