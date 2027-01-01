# pvpn

A fast, lightweight **Proton VPN client for Windows, macOS and Linux** — straight from the terminal. Written in pure Python (or a single standalone binary).

Guest mode uses the same credentialless flow as the official Android app's "Continue as guest" — the VPN connects with **no account, no email, no Proton app**. It picks the best free server automatically, or you choose a country.

Unlike the official Proton VPN apps, pvpn:
- **Needs no account at all** — free tier, zero credentials, zero signup
- **Needs no Proton software** — only the free WireGuard client; the standalone exe needs nothing else
- **Installs itself to your PATH** — download the exe, run it once, `pvpn` works in any terminal
- **Elevates itself on Windows** — `pvpn connect` shows the UAC prompt automatically, no admin terminal needed
- **Is tiny and dependency-free** — pure Python standard library, ~20 KB wheel / single ~8 MB exe

## Demo

```console
$ pvpn servers --country NL | head -5
NAME             CC  LOAD   SCORE   IP               CITY
----------------------------------------------------------------------
NL-FREE#162      NL     77%  3.98    185.107.56.130   Amsterdam
NL-FREE#209      NL     74%  4.99    185.184.195.132  Amsterdam
NL-FREE#137      NL     76%  4.99    169.150.218.75   Amsterdam

$ pvpn connect NL
selected NL-FREE#162 (NL) load=77% score=3.98 endpoint=185.107.56.130:51820
tunnel 'guest-nl' is up. Disconnect with: pvpn disconnect

$ pvpn status
connected (wireguard tunnel 'guest-nl')
public IP: 185.107.56.130
```

## Features

