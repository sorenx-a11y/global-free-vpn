import sys, os, re, base64, json, urllib.parse, collections, hashlib
sys.stdout.reconfigure(encoding="utf-8")
BASE = r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn"
SRC = os.path.join(BASE, "_sources")
WARP_PUB = "bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="

def parse_wg_line(line, src):
    rest = line[len("wireguard://"):]
    frag = ""
    if "#" in rest:
        rest, frag = rest.split("#", 1)
        frag = urllib.parse.unquote(frag)
    query = ""
    if "?" in rest:
        rest, query = rest.split("?", 1)
    if "@" in rest:
        userinfo, hp = rest.rsplit("@", 1)
    else:
        userinfo, hp = "", rest
    userinfo = urllib.parse.unquote(userinfo).strip()
    if hp.startswith("["):
        host, port = (hp[1:].split("]:", 1) if "]:" in hp else (hp, ""))
    elif ":" in hp:
        host, port = hp.rsplit(":", 1)
    else:
        host, port = hp, ""
    q = urllib.parse.parse_qs(query)
    return {
        "src": src, "private": userinfo, "host": host, "port": port,
        "public": (q.get("publickey") or q.get("public_key") or [""])[0],
        "address": (q.get("address") or [""])[0],
        "reserved": (q.get("reserved") or [""])[0],
        "mtu": (q.get("mtu") or [""])[0],
        "label": frag, "raw": line,
    }

def norm_key(s):
    if not s:
        return ""
    s = s.replace(" ", "+")
    # base64url -> standard
    s = s.replace("-", "+").replace("_", "/")
    s = s.rstrip("=")
    s += "=" * ((4 - len(s) % 4) % 4)
    try:
        b = base64.b64decode(s, validate=True)
    except Exception:
        try:
            b = base64.b64decode(s)
        except Exception:
            return ""
    if len(b) != 32:
        return ""
    return base64.b64encode(b).decode()

def first_ipv4(addr):
    for part in re.split(r"[,\s]+", addr or ""):
        part = part.strip()
        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}/\d{1,2}", part):
            return part
    return ""

files = [
    ("argh94", os.path.join(SRC, "Argh94__Proxy-List__WireGuard.txt")),
    ("gfpcom", os.path.join(BASE, "_probe_wg.txt")),
    ("ndsphonemy", os.path.join(SRC, "ndsphonemy__wg.txt")),
    ("lowercase78", os.path.join(SRC, "lowercase78__subscribe.txt")),
]

entries = []
for src, path in files:
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    for line in lines:
        line = line.strip()
        if not line.startswith("wireguard://"):
            continue
        e = parse_wg_line(line, src)
        pk = norm_key(e["private"])
        pub = norm_key(e["public"]) or WARP_PUB
        addr = first_ipv4(e["address"]) or "172.16.0.2/32"
        host = e["host"]
        try:
            port = int(e["port"])
        except Exception:
            continue
        if not pk or not host or ":" in host or not (1 <= port <= 65535):
            continue
        mtu = 1280
        try:
            m = int(e["mtu"])
            if 576 <= m <= 1500:
                mtu = m
        except Exception:
            pass
        entries.append({
            "src": src, "label": e["label"], "private": pk, "public": pub,
            "address": addr, "host": host, "port": port, "mtu": mtu,
            "reserved": e["reserved"], "raw": line,
        })

# dedupe by (private, host, port)
seen = set(); uniq = []
for e in entries:
    k = (e["private"], e["host"], e["port"])
    if k in seen:
        continue
    seen.add(k); uniq.append(e)

print("parsed valid", len(entries), "dedup", len(uniq))
print("by source", collections.Counter(e["src"] for e in uniq))
print("by source raw", collections.Counter(e["src"] for e in entries))
print("unique endpoints(host:port)", len(set((e["host"], e["port"]) for e in uniq)))
print("unique hosts", len(set(e["host"] for e in uniq)))
print("unique private keys", len(set(e["private"] for e in uniq)))
print("defaulted public (gfpcom etc.)", sum(1 for e in entries if not norm_key(e["public"])))

# write configs for testing sample: up to 6 per source with distinct /16
def mkconf(e):
    return (
        "[Interface]\n"
        f"PrivateKey = {e['private']}\n"
        f"Address = {e['address']}\n"
        f"MTU = {e['mtu']}\n"
        "\n[Peer]\n"
        f"PublicKey = {e['public']}\n"
        "AllowedIPs = 0.0.0.0/0\n"
        f"Endpoint = {e['host']}:{e['port']}\n"
        "PersistentKeepalive = 25\n"
    )

json.dump(uniq, open(os.path.join(SRC, "candidates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
test_dir = os.path.join(SRC, "test_confs")
os.makedirs(test_dir, exist_ok=True)
for f in os.listdir(test_dir):
    os.remove(os.path.join(test_dir, f))

# sample: first 8 of each source with distinct /16, plus some with labels flags
used_prefix = collections.Counter()
sample = []
for src in ["argh94", "ndsphonemy", "lowercase78", "gfpcom"]:
    count = 0
    for e in uniq:
        if e["src"] != src: continue
        prefix = ".".join(e["host"].split(".")[:2])
        key = (src, prefix)
        if used_prefix[key] >= 1 and src != "gfpcom":
            continue
        if src == "gfpcom" and used_prefix[key] >= 1:
            continue
        used_prefix[key] += 1
        idx = len(sample)
        conf = mkconf(e)
        e2 = dict(e); e2["idx"] = idx
        sample.append(e2)
        with open(os.path.join(test_dir, f"{idx:03d}_{src}.conf"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(conf)
        count += 1
        if count >= 8:
            break
json.dump(sample, open(os.path.join(SRC, "sample.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("sample", len(sample))
for e in sample:
    print(e["idx"], e["src"], e["host"], e["port"], "|", e["label"][:40])
