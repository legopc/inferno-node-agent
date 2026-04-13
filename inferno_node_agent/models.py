from pydantic import BaseModel


class NodeConfig(BaseModel):
    # Read-only fields (derived at first-boot or build time)
    INFERNO_VERSION: str | None = None          # RO: image version
    INFERNO_INTERFACE: str | None = None        # RO: IP of INFERNO_NIC (derived)
    INFERNO_DEVICE_ID: str | None = None        # RO: MAC-derived 16-char hex
    INFERNO_DEVICE_ID_TX: str | None = None     # RO: Dante TX identity
    INFERNO_DEVICE_ID_RX: str | None = None     # RO: Dante RX identity
    INFERNO_HW_PTP: str | None = None           # RO: "yes" | "no" (detected at boot)
    INFERNO_PLUGIN_PATH: str | None = None      # RO: ALSA plugin .so path

    # Read-write fields
    INFERNO_MODE: str | None = None             # RW: "spotify" | "aux-in" | "aux-out" | "aux-bidir"
    INFERNO_NAME: str | None = None             # RW: base device name
    INFERNO_DANTE_NAME: str | None = None       # RW: override Dante device name
    INFERNO_SPOTIFY_NAME: str | None = None     # RW: override Spotify device name
    INFERNO_NIC: str | None = None              # RW: primary NIC (e.g. enp3s0)
    INFERNO_AUDIO_CARD: int | None = None       # RW: primary ALSA card index
    INFERNO_AUDIO_CARD_IN: int | None = None    # RW: AUX input card
    INFERNO_AUDIO_CARD_OUT: int | None = None   # RW: AUX output card
    INFERNO_AUDIO_CARD_IN2: int | None = None   # RW: second AUX input card
    INFERNO_AUDIO_CARD_OUT2: int | None = None  # RW: second AUX output card
    INFERNO_TX_CHANNELS: int | None = None      # RW: Dante TX channel count
    INFERNO_RX_CHANNELS: int | None = None      # RW: Dante RX channel count

    class Config:
        # Allow extra fields from future inferno.conf additions
        extra = "allow"


RO_FIELDS = frozenset({
    "INFERNO_VERSION", "INFERNO_INTERFACE", "INFERNO_DEVICE_ID",
    "INFERNO_DEVICE_ID_TX", "INFERNO_DEVICE_ID_RX",
    "INFERNO_HW_PTP", "INFERNO_PLUGIN_PATH",
})
