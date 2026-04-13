import asyncio
import re
from typing import Any

import psutil
from fastapi import APIRouter, Depends

from inferno_node_agent.auth import require_auth

router = APIRouter()


async def _get_ptp_offset_ns() -> int | None:
    """Read PTP offset from statime-inferno journal. Returns None if not found or command fails."""
    try:
        proc = await asyncio.create_subprocess_exec(
            "journalctl",
            "-u",
            "statime-inferno.service",
            "-n",
            "30",
            "--output=cat",
            "--no-pager",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()
        output = stdout.decode("utf-8", errors="replace")

        matches = re.finditer(r"offset[:\s]+(-?\d+)", output)
        last_match = None
        for last_match in matches:
            pass

        if last_match:
            return int(last_match.group(1))
        return None
    except Exception:
        return None


@router.get("/metrics", dependencies=[Depends(require_auth)])
async def get_metrics() -> dict[str, Any]:
    """Return system metrics including CPU, memory, disk, uptime, PTP offset, and network stats."""

    cpu_percent = psutil.cpu_percent(interval=0.1)

    vm = psutil.virtual_memory()
    memory = {
        "total_mb": vm.total / (1024 * 1024),
        "used_mb": vm.used / (1024 * 1024),
        "percent": vm.percent,
    }

    disk = psutil.disk_usage("/")
    disk_info = {
        "total_gb": disk.total / (1024**3),
        "used_gb": disk.used / (1024**3),
        "percent": disk.percent,
    }

    try:
        with open("/proc/uptime") as f:
            uptime_seconds = float(f.read().split()[0])
    except (OSError, ValueError, IndexError):
        uptime_seconds = 0.0

    ptp_offset_ns = await _get_ptp_offset_ns()

    net_counters = psutil.net_io_counters(pernic=True)
    net = {
        iface: {
            "bytes_sent": counters.bytes_sent,
            "bytes_recv": counters.bytes_recv,
        }
        for iface, counters in net_counters.items()
        if iface != "lo"
    }

    return {
        "cpu_percent": cpu_percent,
        "memory": memory,
        "disk": disk_info,
        "uptime_seconds": uptime_seconds,
        "ptp_offset_ns": ptp_offset_ns,
        "net": net,
    }
