#!/usr/bin/env python3
import argparse
from scapy.all import Ether, Dot1Q, IP, ICMP, sendp

parser = argparse.ArgumentParser(description="802.1Q / QinQ tagged packet crafter")
parser.add_argument("-i", "--iface", default="eth1", help="Egress interface")
parser.add_argument("--outer-vlan", type=int, required=True, help="Outer S-VLAN ID")
parser.add_argument("--inner-vlan", type=int, default=0, help="Optional Inner C-VLAN ID")
parser.add_argument("-s", "--src-ip", required=True, help="Source IP")
parser.add_argument("-d", "--dst-ip", required=True, help="Destination IP")
parser.add_argument("-c", "--count", type=int, default=5, help="Packet count")
args = parser.parse_args()

frame = Ether() / Dot1Q(vlan=args.outer_vlan)
if args.inner_vlan > 0:
    frame = frame / Dot1Q(vlan=args.inner_vlan)
pkt = frame / IP(src=args.src_ip, dst=args.dst_ip) / ICMP()

print(f"Sending {args.count} tagged frames on {args.iface} (Outer={args.outer_vlan}, Inner={args.inner_vlan})...")
sendp(pkt, iface=args.iface, count=args.count, inter=0.2, verbose=False)
print("Done.")
