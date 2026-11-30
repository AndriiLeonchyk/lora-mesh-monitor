"""Monitor a lora-mesh-stm32 network through the UART of one node (the gateway).

Examples:
    python -m lora_monitor --list-ports
    python -m lora_monitor --port COM5
    python -m lora_monitor --replay examples/sample_log.txt
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator

from lora_monitor.parser import parse_line
from lora_monitor.stats import DEFAULT_TTL, NetworkStats


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="lora-monitor", description=(__doc__ or "").splitlines()[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--port", help="serial port of the gateway node, e.g. COM5")
    src.add_argument("--replay", metavar="FILE", help="replay a saved UART log instead of a live port")
    src.add_argument("--list-ports", action="store_true", help="show serial ports and exit")
    ap.add_argument("--baud", type=int, default=115200, help="UART speed (firmware default 115200)")
    ap.add_argument("--csv", default="packets.csv", help="CSV file for received frames")
    ap.add_argument("--ttl", type=int, default=DEFAULT_TTL, help="TTL nodes start with (MESH_APP_DEFAULT_TTL)")
    ap.add_argument("--delay", type=float, default=0.3, help="seconds between lines in replay mode")
    ap.add_argument("--save-log", metavar="FILE", help="also save the raw UART lines to a file")
    return ap


def process(lines: Iterator[str], stats: NetworkStats, on_event=None, raw_log=None) -> None:
    """Feed lines into stats; the live view and the CSV logger hook in via on_event."""
    for line in lines:
        if raw_log is not None:
            raw_log.write(line + "\n")
            raw_log.flush()
        ev = parse_line(line)
        if ev is None:
            continue
        stats.add(ev)
        if on_event is not None:
            on_event(ev)


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)

    from rich.console import Console
    from rich.live import Live

    from lora_monitor.display import build_view
    from lora_monitor.logger import CsvLogger
    from lora_monitor.serial_reader import list_ports, read_file, read_lines

    console = Console()

    if args.list_ports:
        ports = list_ports()
        if not ports:
            console.print("No serial ports found. Is the USB-UART adapter plugged in?")
        for device, desc in ports:
            console.print(f"{device}  {desc}")
        return 0

    if args.port:
        lines = read_lines(args.port, args.baud)
    else:
        lines = read_file(args.replay, args.delay)

    stats = NetworkStats(default_ttl=args.ttl)
    csv_log = CsvLogger(args.csv, args.ttl)
    raw_log = open(args.save_log, "a", encoding="utf-8") if args.save_log else None

    try:
        with Live(build_view(stats), console=console, refresh_per_second=4) as live:
            def on_event(ev):
                csv_log.write(ev)
                live.update(build_view(stats))

            process(lines, stats, on_event, raw_log)
    except KeyboardInterrupt:
        pass
    except OSError as exc:              # serial port busy or unplugged
        console.print(f"[red]Serial port error:[/red] {exc}")
        return 1
    finally:
        csv_log.close()
        if raw_log is not None:
            raw_log.close()

    console.print(f"Frames logged to [bold]{args.csv}[/bold]")
    return 0
