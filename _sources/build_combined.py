import sys, os, re, json, collections, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
BASE=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
BEH=os.path.join(BASE,"behnam")

def parse_conf(path):
    iface={}; peers=[]; cur=None
    for ln in open(path,encoding="utf-8",errors="replace"):
        s=ln.strip()
        if not s or s.startswith("#"): continue
        if s.startswith("[") and s.endswith("]"):
            sec=s[1:-1].strip().lower()
            if sec=="interface": cur=iface
            elif sec=="peer":
                cur={}; peers.append(cur)
            continue
        if cur is not None and "=" in s:
            k,v=s.split("=",1); cur[k.strip().lower()]=v.strip()
    return iface, peers

def flag_name(fn):
    fn=fn.replace("-am.conf","").replace(".conf","")
    m=re.match(r"^([\U0001F1E6-\U0001F1FF]{2})\s*(.*)$", fn)
    if m: return m.group(1), m.group(2).strip()
    return "", fn.strip()

mapdata=json.load(open(os.path.join(BEH,"_map.json"),encoding="utf-8-sig"))
hosts={}   # host -> record
for item in mapdata:
    idx=item["idx"]; fn=item["name"]
    path=os.path.join(BEH,f"{idx:03d}.conf")
    iface,peers=parse_conf(path)
    if not peers: continue
    p=peers[0]
    ep=p.get("endpoint","")
    host, port = (ep.rsplit(":",1) if ":" in ep else (ep,""))
    flag,name=flag_name(fn)
    rec={
        "host":host, "port":int(port), "public":p.get("publickey",""),
        "preshared":p.get("presharedkey",""), "address":iface.get("address","100.80.234.177/32"),
        "mtu":int(iface.get("mtu","1280") or 1280), "private":iface.get("privatekey",""),
        "flag":flag, "country":name, "src":"behnam"
    }
    if host in hosts:
        # keep first but merge missing
        old=hosts[host]
        for k,v in rec.items():
            if not old.get(k) and v: old[k]=v
    else:
        hosts[host]=rec

# add wind entries (they have flags)
wind=json.load(open(os.path.join(BASE,"wind_entries.json"),encoding="utf-8"))
for e in wind:
    host=e["host"]
    m=re.match(r"^([\U0001F1E6-\U0001F1FF]{2})\s*wind\d+\s*-\s*(.*)$", e["label"])
    flag,country=(m.group(1),m.group(2).strip()) if m else ("","")
    rec={"host":host,"port":e["port"],"public":e["public"],"preshared":e["preshared"],
         "address":e["address"],"mtu":e.get("mtu",1280),"private":e["private"],
         "flag":flag,"country":country,"src":"wind"}
    if host in hosts:
        old=hosts[host]
        for k,v in rec.items():
            if not old.get(k) and v: old[k]=v
    else:
        hosts[host]=rec

print("unique hosts", len(hosts))
print("unique private keys", len(set(r["private"] for r in hosts.values())))
print("unique public keys", len(set(r["public"] for r in hosts.values())))
dup=collections.Counter(r["public"] for r in hosts.values())
print("duplicate pubkeys", [(k[:12],v) for k,v in dup.items() if v>1])
byc=collections.defaultdict(list)
for r in hosts.values(): byc[(r["flag"],r["country"])].append(r["host"])
print("countries", len(byc))
for (flag,c),hs in sorted(byc.items(), key=lambda kv:(-len(kv[1]),kv[0][1])):
    print(f"{flag} {c}: {len(hs)}")
print("sample", list(hosts.values())[0])
json.dump(list(hosts.values()), open(os.path.join(BASE,"combined_hosts.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1)

# build scan configs
PORTS=[80,443,65142,51820]
scan_dir=os.path.join(BASE,"scan"); os.makedirs(scan_dir,exist_ok=True)
for f in os.listdir(scan_dir): os.remove(os.path.join(scan_dir,f))
first=next(iter(hosts.values()))
for port in PORTS:
    lines=["[Interface]",f"PrivateKey = {first['private']}",f"Address = {first['address']}","MTU = 1280","Table = off"]
    for r in hosts.values():
        if not r["public"] or not r["host"]: continue
        lines+=["","[Peer]",f"PublicKey = {r['public']}",f"PresharedKey = {r['preshared']}","AllowedIPs = 0.0.0.0/0",f"Endpoint = {r['host']}:{port}","PersistentKeepalive = 25"]
    open(os.path.join(scan_dir,f"scan{port}.conf"),"w",encoding="utf-8",newline="\n").write("\n".join(lines)+"\n")
print("scan configs built for", PORTS)
