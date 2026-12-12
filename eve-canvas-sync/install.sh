#!/bin/bash
set -e
docker build -t eve-canvas-sync:latest .
mkdir -p /opt/unetlab/html/templates/custom /opt/unetlab/html/templates/intel /opt/unetlab/html/templates/amd
cp template/eve-canvas-sync.yml /opt/unetlab/html/templates/custom/
cp template/eve-canvas-sync.yml /opt/unetlab/html/templates/intel/
cp template/eve-canvas-sync.yml /opt/unetlab/html/templates/amd/
if [ -f /opt/unetlab/html/includes/config.yml ]; then
    grep -q "eve-canvas-sync" /opt/unetlab/html/includes/config.yml || \
    printf "  - name: eve-canvas-sync\n    listname: EVE-Canvas-Sync\n" >> /opt/unetlab/html/includes/config.yml
fi
rm -f /opt/unetlab/data/.image_list_cache_docker.json
/opt/unetlab/wrappers/unl_wrapper -a fixpermissions
echo "Done! Sign out and back into EVE-NG Pro to use EVE-Canvas-Sync."
