import sys,os,json
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
have=set()
for ln in open(os.path.join(B,"warp_all_results.tsv"),encoding="utf-8",errors="replace"):
    idx=ln.strip().split("|")[0]
    if idx: have.add(idx)
td=os.path.join(B,"warp_missing"); os.makedirs(td,exist_ok=True)
for f in os.listdir(td): os.remove(os.path.join(td,f))
miss=[]
for fn in sorted(os.listdir(os.path.join(B,"warp_all_confs"))):
    if fn.endswith(".conf") and fn[:-5] not in have:
        miss.append(fn[:-5]); open(os.path.join(td,fn),"wb").write(open(os.path.join(B,"warp_all_confs",fn),"rb").read())
print("have",len(have),"missing",len(miss))
