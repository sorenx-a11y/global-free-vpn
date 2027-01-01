import sys,json,os
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
C=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn"
meta={m["idx"]:m for m in json.load(open(os.path.join(B,"warp_speed_meta.json"),encoding="utf-8"))}
cands=json.load(open(os.path.join(B,"warp_candidates.json"),encoding="utf-8"))
rows=[]
for ln in open(os.path.join(B,"warp_speed_results.tsv"),encoding="utf-8",errors="replace"):
    p=ln.rstrip("\n").split("\t"); p+=[""]*(6-len(p))
    if p[2]=="200":
        try: sp=float(p[5])
        except: sp=0
        if sp>0:
            m=meta.get(p[0])
            if m: rows.append((sp,cands[m["cand"]]))
rows.sort(key=lambda x:-x[0])
# unique hosts, top 3
pick=[]; seen=set()
for sp,e in rows:
    if e["host"] in seen: continue
    seen.add(e["host"]); pick.append((sp,e))
    if len(pick)==3: break
# avoid duplicates against existing file by host:port
path=os.path.join(C,"xtool","Sources","GlassVPN","FreeNodes.swift")
txt=open(path,encoding="utf-8").read()
new=[]
for n,(sp,e) in enumerate(pick,1):
    if f'host: "{e["host"]}"' in txt and f'port: {e["port"]}' in txt:
        print("skip dup",e["host"],e["port"]); continue
    def esc(s): return (s or "").replace("\\","\\\\").replace('"','\\"')
    new.append(f'        ServerRegion(id: "free_cn_{n}", name: "中国 WARP {n}", flag: "🇨🇳", host: "{e["host"]}", port: {e["port"]},')
    new.append(f'                     staticPrivateKey: "{esc(e["private"])}", staticPublicKey: "{esc(e["public"])}", staticPresharedKey: nil,')
    new.append(f'                     staticAddress: "{e.get("address") or "172.16.0.2/32"}", staticMTU: 1280, speedText: "{sp/1e6:.2f} MB/s"),')
if new:
    marker="    ]\n}"
    assert txt.rstrip().endswith("}") and "    ]\n}" in txt
    txt=txt.replace("    ]\n}", "\n".join(new)+"\n    ]\n}", 1)
    open(path,"w",encoding="utf-8",newline="\n").write(txt)
    print("inserted",len(pick))
for sp,e in pick: print(f"{e['host']}:{e['port']} {sp/1e6:.2f}MB/s")
