import sys,os,json
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
meta={m["idx"]:m for m in json.load(open(os.path.join(B,"warp_all_meta.json"),encoding="utf-8"))}
rows=[]; bad=0; total=0
for ln in open(os.path.join(B,"warp_all_results.tsv"),encoding="utf-8",errors="replace"):
    ln=ln.strip()
    if not ln: continue
    total+=1
    p=ln.split("|")
    if len(p)<5: bad+=1; continue
    idx,code,bytes_,time_,speed=p[0],p[1],p[2],p[3],p[4]
    try: sp=float(speed)
    except: sp=0
    try: by=float(bytes_)
    except: by=0
    if code=="200" and by>=150000 and sp>0:
        m=meta.get(idx)
        if m: rows.append((sp,m,by,time_))
rows.sort(key=lambda x:-x[0])
print("lines",total,"valid200",len(rows))
for sp,m,by,tt in rows[:20]:
    print(f"{m['idx']} {sp/1e6:.3f}MB/s bytes={int(by)} {m['host']}:{m['port']} src={m['src']} label={m.get('label','')[:30]}")
