"""Guest (credentialless) mode: the same "Continue as guest" flow the official
ProtonVPN Android app uses, so the free tier works with no account at all.

Flow (mirrors the official open-source Android client):
  1. POST /auth/v4/sessions        -> anonymous access token + UID
  2. POST /auth/v4/credentialless -> guest token with the "vpn" scope
  3. GET  /vpn/v1/logicals        -> free (Tier=0) servers with live load/score
  4. POST /vpn/v1/certificate     -> WireGuard session certificate for our key
  5. build a wg-quick config with fixed tunnel addresses and connect

All crypto (Ed25519 public key, X25519 private key derivation) is pure stdlib.
"""

import base64
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
import uuid

API_BASE = "https://api.protonmail.ch"
APP_VERSION = "android-vpn@6.0.0+play"
USER_AGENT = "ProtonVPN/6.0.0 (Android 14; samsung SM-S901U)"

WG_PORT = 51820
CLIENT_IPV4 = "10.2.0.2"
CLIENT_IPV6 = "2a07:b944::2:2"
GATEWAY_IPV4 = "10.2.0.1"
GATEWAY_IPV6 = "2a07:b944::2:1"

CHALLENGE_KEY = "vpn-android-v4-challenge-0"


class GuestApiError(Exception):
    pass


# ---------------------------------------------------------------- crypto ----
# Pure-python Ed25519 public key from a 32-byte seed (RFC 8032) and the
# standard Ed25519-seed -> X25519-private-key conversion (RFC 8032 §5.1.5 /
# draft-josefsson-eddsa-x25519). Proton derives the WireGuard private key
# from the same Ed25519 device seed that it registers as the certificate key.

_Q = 2**255 - 19
_D = (-121665 * pow(121666, _Q - 2, _Q)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)


def _inv(x):
    return pow(x, _Q - 2, _Q)


def _xrecover(y):
    xx = (y * y - 1) * _inv(_D * y * y + 1)
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = (x * _I) % _Q
    if x % 2 != 0:
        x = _Q - x
    return x


_BY = (4 * _inv(5)) % _Q
_BX = _xrecover(_BY)
_B = (_BX, _BY, 1, (_BX * _BY) % _Q)


def _edwards(P, Q):
    x1, y1, z1, t1 = P
    x2, y2, z2, t2 = Q
    a = (y1 - x1) * (y2 - x2) % _Q
    b = (y1 + x1) * (y2 + x2) % _Q
    c = 2 * t1 * t2 * _D % _Q
    dd = 2 * z1 * z2 % _Q
    e, f, g, h = b - a, dd - c, dd + c, b + a
    return (e * f % _Q, g * h % _Q, f * g % _Q, e * h % _Q)


def _scalarmult(P, e):
    Q = (0, 1, 1, 0)
    while e > 0:
        if e & 1:
            Q = _edwards(Q, P)
        P = _edwards(P, P)
        e >>= 1
    return Q


def ed25519_public_key(seed):
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= ~7
    a |= 1 << 254
    x, y, z, _ = _scalarmult(_B, a)
    zi = _inv(z)
    x = x * zi % _Q
    y = y * zi % _Q
    bits = y | ((1 << 255) if x & 1 else 0)
    return bits.to_bytes(32, "little")


def ed25519_pub_pem(seed):
    der = bytes([0x30, 0x2A, 0x30, 0x05, 0x06, 0x03, 0x2B, 0x65, 0x70, 0x03, 0x21, 0x00])
    der += ed25519_public_key(seed)
    b64 = base64.b64encode(der).decode()
    return "-----BEGIN PUBLIC KEY-----\n%s\n-----END PUBLIC KEY-----\n" % b64


def ed25519_to_x25519_priv_b64(seed):
    h = hashlib.sha512(seed).digest()
    a = bytearray(h[:32])
    a[0] &= 248
    a[31] &= 127
    a[31] |= 64
    return base64.b64encode(bytes(a)).decode()


def new_seed():
    return os.urandom(32)


