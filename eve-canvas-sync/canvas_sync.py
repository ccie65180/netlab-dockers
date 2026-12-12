#!/usr/bin/env python3
import html
import json
import os
import re
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, urlparse
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

EVE_URL = os.getenv("EVE_URL", "https://10.0.0.101").rstrip("/")
EVE_USER = os.getenv("EVE_USER", "canvas")
EVE_PASS = os.getenv("EVE_PASS", "canvas")
LAB_PATH = os.getenv("LAB_PATH", "").lstrip("/")
POLL_SEC = int(os.getenv("POLL_INTERVAL", "20"))
PUSH_CANVAS = os.getenv("PUSH_CANVAS", "true").lower() == "true"

STATE = {"updated": "Never", "lab": LAB_PATH, "nodes": [], "error": None}
SHAPE_IDS = {}

def telnet_query(host, port, timeout=2.5):
    try:
        with socket.create_connection((host, int(port)), timeout=timeout) as s:
            s.settimeout(timeout)
            s.sendall(b"\r\n\r\n")
            time.sleep(0.3)
            banner = s.recv(4096).decode(errors="ignore")
            if "Username:" in banner or "login:" in banner:
                return None, []
            for cmd in (b"terminal length 0\r\nshow ip interface brief\r\n", b"show ipv4 interface brief\r\n", b"ip -br addr\r\n"):
                s.sendall(cmd)
                time.sleep(0.4)
            out = ""
            while True:
                try:
                    chunk = s.recv(8192).decode(errors="ignore")
                    if not chunk:
                        break
                    out += chunk
                except socket.timeout:
                    break
            return parse_console_output(out)
    except Exception:
        return None, []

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

def sync_once():
    if not LAB_PATH:
        STATE["error"] = "Set LAB_PATH env var (e.g. Lab1.unl or Folder/Lab1.unl)"
        return
    sess = requests.Session()
    sess.verify = False
    try:
        r = sess.post(f"{EVE_URL}/api/auth/login", json={"username": EVE_USER, "password": EVE_PASS, "html5": "-1"}, timeout=5)
        if r.status_code != 200:
            STATE["error"] = f"EVE-NG login failed ({r.status_code})"
            return
        enc_lab = quote(LAB_PATH, safe="/")
        nodes_resp = sess.get(f"{EVE_URL}/api/labs/{enc_lab}/nodes", timeout=5).json()
        nodes_dict = nodes_resp.get("data", {})
        eve_host = urlparse(EVE_URL).hostname or "172.17.0.1"

        def inspect_node(item):
            nid, info = item
            name = info.get("name", f"Node-{nid}")
            status = "RUNNING" if str(info.get("status")) == "2" else "STOPPED"
            url = info.get("url", "")
            host_actual, ifaces = name, []
            if status == "RUNNING" and url.startswith("telnet://"):
                t_parts = url.replace("telnet://", "").split(":")
                t_host = eve_host if t_parts[0] in ("127.0.0.1", "localhost") else t_parts[0]
                if len(t_parts) == 2:
                    detected_hn, detected_ifs = telnet_query(t_host, t_parts[1])
                    if detected_hn:
                        host_actual = detected_hn
                    ifaces = detected_ifs
            return {
                "id": nid,
                "canvas_name": name,
                "hostname": host_actual,
                "template": info.get("template", ""),
                "state": status,
                "left": int(info.get("left", 100)),
                "top": int(info.get("top", 100)),
                "interfaces": ifaces,
            }

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(inspect_node, [(k, v) for k, v in nodes_dict.items() if v.get("template") != "eve-canvas-sync"]))

        if PUSH_CANVAS:
            for node in results:
                if node["state"] != "RUNNING":
                    continue
                lines = [f"<b>{html.escape(node['hostname'])}</b>"]
                for i in node["interfaces"][:6]:
                    color = "#4ade80" if "UP" in i["status"] else "#f87171"
                    lines.append(f"<span style='color:{color}'>●</span> {html.escape(i['if'])}: {html.escape(i['ip'])}")
                if len(lines) == 1:
                    lines.append("<span style='color:#94a3b8'>No L3 IPs detected</span>")
                badge_html = f"<div style='background:rgba(15,23,42,0.88);color:#f8fafc;border:1px solid #38bdf8;border-radius:6px;padding:4px 8px;font-family:monospace;font-size:11px;line-height:1.35'>{'<br>'.join(lines)}</div>"
                payload = {"type": "text", "name": f"sync_{node['id']}", "left": node["left"] + 75, "top": node["top"], "data": badge_html}
                if node["id"] in SHAPE_IDS:
                    sess.put(f"{EVE_URL}/api/labs/{enc_lab}/textobjects/{SHAPE_IDS[node['id']]}", json=payload, timeout=5)
                else:
                    cr = sess.post(f"{EVE_URL}/api/labs/{enc_lab}/textobjects", json=payload, timeout=5).json()
                    if isinstance(cr.get("data"), dict) and "id" in cr["data"]:
                        SHAPE_IDS[node["id"]] = cr["data"]["id"]

        STATE.update({"updated": time.strftime("%Y-%m-%d %H:%M:%S"), "lab": LAB_PATH, "nodes": results, "error": None})
    except Exception as exc:
        STATE["error"] = str(exc)

