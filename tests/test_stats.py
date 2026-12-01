from datetime import datetime
from pathlib import Path

from lora_monitor.cli import process
from lora_monitor.parser import parse_line
from lora_monitor.serial_reader import read_file
from lora_monitor.stats import NetworkStats

T = datetime(2026, 12, 1, 12, 0, 0)
SAMPLE = Path(__file__).parent.parent / "examples" / "sample_log.txt"


def feed(stats, *lines):
    for line in lines:
        ev = parse_line(line, T)
        assert ev is not None, line
        stats.add(ev)


def test_rssi_snr_and_route():
    s = NetworkStats()
    feed(s,
         "RX DELIVER: from 0001 #1 ttl 3, RSSI -60 SNR 9: a",
         "RX DELIVER: from 0001 #2 ttl 3, RSSI -70 SNR 7: b",
         "RX DELIVER: from 0002 #1 ttl 1, RSSI -100 SNR -2: c")
    a, b = s.nodes[1], s.nodes[2]
    assert a.avg_rssi == -65 and a.min_rssi == -70 and a.max_rssi == -60 and a.avg_snr == 8
    assert a.route == "direct" and b.route == "2 relays" and b.last_hops == 2


def test_pdr_counts_gaps_and_ignores_duplicates():
    s = NetworkStats()
    feed(s,
         "RX DELIVER: from 0001 #10 ttl 3, RSSI -60 SNR 9: a",
         "DROP duplicate: from 0001 #10 ttl 2, RSSI -80",
         "RX DELIVER: from 0001 #13 ttl 3, RSSI -60 SNR 9: d")
    n = s.nodes[1]
    assert n.unique_messages == 2 and n.duplicates == 1
    assert n.pdr == 2 / 4          # ids 10..13 sent, 10 and 13 heard
    assert n.avg_rssi == -60       # the relayed duplicate (-80) stays out of the link stats


def test_pdr_survives_msg_id_wraparound():
    s = NetworkStats()
    feed(s,
         "RX DELIVER: from 0001 #65534 ttl 3, RSSI -60 SNR 9: a",
         "RX DELIVER: from 0001 #65535 ttl 3, RSSI -60 SNR 9: b",
         "RX DELIVER: from 0001 #1 ttl 3, RSSI -60 SNR 9: d")
    assert s.nodes[1].pdr == 3 / 4   # 65534, 65535, 0, 1 -> missed only #0


def test_own_echo_is_not_a_remote_node():
    s = NetworkStats()
    feed(s, "Mesh node 1D20, first msg_id 5", "DROP own echo: from 1D20 #5 ttl 2, RSSI -60")
    assert s.gateway == 0x1D20 and s.nodes == {} and s.drops == {"own echo": 1}


def test_sample_log_end_to_end():
    s = NetworkStats()
    process(read_file(str(SAMPLE)), s)
    assert s.gateway == 0x1D20
    assert set(s.nodes) == {0x3A7F, 0x91C2, 0xB044}
    assert s.nodes[0x3A7F].pdr == 1.0
    assert s.nodes[0x91C2].pdr == 4 / 5          # #835 never arrived
    assert s.nodes[0xB044].route == "1 relay"
    assert s.crc_errors == 1 and s.invalid == 1
    assert s.tx_own == 3 and s.tx_fwd == 4
    assert s.drops == {"duplicate": 2, "own echo": 1, "TTL expired": 1}
    assert s.gateway_counters["delivered"] == 15


def test_csv_logger(tmp_path):
    from lora_monitor.logger import CsvLogger

    path = tmp_path / "p.csv"
    log = CsvLogger(path, default_ttl=3)
    log.write(parse_line("RX DELIVER [enc]: from 3A7F #12 ttl 2, RSSI -71 SNR 9: msg 5", T))
    log.write(parse_line("DROP duplicate: from 3A7F #12 ttl 1, RSSI -80", T))
    log.write(parse_line("RX: LoRa CRC error", T))   # not a frame: not logged
    log.close()
    rows = path.read_text(encoding="utf-8").splitlines()
    assert rows[0].startswith("time,event,src")
    assert rows[1] == "2026-12-01T12:00:00,rx,3A7F,12,2,1,-71,9,DELIVER enc"
    assert rows[2] == "2026-12-01T12:00:00,drop,3A7F,12,1,2,-80,,duplicate"
    assert len(rows) == 3


def test_gateway_address_from_own_echo_when_boot_line_missed():
    s = NetworkStats()
    feed(s, "DROP own echo: from 0E0C #7 ttl 2, RSSI -30")
    assert s.gateway == 0x0E0C and s.nodes == {}
