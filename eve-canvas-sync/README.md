# EVE-Canvas-Sync (Zero-API Mode) for EVE-NG Pro

On-demand topology viewer and atomic canvas overlay (`1 vCPU`, `256 MB RAM`, `1 Ethernet`) that reads `.unl` files and local Telnet console ports directly—making zero HTTP/PHP requests to EVE-NG Pro.

## Features
- **Zero EVE-NG API Logins:** Never touches Apache/PHP session tables, leaving your `admin` Web UI session completely fast and uninterrupted.
- **On-Demand Sync & Lab Dropdown:** Auto-discovers your most recently active `.unl` lab under `/labs` and polls console ports only when you click **Sync Now**.
- **Atomic Canvas Overlay:** Click **Push to Canvas** to write floating HTML status cards directly into `.unl` `<objects>`, or **Clear Canvas** to remove them cleanly.
