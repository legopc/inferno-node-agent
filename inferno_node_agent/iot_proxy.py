"""
Thin proxy to the iot-updater sidecar at 127.0.0.1:8088.

iot-updater generates a random SESSION_TOKEN on startup. The token is readable
without auth via GET /session-token. All POSTs require X-Session-Token header.
We fetch the token lazily and retry once on 403 (sidecar restarted).
"""

import httpx

from inferno_node_agent.config import IOT_UPDATER_URL

_session_token: str | None = None


async def _fetch_session_token(client: httpx.AsyncClient) -> str:
    resp = await client.get("/session-token", timeout=5)
    resp.raise_for_status()
    return resp.json()["token"]


async def proxy_get(path: str) -> dict:
    async with httpx.AsyncClient(base_url=IOT_UPDATER_URL) as client:
        resp = await client.get(path, timeout=10)
        resp.raise_for_status()
        return resp.json()


async def proxy_post(path: str, body: dict | None = None) -> dict:
    global _session_token
    async with httpx.AsyncClient(base_url=IOT_UPDATER_URL) as client:
        if _session_token is None:
            _session_token = await _fetch_session_token(client)

        resp = await client.post(
            path,
            json=body or {},
            headers={"X-Session-Token": _session_token},
            timeout=60,
        )
        if resp.status_code == 403:
            # Token may have rotated — fetch once and retry
            _session_token = await _fetch_session_token(client)
            resp = await client.post(
                path,
                json=body or {},
                headers={"X-Session-Token": _session_token},
                timeout=60,
            )
        resp.raise_for_status()
        return resp.json()
