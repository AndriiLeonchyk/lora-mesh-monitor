"""Live table of mesh nodes in the terminal."""

from __future__ import annotations

from rich.table import Table

from lora_monitor.stats import NetworkStats


def build_table(stats: NetworkStats) -> Table:
    table = Table(title="LoRa Mesh Monitor")
    table.add_column("Node", justify="right")
    table.add_column("Packets", justify="right")
    table.add_column("RSSI, dBm", justify="right")
    table.add_column("Avg RSSI", justify="right")
    table.add_column("SNR, dB", justify="right")
    table.add_column("Last seen")
    for node in sorted(stats.nodes.values(), key=lambda n: n.node_id):
        table.add_row(
            str(node.node_id),
            str(node.packets),
            str(node.last_rssi),
            f"{node.avg_rssi:.1f}",
            f"{node.last_snr:.1f}",
            node.last_seen.strftime("%H:%M:%S") if node.last_seen else "-",
        )
    table.caption = f"bad lines: {stats.bad_lines}"
    return table
