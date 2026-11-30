from datetime import datetime

import pytest

from lora_monitor.parser import ParseError, parse_line
from lora_monitor.stats import NetworkStats

T = datetime(2026, 12, 1, 12, 0, 0)


def test_parses_valid_line():
    p = parse_line("PKT,src=2,dst=1,hops=1,rssi=-87,snr=7.5,len=12", T)
    assert (p.src, p.dst, p.hops, p.rssi, p.snr, p.length) == (2, 1, 1, -87, 7.5, 12)
    assert p.received_at == T


def test_field_order_does_not_matter():
    p = parse_line("PKT,len=12,snr=-3,rssi=-110,hops=3,dst=1,src=9", T)
    assert p.src == 9 and p.snr == -3.0


@pytest.mark.parametrize(
    "line",
    [
        "",
        "boot: node ready",
        "PKT,src=2,dst=1",
        "PKT,src=two,dst=1,hops=1,rssi=-87,snr=7.5,len=12",
        "PKT,src2,dst=1,hops=1,rssi=-87,snr=7.5,len=12",
    ],
)
def test_rejects_bad_lines(line):
    with pytest.raises(ParseError):
        parse_line(line, T)


def test_stats_average_rssi():
    stats = NetworkStats()
    stats.add(parse_line("PKT,src=2,dst=1,hops=0,rssi=-60,snr=9,len=12", T))
    stats.add(parse_line("PKT,src=2,dst=1,hops=0,rssi=-70,snr=8,len=12", T))
    node = stats.nodes[2]
    assert node.packets == 2
    assert node.avg_rssi == -65
    assert node.last_snr == 8
