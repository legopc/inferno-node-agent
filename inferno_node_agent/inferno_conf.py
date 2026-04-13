"""Helper to parse /etc/inferno.conf KEY=VALUE format."""

import os
from inferno_node_agent.config import INFERNO_CONF_PATH


def _read_inferno_conf() -> dict[str, str]:
    """
    Read /etc/inferno.conf and return a dict of KEY=VALUE pairs.
    Strips comments (#) and blank lines. Returns empty dict if file doesn't exist or read fails.
    """
    conf = {}
    try:
        if not os.path.exists(INFERNO_CONF_PATH):
            return conf
        with open(INFERNO_CONF_PATH, encoding="utf-8") as f:
            for line in f:
                # Strip whitespace and skip blank lines
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                # Parse KEY=VALUE
                if "=" in line:
                    key, value = line.split("=", 1)
                    key = key.strip()
                    value = value.strip()
                    # Strip surrounding quotes if present
                    if value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
                    elif value.startswith("'") and value.endswith("'"):
                        value = value[1:-1]
                    conf[key] = value
    except (OSError, UnicodeDecodeError):
        pass
    return conf
