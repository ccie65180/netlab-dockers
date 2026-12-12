# Ostinato + FRRouting (FRR) for EVE-NG Pro

Combines **Ostinato Packet Crafter (GUI via RDP)** with a full-featured **FRRouting (FRR)** control plane (`bgpd`, `ospfd`, `ospf6d`, `isisd`, `ripd`, `ldpd`, `bfdd`) in a single EVE-NG Pro Docker container.

## Credentials & Access
- **Ostinato GUI:** Click the node in EVE-NG Pro to open the **RDP** desktop session.
- **FRR Router CLI (`vtysh`):** `ssh frr@<CONTAINER_IP>` (Password: `frr`)
- **Linux Root Shell (`bash`):** `ssh root@<CONTAINER_IP>` (Password: `eve`) — includes `tcpdump`, `ping`, and `traceroute`.

## Interface Mapping (EVE-NG Pro RDP Mode)
- `eth0` (hidden in canvas): Internal `172.17.x.x` Docker management bridge used for RDP and SSH.
- `eth1`–`eth4`: Maps to canvas interfaces `e0`–`e3`. Configure IPs in FRR (`vtysh`), and Ostinato automatically sees the IP and MAC on the shared kernel interface.

## Installation on EVE-NG Pro
1. Ensure `eveng/eve-ostinato-noble:latest` is present on your EVE-NG Pro host.
2. Run:
   ```bash
   cd ostinato-frr
   ./install.sh
   ```
3. Sign out and back into the EVE-NG Web UI, then add **Ostinato-FRR** (`1 vCPU`, `2048 MB RAM`, `4 Ethernets`).
