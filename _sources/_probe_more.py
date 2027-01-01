import sys,os,re,base64,urllib.parse,collections,json
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
WARP="bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="
def nk(s):
    if not s: return ""
    s=s.strip().replace(" ","+").replace("-","+").replace("_","/").rstrip("="); s+="="*((4-len(s)%4)%4)
    try: b=base64.b64decode(s)
    except: return ""
    return base64.b64encode(b).decode() if len(b)==32 else ""
def parse(ln):
    rest=ln[len("wireguard://"):]; frag=""
    if "#" in rest: rest,frag=rest.split("#",1); frag=urllib.parse.unquote(frag)
    qs=""
    if "?" in rest: rest,qs=rest.split("?",1)
    if "@" in rest: user,hp=rest.rsplit("@",1)
    else: return None
    user=urllib.parse.unquote(user).strip()
    host,port=(hp.rsplit(":",1) if ":" in hp else (hp,""))
    q=urllib.parse.parse_qs(qs)
    return user,host,port,nk((q.get("publickey") or [""])[0]),frag,nk((q.get("presharedkey") or [""])[0]),(q.get("address") or [""])[0]
combined=json.load(open(os.path.join(B,"combined_hosts.json"),encoding="utf-8"))
known=set(h["host"] for h in combined)
newhosts=collections.defaultdict(set)
for fn in sorted(os.listdir(B)):
    if not fn.startswith("more_"): continue
    txt=open(os.path.join(B,fn),encoding="utf-8",errors="replace").read()
    lines=txt.splitlines()
    wg=[l.strip() for l in lines if l.strip().startswith("wireguard://")]
    nonwarp=[]; new=[]
    for ln in wg:
        p=parse(ln)
        if not p: continue
        priv,host,port,pub,frag,psk,addr=p
        if not pub or pub==WARP: continue
        nonwarp.append((host,port,pub,psk,frag))
        if host not in known: new.append(host)
        newhosts[host].add(port)
    print(f"=== {fn} size={len(txt)} lines={len(lines)} wg={len(wg)} wg_pubkey={txt.count('publickey')} pre={txt.count('presharedkey')+txt.count('PresharedKey')} addr={txt.count('100.80.234.177')} nonwarp={len(nonwarp)} newhosts={len(set(new))}")
    if nonwarp:
        print("   sample:",nonwarp[:3])
        print("   hosts:",sorted(set(x[0] for x in nonwarp))[:20])
print("NEW HOSTS total", len(newhosts))
for h,ports in list(newhosts.items())[:50]: print("  ",h, sorted(ports))
