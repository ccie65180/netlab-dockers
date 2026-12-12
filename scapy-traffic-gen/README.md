# Scapy-Traffic-Gen for EVE-NG Pro

Full-control Python/Scapy packet crafter and traffic generator (`1 vCPU`, `1024 MB RAM`, `4 Ethernets`) with `ipython3`, `tcpdump`, `tshark`, and ready-to-run CLI scripts in `/opt/scapy-lab/scripts/`.

## Included Traffic Scripts
- `udp_blast.py`: Paced UDP traffic generator with DSCP QoS marking (`--dscp`, `--pps`, `--size`).
- `dot1q_qinq_craft.py`: Single-tagged 802.1Q or double-tagged QinQ frame crafter (`--outer-vlan`, `--inner-vlan`).
