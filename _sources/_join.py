import sys,json,csv,os
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
ents={e["idx"]:e for e in json.load(open(os.path.join(B,"working_speed_entries.json"),encoding="utf-8"))}
rows={}
for ln in open(os.path.join(B,"work_results.tsv"),encoding="utf-8",errors="replace"):
    p=ln.rstrip("\n").split("\t")
    if len(p)<14: p+=[""]*(14-len(p))
    rows[p[0]]=p
def f(x):
    try: return float(x)
    except: return 0.0
for idx in sorted(rows):
    p=rows[idx]; e=ents.get(idx,{})
    cfsp=f(p[9]) if p[6]=="200" else 0; ovhsp=f(p[13]) if p[10]=="200" and f(p[11])>1000 else 0
    best=max(cfsp,ovhsp)
    print(f"{idx} {e.get('cc','')} {e.get('host','')}:{e.get('port','')} hs={'Y' if p[2] not in ('','0') else 'N'} loc={p[3]:2s} cf={p[6]}/{f(p[9])/1e6:.2f}MB/s({p[7]}) ovh={p[10]}/{f(p[13])/1e6:.2f}MB/s({p[11]}) best={best/1e6:.2f}MB/s")
