"""Interactive terminal UI for pvpn — tabbed, like the pVPN TUI.

Tabs: 1 Status | 2 Servers | 3 Settings | 4 Session
Keys: up/down select, Enter connect/toggle, d disconnect, / filter, r refresh,
      q quit. Uses curses (windows-curses on Windows).
"""

import json
import os
import time

try:
    import curses
except ImportError:  # Windows without windows-curses
    curses = None

from . import guest, runner, store

TABS = ["Status", "Servers", "Settings", "Session"]
FOOTER = "1-4 tabs | up/down select | Enter connect/toggle | d disconnect | / filter | r refresh | q quit"


def load_settings():
    path = os.path.join(store.config_dir(), "settings.json")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"ipv6": True, "auto_best": True}


def save_settings(s):
    store.ensure_dirs()
    with open(os.path.join(store.config_dir(), "settings.json"), "w", encoding="utf-8") as fh:
        json.dump(s, fh)


def run_tui():
    try:
        import curses
    except ImportError:
        raise RuntimeError(
            "the interactive UI needs the 'curses' module - on Windows: pip install windows-curses"
        )
    curses.wrapper(_main)


def _draw_header(stdscr, tab):
    stdscr.addstr(0, 0, " pvpn ", curses.A_REVERSE)
    x = 7
    for i, name in enumerate(TABS):
        label = " %d %s " % (i + 1, name)
        if i == tab:
            stdscr.addstr(0, x, label, curses.A_REVERSE)
        else:
            stdscr.addstr(0, x, label)
        x += len(label) + 1
    stdscr.hline(1, 0, curses.ACS_HLINE, curses.COLS - 1)


def _draw_footer(stdscr, msg=""):
    stdscr.hline(curses.LINES - 2, 0, curses.ACS_HLINE, curses.COLS - 1)
    if msg:
        stdscr.addnstr(curses.LINES - 1, 0, msg, curses.COLS - 1, curses.A_BOLD)
    else:
        stdscr.addnstr(curses.LINES - 1, 0, FOOTER, curses.COLS - 1, curses.A_DIM)


def _status_lines():
    lines = []
    state = runner.wg_status()
    if state:
        info = state.get("server") or {}
        lines.append(("Status", "Connected"))
        if info.get("name"):
            lines.append(("Server", info["name"]))
        if info.get("country"):
            lines.append(("Country", info["country"]))
        from . import proton_api

        ip = proton_api.public_ip()
        if ip:
            lines.append(("IP", ip))
        lines.append(("Protocol", "wireguard"))
        if state.get("started"):
            lines.append(("Duration", runner.fmt_duration(time.time() - state["started"])))
        transfer = runner.wg_transfer()
        if transfer:
            lines.append(("Upload", runner.fmt_bytes(transfer[0])))
            lines.append(("Download", runner.fmt_bytes(transfer[1])))
    else:
        lines.append(("Status", "Not connected"))
        lines.append(("", "press 2, pick a server, Enter to connect"))
    return lines


def _connect(stdscr, server, settings):
    """Run the guest WireGuard connect flow for the given server."""
    stdscr.addstr(curses.LINES - 1, 0, "connecting to %s ..." % server.name)
    stdscr.refresh()
    try:
        session = guest.ensure_session()
        guest.fetch_certificate(session)
        priv = guest.wg_private_key(session)
        conf_text = guest.build_wg_config(server, priv, ipv6=settings.get("ipv6", True))
        store.ensure_dirs()
        conf_path = os.path.join(store.run_dir(), "guest-%s.conf" % server.country.lower())
        with open(conf_path, "w", encoding="utf-8") as fh:
            fh.write(conf_text)
        try:
            os.chmod(conf_path, 0o600)
        except OSError:
            pass
        if os.name == "nt" and not runner.is_admin():
            raise PermissionError(
                "Administrator needed - relaunch from an elevated pvpn (or accept the UAC prompt on 'pvpn connect')"
            )
        if os.name != "nt" and not runner.is_admin():
            raise PermissionError("root needed - run 'sudo pvpn connect %s' once, or re-run pvpn under sudo" % server.name)
        runner.wg_up(conf_path, info={"name": server.name, "country": server.country})
        return "connected to %s (%s)" % (server.name, server.country)
    except Exception as exc:  # show any failure in the footer, stay in the TUI
        return "error: %s" % exc


