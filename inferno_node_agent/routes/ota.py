"""OTA (Over-The-Air) update routes. Proxies to iot-updater sidecar."""

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from inferno_node_agent.auth import require_auth
from inferno_node_agent.iot_proxy import proxy_get, proxy_post

router = APIRouter()


class FetchRequest(BaseModel):
    url: str
    version: str | None = None


async def _handle_proxy_error(e: Exception) -> None:
    """Raise HTTPException based on proxy error type."""
    if isinstance(e, httpx.HTTPStatusError):
        raise HTTPException(
            status_code=e.response.status_code,
            detail=str(e),
        )
    elif isinstance(e, httpx.RequestError):
        raise HTTPException(
            status_code=503,
            detail="iot-updater unreachable",
        )
    raise


@router.get("/status")
async def get_status(_: None = Depends(require_auth)) -> dict:
    """Get OTA status from iot-updater."""
    try:
        return await proxy_get("/status")
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        await _handle_proxy_error(e)


@router.get("/bootc")
async def get_bootc(_: None = Depends(require_auth)) -> dict:
    """Get bootc status from iot-updater."""
    try:
        return await proxy_get("/bootc-status")
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        await _handle_proxy_error(e)


@router.get("/preview")
async def get_preview(_: None = Depends(require_auth)) -> dict:
    """Get version preview from iot-updater."""
    try:
        return await proxy_get("/version-preview")
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        await _handle_proxy_error(e)


@router.get("/disk")
async def get_disk(_: None = Depends(require_auth)) -> dict:
    """Get disk space info from iot-updater."""
    try:
        return await proxy_get("/disk-space")
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        await _handle_proxy_error(e)


@router.get("/logs")
async def get_logs(_: None = Depends(require_auth)) -> dict:
    """Get OTA logs from iot-updater."""
    try:
        return await proxy_get("/logs")
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        await _handle_proxy_error(e)


@router.get("/history")
async def get_history(_: None = Depends(require_auth)) -> dict:
    """Get OTA history from iot-updater."""
    try:
        return await proxy_get("/history")
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        await _handle_proxy_error(e)


@router.post("/fetch")
async def post_fetch(
    body: FetchRequest,
    _: None = Depends(require_auth),
) -> dict:
    """Fetch and validate an OTA image from a URL."""
    try:
        return await proxy_post("/fetch-url", body.model_dump(exclude_none=True))
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        await _handle_proxy_error(e)


@router.post("/apply")
async def post_apply(_: None = Depends(require_auth)) -> dict:
    """Apply a fetched OTA image."""
    try:
        return await proxy_post("/upload/apply")
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        await _handle_proxy_error(e)


@router.post("/cancel")
async def post_cancel(_: None = Depends(require_auth)) -> dict:
    """Cancel an in-progress OTA operation."""
    try:
        return await proxy_post("/upload/cancel")
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        await _handle_proxy_error(e)


@router.post("/rollback")
async def post_rollback(_: None = Depends(require_auth)) -> dict:
    """Rollback to the previous bootc deployment."""
    try:
        return await proxy_post("/rollback")
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        await _handle_proxy_error(e)
