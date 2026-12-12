#!/bin/bash
set -e
docker build -t scapy-traffic-gen:latest .
mkdir -p /opt/unetlab/html/templates/custom /opt/unetlab/html/templates/intel /opt/unetlab/html/templates/amd
cp template/scapy-traffic-gen.yml /opt/unetlab/html/templates/custom/
cp template/scapy-traffic-gen.yml /opt/unetlab/html/templates/intel/
cp template/scapy-traffic-gen.yml /opt/unetlab/html/templates/amd/
if [ -f /opt/unetlab/html/includes/config.yml ]; then
    grep -q "scapy-traffic-gen" /opt/unetlab/html/includes/config.yml || \
    printf "  - name: scapy-traffic-gen\n    listname: Scapy-Traffic-Gen\n" >> /opt/unetlab/html/includes/config.yml
fi
rm -f /opt/unetlab/data/.image_list_cache_docker.json
/opt/unetlab/wrappers/unl_wrapper -a fixpermissions
echo "Done! Sign out and back into EVE-NG Pro to use Scapy-Traffic-Gen."
