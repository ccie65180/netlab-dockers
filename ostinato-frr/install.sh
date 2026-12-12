#!/bin/bash
set -e
docker build -t ostinato-frr:latest .
mkdir -p /opt/unetlab/html/templates/custom /opt/unetlab/html/templates/intel /opt/unetlab/html/templates/amd
cp template/ostinato-frr.yml /opt/unetlab/html/templates/custom/
cp template/ostinato-frr.yml /opt/unetlab/html/templates/intel/
cp template/ostinato-frr.yml /opt/unetlab/html/templates/amd/
if [ -f /opt/unetlab/html/includes/config.yml ]; then
    grep -q "ostinato-frr" /opt/unetlab/html/includes/config.yml || \
    printf "  - name: ostinato-frr\n    listname: Ostinato-FRR\n" >> /opt/unetlab/html/includes/config.yml
fi
rm -f /opt/unetlab/data/.image_list_cache_docker.json
/opt/unetlab/wrappers/unl_wrapper -a fixpermissions
echo "Done! Sign out and back into EVE-NG Pro to use Ostinato-FRR."
