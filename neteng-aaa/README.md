# NetEng-AAA (TACACS+ & FreeRADIUS) for EVE-NG Pro

Pre-configured dual-protocol AAA server (`1 vCPU`, `512 MB RAM`, `2 Ethernets`) for testing router/switch authentication, RBAC command authorization, and accounting in EVE-NG Pro labs.

## Default Lab Credentials & Keys
- **TACACS+ (`TCP/49`):** Shared Key = `lab-tacacs-key` (`/etc/tacacs+/tac_plus.conf`)
- **RADIUS (`UDP/1812, 1813`):** Shared Secret = `lab-radius-key` (accepts any `0.0.0.0/0` lab client)
- **Full Privilege User (`priv-lvl 15`):** `admin` / `admin123`
- **Read-Only Operator (`priv-lvl 1`, `show`/`ping`/`traceroute` only):** `operator` / `oper123`

## Quick Verification Inside Container
```bash
radtest admin admin123 127.0.0.1 0 lab-radius-key
tail -f /var/log/tac_plus.acct
```

## Installation on EVE-NG Pro
1. Run:
   ```bash
   cd neteng-aaa
   ./install.sh
   ```
2. Sign out and back into the EVE-NG Pro Web UI, then add **NetEng-AAA**.
