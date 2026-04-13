# inferno-node-agent — Image Integration Guide

This document describes:
1. How to integrate `inferno-node-agent` into the Inferno AoIP appliance image build (`inferno-aoip-releases`)
2. How `inferno-central` communicates with `inferno-node-agent` on running nodes

---

## Part 1: Image Build Integration

---

## 1. Add as a submodule

```bash
cd inferno-aoip-releases
git submodule add https://github.com/your-org/inferno-node-agent node-agent
git submodule update --init --recursive
```

---

## 2. Containerfile changes

Add the following layers **after** the `iot-updater` install block:

```dockerfile
# ── inferno-node-agent ────────────────────────────────────────────────────────
COPY node-agent /usr/local/lib/inferno-node-agent
RUN pip3 install --no-cache-dir /usr/local/lib/inferno-node-agent

COPY node-agent/systemd/inferno-node-agent.service /etc/systemd/system/inferno-node-agent.service
```

Add to the `systemctl enable` block (alongside cockpit, iot-updater, etc.):

```dockerfile
RUN systemctl enable inferno-node-agent.service
```

---

## 3. inferno-configure.sh — token generation

Add the following block to `build/inferno-configure.sh`, **before** the sentinel
`/etc/inferno.conf` is written (so the token exists when the agent starts):

```bash
# ── Generate inferno-node-agent bearer token ──────────────────────────────────
if [ ! -f /etc/inferno-agent.token ]; then
    openssl rand -hex 32 > /etc/inferno-agent.token
    chmod 600 /etc/inferno-agent.token
    echo "Node agent token generated."
fi
```

---

## 4. avahi service fix

The Avahi service template `avahi/inferno-aoip.service.j2` (in `inferno-central`) was
already updated to broadcast `_inferno-aoip._udp` instead of `_inferno-aoip._tcp`.

If `inferno-aoip-releases` ships its own Avahi service file, update it accordingly:

```xml
<!-- Before: -->
<type>_inferno-aoip._tcp</type>

<!-- After: -->
<type>_inferno-aoip._udp</type>
```

---

## 5. Ports reference

| Service | Port | Bind |
|---------|------|------|
| iot-updater | 8088 | 127.0.0.1 (localhost only) |
| inferno-node-agent | 8089 | 0.0.0.0 (externally reachable) |
| Cockpit | 9090 | 0.0.0.0 |

---

## 6. First-boot sequence

1. `inferno-configure.sh` runs → derives NIC, MAC, DEVICE_ID, audio card
2. Token generated → `/etc/inferno-agent.token` (chmod 600)
3. `inferno-node-agent.service` starts → reads token, listens on :8089
4. `avahi-daemon` broadcasts `_inferno-aoip._udp`
5. `inferno-central` discovers node via mDNS → fires SSH bootstrap → stores token in DB
6. All subsequent management uses HTTP + bearer token

---

## Part 2: inferno-central Runtime Integration

Once `inferno-node-agent` is running on nodes, `inferno-central` manages the fleet via HTTP + bearer token auth.

### Token Management

#### Token Rotation

When a node's token expires or is compromised, rotate it via:

```
POST /token/rotate
Authorization: Bearer <current_token>
```

**Response:**
```json
{
  "token": "new_hex_token_here"
}
```

**Flow**:
1. Central calls `POST http://<node>:8089/token/rotate` with old token
2. Node generates new token, saves to `/etc/inferno-agent.token`
3. Node returns new token in JSON response
4. Central updates node record in SQLite with new token
5. All future requests use new token

Token is stored on disk so it persists across node reboots.

---

### Health Status Reporting

Node agent's `GET /health` endpoint should include PTP offset for central's health scoring:

```json
{
  "status": "healthy",
  "uptime_seconds": 86400,
  "cpu_load_avg": [0.25, 0.30, 0.28],
  "memory_percent": 42,
  "disk_percent": 65,
  "ptp_offset_ns": 12500,
  "services": {
    "dante-controller": "running",
    "iot-updater": "running"
  }
}
```

**Key field**: `ptp_offset_ns` (integer, nanoseconds)
- Central scores health as:
  - **Healthy** if `ptp_offset_ns < 100µs` (100,000 ns)
  - **Warning** if `ptp_offset_ns >= 100µs` and `< 500µs`
  - **Critical** if `ptp_offset_ns >= 500µs`
- These thresholds are configurable in `config.toml` (`ptp_offset_warn_ns`, `ptp_offset_crit_ns`)

---

### Configuration Management

#### Full Config Push

```
POST /config
Authorization: Bearer <token>
Content-Type: application/json

{
  "dante_device_id": "abc123",
  "dante_flow_count": 64,
  "alsa_pcm_device": "hw:DANTE"
}
```

#### Targeted Key Update

Central can update a single config key without re-pushing the entire config:

```
PATCH /config/dante_device_id
Authorization: Bearer <token>
Content-Type: application/json

{
  "value": "new_device_id"
}
```

**Note**: Currently, `PATCH /config/{key}` on central calls SSH `patch_config_key()` directly on the node (not via node agent). This is temporary; future versions will route through the agent's `/config/{key}` endpoint.

---

### Service Control

```
POST /services/dante-controller/start
Authorization: Bearer <token>
```

Returns service status in JSON.

---

### Ports Reference

| Service | Port | Bind | Auth |
|---------|------|------|------|
| iot-updater | 8088 | 127.0.0.1 (localhost only) | None (internal) |
| inferno-node-agent | 8089 | 0.0.0.0 (externally reachable) | Bearer token |
| Cockpit | 9090 | 0.0.0.0 | SSH key |
