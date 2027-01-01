import sys,os,urllib.parse,base64
sys.stdout.reconfigure(encoding="utf-8")
p=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources\BIKPOB_-__assets_public-wireguard.txt"
WARP="bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="
for ln in open(p,encoding="utf-8",errors="replace"):
    if not ln.startswith("wireguard://"): continue
    rest=ln.strip()[len("wireguard://"):]
    frag=""
    if "#" in rest: rest,frag=rest.split("#",1); frag=urllib.parse.unquote(frag)
    qs=""
    if "?" in rest: rest,qs=rest.split("?",1)
    user,hp=rest.rsplit("@",1)
    q=urllib.parse.parse_qs(qs)
    pub=q.get("publickey",[""])[0]
    if "wind" in frag:
        print("FRAG:",frag)
        print("QS keys:",sorted(q.keys()))
        print("presharedkey:",q.get("presharedkey"))
        print("publickey:",pub[:20]); break
