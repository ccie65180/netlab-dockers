#!/bin/bash
set -e
docker build -t neteng-wan-emulator:latest .
mkdir -p /opt/unetlab/html/templates/custom /opt/unetlab/html/templates/intel /opt/unetlab/html/templates/amd
cp template/neteng-wan-emulator.yml /opt/unetlab/html/templates/custom/
cp template/neteng-wan-emulator.yml /opt/unetlab/html/templates/intel/
cp template/neteng-wan-emulator.yml /opt/unetlab/html/templates/amd/
if [ -f /opt/unetlab/html/includes/config.yml ]; then
    grep -q "neteng-wan-emulator" /opt/unetlab/html/includes/config.yml || \
    printf "  - name: neteng-wan-emulator\n    listname: NetEng-WAN-Emulator\n" >> /opt/unetlab/html/includes/config.yml
fi
rm -f /opt/unetlab/data/.image_list_cache_docker.json
/opt/unetlab/wrappers/unl_wrapper -a fixpermissions
echo "Done! Sign out and back into EVE-NG Pro to use NetEng-WAN-Emulator."
