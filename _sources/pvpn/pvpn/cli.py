"""Command line interface for pvpn."""

import argparse
import getpass
import json
import os
import subprocess
import sys

from . import __version__, guest, ovpn, proton_api, runner, store


def _print_servers(servers, as_json=False):
    if as_json:
        print(json.dumps([s.__dict__ for s in servers], indent=2))
        return
    if not servers:
        print("No servers found. Import free .ovpn configs first:  pvpn import <folder>")
        return
    print("%-30s %-3s %-42s %-5s %-6s %s" % ("NAME", "CC", "HOST", "PROTO", "LOAD", "SOURCE"))
    print("-" * 100)
    for i, s in enumerate(servers, 1):
        load = "--" if s.load is None else "%.0f%%" % s.load
        print("%2d %-27s %-3s %-42s %-5s %-6s %s" % (i, s.name, s.country, s.host, s.proto, load, s.source))


def _gather_servers(args):
    servers = ovpn.load_local_servers()
    if getattr(args, "live", False):
        try:
            api = proton_api.fetch_logicals()
            proton_api.merge_loads(api, servers)
            servers = sorted(servers, key=lambda s: (s.load is None, s.load if s.load is not None else 0, s.country, s.name))
        except proton_api.ApiUnavailable as exc:
            print("note: %s" % exc, file=sys.stderr)
    return servers


def cmd_setup(args):
    print("""pvpn setup
==========
DEFAULT (guest mode) - no account, no Proton app:
  Just install WireGuard once (NOT the Proton app):
    %s
  Then run 'pvpn connect' - pvpn enrolls a credentialless guest session
  automatically (the same flow as the Android app's "Continue as guest").

ACCOUNT MODE (optional, OpenVPN with a free Proton account):
  1. Create a FREE Proton account at https://account.protonvpn.com/signup.
  2. On the website: Account -> "OpenVPN / IKEv2 username" - copy user/password.
  3. On the website: Downloads -> OpenVPN configuration files -> download the
     FREE server configurations (.ovpn files).
  4. pvpn set-credentials ; pvpn import <that folder>
  5. pvpn connect NL --account

Notes:
- On Windows, run pvpn from an Administrator terminal.
- Guest sessions are cached in ~/.pvpn/guest.json and re-enrolled automatically.
""" % store.platform_hint())


def cmd_set_credentials(args):
    user = args.user or os.environ.get("PROTON_OPENVPN_USER") or input("OpenVPN username: ").strip()
    if args.password is not None:
        password = args.password
    elif os.environ.get("PROTON_OPENVPN_PASS"):
        password = os.environ["PROTON_OPENVPN_PASS"]
    else:
        password = getpass.getpass("OpenVPN password: ")
    if not user or not password:
        print("error: username and password must not be empty", file=sys.stderr)
        return 1
    path = store.save_credentials(user, password)
    if os.name == "nt":
        print("warning: restrict access to %s manually (Windows ACLs are not set by pvpn)" % path)
    print("credentials saved to %s" % path)
    return 0


def cmd_import(args):
    stored = store.import_config(args.path)
    for p in stored:
        print("imported %s" % p)
    print("%d config file(s) stored." % len(stored))
    return 0


def cmd_servers(args):
    if not getattr(args, "account", False):
        return cmd_guest_servers(args)
    servers = _gather_servers(args)
    servers = ovpn.filter_servers(
        servers, country=args.country, proto=args.proto,
        free_only=not args.all,
    )
    servers = sorted(servers, key=lambda s: (s.country, s.name, s.host))
    _print_servers(servers, as_json=args.json)
    return 0


def cmd_connect(args):
    """Default: credentialless guest WireGuard. --account: OpenVPN with imported configs."""
    if getattr(args, "account", False):
        return cmd_account_connect(args)
    return cmd_guest_connect(args)


