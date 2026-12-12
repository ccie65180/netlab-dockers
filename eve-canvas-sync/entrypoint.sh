#!/bin/bash
ip link set eth0 up 2>/dev/null || true
dhclient -nw eth0 2>/dev/null || true
python3 /usr/local/bin/canvas_sync.py &
sleep 0.5
echo "EVE-Canvas-Sync UI running on port 8080 (default user: canvas / canvas)"
exec /bin/bash
