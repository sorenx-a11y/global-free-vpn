"""Locating and launching the system OpenVPN / WireGuard clients."""

import os
import shutil
import subprocess
import sys

from . import store

_WINDOWS_OPENVPN_PATHS = [
    r"C:\Program Files\OpenVPN\bin\openvpn.exe",
    r"C:\Program Files (x86)\OpenVPN\bin\openvpn.exe",
    os.path.expandvars(r"%ProgramFiles%\OpenVPN\bin\openvpn.exe"),
    os.path.expandvars(r"%ProgramFiles(x86)%\OpenVPN\bin\openvpn.exe"),
]

_WINDOWS_WG_PATHS = [
    r"C:\Program Files\WireGuard\wireguard.exe",
    os.path.expandvars(r"%ProgramFiles%\WireGuard\wireguard.exe"),
]


def find_binary(name, extra_paths=()):
    found = shutil.which(name)
    if found:
        return found
    for p in extra_paths:
        if p and os.path.isfile(p):
            return p
    return None


def find_openvpn():
    return find_binary("openvpn", _WINDOWS_OPENVPN_PATHS if os.name == "nt" else ())


def find_wg_quick():
    if os.name == "nt":
        wg = find_binary("wireguard", _WINDOWS_WG_PATHS)
        return ("wireguard", wg) if wg else (None, None)
    p = find_binary("wg-quick")
    return ("wg-quick", p) if p else (None, None)


def launch_openvpn(config_path, auth_path):
    """Start openvpn in the foreground of this terminal; returns the Popen."""
    binary = find_openvpn()
    if not binary:
        raise FileNotFoundError(
            "openvpn binary not found.\n" + store.platform_hint()
        )
    store.ensure_dirs()
    log = open(store.log_file(), "ab", buffering=0)
    proc = subprocess.Popen(
        [binary, "--config", config_path, "--auth-user-pass", auth_path],
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    store.write_pid(proc.pid)
    return proc


def wg_state_file():
    return os.path.join(store.run_dir(), "wg.state")


def _save_wg_state(state):
    store.ensure_dirs()
    import json

    with open(wg_state_file(), "w", encoding="utf-8") as fh:
        json.dump(state, fh)


def _load_wg_state():
    import json

    try:
        with open(wg_state_file(), "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def is_admin():
    if os.name != "nt":
        try:
            return os.geteuid() == 0
        except AttributeError:
            return False
    import ctypes

    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_elevated():
    """Re-run the current command in an elevated process (Windows UAC prompt).

    Returns True if the elevated process was started. Works both for the
    PyInstaller exe and for pip console-script shims (sys.argv[0] is the exe).
    """
    import ctypes

    argv0 = sys.argv[0] or ""
    exe = argv0 if (argv0.lower().endswith(".exe") and os.path.isfile(argv0)) else sys.executable
    params = " ".join('"%s"' % a for a in sys.argv[1:])
    ret = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)
    if ret <= 32:
        raise PermissionError(
            "could not start the elevated process (ShellExecuteW error %d) for %s" % (ret, exe)
        )
    return True


def wg_up(conf_path, info=None):
    """Bring up a WireGuard tunnel. Returns a state dict for wg_down/status."""
    import time
    kind, binary = find_wg_quick()
    if not binary:
        raise FileNotFoundError(
            "neither wg-quick nor wireguard.exe found.\n"
            + ("Windows: install WireGuard from https://www.wireguard.com/install "
               "(the WireGuard app, NOT the Proton app)."
               if os.name == "nt" else "Install wireguard-tools (wg-quick).")
        )
    name = os.path.splitext(os.path.basename(conf_path))[0]
    if kind == "wireguard":  # Windows: install the tunnel as a service
        if not is_admin():
            raise PermissionError(
                "installing a WireGuard tunnel service requires Administrator rights. "
                "Re-run pvpn from an Administrator terminal (right-click the terminal -> Run as administrator)."
            )
        proc = subprocess.run(
            [binary, "/installtunnelservice", conf_path],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(
                "wireguard.exe /installtunnelservice failed (exit %d): %s"
                % (proc.returncode, detail or "no output")
            )
        state = {"mode": "service", "name": name, "conf": conf_path, "binary": binary}
    else:
        cmd = ["wg-quick", "up", conf_path]
        if not is_admin():
            cmd = ["sudo"] + cmd
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(
                "wg-quick up failed (exit %d): %s" % (proc.returncode, detail or "no output")
            )
        state = {"mode": "wg-quick", "name": name, "conf": conf_path, "binary": binary}
    state["started"] = time.time()
    if info:
        state["server"] = info
    _save_wg_state(state)
    return state


def wg_transfer():
    """Best-effort {upload, download} bytes for the active tunnel (POSIX wg show)."""
    state = _load_wg_state()
    if not state or state.get("mode") != "wg-quick":
        return None
    binary = state.get("binary") or find_binary("wg")
    if not binary:
        return None
    try:
        out = subprocess.run([binary, "show", state["name"], "transfer"],
                             capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    up = down = 0
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0] != "interface:":
            try:
                down += int(parts[-2])
                up += int(parts[-1])
            except ValueError:
                pass
    return up, down


def fmt_duration(seconds):
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return "%dh %02dm %02ds" % (h, m, s)
    if m:
        return "%dm %02ds" % (m, s)
    return "%ds" % s


def fmt_bytes(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return "%.1f %s" % (n, unit) if unit != "B" else "%d B" % n
        n /= 1024


def wg_down():
    state = _load_wg_state()
    if not state:
        return False
    if state["mode"] == "service":
        subprocess.run([state["binary"], "/uninstalltunnelservice", state["name"]], check=False)
    else:
        cmd = ["wg-quick", "down", state["conf"]]
        if os.geteuid() != 0:
            cmd = ["sudo"] + cmd
        subprocess.run(cmd, check=False)
    try:
        os.remove(wg_state_file())
    except OSError:
        pass
    return True


def wg_status():
    return _load_wg_state()