def cmd_account_connect(args):
    user, password = store.load_credentials()
    if not user or not password:
        print("error: no OpenVPN credentials. Run 'pvpn set-credentials' first "
              "(or set PROTON_OPENVPN_USER / PROTON_OPENVPN_PASS).", file=sys.stderr)
        return 1

    try:
        if args.ovpn:
            entries = ovpn.parse_ovpn_file(args.ovpn)
            server = ovpn.select_server(entries, query=args.server, country=args.country,
                                        proto=args.proto, pick_random=args.random)
        else:
            servers = _gather_servers(args)
            server = ovpn.select_server(servers, query=args.server, country=args.country,
                                        proto=args.proto, pick_random=args.random)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1
    if not server.path:
        print("error: %s has no local .ovpn config. Import it first with 'pvpn import'." % server.name,
              file=sys.stderr)
        return 1

    store.ensure_dirs()
    auth_path = store.auth_file()
    if not os.path.isfile(auth_path):  # creds may have come from env
        auth_path = os.path.join(store.run_dir(), "auth.txt")
        with open(auth_path, "w", encoding="utf-8") as fh:
            fh.write(user + "\n" + password + "\n")
        try:
            os.chmod(auth_path, 0o600)
        except OSError:
            pass
    final_cfg = os.path.join(store.run_dir(), "active.ovpn")
    ovpn.build_config(server, auth_path, final_cfg)

    print("connecting to %s (%s) via %s:%d/%s ..." % (server.name, server.country, server.host, server.port, server.proto))
    if args.dry_run:
        print("[dry-run] config written to %s" % final_cfg)
        print("[dry-run] command: openvpn --config %s --auth-user-pass %s" % (final_cfg, auth_path))
        return 0

    ensure_windows_admin()
    try:
        proc = runner.launch_openvpn(final_cfg, auth_path)
    except FileNotFoundError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1
    if os.name == "nt":
        print("openvpn started (pid %d). Keep this window open; close it or run 'pvpn disconnect' to stop." % proc.pid)
    else:
        print("openvpn started (pid %d). Press Ctrl+C or run 'pvpn disconnect' to stop." % proc.pid)
    try:
        rc = proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        rc = proc.wait()
    store.clear_pid()
    print("disconnected (exit code %d). Log: %s" % (rc, store.log_file()))
    return 0


def cmd_disconnect(args):
    ensure_windows_admin()
    if runner.wg_down():
        print("wireguard tunnel stopped.")
        return 0
    pid = store.read_pid()
    if not store.pid_alive(pid):
        store.clear_pid()
        print("not connected.")
        return 0
    if store.kill_pid(pid):
        store.clear_pid()
        print("disconnected (pid %d stopped)." % pid)
        return 0
    print("error: could not stop pid %d" % pid, file=sys.stderr)
    return 1


def cmd_status(args):
    state = runner.wg_status()
    if state:
        info = state.get("server") or {}
        print("Status:   Connected")
        if info.get("name"):
            print("Server:   %s" % info["name"])
        if info.get("country"):
            print("Country:  %s" % info["country"])
        ip = proton_api.public_ip()
        if ip:
            print("IP:       %s" % ip)
        print("Protocol: wireguard")
        if state.get("started"):
            import time

            print("Duration: %s" % runner.fmt_duration(time.time() - state["started"]))
        transfer = runner.wg_transfer()
        if transfer:
            print("Upload:   %s" % runner.fmt_bytes(transfer[0]))
            print("Download: %s" % runner.fmt_bytes(transfer[1]))
        return 0
    pid = store.read_pid()
    if store.pid_alive(pid):
        ip = proton_api.public_ip()
        print("connected (openvpn pid %d)" % pid)
        if ip:
            print("public IP: %s" % ip)
        print("log: %s" % store.log_file())
        return 0
    store.clear_pid()
    print("not connected.")
    return 1


def cmd_whereami(args):
    ip = proton_api.public_ip()
    print(ip or "could not determine public IP (network unreachable?)")
    return 0 if ip else 1


def cmd_wg(args):
    ensure_windows_admin()
    try:
        state = runner.wg_up(args.config)
        print("wireguard tunnel '%s' is up (%s). Disconnect with: pvpn disconnect" % (state["name"], state["mode"]))
        return 0
    except (FileNotFoundError, PermissionError, RuntimeError, subprocess.CalledProcessError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1


def ensure_windows_admin():
    """On Windows, relaunch the current command elevated (UAC) if not admin."""
    if os.name == "nt" and not runner.is_admin():
        print("Administrator rights are needed - requesting elevation (UAC prompt)...")
        try:
            runner.relaunch_elevated()
            print("Relaunched as Administrator in a new window; this window will exit.")
            sys.exit(0)
        except PermissionError as exc:
            print("error: %s" % exc, file=sys.stderr)
            print("error: you are running %s (pvpn %s). If this is not the latest build, remove older "
                  "installations ('pip uninstall pvpn', 'pvpn uninstall') and reinstall, or run pvpn "
                  "from an Administrator terminal." % (sys.executable, __version__), file=sys.stderr)
            sys.exit(1)


# --------------------------------------------------------- install/uninstall

def _install_dir():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, "pvpn")
    return os.path.join(os.path.expanduser("~"), ".local", "bin")


