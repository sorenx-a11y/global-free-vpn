import sys, os, re, base64, urllib.parse, collections, json
sys.stdout.reconfigure(encoding="utf-8")
BASE=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn"
SRC=os.path.join(BASE,"_sources")
WARP="bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="
path=os.path.join(SRC,"BIKPOB_-__assets_public-wireguard.txt")

def parse(line):
    rest=line[len("wireguard://"):]; frag=""
    if "#" in rest: rest,frag=rest.split("#",1); frag=urllib.parse.unquote(frag)
    qs=""
    if "?" in rest: rest,qs=rest.split("?",1)
    user,hp=(rest.rsplit("@",1) if "@" in rest else ("",rest))
    user=urllib.parse.unquote(user).strip()
    host,port=(hp.rsplit(":",1) if ":" in hp else (hp,""))
    q=urllib.parse.parse_qs(qs)
    return user,host,int(port),(q.get("publickey") or [""])[0],(q.get("address") or [""])[0],(q.get("mtu") or [""])[0],(q.get("reserved") or [""])[0],frag,(q.get("presharedkey") or [""])[0]

def nk(s):
    s=s.strip().replace(" ","+").replace("-","+").replace("_","/").rstrip("="); s+="="*((4-len(s)%4)%4)
    try: b=base64.b64decode(s)
    except Exception: return ""
    return base64.b64encode(b).decode() if len(b)==32 else ""

def ipv4(a):
    for p in re.split(r"[,\s]+",a or ""):
        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}/\d{1,2}",p): return p
    return ""

entries=[]
for ln in open(path,encoding="utf-8",errors="replace").read().splitlines():
    if not ln.startswith("wireguard://"): continue
    pk,host,port,pub,addr,mtu,res,label,psk=parse(ln)
    pk=nk(pk); pub=nk(pub); psk=nk(psk)
    if not pk or not pub or pub==WARP: continue
    entries.append({"private":pk,"host":host,"port":port,"public":pub,"preshared":psk,"address":ipv4(addr) or "100.80.234.177/32","mtu":int(mtu) if mtu.isdigit() else 1280,"reserved":res,"label":label})

# dedup identical host+port, keep label
seen=set(); uniq=[]
for e in entries:
    k=(e["host"],e["port"])
    if k in seen: continue
    seen.add(k); uniq.append(e)

td=os.path.join(SRC,"wind_confs"); os.makedirs(td,exist_ok=True)
for f in os.listdir(td): os.remove(os.path.join(td,f))
for i,e in enumerate(uniq):
    e["idx"]=i
    lines = [
        "[Interface]",
        f"PrivateKey = {e['private']}",
        f"Address = {e['address']}",
        f"MTU = {e['mtu']}",
        "",
        "[Peer]",
    ]
    if e.get("preshared"):
        lines.append(f"PresharedKey = {e['preshared']}")
    lines += [
        f"PublicKey = {e['public']}",
        "AllowedIPs = 0.0.0.0/0",
        f"Endpoint = {e['host']}:{e['port']}",
        "PersistentKeepalive = 25",
        "",
    ]
    conf = "\n".join(lines)
    fn=f"{i:03d}_wind.conf"
    open(os.path.join(td,fn),"w",encoding="utf-8",newline="\n").write(conf)
json.dump(uniq,open(os.path.join(SRC,"wind_entries.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("wind entries",len(uniq))
by=collections.defaultdict(list)
for e in uniq: by[e["label"]].append(e)
for label,items in sorted(by.items()):
    print(f"{label}: " + ", ".join(f"{x['host']}:{x['port']}" for x in items))
