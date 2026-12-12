# NetLab Dockers (`netlab-dockers`)

Custom Docker builds, `Dockerfile` recipes, and EVE-NG Pro templates built for network engineers and lab builders.

## Available Containers

| Node | Description | Path |
| :--- | :--- | :--- |
| **Ostinato + FRR** | Ostinato Packet Crafter (RDP GUI) + full FRRouting suite (`BGP`, `OSPF`, `IS-IS`, `LDP`, `BFD`) with direct `vtysh` SSH | [`./ostinato-frr`](./ostinato-frr) |

## Licensing & Disclaimer
- Helper scripts, templates, and `Dockerfile` recipes in this repository are licensed under the MIT License for educational and lab use.
- Base images and packages installed during build remain subject to their respective upstream open-source licenses (e.g., FRRouting GPLv2, EVE-NG BSD-3-Clause).
