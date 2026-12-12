# EVE-Canvas-Sync (Read-Only Zero-API Mode) for EVE-NG Pro

On-demand live topology viewer (`1 vCPU`, `256 MB RAM`, `1 Ethernet`) that mounts `/opt/unetlab/labs` **read-only (`:ro`)** and probes local Telnet console ports directly—making zero HTTP/PHP requests and zero disk writes to EVE-NG Pro.

## Features
- **100% Non-Intrusive & Read-Only:** Never modifies `.unl` files and never calls EVE-NG's Apache/PHP API, keeping lab load times and Web UI logins completely fast.
- **Auto-Discovered Lab Dropdown & On-Demand Sync:** Automatically selects your most recently modified `.unl` lab and polls node console ports only when you load the page or click **Sync Now**.
- **Config-Mode Safety Guard:** Skips any router sitting at `Username:`, `Password:`, or `(config)#` prompts.
