#!/bin/bash
set -e
docker build -t neteng-aaa:latest .
mkdir -p /opt/unetlab/html/templates/custom /opt/unetlab/html/templates/intel /opt/unetlab/html/templates/amd
cp template/neteng-aaa.yml /opt/unetlab/html/templates/custom/
cp template/neteng-aaa.yml /opt/unetlab/html/templates/intel/
cp template/neteng-aaa.yml /opt/unetlab/html/templates/amd/
if [ -f /opt/unetlab/html/includes/config.yml ]; then
    grep -q "neteng-aaa" /opt/unetlab/html/includes/config.yml || \
    printf "  - name: neteng-aaa\n    listname: NetEng-AAA\n" >> /opt/unetlab/html/includes/config.yml
fi
rm -f /opt/unetlab/data/.image_list_cache_docker.json
/opt/unetlab/wrappers/unl_wrapper -a fixpermissions
echo "Done! Sign out and back into EVE-NG Pro to use NetEng-AAA."
