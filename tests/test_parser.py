from datetime import datetime

from lora_monitor.parser import (
    CrcErrorEvent,
    DropEvent,
    InvalidEvent,
    NodeInfo,
    NodeReport,
    RxEvent,
    TxEvent,
    parse_line,
)

T = datetime(2026, 12, 1, 12, 0, 0)


def test_rx_deliver_encrypted():
    ev = parse_line("RX DELIVER [enc]: from 3A7F #12 ttl 3, RSSI -71 SNR 9: msg 5", T)
    assert isinstance(ev, RxEvent)
    assert (ev.action, ev.encrypted, ev.src, ev.msg_id, ev.ttl, ev.rssi, ev.snr, ev.text) == (
        "DELIVER", True, 0x3A7F, 12, 3, -71, 9, "msg 5")
    assert ev.at == T


def test_rx_deliver_and_forward_plain():
    ev = parse_line("RX DELIVER+FWD: from 91C2 #834 ttl 3, RSSI -90 SNR -5: hello", T)
    assert isinstance(ev, RxEvent)
    assert ev.action == "DELIVER+FWD" and not ev.encrypted and ev.snr == -5 and ev.text == "hello"


def test_rx_forward_only_has_empty_text():
    # The firmware prints no text for frames it only forwards: "...SNR -3: " (trailing space)
    ev = parse_line("RX FWD [enc]: from B044 #7 ttl 2, RSSI -98 SNR -3: ", T)
    assert isinstance(ev, RxEvent) and ev.action == "FWD" and ev.text == ""


def test_drop_with_multiword_reason():
    ev = parse_line("DROP bad tag (forged or other key): from 3A7F #12 ttl 2, RSSI -95", T)
    assert isinstance(ev, DropEvent)
    assert (ev.reason, ev.src, ev.msg_id, ev.ttl, ev.rssi) == ("bad tag (forged or other key)", 0x3A7F, 12, 2, -95)


def test_invalid_and_crc():
    ev = parse_line("RX 9 B: not a mesh frame (error -3), RSSI -110", T)
    assert isinstance(ev, InvalidEvent) and (ev.length, ev.error, ev.rssi) == (9, -3, -110)
    assert isinstance(parse_line("RX: LoRa CRC error", T), CrcErrorEvent)


def test_tx_lines():
    own = parse_line("TX own #4712 ttl 3 [enc, 41 B on air]: msg 7", T)
    assert isinstance(own, TxEvent) and own.kind == "own" and own.msg_id == 4712 and own.src is None
    plain = parse_line("TX own #5 ttl 3: msg 1", T)
    assert isinstance(plain, TxEvent) and plain.kind == "own"
    fwd = parse_line("TX fwd: from B044 #7 ttl 1", T)
    assert isinstance(fwd, TxEvent) and fwd.kind == "fwd" and fwd.src == 0xB044 and fwd.ttl == 1


def test_node_info_and_report():
    info = parse_line("Mesh node 1D20, first msg_id 4711", T)
    assert isinstance(info, NodeInfo) and info.addr == 0x1D20 and info.first_msg_id == 4711
    rep = parse_line("NODE 1D20: sent 7, fwd 3, rx 40, delivered 30, dup 6, own echo 2, queue full 0", T)
    assert isinstance(rep, NodeReport) and rep.addr == 0x1D20
    assert rep.counters["sent"] == 7 and rep.counters["own echo"] == 2 and rep.counters["queue full"] == 0


def test_windows_line_ending_and_noise():
    assert isinstance(parse_line("RX: LoRa CRC error\r\n", T), CrcErrorEvent)
    for line in ["", "SX1276 init: status 0, RegVersion 0x12", "garbage", "RX DELIVER: from XYZ1 #1 ttl 3"]:
        assert parse_line(line, T) is None
