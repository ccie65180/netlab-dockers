#!/usr/bin/env python3
import html
import json
import os
import re
import socket
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

LABS_ROOT = os.getenv("LABS_ROOT", "/labs")
HOST_PROC = os.getenv("HOST_PROC", "/host_proc")
def detect_eve_host():
    env_host = os.getenv("EVE_HOST", "").strip()
    if env_host:
        return env_host
    my_prefix = ""
    try:
        out = os.popen("ip -4 -o addr show eth0").read().strip()
        if out:
            my_prefix = out.split()[3].split("/")[0].rsplit(".", 1)[0] + "."
    except Exception:
        pass
    local_ips = []
    trie_path = os.path.join(HOST_PROC, "1/net/fib_trie")
    try:
        lines = open(trie_path).readlines()
        for idx, line in enumerate(lines):
            if "/32 host LOCAL" in line and idx > 0:
                ip = lines[idx - 1].strip().replace("|-- ", "")
                if not ip.startswith("127.") and ip not in local_ips:
                    local_ips.append(ip)
    except Exception:
        pass
    for ip in local_ips:
        if my_prefix and ip.startswith(my_prefix):
            return ip
    return local_ips[0] if local_ips else "127.0.0.1"

EVE_HOST = detect_eve_host()
POD_ID = int(os.getenv("POD_ID", "0"))
STATE = {"updated": "Never", "lab": "", "nodes": [], "error": None}

def list_labs():
    found = []
    if not os.path.isdir(LABS_ROOT):
        return found
    for root, _, files in os.walk(LABS_ROOT):
        for f in files:
            if f.endswith(".unl"):
                full = os.path.join(root, f)
                found.append((os.path.getmtime(full), os.path.relpath(full, LABS_ROOT)))
    found.sort(reverse=True)
    return [rel for _, rel in found]

def get_default_lab():
    env_lab = os.getenv("LAB_PATH", "").lstrip("/")
    if env_lab:
        return env_lab
    labs = list_labs()
    return labs[0] if labs else ""

def discover_live_ports():
    port_map = {}
    if not os.path.isdir(HOST_PROC):
        return port_map
    for pid in os.listdir(HOST_PROC):
        if not pid.isdigit():
            continue
        cmd_file = os.path.join(HOST_PROC, pid, "cmdline")
        try:
            raw = open(cmd_file, "rb").read().decode(errors="ignore")
            args = [a for a in raw.split("\x00") if a]
            if any("wrapper" in a for a in args) and "-C" in args and "-D" in args:
                c_port = int(args[args.index("-C") + 1])
                d_id = int(args[args.index("-D") + 1])
                t_pod = int(args[args.index("-T") + 1]) if "-T" in args else 0
                if t_pod == POD_ID:
                    port_map[d_id] = c_port
        except Exception:
            continue
    return port_map

def parse_console_output(raw):
    clean = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", raw)
    hostname = None
    for line in clean.splitlines():
        m = re.match(r"^(?:RP/\d+/RP\d+/CPU\d+:)?([A-Za-z0-9._-]+)[#>]", line.strip())
        if m and m.group(1) not in ("Switch", "Router"):
            hostname = m.group(1)
    ifaces = []
    for line in clean.splitlines():
        m_cisco = re.match(r"^([A-Za-z]+\d+(?:/\d+)*(?:\.\d+)?|Loopback\d+|lo)\s+(\d+\.\d+\.\d+\.\d+)\s+\S+\s+\S+\s+(up|down|administratively down)", line.strip(), re.I)
        if m_cisco:
            ifaces.append({"if": m_cisco.group(1), "ip": m_cisco.group(2), "status": m_cisco.group(3).upper()})
            continue
        m_linux = re.match(r"^([a-zA-Z0-9._@-]+)\s+(UP|DOWN|UNKNOWN)\s+([0-9./]+)", line.strip())
        if m_linux and m_linux.group(1) != "lo":
            ifaces.append({"if": m_linux.group(1), "ip": m_linux.group(3), "status": m_linux.group(2)})
    return hostname, ifaces

def probe_console(port, timeout=1.5):
    if not port:
        return "STOPPED", None, []
    try:
        with socket.create_connection((EVE_HOST, int(port)), timeout=timeout) as s:
            s.settimeout(timeout)
            s.sendall(b"\r\n")
            time.sleep(0.2)
            banner = s.recv(4096).decode(errors="ignore")
            clean_banner = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", banner).strip()
            last_line = clean_banner.splitlines()[-1].strip() if clean_banner else ""
            if any(k in last_line for k in ("Username:", "Password:", "login:", "(config")):
                return "RUNNING", None, []
            for cmd in (b"terminal length 0\r\nshow ip interface brief\r\n", b"show ipv4 interface brief\r\n", b"ip -4 -br addr\r\n"):
                s.sendall(cmd)
                time.sleep(0.3)
            out = ""
            while True:
                try:
                    chunk = s.recv(8192).decode(errors="ignore")
                    if not chunk:
                        break
                    out += chunk
                except socket.timeout:
                    break
            hn, ifs = parse_console_output(out)
            return "RUNNING", hn, ifs
    except Exception:
        return "STOPPED", None, []

