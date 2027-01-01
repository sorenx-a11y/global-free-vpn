import sys, os, re, base64, urllib.parse, collections, json
sys.stdout.reconfigure(encoding="utf-8")
BASE=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn"
path=os.path.join(BASE,"_sources","BIKPOB_-__assets_public-wireguard.txt")
WARP="bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="
def parse(line):
    rest=line[len("wireguard://"):]; frag=""
    if "#" in rest: rest,frag=rest.split("#",1); frag=urllib.parse.unquote(frag)
    qs=""
    if "?" in rest: rest,qs=rest.split("?",1)
    user,hp=(rest.rsplit("@",1) if "@" in rest else ("",rest))
    user=urllib.parse.unquote(user).strip()
    host,port=(hp.rsplit(":",1) if ":" in hp else (hp,""))
    q=urllib.parse.parse_qs(qs)
    return user,host,port,(q.get("publickey") or [""])[0],(q.get("address") or [""])[0],(q.get("mtu") or [""])[0],(q.get("reserved") or [""])[0],frag
def nk(s):
    s=s.strip().replace(" ","+").replace("-","+").replace("_","/").rstrip("="); s+="="*((4-len(s)%4)%4)
    try: b=base64.b64decode(s)
    except: return ""
    return base64.b64encode(b).decode() if len(b)==32 else ""
lines=open(path,encoding="utf-8",errors="replace").read().splitlines()
nw=[]
for ln in lines:
    if not ln.startswith("wireguard://"): continue
    pk,host,port,pub,addr,mtu,res,label=parse(ln)
    pk=nk(pk); pub=nk(pub) or WARP
    if pub!=WARP: nw.append((pk,host,port,pub,addr,mtu,res,label,ln))
print("nonwarp",len(nw))
by=collections.defaultdict(list)
for e in nw: by[e[7]].append(e)
for label,items in sorted(by.items(), key=lambda kv:(-len(kv[1]),kv[0])):
    print(f"--- {label} ({len(items)})")
    seen=set()
    for pk,host,port,pub,addr,mtu,res,label,ln in items:
        k=(host,port)
        if k in seen: continue
        seen.add(k)
        print("   ",host,port,"pub",pub[:12]+"..","addr",addr,"mtu",mtu,"res",res,"priv",pk[:10]+"..")
# unique endpoints and all entries per nonwarp city
print("unique nonwarp endpoints", len(set((e[1],e[2]) for e in nw)))
print("unique labels", len(by))
# count flags
flagre=re.compile(r"[\U0001F1E6-\U0001F1FF]{2}")
print(collections.Counter(m.group(0) for e in nw for m in flagre.finditer(e[7])))
