# NetEng-WAN-Emulator for EVE-NG Pro

Inline transparent L2/MPLS WAN and chaos impairment bridge (`1 vCPU`, `512 MB RAM`, `5 Ethernets`) with `group_fwd_mask 65535` pass-through for LLDP, LACP, CDP, STP, IS-IS, and MPLS.

## Port Mapping
- `eth0` <-> `eth1`: Transparent Wire 0 (`br0`: Forward = `eth0->eth1`, Reverse = `eth1->eth0`)
- `eth2` <-> `eth3`: Transparent Wire 1 (`br1`: Forward = `eth2->eth3`, Reverse = `eth3->eth2`)
- `eth4`: Out-of-Band Management Interface for REST API (`TCP/8080`)

## CLI Usage (`wan-chaos`)
```bash
wan-chaos status
wan-chaos apply br0 satellite
wan-chaos asym br0 --fwd "delay 5ms" --rev "delay 120ms 20ms loss 3%"
wan-chaos asym br0 --fwd metro --rev brownout
wan-chaos blackhole br0 5 --dir fwd
wan-chaos flap br0 2 5
wan-chaos apply br0 clean
```

## REST API Usage (`http://<ETH4_IP>:8080`)
```bash
curl http://<ETH4_IP>:8080/status
curl -X POST http://<ETH4_IP>:8080/apply -d '{"bridge":"br0","profile":"brownout"}'
curl -X POST http://<ETH4_IP>:8080/asymmetric -d '{"bridge":"br0","fwd":"delay 5ms","rev":"delay 120ms loss 3%"}'
curl -X POST http://<ETH4_IP>:8080/blackhole -d '{"bridge":"br0","seconds":5,"direction":"fwd"}'
```
