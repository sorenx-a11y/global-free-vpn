import os,json,sys
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
ents=json.load(open(os.path.join(B,"warp_candidates.json"),encoding="utf-8"))
td=os.path.join(B,"warp_scan"); os.makedirs(td,exist_ok=True)
for f in os.listdir(td): os.remove(os.path.join(td,f))
for i,e in enumerate(ents):
    iface=f"w{i:03d}"
    e["idx"]=i; e["iface"]=iface
    lines=["[Interface]",f"PrivateKey = {e['private']}","MTU = 1280","Table = off"]
    if e.get("preshared"): lines.append(f"PresharedKey = {e['preshared']}")
    lines += ["","[Peer]",f"PublicKey = {e['public']}", "AllowedIPs = 0.0.0.0/0", f"Endpoint = {e['host']}:{e['port']}", "PersistentKeepalive = 25",""]
    open(os.path.join(td,iface+".conf"),"w",encoding="utf-8",newline="\n").write("\n".join(lines))
json.dump(ents,open(os.path.join(B,"warp_candidates.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("scan confs",len(ents))