- **No account required** — credentialless guest session (same flow as the Android app's "Continue as guest")
- **Free-tier server list with live load/score** — best server picked for you, or filter by country/name
- **WireGuard** — fast, modern protocol; config generated locally from Proton's API
- **Cross-platform** — Windows (x64 + ARM64), Linux, macOS; standalone binaries or pip
- **Self-installing binaries** — the release exe installs `pvpn` to your user PATH when run
- **Automatic UAC elevation on Windows** — `pvpn connect` prompts for Administrator itself
- **Session caching** — guest session stored in `~/.pvpn/guest.json`, re-enrolled automatically on expiry
- **Optional account mode** — OpenVPN with a free Proton account (`pvpn connect NL --account`)
- **Scriptable** — `pvpn servers --json`, `--dry-run`, clean exit codes; easy to wrap in scripts/cron

## Requirements

**Required:**

- Windows, macOS or Linux (x86_64 / ARM64)
- The **WireGuard client** (NOT the Proton app): https://www.wireguard.com/install on Windows, `wireguard-tools` (`wg-quick`) on Linux/macOS
- Standalone binary: nothing else. pip install: Python 3.8+

**NOT required** (unlike the official Proton VPN apps):

- **A Proton account** — guest mode needs no login at all
- **The Proton VPN app or any Proton software**
- **Administrator terminal** — on Windows, pvpn relaunches itself via UAC; on Linux/macOS it wraps `wg-quick` with `sudo`
- **Python** — if you use the standalone binary from Releases

## Install

### Standalone binary (recommended)

Download the asset for your platform from **[Releases](https://github.com/ShadyF4RR/pvpn/releases)** and run it once — it installs itself to your user PATH:

```powershell
# Windows
.\pvpn-windows-x86_64.exe        # or pvpn-windows-arm64.exe on ARM64
```

```bash
# Linux / macOS
chmod +x pvpn-linux-x86_64 && ./pvpn-linux-x86_64    # or pvpn-macos-arm64
```

Then open a **new** terminal:

```console
$ pvpn --version
pvpn 1.0.3
$ pvpn servers
```

| File | Platform |
|---|---|
| `pvpn-windows-x86_64.exe` | Windows x64 |
| `pvpn-windows-arm64.exe` | Windows ARM64 |
| `pvpn-linux-x86_64` | Linux x86_64 |
| `pvpn-macos-arm64` | macOS Apple Silicon |

`pvpn install` / `pvpn uninstall` manage the PATH entry explicitly.

### pip / pipx (any OS with Python 3.8+)

```bash
pipx install pvpn        # or: pip install --user pvpn
```

### Build from source

```bash
git clone https://github.com/ShadyF4RR/pvpn.git && cd pvpn
./install.sh             # or install.bat on Windows
pvpn --version
```

## Usage

Running `pvpn` with no arguments opens the **interactive terminal UI** (tabs, like pVPN):

```console
$ pvpn
 pvpn  1 Status  2 Servers  3 Settings  4 Session
--------------------------------------------------
Status:   Not connected
          press 2, pick a server, Enter to connect
...
1-4 tabs | up/down select | Enter connect/toggle | d disconnect | / filter | r refresh | q quit
```

### Keybindings

| Key | Action |
|-----|--------|
| `1` | Status tab |
| `2` | Servers tab |
| `3` | Settings tab |
| `4` | Session tab (guest session info, re-enroll/logout) |
| `up`/`down` | Select server / setting |
| `Enter` | Connect to selected server / toggle setting |
| `d` | Disconnect |
| `/` | Filter servers |
| `r` | Refresh server list / re-enroll session |
| `q` / `Ctrl+C` | Quit |

### CLI (scriptable)

```bash
pvpn servers                          # live free-server list, best first
pvpn servers --country NL            # filter by country
pvpn connect                          # best free server right now
pvpn connect NL                       # best server in the Netherlands
pvpn connect "NL-FREE#90"             # exact server (quote it: '#' is a comment in shells)
pvpn connect --random                 # random free server
pvpn connect --dry-run NL             # write the WireGuard config, don't connect
pvpn status                           # tunnel state + current public IP
pvpn disconnect
pvpn whereami                         # current public IP
pvpn guest login / logout             # manage the stored guest session
pvpn setup                            # print setup help
```

### Command reference

| Command | Action |
|---|---|
| `servers [query] [--country CC] [--json] [--limit N]` | List free servers (live load/score) |
| `connect [SERVER] [--country CC] [--random] [--dry-run]` | Connect via WireGuard |
| `connect ... --account` | OpenVPN mode with a free Proton account |
| `status` / `disconnect` | Tunnel state / stop |
| `whereami` | Current public IP |
| `guest login / logout` | Enroll / delete the guest session |
| `install` / `uninstall` | Add/remove `pvpn` from your user PATH |
| `setup` | Print setup instructions |

## How it works

1. `POST /auth/v4/sessions` with an Android device-challenge payload → anonymous token
2. `POST /auth/v4/credentialless` → guest token with the `vpn` scope (the Android app's "Continue as guest")
3. `GET /vpn/v1/logicals` → free (Tier 0) servers with live load/score, WireGuard public keys, entry IPs
4. `POST /vpn/v1/certificate` → WireGuard session certificate for a locally generated Ed25519 key (pure Python, RFC 8032); its X25519 form is the tunnel private key
5. A wg-quick config (fixed tunnel addresses `10.2.0.2/32`, DNS `10.2.0.1`) is written to `~/.pvpn/run/` and brought up via `wireguard.exe` / `wg-quick`

## Config

State lives in `~/.pvpn/` (override with `PVPN_HOME`):

- `guest.json` — cached guest session (uid, tokens, device key), chmod 600
- `run/` — generated WireGuard configs, tunnel state, logs
- `configs/` — imported `.ovpn` files (account mode)
- `auth.txt` — OpenVPN credentials (account mode; or use `PROTON_OPENVPN_USER` / `PROTON_OPENVPN_PASS`)

## Troubleshooting

- **Windows: UAC/elevation errors** → run `pvpn --version`; if it's not the latest release, remove old installs (`pip uninstall pvpn`, `pvpn uninstall`) and reinstall. The installer puts its folder first in your user PATH.
- **"no WireGuard client found"** → install WireGuard (link above); pvpn prints the exact command for your OS.
- **Empty server list / API errors** → Proton rotates accepted app versions; bump `APP_VERSION` in [pvpn/guest.py](pvpn/guest.py), then `pvpn guest logout` and retry.
- **New terminal doesn't find `pvpn`** → PATH changes apply to new terminals only.

## Development

```bash
git clone https://github.com/ShadyF4RR/pvpn.git && cd pvpn
python pvpn.py servers               # run from source, no install needed
python -m build                       # wheel + sdist into dist/
pyinstaller --onefile --name pvpn.exe run_pvpn.py   # standalone exe
```

Releases are automated: pushing a `v*` tag runs [.github/workflows/release.yml](.github/workflows/release.yml), which builds binaries for all four platforms and attaches them to the GitHub Release.

## License

MIT — see [LICENSE](LICENSE). Not affiliated with Proton AG; uses the same public API flow as their open-source Android app.
