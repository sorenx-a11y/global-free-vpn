"""Local storage: credentials, imported .ovpn configs, runtime state."""

import os
import shutil
import stat
import sys

APP_DIR_NAME = ".pvpn"


def config_dir():
    """Directory where pvpn keeps its state (override with PVPN_HOME)."""
    env = os.environ.get("PVPN_HOME")
    if env:
        return os.path.abspath(env)
    return os.path.join(os.path.expanduser("~"), APP_DIR_NAME)


def configs_dir():
    return os.path.join(config_dir(), "configs")


def run_dir():
    return os.path.join(config_dir(), "run")


def auth_file():
    return os.path.join(config_dir(), "auth.txt")


def pid_file():
    return os.path.join(run_dir(), "openvpn.pid")


def log_file():
    return os.path.join(run_dir(), "openvpn.log")


def ensure_dirs():
    for d in (config_dir(), configs_dir(), run_dir()):
        os.makedirs(d, exist_ok=True)


def save_credentials(user, password):
    ensure_dirs()
    path = auth_file()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(user + "\n" + password + "\n")
    try:
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)  # 0600 on POSIX
    except OSError:
        pass  # Windows: ACLs are not set via chmod; warn in CLI instead
    return path


def load_credentials():
    """Return (user, password). Env vars win over the stored file."""
    user = os.environ.get("PROTON_OPENVPN_USER")
    password = os.environ.get("PROTON_OPENVPN_PASS")
    if user and password:
        return user, password
    path = auth_file()
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as fh:
            lines = [ln.rstrip("\r\n") for ln in fh if ln.strip()]
        if len(lines) >= 2:
            return lines[0], lines[1]
    return None, None


def import_config(path):
    """Copy a .ovpn file (or every .ovpn in a directory) into the store.

    Returns the list of newly stored file paths.
    """
    ensure_dirs()
    stored = []
    if os.path.isdir(path):
        candidates = sorted(
            os.path.join(path, f)
            for f in os.listdir(path)
            if f.lower().endswith(".ovpn")
        )
    elif os.path.isfile(path):
        candidates = [path]
    else:
        raise FileNotFoundError("no such file or directory: %s" % path)
    if not candidates:
        raise FileNotFoundError("no .ovpn files found in: %s" % path)
    for src in candidates:
        dst = os.path.join(configs_dir(), os.path.basename(src))
        shutil.copyfile(src, dst)
        stored.append(dst)
    return stored


def list_config_files():
    d = configs_dir()
    if not os.path.isdir(d):
        return []
    return sorted(
        os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(".ovpn")
    )


def write_pid(pid):
    ensure_dirs()
    with open(pid_file(), "w", encoding="utf-8") as fh:
        fh.write(str(pid))


def read_pid():
    try:
        with open(pid_file(), "r", encoding="utf-8") as fh:
            return int(fh.read().strip())
    except (OSError, ValueError):
        return None


def clear_pid():
    try:
        os.remove(pid_file())
    except OSError:
        pass


def pid_alive(pid):
    if pid is None:
        return False
    if os.name == "nt":
        import subprocess

        try:
            out = subprocess.run(
                ["tasklist", "/FI", "PID eq %d" % pid],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return str(pid) in out.stdout
        except (OSError, subprocess.SubprocessError):
            return True  # cannot verify; assume alive
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def kill_pid(pid):
    if pid is None:
        return False
    if os.name == "nt":
        import subprocess

        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/F"],
                capture_output=True,
                timeout=15,
            )
            return True
        except (OSError, subprocess.SubprocessError):
            return False
    try:
        os.kill(pid, 15)
        return True
    except OSError:
        return False


def platform_hint():
    if os.name == "nt":
        return (
            "Windows: install the OpenVPN client once (no Proton app needed):\n"
            "  winget install --id OpenVPNTechnologies.OpenVPN\n"
            "Then run pvpn from an Administrator terminal."
        )
    if sys.platform == "darwin":
        return "macOS: brew install openvpn  (or download from openvpn.net)"
    return "Linux: sudo apt install openvpn   (Debian/Ubuntu)  or your distro's package"
