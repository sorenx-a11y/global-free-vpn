import urllib.parse, collections, json, os
base = r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn"
files = [
    (os.path.join(base, "_sources", "Argh94__Proxy-List__WireGuard.txt"), "argh94"),
    (os.path.join(base, "_probe_wg.txt"), "gfpcom"),
    (os.path.join(base, "_sources", "faragate__sub__FaraGATE"), "faragate"),
]
all_entries=[]
for path, src in files:
    print("====", src, os.path.exists(path), os.path.getsize(path) if os.path.exists(path) else 0)
    if not os.path.exists(path): continue
    text = open(path, encoding="utf-8", errors="replace").read()
    lines = text.splitlines()
    print("lines", len(lines), "prefixes", collections.Counter(l.split("://",1)[0] for l in lines if "://" in l).most_common(8))
    cnt=0; bad=0
    for line in lines:
        if not line.startswith("wireguard://"): continue
        u = urllib.parse.urlsplit(line)
        q = urllib.parse.parse_qs(u.query)
        frag = urllib.parse.unquote(u.fragment)
        pk = urllib.parse.unquote(u.username or "")
        host = u.hostname; port = u.port
        if not (pk and host and port): 
            bad+=1
            print("  BAD", line[:80].replace("\n",""))
            continue
        cnt+=1
        all_entries.append({"src":src,"private":pk,"host":host,"port":port,"public":(q.get("publickey") or q.get("public_key") or [""])[0],"address":(q.get("address") or [""])[0],"reserved":(q.get("reserved") or [""])[0],"mtu":(q.get("mtu") or [""])[0],"label":frag,"raw":line})
    print("valid", cnt, "bad", bad)
print("TOTAL", len(all_entries))
print("--- labels sample ---")
for e in all_entries[:15]:
    print(e["src"], e["host"], e["port"], "| label:", e["label"][:80], "| pub:", (e["public"][:16]+"..."), "| addr:", e["address"], "| res:", e["reserved"])
print("--- unique public keys ---")
print(collections.Counter(e["public"] for e in all_entries).most_common(5))
print("--- unique hosts ---")
print(len(set(e["host"] for e in all_entries)), collections.Counter(e["host"] for e in all_entries).most_common(10))
json.dump(all_entries, open(os.path.join(base,"_sources","parsed_entries.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1)
