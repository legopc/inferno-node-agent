"""Hardware endpoints: NICs, audio cards, and current device selection."""

import asyncio
import json
import os
import re
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from inferno_node_agent.auth import require_auth
from inferno_node_agent.inferno_conf import _read_inferno_conf


router = APIRouter(tags=["hardware"])


class NIC(BaseModel):
    name: str
    mac: str | None
    ptp_capable: bool


class AudioCard(BaseModel):
    index: int
    name: str
    id: str | None


class HardwareResponse(BaseModel):
    nics: list[NIC]
    audio_cards: list[AudioCard]
    current_nic: str | None
    current_audio_card: int | None


@router.get("/hardware", response_model=HardwareResponse)
async def hardware(auth=Depends(require_auth)):
    """
    Get hardware info: NICs, audio cards, and current device selections.
    Requires authentication.
    """
    nics = await _get_nics()
    audio_cards = await _get_audio_cards()
    conf = _read_inferno_conf()
    current_nic = conf.get("INFERNO_NIC")
    current_audio_card_str = conf.get("INFERNO_AUDIO_CARD")
    current_audio_card = None
    if current_audio_card_str:
        try:
            current_audio_card = int(current_audio_card_str)
        except ValueError:
            pass

    return {
        "nics": nics,
        "audio_cards": audio_cards,
        "current_nic": current_nic,
        "current_audio_card": current_audio_card,
    }


async def _get_nics() -> list[NIC]:
    """
    Get list of network interfaces from 'ip -j link show'.
    Exclude: lo, docker*, br-*, veth*, tun*, tap*, wl*, virbr*
    Check PTP capability via /sys/class/net or ethtool.
    """
    nics = []
    try:
        proc = await asyncio.create_subprocess_exec(
            "ip", "-j", "link", "show",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await proc.communicate()
        data = json.loads(stdout.decode())

        # Filter interfaces
        for iface in data:
            name = iface.get("ifname", "")

            # Skip virtual/managed interfaces
            if _should_skip_nic(name):
                continue

            address = iface.get("address")
            ptp_capable = await _check_ptp_capable(name)

            nics.append(NIC(
                name=name,
                mac=address,
                ptp_capable=ptp_capable,
            ))
    except Exception:
        pass

    return nics


def _should_skip_nic(name: str) -> bool:
    """Check if NIC should be excluded from list."""
    skip_patterns = ["lo", "docker", "br-", "veth", "tun", "tap", "wl", "virbr"]
    return any(name.startswith(p) or p in name for p in skip_patterns)


async def _check_ptp_capable(nic_name: str) -> bool:
    """
    Check if NIC is PTP capable by checking:
    1. /sys/class/net/{name}/device/ptp/ exists and has entries
    2. OR ethtool -T {name} contains "hardware-transmit"
    """
    # Check sysfs first
    ptp_dir = f"/sys/class/net/{nic_name}/device/ptp/"
    try:
        if os.path.exists(ptp_dir) and os.listdir(ptp_dir):
            return True
    except Exception:
        pass

    # Check ethtool
    try:
        proc = await asyncio.create_subprocess_exec(
            "ethtool", "-T", nic_name,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await proc.communicate()
        output = stdout.decode()
        return "hardware-transmit" in output
    except Exception:
        return False


async def _get_audio_cards() -> list[AudioCard]:
    """
    Parse 'aplay -l' output to extract audio card indices and names.
    Lines like: "card 0: Intel [HDA Intel PCH], device 0:"
    """
    cards = []
    try:
        proc = await asyncio.create_subprocess_exec(
            "aplay", "-l",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await proc.communicate()
        lines = stdout.decode().split("\n")

        seen_cards = set()

        for line in lines:
            # Match: card 0: Intel [HDA Intel PCH], device 0:
            match = re.match(r"card\s+(\d+):\s+(\S+)\s+\[([^\]]+)\]", line)
            if match:
                index = int(match.group(1))
                card_id = match.group(2)
                card_name = match.group(3)

                # Avoid duplicates (aplay lists multiple devices per card)
                if index not in seen_cards:
                    cards.append(AudioCard(
                        index=index,
                        name=card_name,
                        id=card_id,
                    ))
                    seen_cards.add(index)
    except Exception:
        pass

    return cards
