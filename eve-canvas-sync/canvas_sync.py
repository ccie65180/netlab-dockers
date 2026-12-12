#!/usr/bin/env python3
import fcntl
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
EVE_HOST = os.getenv("EVE_HOST", "10.0.0.101")
POD_ID = int(os.getenv("POD_ID", "0"))
STATE = {"updated": "Never", "lab": "", "nodes": [], "error": None, "notice": None}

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

def probe_console(port, timeout=1.8):
    try:
        with socket.create_connection((EVE_HOST, int(port)), timeout=timeout) as s:
            s.settimeout(timeout)
            s.sendall(b"\r\n")
            time.sleep(0.25)
            banner = s.recv(4096).decode(errors="ignore")
            clean_banner = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", banner).strip()
            last_line = clean_banner.splitlines()[-1].strip() if clean_banner else ""
            if any(k in last_line for k in ("Username:", "Password:", "login:", "(config")):
                return "RUNNING", None, []
            for cmd in (b"terminal length 0\r\nshow ip interface brief\r\n", b"show ipv4 interface brief\r\n", b"ip -4 -br addr\r\n"):
                s.sendall(cmd)
                time.sleep(0.35)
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
        tree = ET.parse(full_path)
        raw_nodes = []
        for n in tree.getroot().findall(".//topology/nodes/node"):
            tpl = n.attrib.get("template", "")
            if tpl == "eve-canvas-sync":
                continue
            nid = int(n.attrib.get("id", "0"))
            cport = int(n.attrib.get("console_port", str(32768 + (128 * POD_ID) + nid)))
            raw_nodes.append({"id": nid, "canvas_name": n.attrib.get("name", f"Node-{nid}"), "template": tpl, "left": int(n.attrib.get("left", "100")), "top": int(n.attrib.get("top", "100")), "port": cport})
        def check_one(item):
            st, hn, ifs = probe_console(item["port"])
            return {"id": item["id"], "canvas_name": item["canvas_name"], "hostname": hn or item["canvas_name"], "template": item["template"], "port": item["port"], "state": st, "left": item["left"], "top": item["top"], "interfaces": ifs}
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(check_one, raw_nodes))
        results.sort(key=lambda x: x["id"])
        STATE.update({"updated": time.strftime("%Y-%m-%d %H:%M:%S"), "lab": lab_rel, "nodes": results, "error": None})
    except Exception as exc:
        STATE["error"] = str(exc)

def tag(name, text="", attrs=""):
    a = f" {attrs}" if attrs else ""
    return f"<{name}{a}>{text}</{name}>"

