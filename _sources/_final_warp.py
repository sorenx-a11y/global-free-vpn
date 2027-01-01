import sys,os,json
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
meta={m["idx"]:m for m in json.load(open(os.path.join(B,"warp_all_meta.json"),encoding="utf-8"))}
res={}
for fn in ["warp_all_results.tsv","warp_missing_results.tsv"]:
    for ln in open(os.path.join(B,fn),encoding="utf-8",errors="replace"):
        p=ln.strip().split("|")
        if len(p)<5: continue
        try: sp=float(p[4]); by=float(p[2])
        except: continue
        if p[1]=="200" and by>=150000 and sp>0:
            res[p[0]]=(sp,meta.get(p[0]))
print("valid measured",len(res),"of",len(meta))
rows=[(sp,m) for sp,m in res.values() if m]
rows.sort(key=lambda x:-x[0])
for sp,m in rows[:8]:
    print(f"{sp/1e6:.3f}MB/s {m['host']}:{m['port']}")
# retest results top
rr=[]
for ln in open(os.path.join(B,"warp_retest_results.tsv"),encoding="utf-8",errors="replace"):
    p=ln.strip().split("\t")
    if len(p)>=6 and p[2]=="200":
        try: rr.append((float(p[5]),p[0]))
        except: pass
rr.sort(reverse=True)
print("sequential retest max", rr[0][0]/1e6 if rr else 0)
