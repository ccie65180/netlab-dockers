# NetEng-Toolbox for EVE-NG Pro

Lightweight Ubuntu 24.04 network engineering diagnostics and automation container (`1 vCPU`, `1024 MB RAM`, `4 Ethernets`).

## Pre-Installed Tools
- **Throughput & Diagnostics:** `iperf3`, `mtr`, `tcpdump`, `tshark`, `nmap`, `snmp`, `dig`, `curl`, `socat`
- **Packet Crafting & Automation:** `scapy`, `ansible`, `netmiko`, `napalm`, `nornir`, `paramiko`, `jq`
- **Access:** Telnet console in EVE-NG Web UI + SSH (`root` / `eve`)

## Installation on EVE-NG Pro
1. Run:
   ```bash
   cd neteng-toolbox
   ./install.sh
   ```
2. Sign out and back into the EVE-NG Pro Web UI, then add **NetEng-Toolbox**.
