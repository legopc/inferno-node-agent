"""Zero-touch adoption endpoint.

POST /bootstrap — no authentication required.

Returns the node's bearer token so inferno-central can adopt the node over
HTTP without needing SSH credentials. Protected against re-use by a sentinel
file that is created on first call and persists until next reboot.

Sentinel lives in /run/ (tmpfs) so it clears automatically on reboot, allowing
inferno-central to re-adopt after a reboot if the token has been rotated.
"""

from __future__ import annotations

import socket
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from inferno_node_agent.config import TOKEN_PATH
from inferno_node_agent.inferno_conf import _read_inferno_conf

router = APIRouter(tags=["bootstrap"])

_SENTINEL = Path("/run/inferno-bootstrap-done")


class BootstrapResponse(BaseModel):
    token: str
    device_id: str | None
    hostname: str


@router.post("/bootstrap", response_model=BootstrapResponse, status_code=200)
async def bootstrap() -> BootstrapResponse:
    """Return the node agent bearer token for zero-touch central adoption.

    Only works once per boot. Subsequent calls return 409 so inferno-central
    knows this node was already adopted (possibly by another central instance).
    """
    if _SENTINEL.exists():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Already bootstrapped this boot. Use SSH provisioning to re-adopt.",
        )

    try:
        token = Path(TOKEN_PATH).read_text().strip()
    except OSError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Node not yet configured (token file missing).",
        )

    if not token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Token file is empty — node configuration incomplete.",
        )

    # Burn the sentinel before returning — safe even if the response never reaches central
    # because the token itself is still valid and SSH fallback handles the re-adopt case.
    _SENTINEL.touch(mode=0o600)

    conf = _read_inferno_conf()
    return BootstrapResponse(
        token=token,
        device_id=conf.get("INFERNO_DEVICE_ID"),
        hostname=socket.gethostname(),
    )