# ------------------------------------------------------------------ http ----

def _headers(uid, token=None):
    h = {
        "User-Agent": USER_AGENT,
        "x-pm-appversion": APP_VERSION,
        "x-pm-apiversion": "4",
        "Accept": "application/vnd.protonmail.v1+json",
        "Content-Type": "application/json",
        "x-pm-uid": uid or "guest",
    }
    if token:
        h["Authorization"] = "Bearer " + token
    return h


def _challenge_payload():
    frame = {
        "v": "2.0.7",
        "appLang": "en",
        "timezone": "Europe/Zurich",
        "deviceName": 3605,
        "regionCode": "CH",
        "timezoneOffset": 60,
        "isJailbreak": False,
        "preferredContentSize": "1.0",
        "storageCapacity": 128.0,
        "isDarkmodeOn": False,
        "keyboards": ["com.google.android.inputmethod.latin"],
    }
    return {"Payload": {CHALLENGE_KEY: frame}}


def _request(method, path, uid, token=None, body=None, timeout=15):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(API_BASE + path, data=data, headers=_headers(uid, token), method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:200]
        if exc.code == 401:
            raise GuestApiError("unauthorized (token expired?)")
        raise GuestApiError("HTTP %d on %s: %s" % (exc.code, path, detail))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise GuestApiError("request failed on %s: %s" % (path, exc))


# --------------------------------------------------------------- session ----

def session_file():
    from . import store

    return os.path.join(store.config_dir(), "guest.json")


def enroll():
    """Full credentialless enrollment. Returns a session dict."""
    seed = new_seed()
    uid = str(uuid.uuid4())
    anon = _request("POST", "/auth/v4/sessions", uid, body=_challenge_payload())
    if anon.get("Code") not in (1000, None) or not anon.get("AccessToken"):
        raise GuestApiError("anonymous session failed: %s" % str(anon)[:200])
    uid = anon.get("UID") or uid
    cred = _request("POST", "/auth/v4/credentialless", uid, token=anon["AccessToken"], body=_challenge_payload())
    token = cred.get("AccessToken") or anon["AccessToken"]
    session = {
        "uid": uid,
        "access_token": token,
        "refresh_token": cred.get("RefreshToken") or anon.get("RefreshToken"),
        "expires_at": int(time.time()) + int(cred.get("ExpiresIn") or anon.get("ExpiresIn") or 3600),
        "seed_b64": base64.b64encode(seed).decode(),
        "created": int(time.time()),
    }
    save_session(session)
    return session


def refresh(session):
    body = {
        "UID": session["uid"],
        "RefreshToken": session["refresh_token"],
        "ResponseType": "token",
        "GrantType": "refresh_token",
        "RedirectURI": "http://protonmail.ch",
    }
    resp = _request("POST", "/auth/v4/refresh", session["uid"], body=body)
    session["access_token"] = resp.get("AccessToken") or session["access_token"]
    session["refresh_token"] = resp.get("RefreshToken") or session["refresh_token"]
    session["expires_at"] = int(time.time()) + int(resp.get("ExpiresIn") or 3600)
    save_session(session)
    return session


def save_session(session):
    from . import store

    store.ensure_dirs()
    path = session_file()
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(session, fh)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def load_session():
    path = session_file()
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def delete_session():
    try:
        os.remove(session_file())
    except OSError:
        pass


def ensure_session():
    """Return a usable guest session, enrolling or refreshing as needed."""
    s = load_session()
    if s and s.get("access_token"):
        if s.get("expires_at", 0) > time.time() + 60:
            return s
        if s.get("refresh_token"):
            try:
                return refresh(s)
            except GuestApiError:
                pass
    return enroll()


def api_call(session, method, path, body=None):
    """Call the VPN API with the guest token; re-enroll once on auth failure."""
    try:
        return _request(method, path, session["uid"], token=session["access_token"], body=body)
    except GuestApiError as exc:
        if "unauthorized" in str(exc):
            session = enroll()
            return _request(method, path, session["uid"], token=session["access_token"], body=body)
        raise


