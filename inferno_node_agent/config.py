import os

# Path to the bearer token written by inferno-configure.sh at first boot
TOKEN_PATH = os.environ.get("INFERNO_AGENT_TOKEN_PATH", "/etc/inferno-agent.token")

# Bind settings
BIND_HOST = os.environ.get("INFERNO_AGENT_HOST", "0.0.0.0")
BIND_PORT = int(os.environ.get("INFERNO_AGENT_PORT", "8089"))

# iot-updater sidecar URL (localhost-only)
IOT_UPDATER_URL = os.environ.get("INFERNO_IOT_UPDATER_URL", "http://127.0.0.1:8088")

# inferno.conf path
INFERNO_CONF_PATH = os.environ.get("INFERNO_CONF_PATH", "/etc/inferno.conf")
