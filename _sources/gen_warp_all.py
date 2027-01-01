import os,json,sys
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
ents=json.load(open(os.path.join(B,"warp_candidates.json"),encoding="utf-8"))
succ=sorted({int(x.strip()) for x in open(os.path.join(B,"warp_handshakes.txt")) if x.strip().isdigit()})
td=os.path.join(B,"warp_all_confs"); os.makedirs(td,exist_ok=True)
for f in os.listdir(td): os.remove(os.path.join(td,f))
meta=[]
for n,i in enumerate(succ):
    e=ents[i]
    lines=["[Interface]",f"PrivateKey = {e['private']}",f"Address = {e.get('address') or '172.16.0.2/32'}","MTU = 1280","","[Peer]",f"PublicKey = {e['public']}","AllowedIPs = 0.0.0.0/0",f"Endpoint = {e['host']}:{e['port']}","PersistentKeepalive = 25",""]
    open(os.path.join(td,f"{n:03d}.conf"),"w",encoding="utf-8",newline="\n").write("\n".join(lines))
    meta.append({"idx":f"{n:03d}","cand":i,"host":e["host"],"port":e["port"],"private":e["private"],"public":e["public"],"address":e.get("address") or "172.16.0.2/32","src":e["src"],"label":e.get("label","")})
json.dump(meta,open(os.path.join(B,"warp_all_meta.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("all confs",len(meta))
