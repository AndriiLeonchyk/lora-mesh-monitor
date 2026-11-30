"""Terminal view: a table of nodes and a summary of the gateway."""

from __future__ import annotations

from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from lora_monitor.parser import format_addr
from lora_monitor.stats import NetworkStats

# Rough LoRa link quality bands for SF7 / BW 125 kHz.
GOOD_RSSI = -90
WEAK_RSSI = -110


def _rssi_text(rssi: int) -> Text:
    style = "green" if rssi >= GOOD_RSSI else "yellow" if rssi >= WEAK_RSSI else "red"
    return Text(str(rssi), style=style)


def _pdr_text(pdr: float) -> Text:
    style = "green" if pdr >= 0.9 else "yellow" if pdr >= 0.7 else "red"
    return Text(f"{pdr * 100:.0f} %", style=style)


def build_nodes_table(stats: NetworkStats) -> Table:
    table = Table(title="Nodes heard by the gateway", expand=True)
    table.add_column("Node")
    table.add_column("Route")
    table.add_column("Msgs", justify="right")
    table.add_column("PDR", justify="right")
    table.add_column("Dup", justify="right")
    table.add_column("RSSI dBm", justify="right")
    table.add_column("min / avg / max", justify="right")
    table.add_column("SNR dB", justify="right")
    table.add_column("Last seen")
    for n in sorted(stats.nodes.values(), key=lambda n: n.addr):
        table.add_row(
            format_addr(n.addr),
            n.route,
            str(n.unique_messages),
            _pdr_text(n.pdr),
            str(n.duplicates),
            _rssi_text(n.last_rssi),
            f"{n.min_rssi} / {n.avg_rssi:.0f} / {n.max_rssi}",
            f"{n.last_snr} (avg {n.avg_snr:.1f})",
            n.last_seen.strftime("%H:%M:%S") if n.last_seen else "-",
        )
    if not stats.nodes:
        table.add_row("-", "waiting for packets...", "", "", "", "", "", "", "")
    return table


def build_summary(stats: NetworkStats) -> Panel:
    gw = format_addr(stats.gateway) if stats.gateway is not None else "unknown (boot line not seen)"
    drops = ", ".join(f"{k} {v}" for k, v in sorted(stats.drops.items())) or "none"
    lines = [
        f"Gateway node: [bold]{gw}[/bold]",
        f"Delivered {stats.delivered} · relayed {stats.forwarded_rx} · "
        f"own TX {stats.tx_own} · forwarded TX {stats.tx_fwd}",
        f"Dropped {stats.total_drops} ({drops})",
        f"Not mesh frames {stats.invalid} · LoRa CRC errors {stats.crc_errors}",
    ]
    if stats.gateway_counters:
        c = stats.gateway_counters
        lines.append(
            "Last NODE report: " + ", ".join(f"{k} {v}" for k, v in c.items())
        )
    return Panel("\n".join(lines), title="LoRa Mesh Monitor", border_style="cyan")


def build_view(stats: NetworkStats) -> Group:
    return Group(build_summary(stats), build_nodes_table(stats))
