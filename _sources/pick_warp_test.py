import os,json,sys
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
ents=json.load(open(os.path.join(B,"warp_candidates.json"),encoding="utf-8"))
succ=[]
for ln in open(os.path.join(B,"warp_handshakes.txt")):
    s=ln.strip()
    if s.isdigit(): succ.append(int(s))
succ=sorted(set(succ))
print("success",len(succ))
# sample evenly up to 48
N=48
if len(succ)<=N: pick=succ
else:
    pick=[]
    for k in range(N):
        idx=succ[round(k*(len(succ)-1)/(N-1))]
        if idx not in pick: pick.append(idx)
td=os.path.join(B,"warp_speed_confs"); os.makedirs(td,exist_ok=True)
for f in os.listdir(td): os.remove(os.path.join(td,f))
meta=[]
for n,i in enumerate(pick):
    e=ents[i]
    lines=["[Interface]",f"PrivateKey = {e['private']}",f"Address = {e.get('address') or '172.16.0.2/32'}","MTU = 1280","","[Peer]",f"PublicKey = {e['public']}","AllowedIPs = 0.0.0.0/0",f"Endpoint = {e['host']}:{e['port']}","PersistentKeepalive = 25",""]
    fn=f"{n:03d}.conf"
    open(os.path.join(td,fn),"w",encoding="utf-8",newline="\n").write("\n".join(lines))
    meta.append({"idx":f"{n:03d}","cand":i,"host":e["host"],"port":e["port"],"src":e["src"],"label":e.get("label","")})
json.dump(meta,open(os.path.join(B,"warp_speed_meta.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("picked",len(pick))
