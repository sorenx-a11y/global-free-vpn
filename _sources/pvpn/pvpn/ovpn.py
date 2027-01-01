"""Parsing of OpenVPN .ovpn config files and free-server selection."""

import os
import re
import random
from dataclasses import dataclass, field
from typing import List, Optional

# e.g. "nl-free-123456.protonvpn.udp.ovpn", "US#45.protonvpn.tcp.ovpn", "free-nl-01.ovpn"
_NAME_RE = re.compile(r"^([a-z]{2})[-#]?", re.IGNORECASE)
_HOST_RE = re.compile(r"^([a-z0-9.-]+)\.(protonvpn\.(?:com|ch|net)|protonmail\.(?:com|ch))", re.IGNORECASE)


@dataclass
class Server:
    name: str
    country: str
    host: str
    port: int
    proto: str
    path: Optional[str] = None      # source .ovpn file, None if API-only
    free: bool = True
    load: Optional[float] = None    # percent, None = unknown
    source: str = "config"          # "config" or "api"

    def label(self):
        load = "--" if self.load is None else "%.0f%%" % self.load
        return "%-28s %-3s %-40s %-4s %s" % (self.name, self.country, self.host, self.proto, load)


def _parse_remotes(text, default_proto="udp"):
    """Yield (host, port, proto) for every 'remote' line in the config.

    A 'remote' line without an explicit protocol inherits the config's
    top-level 'proto' directive.
    """
    file_proto = default_proto
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("proto "):
            file_proto = stripped.split()[1].lower()
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        parts = line.split()
        if parts[0].lower() == "remote" and len(parts) >= 2:
            host = parts[1]
            port = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1194
            proto = parts[3].lower() if len(parts) > 3 else file_proto
            out.append((host, port, proto))
    return out


def _proto_of_file(path):
    base = os.path.basename(path).lower()
    if base.endswith(".tcp.ovpn") or ".tcp." in base:
        return "tcp"
    return "udp"


def parse_ovpn_file(path):
    """Turn one .ovpn file into one Server per 'remote' line."""
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    base = os.path.basename(path)
    name = base
    for suffix in (".ovpn", ".udp", ".tcp", ".protonvpn"):
        if name.lower().endswith(suffix):
            name = name[: -len(suffix)]
    free = "free" in base.lower()
    m = _NAME_RE.match(base)
    country = m.group(1).upper() if m else "??"
    servers = []
    for host, port, proto in _parse_remotes(text, default_proto=_proto_of_file(path)):
        hm = _HOST_RE.match(host)
        if hm and country == "??":
            country = hm.group(1)[:2].upper()
        servers.append(
            Server(
                name=name,
                country=country,
                host=host,
                port=port,
                proto=proto or _proto_of_file(path),
                path=path,
                free=free,
            )
        )
    if not servers:
        servers.append(
            Server(name=name, country=country, host="", port=1194,
                   proto=_proto_of_file(path), path=path, free=free)
        )
    return servers


def load_local_servers():
    from . import store

    servers = []
    for path in store.list_config_files():
        servers.extend(parse_ovpn_file(path))
    return servers


def filter_servers(servers, country=None, proto=None, query=None, free_only=True):
    out = []
    for s in servers:
        if free_only and not s.free:
            continue
        if country and s.country.upper() != country.upper():
            continue
        if proto and s.proto.lower() != proto.lower():
            continue
        if query:
            q = query.lower()
            if q.upper() not in (s.country.upper(),) and q not in s.name.lower() and q not in s.host.lower():
                continue
        out.append(s)
    return out


def select_server(servers, query=None, country=None, proto=None, pick_random=False):
    """Pick one server from the list. Raises ValueError with a helpful message."""
    candidates = filter_servers(servers, country=country, proto=proto, query=query)
    if not candidates:
        base = filter_servers(servers, country=country, proto=proto)
        if base:
            raise ValueError(
                "no server matches %r. Available: %s"
                % (query, ", ".join(sorted({s.name for s in base})))
            )
        if filter_servers(servers, free_only=False):
            filters = []
            if country:
                filters.append("country %s" % country.upper())
            if proto:
                filters.append("proto %s" % proto)
            raise ValueError(
                "no free servers for %s. Try 'pvpn servers --all' to see everything."
                % " + ".join(filters)
            )
        raise ValueError(
            "no free servers available. Run 'pvpn import <folder-with-ovpn-files>' first "
            "(download the free configs from account.protonvpn.com, no app needed)."
        )
    if pick_random:
        return random.choice(candidates)
    with_load = [s for s in candidates if s.load is not None]
    if with_load:
        return min(with_load, key=lambda s: s.load)
    return sorted(candidates, key=lambda s: (s.country, s.name, s.host))[0]


def build_config(server, auth_path, dest_path):
    """Write a ready-to-run .ovpn for the chosen server.

    Keeps only the selected 'remote' line and injects auth-user-pass.
    """
    with open(server.path, "r", encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    out = []
    remote_written = False
    for line in lines:
        stripped = line.strip()
        low = stripped.lower()
        if low.startswith("auth-user-pass"):
            continue
        if low.startswith("remote ") or low == "remote":
            if not remote_written:
                out.append("remote %s %d %s" % (server.host, server.port, server.proto))
                remote_written = True
            continue
        out.append(line)
    if not remote_written:
        out.insert(0, "remote %s %d %s" % (server.host, server.port, server.proto))
    out.append("auth-user-pass %s" % auth_path)
    with open(dest_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    return dest_path
