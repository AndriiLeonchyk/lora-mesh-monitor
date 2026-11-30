"""Command-line entry point.

Examples:
    python -m lora_monitor --port COM5
    python -m lora_monitor --replay examples/sample_log.txt
"""

from __future__ import annotations

import argparse
import time

from rich.live import Live

from lora_monitor.display import build_table
from lora_monitor.logger import CsvLogger
from lora_monitor.parser import ParseError, parse_line
from lora_monitor.serial_reader import read_file, read_lines
from lora_monitor.stats import NetworkStats


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="lora-monitor", description=__doc__.splitlines()[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--port", help="serial port of the gateway node, e.g. COM5")
    src.add_argument("--replay", help="replay a saved UART log instead of a live port")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--csv", default="packets.csv", help="where to log packets")
    ap.add_argument("--delay", type=float, default=0.2, help="seconds between lines in replay mode")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    lines = read_lines(args.port, args.baud) if args.port else read_file(args.replay)
    stats = NetworkStats()
    log = CsvLogger(args.csv)
    try:
        with Live(build_table(stats), refresh_per_second=4) as live:
            for line in lines:
                if not line.startswith("PKT"):
                    continue  # debug output from the firmware
                try:
                    packet = parse_line(line)
                except ParseError:
                    stats.bad_lines += 1
                    continue
                stats.add(packet)
                log.write(packet)
                live.update(build_table(stats))
                if args.replay:
                    time.sleep(args.delay)
    except KeyboardInterrupt:
        pass
    finally:
        log.close()
    return 0
