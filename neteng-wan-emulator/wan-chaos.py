#!/usr/bin/env python3
import argparse
import json
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BRIDGES = {
    "br0": ("eth0", "eth1"),
    "br1": ("eth2", "eth3"),
}

PROFILES = {
    "clean": "clear",
    "metro": "delay 5ms 1ms loss 0.01%",
    "wan-normal": "delay 40ms 5ms loss 0.1%",
    "satellite": "delay 600ms 30ms loss 0.5%",
    "brownout": "delay 150ms 50ms distribution normal loss 8% reorder 2% 50%",
    "congested": "delay 80ms 40ms loss 3% rate 10mbit",
    "blackhole": "loss 100%",
}

def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

def init_bridges():
    for br, (p1, p2) in BRIDGES.items():
        if run(f"ip link show {p1}").returncode == 0 and run(f"ip link show {p2}").returncode == 0:
            run(f"ip link add name {br} type bridge group_fwd_mask 65535 2>/dev/null || true")
            run(f"echo 65535 > /sys/class/net/{br}/bridge/group_fwd_mask 2>/dev/null || true")
            for p in (p1, p2):
                run(f"ip addr flush dev {p}")
                run(f"ip link set {p} master {br}")
                run(f"ip link set {p} up")
            run(f"ip link set {br} up")

def apply_profile(br, profile, custom_tc=None):
    if br not in BRIDGES:
        return {"error": f"Unknown bridge {br}. Valid: {list(BRIDGES.keys())}"}
    p1, p2 = BRIDGES[br]
    spec = custom_tc if custom_tc else PROFILES.get(profile)
    if not spec:
        return {"error": f"Unknown profile {profile}. Valid: {list(PROFILES.keys())}"}
    for p in (p1, p2):
        run(f"tc qdisc del dev {p} root 2>/dev/null || true")
        if spec != "clear":
            res = run(f"tc qdisc replace dev {p} root netem {spec}")
            if res.returncode != 0:
                return {"error": res.stderr.strip()}
    return {"status": "ok", "bridge": br, "profile": profile or "custom", "tc": spec}

def blackhole_timer(br, seconds):
    apply_profile(br, "blackhole")
    def restore():
        time.sleep(seconds)
        apply_profile(br, "clean")
    threading.Thread(target=restore, daemon=True).start()
    return {"status": "ok", "bridge": br, "action": "blackhole", "duration_sec": seconds}

def flap_worker(br, interval, count):
    p1, p2 = BRIDGES[br]
    def run_flap():
        for _ in range(count):
            run(f"ip link set {p1} down; ip link set {p2} down")
            time.sleep(interval)
            run(f"ip link set {p1} up; ip link set {p2} up")
            time.sleep(interval)
    threading.Thread(target=run_flap, daemon=True).start()
    return {"status": "ok", "bridge": br, "action": "flap", "interval_sec": interval, "cycles": count}

def get_status():
    out = {}
    for br, (p1, p2) in BRIDGES.items():
        q1 = run(f"tc qdisc show dev {p1}").stdout.strip()
        q2 = run(f"tc qdisc show dev {p2}").stdout.strip()
        out[br] = {"ports": [p1, p2], "qdisc": {p1: q1, p2: q2}}
    return out

class ChaosHandler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload, indent=2).encode())

    def do_GET(self):
        if self.path == "/status":
            self._send(200, get_status())
        elif self.path == "/profiles":
            self._send(200, PROFILES)
        else:
            self._send(404, {"error": "Endpoints: GET /status, GET /profiles, POST /apply, POST /blackhole, POST /flap"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or "{}")
        br = body.get("bridge", "br0")
        if self.path == "/apply":
            res = apply_profile(br, body.get("profile", "clean"), body.get("tc"))
            self._send(200 if "status" in res else 400, res)
        elif self.path == "/blackhole":
            res = blackhole_timer(br, float(body.get("seconds", 5)))
            self._send(200, res)
        elif self.path == "/flap":
            res = flap_worker(br, float(body.get("interval", 2)), int(body.get("cycles", 5)))
            self._send(200, res)
        else:
            self._send(404, {"error": "Unknown POST endpoint"})

    def log_message(self, format, *args):
        return

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="WAN & Chaos Emulator CLI + HTTP API")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("init")
    sub.add_parser("status")
    p_app = sub.add_parser("apply")
    p_app.add_argument("bridge", choices=["br0", "br1"])
    p_app.add_argument("profile")
    p_tc = sub.add_parser("tc")
    p_tc.add_argument("bridge", choices=["br0", "br1"])
    p_tc.add_argument("spec")
    p_bh = sub.add_parser("blackhole")
    p_bh.add_argument("bridge", choices=["br0", "br1"])
    p_bh.add_argument("seconds", type=float)
    p_fl = sub.add_parser("flap")
    p_fl.add_argument("bridge", choices=["br0", "br1"])
    p_fl.add_argument("interval", type=float)
    p_fl.add_argument("cycles", type=int)
    p_srv = sub.add_parser("serve")
    p_srv.add_argument("--port", type=int, default=8080)

    args = parser.parse_args()
    if args.cmd == "init":
        init_bridges()
        print("Transparent L2 bridges initialized (br0: eth0<->eth1, br1: eth2<->eth3)")
    elif args.cmd == "status":
        print(json.dumps(get_status(), indent=2))
    elif args.cmd == "apply":
        print(json.dumps(apply_profile(args.bridge, args.profile), indent=2))
    elif args.cmd == "tc":
        print(json.dumps(apply_profile(args.bridge, None, args.spec), indent=2))
    elif args.cmd == "blackhole":
        blackhole_timer(args.bridge, args.seconds)
        print(f"Blackhole active on {args.bridge} for {args.seconds}s...")
        time.sleep(args.seconds + 0.2)
        print("Link restored.")
    elif args.cmd == "flap":
        print(json.dumps(flap_worker(args.bridge, args.interval, args.cycles), indent=2))
        time.sleep(args.interval * args.cycles * 2 + 0.5)
    elif args.cmd == "serve":
        init_bridges()
        server = ThreadingHTTPServer(("0.0.0.0", args.port), ChaosHandler)
        print(f"WAN-Chaos HTTP API listening on 0.0.0.0:{args.port}")
        server.serve_forever()
    else:
        parser.print_help()
