# LoRa Mesh Monitor

![CI](https://github.com/AndriiLeonchyk/lora-mesh-monitor/actions/workflows/ci.yml/badge.svg)

Python tool for monitoring and diagnosing a LoRa mesh network built on STM32 + SX1276.
Companion to [lora-mesh-stm32](https://github.com/AndriiLeonchyk/lora-mesh-stm32).

A gateway node prints every received packet to UART. The monitor reads that stream,
decodes the packets, logs them to CSV and shows a live table of nodes with RSSI and SNR.

## Features

- Reads packets from the gateway node over USB-UART (pyserial)
- Decodes and validates packet lines
- Live per-node table in the terminal: packets, RSSI, average RSSI, SNR, last seen (rich)
- CSV log for later analysis
- Replay mode: run on a saved log without hardware
- Unit tests (pytest) and CI on GitHub Actions

## UART packet format

```
PKT,src=2,dst=1,hops=1,rssi=-87,snr=7.5,len=12
```

| Field | Meaning |
|-------|---------|
| src / dst | source and destination node id |
| hops | number of relays the packet passed |
| rssi | signal strength, dBm |
| snr | signal-to-noise ratio, dB |
| len | payload length, bytes |

Lines that don't start with `PKT` (debug output) are ignored.

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1   Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"

# without hardware
python -m lora_monitor --replay examples/sample_log.txt

# with the gateway node connected
python -m lora_monitor --port COM5
```

Run tests: `pytest -v`

## Roadmap

- [ ] Network topology graph (who hears whom)
- [ ] Range test mode: RSSI/SNR vs distance plot
- [ ] Binary packet format support

## License

MIT