def _main(stdscr):
    curses.curs_set(0)
    stdscr.timeout(5000)  # for status auto-refresh
    state = {"tab": 0, "servers": [], "sel": 0, "filter": "", "msg": "", "settings": load_settings(), "loaded": 0}

    while True:
        stdscr.erase()
        _draw_header(stdscr, state["tab"])
        top = 2
        if state["tab"] == 0:  # Status
            for i, (k, v) in enumerate(_status_lines()):
                if k:
                    stdscr.addstr(top + i, 2, "%-9s %s" % (k + ":", v))
                else:
                    stdscr.addstr(top + i, 2, v, curses.A_DIM)
        elif state["tab"] == 1:  # Servers
            if time.time() - state["loaded"] > 60 or not state["servers"]:
                stdscr.addstr(top, 2, "loading free servers ...")
                stdscr.refresh()
                try:
                    session = guest.ensure_session()
                    state["servers"] = guest.fetch_free_servers(session)
                    state["loaded"] = time.time()
                    state["sel"] = 0
                except Exception as exc:
                    state["msg"] = "error: %s" % exc
            servers = state["servers"]
            if state["filter"]:
                q = state["filter"].lower()
                servers = [s for s in servers if q in s.name.lower() or q in s.country.lower()]
            stdscr.addstr(top, 2, "%-16s %-3s %5s  %-14s %s" % ("NAME", "CC", "LOAD", "FEATURES", "CITY"), curses.A_BOLD)
            stdscr.addstr(top + 1, 2, "-" * 60)
            visible = servers[: max(0, curses.LINES - top - 4)]
            for i, s in enumerate(visible):
                if i == state["sel"] % max(1, len(visible)):
                    stdscr.addstr(top + 2 + i, 2, "%-16s %-3s %4.0f%%  %-14s %s" % (
                        s.name, s.country, s.load, guest.feature_label(s.features), s.city), curses.A_REVERSE)
                else:
                    stdscr.addstr(top + 2 + i, 2, "%-16s %-3s %4.0f%%  %-14s %s" % (
                        s.name, s.country, s.load, guest.feature_label(s.features), s.city))
            if not servers:
                stdscr.addstr(top + 2, 2, "no servers - press r to retry", curses.A_DIM)
        elif state["tab"] == 2:  # Settings
            rows = [
                ("ipv6", "IPv6 inside the tunnel"),
                ("auto_best", "Auto-pick best server (lowest score)"),
            ]
            for i, (key, label) in enumerate(rows):
                mark = "[x]" if state["settings"].get(key, True) else "[ ]"
                stdscr.addstr(top + i, 2, "%s %s" % (mark, label))
            stdscr.addstr(top + len(rows) + 1, 2, "Enter toggles the selected row", curses.A_DIM)
        elif state["tab"] == 3:  # Session
            s = guest.load_session()
            if s:
                stdscr.addstr(top, 2, "Status:   Guest session active")
                stdscr.addstr(top + 1, 2, "UID:      %s" % s.get("uid"))
                exp = s.get("expires_at", 0)
                stdscr.addstr(top + 2, 2, "Expires:  %s" % time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(exp)))
                stdscr.addstr(top + 4, 2, "r = re-enroll   l = logout", curses.A_DIM)
            else:
                stdscr.addstr(top, 2, "No guest session - it is created automatically on connect.", curses.A_DIM)
        _draw_footer(stdscr, state["msg"])
        state["msg"] = ""

        ch = stdscr.getch()
        if ch in (ord("q"), 3):  # q or Ctrl+C
            break
        if ch in (ord("1"), ord("2"), ord("3"), ord("4")):
            state["tab"] = int(chr(ch)) - 1
        elif ch == ord("d"):
            if runner.wg_down():
                state["msg"] = "disconnected"
            else:
                state["msg"] = "not connected"
        elif ch == ord("r"):
            state["loaded"] = 0
            if state["tab"] == 3 and guest.load_session():
                try:
                    guest.enroll()
                    state["msg"] = "guest session re-enrolled"
                except Exception as exc:
                    state["msg"] = "error: %s" % exc
        elif ch == ord("l") and state["tab"] == 3:
            guest.delete_session()
            state["msg"] = "guest session deleted"
        elif ch == ord("/") and state["tab"] == 1:
            curses.echo()
            stdscr.addstr(curses.LINES - 1, 0, "filter: ")
            stdscr.refresh()
            state["filter"] = curses.editwin(curses.newwin(1, 40, curses.LINES - 1, 8)).decode().strip() if False else _prompt(stdscr)
            curses.noecho()
            state["sel"] = 0
        elif state["tab"] == 1 and ch in (curses.KEY_UP, curses.KEY_DOWN):
            servers = state["servers"]
            if state["filter"]:
                q = state["filter"].lower()
                servers = [s for s in servers if q in s.name.lower() or q in s.country.lower()]
            if servers:
                delta = 1 if ch == curses.KEY_DOWN else -1
                state["sel"] = (state["sel"] + delta) % len(servers)
        elif state["tab"] == 1 and ch in (10, curses.KEY_ENTER):
            servers = state["servers"]
            if state["filter"]:
                q = state["filter"].lower()
                servers = [s for s in servers if q in s.name.lower() or q in s.country.lower()]
            if servers:
                server = servers[state["sel"] % len(servers)]
                state["msg"] = _connect(stdscr, server, state["settings"])
                state["tab"] = 0
        elif state["tab"] == 2 and ch in (curses.KEY_UP, curses.KEY_DOWN):
            state["sel"] = (state["sel"] + (1 if ch == curses.KEY_DOWN else -1)) % 2
        elif state["tab"] == 2 and ch in (10, ord(" "), curses.KEY_ENTER):
            key = ["ipv6", "auto_best"][state["sel"] % 2]
            state["settings"][key] = not state["settings"].get(key, True)
            save_settings(state["settings"])


def _prompt(stdscr):
    curses.echo()
    win = curses.newwin(1, 40, curses.LINES - 1, 8)
    return win.getstr().decode(errors="replace").strip()