def _add_to_path_windows(directory):
    import winreg

    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE)
    try:
        current, _ = winreg.QueryValueEx(key, "PATH")
    except FileNotFoundError:
        current = ""
    parts = [p for p in current.split(";") if p]
    if directory.lower() in [p.lower() for p in parts]:
        parts = [p for p in parts if p.lower() != directory.lower()]
    parts.insert(0, directory)  # prepend so the fresh self-installed exe wins over stale entries
    winreg.SetValueEx(key, "PATH", 0, winreg.REG_EXPAND_SZ, ";".join(parts))
    winreg.CloseKey(key)


def _remove_from_path_windows(directory):
    import winreg

    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE)
    try:
        current, _ = winreg.QueryValueEx(key, "PATH")
    except FileNotFoundError:
        current = ""
    parts = [p for p in current.split(";") if p and p.lower() != directory.lower()]
    winreg.SetValueEx(key, "PATH", 0, winreg.REG_EXPAND_SZ, ";".join(parts))
    winreg.CloseKey(key)


def _add_to_path_posix(directory):
    home = os.path.expanduser("~")
    line = 'export PATH="%s:$PATH"' % directory
    touched = False
    for rc in (os.path.join(home, ".profile"), os.path.join(home, ".bashrc"), os.path.join(home, ".zshrc")):
        if os.path.isfile(rc):
            with open(rc, "r", encoding="utf-8", errors="replace") as fh:
                if line in fh.read():
                    touched = True
                    break
    if not touched and os.path.isdir(directory):
        rc = os.path.join(home, ".profile")
        with open(rc, "a", encoding="utf-8") as fh:
            fh.write("\n" + line + "\n")
        return rc
    return None


