import asyncio
from fastapi import APIRouter, HTTPException
from inferno_node_agent.auth import require_auth
from inferno_node_agent.config import INFERNO_CONF_PATH
from inferno_node_agent.models import NodeConfig, RO_FIELDS


router = APIRouter(prefix="/config", tags=["config"])

# Integer fields that should be parsed as int instead of str
INT_FIELDS = {
    "INFERNO_AUDIO_CARD",
    "INFERNO_AUDIO_CARD_IN",
    "INFERNO_AUDIO_CARD_OUT",
    "INFERNO_AUDIO_CARD_IN2",
    "INFERNO_AUDIO_CARD_OUT2",
    "INFERNO_TX_CHANNELS",
    "INFERNO_RX_CHANNELS",
}


def _parse_conf(path: str) -> dict[str, str]:
    """
    Parse inferno.conf file.
    Reads KEY=VALUE lines, strips comments and blank lines.
    Returns dict[str, str].
    """
    result = {}
    try:
        with open(path, "r") as f:
            for line in f:
                line = line.strip()
                # Skip empty lines and comment lines
                if not line or line.startswith("#"):
                    continue
                # Parse KEY=VALUE
                if "=" in line:
                    key, value = line.split("=", 1)
                    result[key.strip()] = value.strip()
    except FileNotFoundError:
        pass
    return result


def _get_comment_header(path: str) -> list[str]:
    """
    Extract all leading comment lines (header) from inferno.conf.
    Returns list of lines (with newlines stripped).
    """
    header = []
    try:
        with open(path, "r") as f:
            for line in f:
                stripped = line.rstrip("\n")
                if stripped.startswith("#") or not stripped.strip():
                    header.append(stripped)
                else:
                    # Stop at first non-comment, non-empty line
                    break
    except FileNotFoundError:
        pass
    return header


@router.get("")
async def get_config(token: str = require_auth):
    """
    Get current inferno.conf as NodeConfig.
    """
    conf_dict = _parse_conf(INFERNO_CONF_PATH)

    # Convert integer fields
    for key in INT_FIELDS:
        if key in conf_dict:
            try:
                conf_dict[key] = int(conf_dict[key])
            except ValueError:
                # If conversion fails, leave as string
                pass

    # Create NodeConfig from parsed values
    config = NodeConfig(**conf_dict)
    return config


@router.put("")
async def put_config(body: NodeConfig, token: str = require_auth):
    """
    Update inferno.conf from NodeConfig body.
    - Strips RO_FIELDS from incoming payload
    - Merges with current config
    - Preserves comment header
    - Restarts inferno-bridge.service
    """
    # Read current config
    current_dict = _parse_conf(INFERNO_CONF_PATH)

    # Build update dict from request body (only non-None fields, excluding RO fields)
    update_dict = {}
    for key, value in body.dict(exclude_unset=True).items():
        if value is not None and key not in RO_FIELDS:
            update_dict[key] = str(value)

    # Merge: update only fields present in request
    current_dict.update(update_dict)

    # Get header from original file
    header = _get_comment_header(INFERNO_CONF_PATH)

    # Write updated config back
    try:
        with open(INFERNO_CONF_PATH, "w") as f:
            # Write header
            for line in header:
                f.write(line + "\n")
            # Write config lines
            for key, value in sorted(current_dict.items()):
                f.write(f"{key}={value}\n")
    except IOError as e:
        raise HTTPException(status_code=500, detail=f"Failed to write config: {e}")

    # Fire-and-forget restart of inferno-bridge.service
    asyncio.create_task(_restart_service())

    # Parse and return updated config
    for key in INT_FIELDS:
        if key in current_dict:
            try:
                current_dict[key] = int(current_dict[key])
            except ValueError:
                pass

    config = NodeConfig(**current_dict)
    return config


async def _restart_service():
    """
    Restart inferno-bridge.service via systemctl.
    Fire and forget - errors are logged but not returned to client.
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            "systemctl", "restart", "inferno-bridge.service",
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        # Don't wait for completion
    except Exception as e:
        # Silently log/ignore errors
        pass
