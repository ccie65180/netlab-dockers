# EVE-Canvas-Sync for EVE-NG Pro

On/off topology companion container (`1 vCPU`, `256 MB RAM`, `1 Ethernet`) that queries EVE-NG Pro's REST API and local Telnet console ports with zero management wiring required.

## Features
- **Zero-Wiring Discovery:** Uses EVE-NG's `/api/labs/<lab>/nodes` endpoint and local Telnet console ports to detect actual hostnames, interface `UP/DOWN` status, and IPv4 addresses.
- **Direct Canvas Overlay:** Creates and updates floating status badges directly on the EVE-NG Pro canvas via `/api/labs/<lab>/textobjects`.
- **Live Tabular Web UI (`port 8080`):** Auto-refreshing HTML table and `/api/state` JSON endpoint accessible at `http://<CONTAINER_172_IP>:8080`.

## Environment Variables
Set these before starting or via container environment:
- `EVE_URL` (default: `https://172.17.0.1`)
- `EVE_USER` (default: `admin`)
- `EVE_PASS` (default: `eve`)
- `LAB_PATH` (required: e.g., `Lab1.unl` or `CCIE/Lab1.unl`)
- `POLL_INTERVAL` (default: `20` seconds)
- `PUSH_CANVAS` (default: `true`)