def do_install():
    """Install the pvpn command into a per-user PATH directory (no admin)."""
    directory = _install_dir()
    os.makedirs(directory, exist_ok=True)
    frozen = getattr(sys, "frozen", False)
    if frozen and sys.executable:
        src = sys.executable
        dst = os.path.join(directory, "pvpn.exe" if os.name == "nt" else "pvpn")
        import shutil

        shutil.copyfile(src, dst)
        if os.name != "nt":
            os.chmod(dst, 0o755)
    else:
        # running from source (python pvpn.py): install a small wrapper
        repo_entry = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pvpn.py")
        if os.name == "nt":
            dst = os.path.join(directory, "pvpn.bat")
            with open(dst, "w", encoding="utf-8") as fh:
                fh.write('@echo off\r\n"%s" "%s" %%*\r\n' % (sys.executable, repo_entry))
        else:
            dst = os.path.join(directory, "pvpn")
            with open(dst, "w", encoding="utf-8") as fh:
                fh.write('#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, repo_entry))
            os.chmod(dst, 0o755)
    if os.name == "nt":
        _add_to_path_windows(directory)
    else:
        _add_to_path_posix(directory)
    return dst, directory


def cmd_install(args):
    dst, directory = do_install()
    print("installed: %s" % dst)
    print("added to your user PATH: %s" % directory)
    print("open a NEW terminal, then just run:  pvpn servers   /   pvpn connect NL")
    if os.name == "nt":
        print("(on connect, a UAC Administrator prompt will appear automatically - just accept it)")
    return 0


def cmd_uninstall(args):
    directory = _install_dir()
    for name in ("pvpn.exe", "pvpn.bat", "pvpn"):
        p = os.path.join(directory, name)
        if os.path.isfile(p):
            os.remove(p)
            print("removed %s" % p)
    if os.name == "nt":
        _remove_from_path_windows(directory)
    print("removed %s from your user PATH. Open a new terminal to apply." % directory)
    return 0


# ------------------------------------------------------------ guest mode ----

def cmd_guest_login(args):
    s = guest.enroll()
    print("guest session enrolled (no account needed). uid=%s" % s["uid"])
    print("session stored in %s" % guest.session_file())
    return 0


def cmd_guest_servers(args):
    session = guest.ensure_session()
    servers = guest.fetch_free_servers(session)
    if args.country:
        servers = [s for s in servers if s.country.upper() == args.country.upper()]
    if args.query:
        q = args.query.lower()
        servers = [s for s in servers if q in s.name.lower() or q in s.country.lower()]
    if args.json:
        print(json.dumps([s.__dict__ for s in servers], indent=2))
        return 0
    if not servers:
        print("no free servers found.")
        return 1
    print("%-16s %-3s %5s  %-14s %s" % ("NAME", "CC", "LOAD", "FEATURES", "CITY"))
    print("-" * 60)
    for s in servers[: args.limit]:
        print("%-16s %-3s %4.0f%%  %-14s %s" % (s.name, s.country, s.load, guest.feature_label(s.features), s.city))
    print("(%d free servers total, sorted best-first)" % len(servers))
    return 0


def cmd_guest_connect(args):
    session = guest.ensure_session()
    servers = guest.fetch_free_servers(session)
    server = guest.select(servers, query=args.server, country=args.country, pick_random=args.random)
    cert = guest.fetch_certificate(session)
    priv = guest.wg_private_key(session)
    conf_text = guest.build_wg_config(server, priv, ipv6=not args.no_ipv6)
    store.ensure_dirs()
    conf_path = os.path.join(store.run_dir(), "guest-%s.conf" % server.country.lower())
    with open(conf_path, "w", encoding="utf-8") as fh:
        fh.write(conf_text)
    try:
        os.chmod(conf_path, 0o600)
    except OSError:
        pass
    print("selected %s (%s) load=%.0f%% score=%.2f endpoint=%s:%d"
          % (server.name, server.country, server.load, server.score, server.entry_ip, guest.WG_PORT))
    print("certificate expires at %s" % cert.get("ExpirationTime"))
    print("wireguard config written to %s" % conf_path)
    if args.dry_run:
        print("[dry-run] not connecting. Config:\n" + conf_text)
        return 0
    ensure_windows_admin()
    try:
        state = runner.wg_up(conf_path, info={"name": server.name, "country": server.country})
    except (FileNotFoundError, PermissionError, RuntimeError, subprocess.CalledProcessError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1
    print("Status:   Connected")
    print("Server:   %s" % server.name)
    print("Country:  %s" % server.country)
    print("Protocol: wireguard")
    print("Endpoint: %s:%d" % (server.entry_ip, guest.WG_PORT))
    print("Disconnect with: pvpn disconnect")
    return 0


def cmd_guest_disconnect(args):
    if runner.wg_down():
        print("wireguard tunnel stopped.")
        return 0
    print("no active wireguard tunnel.")
    return 1


def cmd_guest_status(args):
    state = runner.wg_status()
    if state:
        print("guest tunnel up: %s (%s) conf=%s" % (state["name"], state["mode"], state["conf"]))
        ip = proton_api.public_ip()
        if ip:
            print("public IP: %s" % ip)
        return 0
    print("not connected.")
    return 1


def cmd_guest_logout(args):
    guest.delete_session()
    print("guest session deleted.")
    return 0


def build_parser():
    p = argparse.ArgumentParser(
        prog="pvpn",
        description="Connect to Proton VPN free-tier servers from the command line - "
                    "no Proton app and no interactive login required.",
    )
    p.add_argument("--version", action="version", version="pvpn " + __version__)
    sub = p.add_subparsers(dest="command")

    sub.add_parser("setup", help="print the one-time setup instructions").set_defaults(func=cmd_setup)

    sc = sub.add_parser("set-credentials", help="store your OpenVPN username/password once")
    sc.add_argument("--user", help="OpenVPN username (else prompted)")
    sc.add_argument("--password", help="OpenVPN password (else prompted; prefer env PROTON_OPENVPN_PASS)")
    sc.set_defaults(func=cmd_set_credentials)

    imp = sub.add_parser("import", help="import .ovpn config file(s) downloaded from account.protonvpn.com")
    imp.add_argument("path", help=".ovpn file or folder containing .ovpn files")
    imp.set_defaults(func=cmd_import)

    ls = sub.add_parser("servers", help="list free-tier servers (live, guest mode by default)")
    ls.add_argument("query", nargs="?", help="optional name/country filter")
    ls.add_argument("--country", help="filter by 2-letter country code, e.g. NL")
    ls.add_argument("--account", action="store_true", help="list imported .ovpn servers instead of the live guest list")
    ls.add_argument("--proto", choices=["udp", "tcp"], help="filter by protocol (account mode)")
    ls.add_argument("--all", action="store_true", help="include non-free servers too (account mode)")
    ls.add_argument("--live", action="store_true", help="try to enrich with live load from Proton API (account mode)")
    ls.add_argument("--json", action="store_true", help="output JSON")
    ls.add_argument("--limit", type=int, default=50, help="max rows to show")
    ls.set_defaults(func=cmd_servers)

    con = sub.add_parser("connect", help="connect to a free server (guest WireGuard by default, no account needed)")
    con.add_argument("server", nargs="?", help="server name or country code (optional)")
    con.add_argument("--country", help="choose by 2-letter country code")
    con.add_argument("--random", action="store_true", help="pick a random matching free server")
    con.add_argument("--account", action="store_true", help="use OpenVPN with imported .ovpn configs + stored credentials instead")
    con.add_argument("--no-ipv6", action="store_true", help="IPv4-only tunnel (guest mode)")
    con.add_argument("--proto", choices=["udp", "tcp"], help="restrict protocol (account mode)")
    con.add_argument("--ovpn", help="use a specific .ovpn file instead of the imported ones (account mode)")
    con.add_argument("--live", action="store_true", help="try live load data from the Proton API (account mode)")
    con.add_argument("--dry-run", action="store_true", help="prepare everything but do not connect")
    con.set_defaults(func=cmd_connect)

    sub.add_parser("disconnect", help="stop the running VPN connection").set_defaults(func=cmd_disconnect)
    sub.add_parser("status", help="show connection status").set_defaults(func=cmd_status)
    sub.add_parser("whereami", help="show current public IP").set_defaults(func=cmd_whereami)

    wg = sub.add_parser("wg", help="bring up a WireGuard config (wg-quick / wireguard.exe) instead of OpenVPN")
    wg.add_argument("config", help="path to a WireGuard .conf (download from account.protonvpn.com)")
    wg.set_defaults(func=cmd_wg)

    g = sub.add_parser("guest", help="NO-ACCOUNT guest mode (same flow as the Android app's 'Continue as guest')")
    gsub = g.add_subparsers(dest="guest_command", required=True)
    gsub.add_parser("login", help="enroll a credentialless guest session").set_defaults(func=cmd_guest_login)
    gs = gsub.add_parser("servers", help="list free-tier servers with live load/score")
    gs.add_argument("query", nargs="?", help="optional name/country filter")
    gs.add_argument("--country", help="2-letter country code")
    gs.add_argument("--json", action="store_true")
    gs.add_argument("--limit", type=int, default=50)
    gs.set_defaults(func=cmd_guest_servers)
    gc = gsub.add_parser("connect", help="connect to the best free server via WireGuard (no account)")
    gc.add_argument("server", nargs="?", help="server name or country code (optional)")
    gc.add_argument("--country", help="choose by 2-letter country code")
    gc.add_argument("--random", action="store_true", help="random free server instead of best")
    gc.add_argument("--no-ipv6", action="store_true", help="IPv4-only tunnel")
    gc.add_argument("--dry-run", action="store_true", help="write the wg config but do not connect")
    gc.set_defaults(func=cmd_guest_connect)
    gsub.add_parser("disconnect", help="stop the guest WireGuard tunnel").set_defaults(func=cmd_guest_disconnect)
    gsub.add_parser("status", help="guest tunnel status + public IP").set_defaults(func=cmd_guest_status)
    gsub.add_parser("logout", help="delete the stored guest session").set_defaults(func=cmd_guest_logout)

    sub.add_parser("install", help="install the pvpn command into your user PATH (no admin needed)").set_defaults(func=cmd_install)
    sub.add_parser("uninstall", help="remove the installed pvpn command").set_defaults(func=cmd_uninstall)
    sub.add_parser("tui", help="open the interactive terminal UI (tabs: Status/Servers/Settings/Session)").set_defaults(func=cmd_tui)

    return p


def cmd_tui(args):
    from . import tui

    try:
        tui.run_tui()
    except RuntimeError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        # bare run: self-install the standalone exe if needed, then open the TUI
        if getattr(sys, "frozen", False):
            installed = os.path.join(_install_dir(), "pvpn.exe" if os.name == "nt" else "pvpn")
            if os.path.abspath(sys.executable) != os.path.abspath(installed):
                cmd_install(args)
                print()
        return cmd_tui(args)
    rc = args.func(args)
    return rc or 0


if __name__ == "__main__":
    sys.exit(main())
