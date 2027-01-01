import os,shutil
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
rows={}
for ln in open(os.path.join(B,"work_results.tsv"),encoding="utf-8",errors="replace"):
    p=ln.rstrip("\n").split("\t"); p+=[""]*(14-len(p)); rows[p[0]]=p
def f(x):
    try: return float(x)
    except: return 0.0
retry=set()
for idx,p in rows.items():
    hs_ok = p[2] not in ("","0")
    cfsp=f(p[9]) if p[6]=="200" else 0; ovhsp=f(p[13]) if p[10]=="200" and f(p[11])>1000 else 0
    if (not hs_ok) or max(cfsp,ovhsp)==0:
        retry.add(idx)
td=os.path.join(B,"retry_confs"); os.makedirs(td,exist_ok=True)
for x in os.listdir(td): os.remove(os.path.join(td,x))
for idx in sorted(retry):
    shutil.copy(os.path.join(B,"speed_work",idx+".conf"), os.path.join(td,idx+".conf"))
print("retry", len(retry), sorted(retry))
