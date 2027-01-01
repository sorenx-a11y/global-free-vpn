import sys, os, base64, urllib.parse, collections, json
sys.stdout.reconfigure(encoding="utf-8")
base = r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn"
def parse_wg_line(line, src):
    # manual parse: scheme://userinfo@host:port?query#frag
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
    userinfo = urllib.parse.unquote(userinfo)
    if hp.startswith("["):
        host, port = hp[1:].split("]:", 1) if "]:" in hp else (hp, "")
    elif ":" in hp:
        host, port = hp.rsplit(":", 1)
    else:
        host, port = hp, ""
    q = urllib.parse.parse_qs(query)
    return {"src":src, "private":userinfo, "host":host, "port":port, "public":(q.get("publickey") or q.get("public_key") or [""])[0], "address":(q.get("address") or [""])[0], "reserved":(q.get("reserved") or [""])[0], "mtu":(q.get("mtu") or [""])[0], "allowed_ips":(q.get("allowed_ips") or [""])[0], "label":frag, "raw":line}

texts = {}
texts["argh94"] = open(os.path.join(base,"_sources","Argh94__Proxy-List__WireGuard.txt"), encoding="utf-8", errors="replace").read()
texts["gfpcom"] = open(os.path.join(base,"_probe_wg.txt"), encoding="utf-8", errors="replace").read()
texts["ndsphonemy"] = open(os.path.join(base,"_sources","ndsphonemy__wg.txt"), encoding="utf-8", errors="replace").read()
texts["lowercase78"] = open(os.path.join(base,"_sources","lowercase78__subscribe.txt"), encoding="utf-8", errors="replace").read()

# faragate is base64 subscription
fg_raw = open(os.path.join(base,"_sources","faragate__sub__FaraGATE"), "rb").read().strip()
try:
    texts["faragate"] = base64.b64decode(fg_raw + b"=" * (-len(fg_raw) % 4)).decode("utf-8", errors="replace")
except Exception as e:
    print("faragate decode err", e); texts["faragate"]=""

all_entries=[]
for src, text in texts.items():
    lines = text.splitlines()
    wglines = [l.strip() for l in lines if l.strip().startswith("wireguard://")]
    print("====", src, "lines", len(lines), "wg", len(wglines), "prefixes", collections.Counter(l.split("://",1)[0] for l in lines if "://" in l).most_common(6))
    bad=0
    for ln in wglines:
        e = parse_wg_line(ln, src)
        if not (e["private"] and e["host"] and e["port"]): bad+=1; continue
        all_entries.append(e)
    print("valid", len([e for e in all_entries if e["src"]==src]), "bad", bad)
print("TOTAL", len(all_entries))
print("public keys:", collections.Counter(e["public"] for e in all_entries).most_common(3))
print("addresses:", collections.Counter(e["address"] for e in all_entries).most_common(3))
print("src per sample:")
for e in all_entries[:3]:
    print(" ", e["src"], e["host"], e["port"], "label=", e["label"][:70], "pub=", e["public"][:20], "addr=", e["address"], "res=", e["reserved"])
# label flags distribution for sources with labels
for src in texts:
    labels=[e["label"] for e in all_entries if e["src"]==src and e["label"]]
    print(src, "labels", len(labels), "sample:", [l[:50] for l in labels[:5]])
# print faragate protocol counts
if texts["faragate"]:
    print("faragate decoded lines:", len(texts["faragate"].splitlines()))
    for l in texts["faragate"].splitlines()[:8]:
        print("  FG:", l[:120])
json.dump(all_entries, open(os.path.join(base,"_sources","parsed_entries.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1)
