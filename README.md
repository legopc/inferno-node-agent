# inferno-node-agent

Unified management HTTP API daemon for Inferno AoIP Virgil appliances.

Runs on port **8089**, secured with a per-node bearer token generated at first boot by `inferno-configure.sh`.

## Endpoints

- `GET /ping` — no-auth liveness check
- `GET /` — node identity (hostname, device_id, version, mode, uptime)
- `GET /health` — service statuses, PTP offset, reachability checks
- `GET /config` — read `/etc/inferno.conf`
- `PUT /config` — update writable config fields
- `GET /services` — all service statuses
- `POST /services/{name}/{action}` — start/stop/restart/enable/disable
- `GET /ota/*` — OTA status, history, logs (proxied to iot-updater :8088)
- `POST /ota/*` — OTA fetch, apply, cancel, rollback
- `GET /metrics` — CPU, memory, disk, PTP offset, net stats
- `GET /logs` — journalctl query
- `GET /bootc/status` — raw bootc status
- `GET /hardware` — available NICs and audio cards

## Auth

All endpoints except `GET /ping` require `Authorization: Bearer <token>`.  
Token is stored at `/etc/inferno-agent.token` (chmod 600, root only).

## Integration

See `INTEGRATION.md` for Containerfile and `inferno-configure.sh` changes needed to include this agent in the image build.
