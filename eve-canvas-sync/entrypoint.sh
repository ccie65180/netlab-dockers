#!/bin/bash
ip link set eth0 up 2>/dev/null || true
dhclient -nw eth0 2>/dev/null || true
sleep 2
IP_ADDR=$(ip -4 -o addr show eth0 | awk '{split($4,a,"/"); print a[1]}')
python3 /usr/local/bin/canvas_sync.py &
echo "EVE-Canvas-Sync UI ready on port 8080 (IP: ${IP_ADDR:-check_eth0})"
exec /bin/bash
