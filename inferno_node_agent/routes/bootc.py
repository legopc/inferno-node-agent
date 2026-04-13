import asyncio
import json

from fastapi import APIRouter, Depends

from inferno_node_agent.auth import require_auth

router = APIRouter(prefix="/bootc", tags=["bootc"])


@router.get("/status")
async def bootc_status(_: None = Depends(require_auth)) -> dict:
    """Get bootc status as JSON."""
    try:
        proc = await asyncio.create_subprocess_exec(
            "bootc",
            "status",
            "--json",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()

        if proc.returncode != 0:
            return {
                "error": "bootc unavailable",
                "raw": stdout.decode(),
            }

        data = json.loads(stdout.decode())
        return data
    except json.JSONDecodeError as e:
        return {
            "error": "bootc unavailable",
            "raw": stdout.decode() if stdout else "",
        }
    except Exception as e:
        return {
            "error": "bootc unavailable",
            "raw": str(e),
        }
