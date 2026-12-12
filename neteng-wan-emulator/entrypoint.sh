#!/bin/bash
/usr/local/bin/wan-chaos serve --port 8080 &
sleep 0.5
echo "NetEng-WAN-Emulator ready! Bridges: br0 (eth0<->eth1), br1 (eth2<->eth3), Management: eth4, API: :8080"
exec /bin/bash