def update_canvas_xml(lab_rel, clear_only=False):
    full_path = os.path.join(LABS_ROOT, lab_rel)
    if not os.path.isfile(full_path):
        STATE["error"] = f"Lab file not found: {lab_rel}"
        return
    with open(full_path, "r+", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        tree = ET.parse(fh)
        root = tree.getroot()
        objects = root.find(".//topology/objects")
        if objects is None:
            objects = ET.SubElement(root.find(".//topology"), "objects")
        for existing in list(objects.findall("text")):
            if existing.attrib.get("name", "").startswith("sync_"):
                objects.remove(existing)
        max_id = max([int(t.attrib.get("id", "0")) for t in objects.findall("text")] +)
        if not clear_only:
            for node in STATE["nodes"]:
                if node["state"] != "RUNNING":
                    continue
                max_id += 1
                lines = [tag("b", html.escape(node["hostname"]))]
                for i in node["interfaces"][:6]:
                    c = "#4ade80" if "UP" in i["status"] else "#f87171"
                    lines.append(f"{tag('span', '●', f'style=\"color:{c}\"')} {html.escape(i['if'])}: {html.escape(i['ip'])}")
                if len(lines) == 1:
                    lines.append(tag("span", "No L3 IPs", "style='color:#94a3b8'"))
                box = tag("div", "<br>".join(lines), "style='background:rgba(15,23,42,0.9);color:#f8fafc;border:1px solid #38bdf8;border-radius:6px;padding:4px 8px;font-family:monospace;font-size:11px;line-height:1.35'")
                txt = ET.SubElement(objects, "text", {"id": str(max_id), "name": f"sync_{node['id']}", "type": "text", "left": str(node["left"] + 75), "top": str(node["top"])})
                ET.SubElement(txt, "data").text = box
        tmp_path = full_path + ".tmp"
        tree.write(tmp_path, encoding="utf-8", xml_declaration=True)
        os.replace(tmp_path, full_path)
        fcntl.flock(fh, fcntl.LOCK_UN)
    STATE["notice"] = "Canvas badges cleared." if clear_only else "Canvas badges written! Refresh your EVE-NG canvas tab."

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
        if parsed.path == "/push":
            sync_lab(selected)
            update_canvas_xml(selected, clear_only=False)
            self.send_response(302)
            self.send_header("Location", f"/?lab={quote(selected)}")
            self.end_headers()
            return
        if parsed.path == "/clear":
            update_canvas_xml(selected, clear_only=True)
            self.send_response(302)
            self.send_header("Location", f"/?lab={quote(selected)}")
            self.end_headers()
            return
        if parsed.path == "/sync":
            STATE["notice"] = None
        sync_lab(selected)
        opts = "".join(tag("option", html.escape(l), f"value='{html.escape(l)}' {'selected' if l == selected else ''}") for l in list_labs())
        rows = []
        for n in STATE["nodes"]:
            bc = "#22c55e" if n["state"] == "RUNNING" else "#64748b"
            ifs = "<br>".join(f"{tag('span', '[' + html.escape(i['status']) + ']', f'style=\"color:{\"#4ade80\" if \"UP\" in i[\"status\"] else \"#f87171\"}\"')} {tag('b', html.escape(i['if']))}: {html.escape(i['ip'])}" for i in n["interfaces"]) or "—"
            rows.append(tag("tr", tag("td", html.escape(n["canvas_name"])) + tag("td", tag("b", html.escape(n["hostname"]))) + tag("td", html.escape(n["template"])) + tag("td", str(n["port"])) + tag("td", tag("span", n["state"], f"style='color:{bc};font-weight:bold'")) + tag("td", ifs)))
        css = "body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;padding:24px}table{width:100%;border-collapse:collapse;background:#1e293b;border-radius:8px;overflow:hidden}th,td{padding:11px 14px;text-align:left;border-bottom:1px solid #334155;vertical-align:top}th{background:#020617;color:#38bdf8}.btn{background:#0284c7;color:#fff;padding:8px 13px;border-radius:6px;text-decoration:none;font-weight:600;margin-left:6px}.b2{background:#0f766e}.b3{background:#475569}select{padding:7px;border-radius:6px;background:#1e293b;color:#fff;border:1px solid #475569}"
        ql = quote(selected)
        hdr = tag("div", tag("div", tag("h2", "EVE-Canvas-Sync (Zero-API)", "style='margin:0'") + tag("small", f"Updated: {STATE['updated']} | Host: {html.escape(EVE_HOST)}", "style='color:#94a3b8'")) + tag("div", tag("select", opts, "onchange=\"location='/?lab='+encodeURIComponent(this.value)\"") + tag("a", "Sync Now", f"class='btn' href='/sync?lab={ql}'") + tag("a", "Push to Canvas", f"class='btn b2' href='/push?lab={ql}'") + tag("a", "Clear Canvas", f"class='btn b3' href='/clear?lab={ql}'")), "style='display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;flex-wrap:wrap;gap:10px'")
        msg = (tag("div", html.escape(str(STATE["error"])), "style='background:#7f1d1d;padding:10px;border-radius:6px;margin-bottom:12px'") if STATE["error"] else "") + (tag("div", html.escape(str(STATE["notice"])), "style='background:#065f46;padding:10px;border-radius:6px;margin-bottom:12px'") if STATE["notice"] else "")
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