def poller_loop():
    while True:
        sync_once()
        time.sleep(POLL_SEC)

class UIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/state":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(STATE, indent=2).encode())
            return
        if self.path == "/refresh":
            sync_once()
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
            return
        rows = []
        for n in STATE["nodes"]:
            badge = "#22c55e" if n["state"] == "RUNNING" else "#64748b"
            if_html = "<br>".join(
                f"<span style='color:{'#4ade80' if 'UP' in i['status'] else '#f87171'}'>[{html.escape(i['status'])}]</span> <b>{html.escape(i['if'])}</b>: {html.escape(i['ip'])}"
                for i in n["interfaces"]
            ) or "<span style='color:#64748b'>—</span>"
            rows.append(f"<tr><td>{html.escape(n['canvas_name'])}</td><td><b>{html.escape(n['hostname'])}</b></td><td>{html.escape(n['template'])}</td><td><span style='color:{badge};font-weight:bold'>{n['state']}</span></td><td>{if_html}</td></tr>")
        err_banner = f"<div style='background:#7f1d1d;padding:10px;border-radius:6px;margin-bottom:14px'>Warning: {html.escape(str(STATE['error']))}</div>" if STATE["error"] else ""
        page = f"""<!doctype html><html><head><meta charset='utf-8'><meta http-equiv='refresh' content='{POLL_SEC}'><title>EVE-Canvas-Sync</title>
<style>body{{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;padding:24px}}table{{width:100%;border-collapse:collapse;background:#1e293b;border-radius:8px;overflow:hidden}}th,td{{padding:12px 14px;text-align:left;border-bottom:1px solid #334155;vertical-align:top}}th{{background:#020617;color:#38bdf8}}.btn{{background:#0284c7;color:#fff;padding:8px 14px;border-radius:6px;text-decoration:none;font-weight:600}}</style></head>
<body><div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:16px'><div><h2 style='margin:0'>EVE-Canvas-Sync Live Topology</h2><small style='color:#94a3b8'>Lab: {html.escape(STATE['lab'] or 'Not Set')} | Updated: {STATE['updated']}</small></div><a class='btn' href='/refresh'>Sync Now</a></div>{err_banner}
<table><thead><tr><th>Canvas Node</th><th>Detected Hostname</th><th>Template</th><th>Node State</th><th>Interfaces & IP Addressing</th></tr></thead><tbody>{''.join(rows) or '<tr><td colspan=5>No nodes discovered yet.</td></tr>'}</tbody></table></body></html>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(page.encode())

    def log_message(self, format, *args):
        return

if __name__ == "__main__":
    threading.Thread(target=poller_loop, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 8080), UIHandler).serve_forever()
