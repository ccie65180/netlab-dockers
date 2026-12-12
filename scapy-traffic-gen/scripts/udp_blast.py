#!/usr/bin/env python3
import argparse
from scapy.all import Ether, IP, UDP, Raw, sendpfast, sendp

parser = argparse.ArgumentParser(description="High-rate or paced UDP traffic generator")
parser.add_argument("-i", "--iface", default="eth1", help="Egress interface")
parser.add_argument("-s", "--src-ip", required=True, help="Source IP")
parser.add_argument("-d", "--dst-ip", required=True, help="Destination IP")
parser.add_argument("--sport", type=int, default=12345, help="Source UDP port")
parser.add_argument("--dport", type=int, default=5001, help="Destination UDP port")
parser.add_argument("-c", "--count", type=int, default=100, help="Packet count")
parser.add_argument("--pps", type=int, default=10, help="Packets per second")
parser.add_argument("--size", type=int, default=512, help="Payload bytes")
parser.add_argument("--dscp", type=int, default=0, help="DSCP value (0-63)")
args = parser.parse_args()

pkt = Ether() / IP(src=args.src_ip, dst=args.dst_ip, tos=(args.dscp << 2)) / UDP(sport=args.sport, dport=args.dport) / Raw(b"X" * args.size)
print(f"Sending {args.count} UDP packets on {args.iface} ({args.src_ip} -> {args.dst_ip}, DSCP={args.dscp}) at {args.pps} pps...")
sendp(pkt, iface=args.iface, count=args.count, inter=1.0 / args.pps, verbose=False)
print("Done.")
