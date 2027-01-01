import sys,json,os
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
meta={m["idx"]:m for m in json.load(open(os.path.join(B,"warp_speed_meta.json"),encoding="utf-8"))}
cands=json.load(open(os.path.join(B,"warp_candidates.json"),encoding="utf-8"))
rows=[]
for ln in open(os.path.join(B,"warp_speed_results.tsv"),encoding="utf-8",errors="replace"):
    p=ln.rstrip("\n").split("\t"); p+=[""]*(6-len(p))
    if p[2]=="200":
        try: sp=float(p[5])
        except: sp=0
        if sp>0:
            m=meta.get(p[0]); 
            if m:
                e=cands[m["cand"]]
                rows.append((sp,e,m))
rows.sort(key=lambda x:-x[0])
for sp,e,m in rows[:6]:
    print(f"{p[0] if False else m['idx']} speed={sp/1e6:.2f}MB/s host={e['host']}:{e['port']} src={e['src']} priv={e['private'][:12]}.. pub={e['public'][:16]}.. addr={e.get('address')} mtu={e.get('mtu')} label={e.get('label','')[:40]}")
