import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query, status

from inferno_node_agent.auth import require_auth

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("")
async def get_logs(
    unit: str = Query(..., description="Systemd unit name (required)"),
    lines: int = Query(100, ge=1, le=1000, description="Number of lines (1-1000)"),
    since: str | None = Query(None, description="ISO 8601 timestamp"),
    _: None = Depends(require_auth),
) -> dict:
    """Retrieve logs from journalctl for a given unit."""
    if lines > 1000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="lines must be <= 1000",
        )

    cmd = ["journalctl", "-u", unit, "-n", str(lines), "--output=cat", "--no-pager"]
    if since:
        cmd.extend(["--since", since])

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()
        log_lines = stdout.decode().strip().split("\n") if stdout else []
        # Filter out empty lines
        log_lines = [line for line in log_lines if line]
    except Exception:
        log_lines = []

    return {"unit": unit, "lines": log_lines}
