import sys,os,re,base64,json,urllib.parse,collections
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
WARP="bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="
files=["NiREvil_vless__v2rayng-wg.txt","lowercase78__subscribe.txt","ndsphonemy__wg.txt","tahmaseb73__WireGuard.txt","Argh94__Proxy-List__WireGuard.txt","more_0.txt","more_2.txt","more_3.txt","more_5.txt","more_6.txt","more_10.txt"]
def nk(s):
    if not s: return ""
    s=s.strip().replace(" ","+").replace("-","+").replace("_","/").rstrip("="); s+="="*((4-len(s)%4)%4)
    try: b=base64.b64decode(s)
    except: return ""
    return base64.b64encode(b).decode() if len(b)==32 else ""
def ipv4(a):
    for p in re.split(r"[,\s]+",a or ""):
        p=p.strip()
        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}/\d{1,2}",p): return p
    return ""
def parse(ln,src):
    rest=ln.strip()[len("wireguard://"):]; frag=""
    if "#" in rest: rest,frag=rest.split("#",1); frag=urllib.parse.unquote(frag)
    qs=""
    if "?" in rest: rest,qs=rest.split("?",1)
    if "@" not in rest: return None
    user,hp=rest.rsplit("@",1); user=urllib.parse.unquote(user).strip()
    if hp.startswith("["): return None
    if ":" in hp: host,portstr=hp.rsplit(":",1)
    else: host,portstr=hp,""
    m=re.match(r"(\d+)",portstr.strip())
    if not m or not host: return None
    q=urllib.parse.parse_qs(qs)
    def q1(k): return (q.get(k) or [""])[0]
    return {"src":src,"private":nk(user),"public":nk(q1("publickey")),"preshared":nk(q1("presharedkey") or q1("preshared_key")),"address":ipv4(q1("address")) or "172.16.0.2/32","mtu":q1("mtu"),"host":host,"port":int(m.group(1)),"label":frag}
out=[]; counts=collections.Counter()
for fn in files:
    p=os.path.join(B,fn)
    if not os.path.exists(p): continue
    for ln in open(p,encoding="utf-8",errors="replace").read().splitlines():
        ln=ln.strip()
        if not ln.startswith("wireguard://"): continue
        e=parse(ln,fn)
        if not e or not e["private"] or not e["host"]: continue
        pub=e["public"] or WARP
        if pub!=WARP: continue
        e["public"]=WARP
        out.append(e); counts[fn]+=1
seen=set(); uniq=[]
for e in out:
    k=(e["private"],e["host"],e["port"])
    if k in seen: continue
    seen.add(k); uniq.append(e)
print("warp raw",len(out),"dedup",len(uniq),"sources",counts.most_common())
print("unique hosts",len(set(e["host"] for e in uniq)),"unique endpoints",len(set((e["host"],e["port"]) for e in uniq)))
# cap? keep all
json.dump(uniq,open(os.path.join(B,"warp_candidates.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("first",[(e["host"],e["port"],e["src"]) for e in uniq[:5]])
