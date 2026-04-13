import asyncio
from fastapi import APIRouter, Depends, HTTPException, status

from inferno_node_agent.auth import require_auth

router = APIRouter(prefix="/services", tags=["services"])

SYSTEM_SERVICES = [
    "inferno-bridge.service",
    "statime-inferno.service",
    "iot-updater.service",
    "inferno-node-agent.service",
    "avahi-daemon.service",
    "NetworkManager.service",
]
USER_SERVICES = [
    "librespot.service",
    "inferno-aux-in.service",
    "inferno-aux-out.service",
    "inferno-iradio.service",
]

ALL_SERVICES = SYSTEM_SERVICES + USER_SERVICES


async def _check_service_status(name: str) -> str:
    """Check if a service is active/inactive/failed/unknown."""
    is_user = name in USER_SERVICES

    if is_user:
        cmd = ("sudo", "-u", "core", "systemctl", "--user", "is-active", name)
    else:
        cmd = ("systemctl", "is-active", name)

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()
        status = stdout.decode().strip()
        if status in ("active", "inactive", "failed"):
            return status
        return "unknown"
    except Exception:
        return "unknown"


@router.get("")
async def get_services(_: None = Depends(require_auth)) -> dict[str, str]:
    """Get status of all known services."""
    statuses = {}
    for service in ALL_SERVICES:
        statuses[service] = await _check_service_status(service)
    return statuses


@router.post("/{name}/{action}")
async def control_service(
    name: str,
    action: str,
    _: None = Depends(require_auth),
) -> dict:
    """Start, stop, restart, enable, or disable a service."""
    valid_actions = {"start", "stop", "restart", "enable", "disable"}
    if action not in valid_actions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"action must be one of {valid_actions}",
        )

    if name not in ALL_SERVICES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"service {name!r} not found",
        )

    is_user = name in USER_SERVICES
    if is_user:
        cmd = ("sudo", "-u", "core", "systemctl", "--user", action, name)
    else:
        cmd = ("systemctl", action, name)

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, _ = await proc.communicate()
        returncode = proc.returncode
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute systemctl: {e}",
        ) from e

    return {"service": name, "action": action, "returncode": returncode}