# --------------------------------------------------------------- servers ----

FEATURE_NAMES = [(1, "SecureCore"), (2, "Tor"), (4, "P2P"), (8, "Stream")]


def feature_label(bits):
    names = [n for mask, n in FEATURE_NAMES if bits & mask]
    return ",".join(names) if names else "-"


class GuestServer:
    def __init__(self, name, country, load, score, entry_ip, domain, wg_pubkey, server_id, city="", features=0):
        self.name = name
        self.country = country
        self.load = load
        self.score = score
        self.entry_ip = entry_ip
        self.domain = domain
        self.wg_pubkey = wg_pubkey
        self.server_id = server_id
        self.city = city
        self.features = features

    def __repr__(self):
        return "<GuestServer %s %s load=%.0f score=%.2f>" % (self.name, self.country, self.load, self.score)


def fetch_free_servers(session):
    data = api_call(session, "GET", "/vpn/v1/logicals?SecureCoreFilter=all&WithState=true")
    logicals = data.get("LogicalServers", []) if isinstance(data, dict) else []
    servers = []
    for e in logicals:
        if e.get("Tier") != 0:
            continue
        status = e.get("Status", 1)
        if status in (0, False):
            continue
        phys = e.get("Servers") or [{}]
        p = phys[0]
        servers.append(
            GuestServer(
                name=e.get("Name", "?"),
                country=e.get("ExitCountry") or e.get("EntryCountry") or "??",
                load=float(e.get("Load") or 0),
                score=float(e.get("Score") or 1e9),
                entry_ip=p.get("EntryIP") or "",
                domain=p.get("Domain") or "",
                wg_pubkey=p.get("X25519PublicKey") or "",
                server_id=e.get("ID", ""),
                city=e.get("City") or "",
                features=e.get("Features") or 0,
            )
        )
    servers.sort(key=lambda s: (s.score if s.score > 0 else 1e9, s.load))
    return servers


def select(servers, query=None, country=None, pick_random=False):
    import random

    out = servers
    if country:
        out = [s for s in out if s.country.upper() == country.upper()]
    if query:
        q = query.lower()
        out = [s for s in out if q in s.name.lower() or q in s.country.lower() or q in s.entry_ip]
    if not out:
        raise GuestApiError("no free server matches (query=%r country=%r)" % (query, country))
    if pick_random:
        return random.choice(out)
    return out[0]  # already sorted best-first by score


# ------------------------------------------------------------ certificate ----

def fetch_certificate(session):
    seed = base64.b64decode(session["seed_b64"])
    body = {
        "ClientPublicKey": ed25519_pub_pem(seed),
        "ClientPublicKeyMode": "EC",
        "DeviceName": "SM-S901U",
        "Mode": "session",
        "Features": [],
    }
    resp = api_call(session, "POST", "/vpn/v1/certificate", body=body)
    return resp


def wg_private_key(session):
    seed = base64.b64decode(session["seed_b64"])
    return ed25519_to_x25519_priv_b64(seed)


def build_wg_config(server, priv_b64, ipv6=True):
    addresses = ["%s/32" % CLIENT_IPV4]
    dns = [GATEWAY_IPV4]
    allowed = ["0.0.0.0/0"]
    if ipv6:
        addresses.append("%s/128" % CLIENT_IPV6)
        dns.append(GATEWAY_IPV6)
        allowed.append("::/0")
    lines = [
        "[Interface]",
        "PrivateKey = %s" % priv_b64,
        "Address = %s" % ", ".join(addresses),
        "DNS = %s" % ", ".join(dns),
        "",
        "[Peer]",
        "PublicKey = %s" % server.wg_pubkey,
        "AllowedIPs = %s" % ", ".join(allowed),
        "Endpoint = %s:%d" % (server.entry_ip, WG_PORT),
        "PersistentKeepalive = 60",
        "",
    ]
    return "\n".join(lines)