def sync_lab(lab_rel):
    if not lab_rel:
        STATE.update({"error": "No .unl lab found under /labs", "nodes": []})
        return
    full_path = os.path.join(LABS_ROOT, lab_rel)
    if not os.path.isfile(full_path):
        STATE.update({"error": f"Lab file not found: {lab_rel}", "nodes": []})
        return
    try:
        live_ports = discover_live_ports()
        tree = ET.parse(full_path)
        raw_nodes = []
        for n in tree.getroot().findall(".//topology/nodes/node"):
            tpl = n.attrib.get("template", "")
            if tpl == "eve-canvas-sync":
                continue
            nid = int(n.attrib.get("id", "0"))
            cport = live_ports.get(nid, 0)
            raw_nodes.append({"id": nid, "canvas_name": n.attrib.get("name", f"Node-{nid}"), "template": tpl, "port": cport})
        def check_one(item):
            st, hn, ifs = probe_console(item["port"])
            return {"id": item["id"], "canvas_name": item["canvas_name"], "hostname": hn or item["canvas_name"], "template": item["template"], "port": item["port"] or "—", "state": st, "interfaces": ifs}
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(check_one, raw_nodes))
        results.sort(key=lambda x: x["id"])
        STATE.update({"updated": time.strftime("%Y-%m-%d %H:%M:%S"), "lab": lab_rel, "nodes": results, "error": None})
    except Exception as exc:
        STATE["error"] = str(exc)

def tag(name, text="", attrs=""):
    a = f" {attrs}" if attrs else ""
    return f"<{name}{a}>{text}</{name}>"

class UIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        selected = qs.get("lab", [STATE["lab"] or get_default_lab()])[0]
        if parsed.path == "/api/state":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(STATE, indent=2).encode())
            return
        sync_lab(selected)
        opts = "".join(tag("option", html.escape(l), f"value='{html.escape(l)}' {'selected' if l == selected else ''}") for l in list_labs())
        rows = []
        for n in STATE["nodes"]:
            bc = "#22c55e" if n["state"] == "RUNNING" else "#64748b"
            ifs = "<br>".join(tag("span", "[" + html.escape(i["status"]) + "]", "style=color:" + ("#4ade80" if "UP" in i["status"] else "#f87171")) + " " + tag("b", html.escape(i["if"])) + ": " + html.escape(i["ip"]) for i in n["interfaces"]) or "—"
            rows.append(tag("tr", tag("td", html.escape(n["canvas_name"])) + tag("td", tag("b", html.escape(n["hostname"]))) + tag("td", html.escape(n["template"])) + tag("td", str(n["port"])) + tag("td", tag("span", n["state"], f"style='color:{bc};font-weight:bold'")) + tag("td", ifs)))
        css = "body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;padding:24px}table{width:100%;border-collapse:collapse;background:#1e293b;border-radius:8px;overflow:hidden}th,td{padding:11px 14px;text-align:left;border-bottom:1px solid #334155;vertical-align:top}th{background:#020617;color:#38bdf8}.btn{background:#0284c7;color:#fff;padding:8px 13px;border-radius:6px;text-decoration:none;font-weight:600;margin-left:6px}select{padding:7px;border-radius:6px;background:#1e293b;color:#fff;border:1px solid #475569}"
        ql = quote(selected)
        hdr = tag("div", tag("div", tag("h2", "EVE-Canvas-Sync (Read-Only Zero-API)", "style='margin:0'") + tag("small", f"Updated: {STATE['updated']} | Host: {html.escape(EVE_HOST)}", "style='color:#94a3b8'")) + tag("div", tag("select", opts, "onchange=\"location='/?lab='+encodeURIComponent(this.value)\"") + tag("a", "Sync Now", f"class='btn' href='/?lab={ql}'")), "style='display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;flex-wrap:wrap;gap:10px'")
        msg = tag("div", html.escape(str(STATE["error"])), "style='background:#7f1d1d;padding:10px;border-radius:6px;margin-bottom:12px'") if STATE["error"] else ""
        thead = tag("thead", tag("tr", tag("th", "Canvas Node") + tag("th", "Hostname") + tag("th", "Template") + tag("th", "Console") + tag("th", "State") + tag("th", "Interfaces & IP Addressing")))
        tbody = tag("tbody", "".join(rows) or tag("tr", tag("td", "No nodes found in selected .unl file.", "colspan='6'")))
        page = "<!doctype html>" + tag("html", tag("head", "<meta charset='utf-8'>" + tag("title", "EVE-Canvas-Sync") + tag("style", css)) + tag("body", hdr + msg + tag("table", thead + tbody)))
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(page.encode())

    def log_message(self, format, *args):
        return

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), UIHandler).serve_forever()
