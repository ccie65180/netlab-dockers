# EVE-Canvas-Sync (Zero-API Read-Only Mode) for EVE-NG Pro

An on-demand, zero-API live topology viewer (`1 vCPU`, `256 MB RAM`, `1 Ethernet`) for EVE-NG Pro. It reads `.unl` lab files and `/proc` wrapper command lines **read-only**, then probes live node Telnet console ports directly—without ever touching EVE-NG's Apache/PHP Web API or modifying `.unl` files on disk.

## Why Zero-API Read-Only Mode?
- **No Browser Session Kickouts:** EVE-NG Pro enforces one active session per user; bypassing `/api/auth/login` ensures your `admin` Web UI session never gets logged out.
- **Zero Lab Load Latency:** Mounting `/opt/unetlab/labs` as `:ro` preserves `www-data` file ownership and prevents Apache/PHP session lock contention.
- **Dynamic EVE-NG Pro 6.x Port Discovery:** Automatically reads live `-C <PORT>` assignments from `/opt/unetlab/wrappers/*_wrapper` processes via `/host_proc`, discovering dynamic console ports without manual configuration.
- **Config-Mode Safety Guard:** Skips any router sitting at `Username:`, `Password:`, or `(config)#` prompts so interactive CLI sessions are never disturbed.

## Installation on EVE-NG Pro
1. Clone this repository on your EVE-NG Pro host and run the installer:
   ```bash
   git clone https://github.com /root/netlab-dockers
   cd /root/netlab-dockers/eve-canvas-sync
   ./install.sh
   ```
2. Sign out and back into the EVE-NG Pro Web UI so the **EVE-Canvas-Sync** template loads.

## Lab Usage Guide
1. **Add Management Connectivity:** Right-click your lab canvas -> **Network** -> add **Management(Cloud0)**.
2. **Add the Node:** Right-click the canvas -> **Node** -> select **EVE-Canvas-Sync** -> **Save**.
3. **Wire & Start:** Connect **EVE-Canvas-Sync (`eth0`)** to **Management(Cloud0)**, then **Start** the node alongside your lab routers/switches.
4. **Find the Dashboard IP:** Click **EVE-Canvas-Sync** to open its console—its auto-assigned DHCP IP is printed on boot (or check with `ip -4 -o addr show eth0`; if your `Cloud0` lacks DHCP, assign a static IP on `eth0`).
5. **Open the Live Dashboard:** Open `http://<CONTAINER_DHCP_IP>:8080` in your browser:
   - The most recently modified `.unl` lab is selected automatically in the top dropdown.
   - Click **Sync Now** anytime to refresh live hostnames, console ports, `RUNNING`/`STOPPED` states, and `UP`/`DOWN` interface IPv4 addresses.
   - Query `http://<CONTAINER_DHCP_IP>:8080/api/state` for raw JSON output in automation scripts.

## Optional Environment Variables
- `EVE_HOST` (default: auto-detected via `/host_proc/1/net/fib_trie` matching `eth0` subnet) — Override IP address of the EVE-NG Pro host
- `POD_ID` (default: `0`) — EVE-NG user Pod ID (`0` for `admin`)
- `LAB_PATH` (default: auto-detects most recent `.unl`) — Relative path under `/opt/unetlab/labs`
