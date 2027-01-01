import sys,os,json,shutil
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
meta={m["idx"]:m for m in json.load(open(os.path.join(B,"warp_all_meta.json"),encoding="utf-8"))}
rows=[]
for ln in open(os.path.join(B,"warp_all_results.tsv"),encoding="utf-8",errors="replace"):
    p=ln.strip().split("|")
    if len(p)<5: continue
    try: sp=float(p[4]); by=float(p[2])
    except: continue
    if p[1]=="200" and by>=150000 and sp>0 and p[0] in meta:
        rows.append((sp,p[0]))
rows.sort(reverse=True)
# distinct endpoints top 15
td=os.path.join(B,"warp_retest"); os.makedirs(td,exist_ok=True)
for f in os.listdir(td): os.remove(os.path.join(td,f))
seen=set(); pick=[]
for sp,idx in rows:
    m=meta[idx]; k=(m["host"],m["port"])
    if k in seen: continue
    seen.add(k); pick.append((idx,m))
    if len(pick)>=15: break
for idx,m in pick:
    shutil.copy(os.path.join(B,"warp_all_confs",idx+".conf"), os.path.join(td,idx+".conf"))
    print(idx,m["host"],m["port"])
