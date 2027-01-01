import os,json,sys
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
entries=json.load(open(os.path.join(B,"new_entries.json"),encoding="utf-8"))
td=os.path.join(B,"new_confs"); os.makedirs(td,exist_ok=True)
for f in os.listdir(td): os.remove(os.path.join(td,f))
for i,e in enumerate(entries):
    e["idx"]=f"{i:03d}"
    mtu=1280
    try:
        m=int(e.get("mtu") or 0)
        if 576<=m<=1500: mtu=m
    except Exception: pass
    lines=["[Interface]",f"PrivateKey = {e['private']}",f"Address = {e['address'] or '10.2.0.2/32'}",f"MTU = {mtu}","","[Peer]"]
    if e.get("preshared"): lines.append(f"PresharedKey = {e['preshared']}")
    lines += [f"PublicKey = {e['public']}","AllowedIPs = 0.0.0.0/0",f"Endpoint = {e['host']}:{e['port']}","PersistentKeepalive = 25",""]
    open(os.path.join(td,f"{i:03d}.conf"),"w",encoding="utf-8",newline="\n").write("\n".join(lines))
json.dump(entries,open(os.path.join(B,"new_entries.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("confs",len(entries))
