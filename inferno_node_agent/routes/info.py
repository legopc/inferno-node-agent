"""Info endpoints: /ping (public) and GET / (auth-required device info)."""

import asyncio
import json
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from inferno_node_agent.auth import require_auth
from inferno_node_agent.inferno_conf import _read_inferno_conf
import socket
import os


router = APIRouter(tags=["info"])


class PingResponse(BaseModel):
    ok: bool


class InfoResponse(BaseModel):
    hostname: str
    device_id: str | None
    version: str | None
    mode: str | None
    uptime_seconds: float | None
    image_digest: str | None


@router.get("/ping", response_model=PingResponse)
async def ping():
    """Public health check endpoint (no auth required)."""
    return {"ok": True}


async def _get_bootc_digest() -> str | None:
    """Run 'bootc status --json' and extract imageDigest from booted image."""
    try:
        proc = await asyncio.create_subprocess_exec(
            "bootc", "status", "--json",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await proc.communicate()
        data = json.loads(stdout.decode())
        return data.get("status", {}).get("booted", {}).get("image", {}).get("imageDigest")
    except Exception:
        return None


def _get_uptime() -> float | None:
    """Read /proc/uptime and return uptime in seconds."""
    try:
        with open("/proc/uptime", encoding="utf-8") as f:
            uptime_str = f.read().split()[0]
            return float(uptime_str)
    except Exception:
        return None


@router.get("/", response_model=InfoResponse)
async def info(auth=Depends(require_auth)):
    """
    Get device info: hostname, device ID, version, mode, uptime, and bootc image digest.
    Requires authentication.
    """
    conf = _read_inferno_conf()

    # Get hostname
    hostname = socket.gethostname()

    # Extract config values
    device_id = conf.get("INFERNO_DEVICE_ID")
    version = conf.get("INFERNO_VERSION")
    mode = conf.get("INFERNO_MODE")

    # Get uptime
    uptime_seconds = _get_uptime()

    # Get bootc image digest
    image_digest = await _get_bootc_digest()

    return {
        "hostname": hostname,
        "device_id": device_id,
        "version": version,
        "mode": mode,
        "uptime_seconds": uptime_seconds,
        "image_digest": image_digest,
    }
