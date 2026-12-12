#!/bin/bash
python3 /usr/local/bin/canvas_sync.py &
sleep 0.5
echo "EVE-Canvas-Sync UI running on port 8080 (set EVE_URL, EVE_USER, EVE_PASS, LAB_PATH)"
exec /bin/bash
