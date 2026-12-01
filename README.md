# LoRa Mesh Monitor

![CI](https://github.com/AndriiLeonchyk/lora-mesh-monitor/actions/workflows/ci.yml/badge.svg)

Live monitor for the LoRa mesh network from
[lora-mesh-stm32](https://github.com/AndriiLeonchyk/lora-mesh-stm32)
(STM32F103 + SX1276 / RFM95W, 868 MHz).

Plug one node (the gateway) into the PC through a USB-UART adapter. The monitor reads the
node's log, decodes every radio event and shows which nodes are in the network, how good
each link is and how messages travel through it.

![LoRa Mesh Monitor with real hardware](docs/screenshot.png)

*Two Blue Pill + RFM95W boards on one desk: the gateway hears node 0E0C directly, 4 of 4 messages, RSSI -26 dBm, SNR 9 dB.*

## What it shows

For every node the gateway hears:

| Column | Meaning |
|--------|---------|
| Route | `direct`, or how many relays a message passed (from the TTL) |
| Msgs | unique messages received |
| PDR | packet delivery ratio: messages heard / messages the node sent (from gaps in `msg_id`, 16-bit wraparound handled) |
| Dup | copies of the same message dropped as duplicates (flooding at work) |
| RSSI | last value, colored by link quality, plus min / avg / max (dropped relayed copies are left out) |
| SNR | last value and average |
| Last seen | time of the last frame |

Network summary: gateway address, delivered / relayed / transmitted frames, drops by reason
(duplicate, own echo, TTL expired, bad tag, replayed), invalid frames, LoRa CRC errors and the
gateway's own once-a-minute `NODE` counters.

Every received frame is also written to a CSV file (time, src, msg_id, TTL, hops, RSSI, SNR)
for analysis in Excel or pandas.

## Quick start (Windows)

```powershell
.\setup.ps1      # one time: Python (if missing), .venv, dependencies, tests
.venv\Scripts\Activate.ps1

# demo without hardware
python -m lora_monitor --replay examples\sample_log.txt

# with the gateway node connected
python -m lora_monitor --list-ports
python -m lora_monitor --port COM5 --save-log session.txt
```

Linux / macOS: `python -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"`.

Options: `--baud` (default 115200), `--csv FILE` (default `packets.csv`),
`--ttl N` (start TTL of the nodes, default 3 as `MESH_APP_DEFAULT_TTL`),
`--save-log FILE` (keep the raw UART lines, which can be replayed later with `--replay`).

## How it works

```
STM32 gateway node --UART 115200--> serial_reader --> parser --> stats --> display (rich)
                                                         \--> logger (CSV)
```

- `parser.py` turns each firmware log line (`RX DELIVER [enc]: from 3A7F #12 ttl 3, RSSI -71 SNR 9: msg 5`,
  `DROP duplicate: ...`, `TX fwd: ...`, `NODE 1D20: ...`) into a typed event with regular expressions.
  Unknown lines (boot messages, debug output) are skipped, so the firmware can print anything else.
- `stats.py` keeps per-node statistics. Hops come from the TTL (each relay lowers it by one).
  PDR counts message ids as offsets from the first id seen, modulo 2^16, so it stays correct when
  the 16-bit `msg_id` wraps around.
- `display.py` draws the live view; `logger.py` writes the CSV; `cli.py` wires it together.

The parsing and statistics have no dependency on the serial port or the terminal, so they are
covered by unit tests on any machine.

## Tests

```bash
pytest -v
```

15 tests: every log line type of the firmware, Windows line endings and noise, RSSI/SNR averages,
route detection, PDR with gaps, duplicates and `msg_id` wraparound, own echo handling (and learning the gateway address from it), CSV output,
and an end-to-end run over `examples/sample_log.txt`. CI runs them on Python 3.10 and 3.12.

## License

MIT
