import sys, os, re, base64, json, urllib.parse, collections
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
WARP="bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="

def nk(s):
    if not s: return ""
    s=s.strip().replace(" ","+").replace("-","+").replace("_","/").rstrip("=")
    s+="="*((4-len(s)%4)%4)
    try: b=base64.b64decode(s,validate=True)
    except Exception:
        try: b=base64.b64decode(s)
        except Exception: return ""
    return base64.b64encode(b).decode() if len(b)==32 else ""

def ipv4(a):
    for p in re.split(r"[,\s]+", a or ""):
        p=p.strip()
        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}/\d{1,2}",p): return p
    return ""

def parse(line, src):
    rest=line.strip()[len("wireguard://"):]; frag=""
    if "#" in rest: rest,frag=rest.split("#",1); frag=urllib.parse.unquote(frag)
    qs=""
    if "?" in rest: rest,qs=rest.split("?",1)
    if "@" not in rest: return None
    user,hp=rest.rsplit("@",1)
    user=urllib.parse.unquote(user).strip()
    if hp.startswith("["):
        return None
    if ":" in hp: host,portstr=hp.rsplit(":",1)
    else: host,portstr=hp,""
    m=re.match(r"(\d+)",portstr.strip())
    if not m: return None
    port=int(m.group(1))
    q=urllib.parse.parse_qs(qs)
    def q1(k): return (q.get(k) or [""])[0]
    return {
        "src":src,"private":nk(user),"public":nk(q1("publickey")),
        "preshared":nk(q1("presharedkey") or q1("preshared_key")),
        "address":ipv4(q1("address")),"mtu":q1("mtu"),
        "host":host,"port":port,"label":frag,"raw":line.strip(),
        "allowed_ips":q1("allowed_ips"),
    }

files={}
for fn in sorted(os.listdir(B)):
    if fn.startswith("more_") and fn.endswith(".txt"):
        files[fn]=os.path.join(B,fn)
# add some known extras
for fn in ["NiREvil_vless__v2rayng-wg.txt","ndsphonemy__wg.txt","lowercase78__subscribe.txt","Argh94__Proxy-List__WireGuard.txt","tahmaseb73__WireGuard.txt"]:
    p=os.path.join(B,fn)
    if os.path.exists(p): files[fn]=p

entries=[]; counts=collections.Counter()
for src,path in files.items():
    lines=open(path,encoding="utf-8",errors="replace").read().splitlines()
    for ln in lines:
        ln=ln.strip()
        if not ln.startswith("wireguard://"): continue
        e=parse(ln,src)
        if not e: continue
        if not e["private"] or not e["public"] or not e["host"] or not e["port"]: continue
        if e["public"]==WARP: continue
        entries.append(e)
        counts[src]+=1

# dedupe by host,port,private,public
seen=set(); uniq=[]
for e in entries:
    k=(e["host"],e["port"],e["private"],e["public"])
    if k in seen: continue
    seen.add(k); uniq.append(e)
print("nonwarp entries",len(entries),"dedup",len(uniq))
print("by src",counts.most_common())
print("unique private keys",len(set(e["private"] for e in uniq)))
print("top private keys:")
for k,c in collections.Counter(e["private"] for e in uniq).most_common(12):
    print("  ",k[:10]+"..",c)
print("entries with address",sum(1 for e in uniq if e["address"]),"missing",sum(1 for e in uniq if not e["address"]))
print("entries with psk",sum(1 for e in uniq if e["preshared"]))
print("unique hosts",len(set(e["host"] for e in uniq)),"unique endpoints",len(set((e["host"],e["port"]) for e in uniq)))
# labels distribution sample
labels=collections.Counter(e["label"] for e in uniq)
print("labels sample:")
for l,c in labels.most_common(20): print("  ",repr(l[:60]),c)
json.dump(uniq,open(os.path.join(B,"new_entries.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("-- sample records --")
for e in uniq[:12]:
    print(e["host"],e["port"],"priv",e["private"][:8],"pub",e["public"][:10],"psk",bool(e["preshared"]),"addr",e["address"],"label",e["label"][:50])
