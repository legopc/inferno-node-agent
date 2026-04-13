"""Health check endpoints: service status, PTP offset, connectivity."""

import asyncio
import re
import socket
from fastapi import APIRouter, Depends
from pydantic import BaseModel
import httpx

from inferno_node_agent.auth import require_auth


router = APIRouter(tags=["health"])


class ServiceStatus(BaseModel):
    services: dict[str, str]
    ptp_offset_ns: int | None
    iot_updater_reachable: bool
    cockpit_reachable: bool


@router.get("/health", response_model=ServiceStatus)
async def health(auth=Depends(require_auth)):
    """
    Get health status: service states, PTP offset, and connectivity checks.
    Requires authentication.
    """
    services = await _get_service_statuses()
    ptp_offset_ns = await _get_ptp_offset()
    iot_updater_reachable = await _check_iot_updater()
    cockpit_reachable = _check_cockpit()

    return {
        "services": services,
        "ptp_offset_ns": ptp_offset_ns,
        "iot_updater_reachable": iot_updater_reachable,
        "cockpit_reachable": cockpit_reachable,
    }


async def _get_service_statuses() -> dict[str, str]:
    """Check status of key systemd services."""
    service_names = [
        "inferno-bridge.service",
        "statime-inferno.service",
        "librespot.service",
        "iot-updater.service",
        "inferno-node-agent.service",
    ]

    results = {}
    tasks = []
    for svc in service_names:
        tasks.append(_check_service(svc))

    statuses = await asyncio.gather(*tasks, return_exceptions=True)
    for svc, status in zip(service_names, statuses):
        if isinstance(status, Exception):
            results[svc] = "unknown"
        else:
            results[svc] = status

    return results


async def _check_service(service_name: str) -> str:
    """Run 'systemctl is-active <service>' and return the status."""
    try:
        proc = await asyncio.create_subprocess_exec(
            "systemctl", "is-active", service_name,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await proc.communicate()
        return stdout.decode().strip()
    except Exception:
        return "unknown"


async def _get_ptp_offset() -> int | None:
    """
    Parse PTP offset from statime-inferno.service journal.
    Looks for 'offset: NNNN' or 'offset NNNN' pattern in last 20 lines.
    Returns the last match (in nanoseconds) or None.
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            "journalctl", "-u", "statime-inferno.service", "-n", "20",
            "--output=cat", "--no-pager",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await proc.communicate()
        lines = stdout.decode().split("\n")

        # Look for offset pattern in lines, take the last match
        pattern = r"offset[:\s]+(-?\d+)"
        last_match = None
        for line in lines:
            match = re.search(pattern, line)
            if match:
                last_match = int(match.group(1))

        return last_match
    except Exception:
        return None


async def _check_iot_updater() -> bool:
    """Check if iot-updater is reachable at http://127.0.0.1:8088/status."""
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get("http://127.0.0.1:8088/status")
            return resp.status_code == 200
    except Exception:
        return False


def _check_cockpit() -> bool:
    """Check if Cockpit is reachable on port 9090 via socket."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(("127.0.0.1", 9090))
    sock.close()
    return result == 0
