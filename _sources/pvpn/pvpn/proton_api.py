"""Optional live data from the Proton VPN API.

The public logicals endpoint currently rejects unauthenticated requests, so
this module degrades gracefully: without a token it raises ApiUnavailable and
the CLI falls back to the locally imported .ovpn configs. If you have a valid
Proton API access token, set PROTON_ACCESS_TOKEN to enrich the server list
with live load values.
"""

import json
import os
import urllib.request
import urllib.error

from .ovpn import Server

API_BASE = "https://api.protonvpn.ch"
HEADERS = {
    "User-Agent": "pvpn-cli/1.0.0",
    "x-pm-appversion": "LinuxVPN_4.20.1",
    "x-pm-apiversion": "3",
    "Accept": "application/json",
}


class ApiUnavailable(Exception):
    pass


def _get(path, token=None, timeout=8):
    url = API_BASE + path
    headers = dict(HEADERS)
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 422):
            raise ApiUnavailable(
                "Proton API requires authentication (HTTP %d). "
                "The CLI will use your locally imported .ovpn configs instead; "
                "set PROTON_ACCESS_TOKEN to enable live data." % exc.code
            )
        raise ApiUnavailable("Proton API request failed: HTTP %d" % exc.code)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise ApiUnavailable("Proton API unreachable: %s" % exc)


def fetch_logicals(token=None, timeout=8):
    """Return a list of Server objects for free (tier 0) logical servers."""
    token = token or os.environ.get("PROTON_ACCESS_TOKEN")
    data = _get("/vpn/logicals", token=token, timeout=timeout)
    servers = []
    for logical in data.get("LogicalServers", []):
        tier = logical.get("Tier", 0)
        name = logical.get("Name", "?")
        country = logical.get("Country", "??")
        entry = logical.get("EntryCountry") or country
        load = logical.get("Load")
        servers_field = logical.get("Servers") or []
        host = ""
        if servers_field:
            host = servers_field[0].get("ExitIP") or servers_field[0].get("Domain", "")
        servers.append(
            Server(
                name=name,
                country=country.upper() or entry.upper(),
                host=host,
                port=1194,
                proto="udp",
                path=None,
                free=(tier == 0),
                load=float(load) if load is not None else None,
                source="api",
            )
        )
    return servers


def merge_loads(api_servers, local_servers):
    """Copy load values from API servers onto matching local servers."""
    by_key = {}
    for s in api_servers:
        by_key.setdefault((s.country.upper(), s.name.lower()), s.load)
        by_key.setdefault((s.country.upper(),), s.load)
    for s in local_servers:
        if s.load is None:
            s.load = by_key.get((s.country.upper(), s.name.lower())) or by_key.get((s.country.upper(),))
    return local_servers


def public_ip(timeout=5):
    req = urllib.request.Request("https://api.ipify.org?format=json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8")).get("ip")
    except Exception:
        return None
