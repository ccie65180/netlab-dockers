#!/bin/bash
service tacacs_plus start
service freeradius start
echo "NetEng-AAA ready: TACACS+ (port 49, key: lab-tacacs-key) & RADIUS (ports 1812/1813, secret: lab-radius-key)"
exec /bin/bash
