import sys, os, re, base64, urllib.parse, collections, json
sys.stdout.reconfigure(encoding="utf-8")
BASE = r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn"
SRC = os.path.join(BASE, "_sources")
WARP_PUB = "bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="

def parse_wg_line(line):
    rest = line[len("wireguard://"):]
    frag = ""
    if "#" in rest:
        rest, frag = rest.split("#", 1); frag = urllib.parse.unquote(frag)
    query = ""
    if "?" in rest:
        rest, query = rest.split("?", 1)
    if "@" in rest: userinfo, hp = rest.rsplit("@", 1)
    else: userinfo, hp = "", rest
    userinfo = urllib.parse.unquote(userinfo).strip()
    if hp.startswith("["):
        host, port = (hp[1:].split("]:", 1) if "]:" in hp else (hp, ""))
    elif ":" in hp: host, port = hp.rsplit(":", 1)
    else: host, port = hp, ""
    q = urllib.parse.parse_qs(query)
    return {"private":userinfo,"host":host,"port":port,"public":(q.get("publickey") or q.get("public_key") or [""])[0],"address":(q.get("address") or [""])[0],"reserved":(q.get("reserved") or [""])[0],"mtu":(q.get("mtu") or [""])[0],"label":frag,"raw":line}

def norm_key(s):
    if not s: return ""
    s = s.strip().replace(" ", "+").replace("-", "+").replace("_", "/").rstrip("=")
    s += "=" * ((4 - len(s) % 4) % 4)
    try: b = base64.b64decode(s, validate=True)
    except Exception:
        try: b = base64.b64decode(s)
        except Exception: return ""
    return base64.b64encode(b).decode() if len(b)==32 else ""

def first_ipv4(a):
    for p in re.split(r"[,\s]+", a or ""):
        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}/\d{1,2}", p.strip()): return p.strip()
    return ""

paths = []
# all .txt files in _sources except maybe those with non-wg content fine
for fn in sorted(os.listdir(SRC)):
    if fn.endswith(".txt") and ("__" in fn or fn in ("ndsphonemy__wg.txt",)):
        paths.append(os.path.join(SRC, fn))
paths.append(os.path.join(BASE, "_probe_wg.txt"))
all_entries=[]
for path in paths:
    lines=[l.strip() for l in open(path,encoding="utf-8",errors="replace").read().splitlines()]
    wg=[l for l in lines if l.startswith("wireguard://")]
    valid=0; nonwarp=0; labels=[]
    for ln in wg:
        e=parse_wg_line(ln); pk=norm_key(e["private"]); pub=norm_key(e["public"]); host=e["host"]
        try: port=int(e["port"])
        except: continue
        if not pk or not host or ":" in host or not (1<=port<=65535): continue
        valid+=1
        pub2 = pub or WARP_PUB
        if pub2 != WARP_PUB: nonwarp+=1
        if e["label"]: labels.append(e["label"])
        e.update({"src":os.path.basename(path),"private":pk,"public":pub2,"address":first_ipv4(e["address"]) or "172.16.0.2/32","port":port,"is_warp":(pub2==WARP_PUB)})
        all_entries.append(e)
    print(f"{os.path.basename(path)[:65]:65s} lines={len(lines):4d} wg={len(wg):4d} valid={valid:4d} nonwarp={nonwarp:4d} label0={labels[0][:40] if labels else ''}")
print("TOTAL", len(all_entries))
# non-warp candidates
nw=[e for e in all_entries if not e["is_warp"]]
print("nonwarp total", len(nw), "unique endpoints", len(set((e["host"],e["port"]) for e in nw)))
for e in nw[:25]:
    print("NW", e["src"][:25], e["host"], e["port"], "|", e["label"][:50], "| pub", e["public"][:16])
# flags in labels across all
flagre = re.compile(r"[\U0001F1E6-\U0001F1FF]{2}")
flagcount=collections.Counter()
for e in all_entries:
    for m in flagre.finditer(e["label"]): flagcount[m.group(0)]+=1
print("flag labels", flagcount.most_common(15))
json.dump(all_entries, open(os.path.join(SRC,"all_entries.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1)
