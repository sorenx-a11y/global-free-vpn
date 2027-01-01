import sys,json,os
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
ents={e["idx"]:e for e in json.load(open(os.path.join(B,"new_entries.json"),encoding="utf-8"))}
def num(s):
    try: return float(s)
    except: return 0.0
for ln in open(os.path.join(B,"new_results.tsv"),encoding="utf-8",errors="replace"):
    p=ln.rstrip("\n").split("\t"); p+=[""]*(14-len(p))
    e=ents.get(p[0])
    if not e: continue
    ok=False; sp=0; src=""
    if p[6]=="200" and num(p[7])>=900000: ok=True; sp=num(p[9]); src="CF"
    if p[10]=="200" and num(p[11])>=900000 and num(p[13])>sp: ok=True; sp=num(p[13]); src="OVH"
    if ok:
        print(f"{p[0]} {e['label'][:45]:45s} {e['host']}:{e['port']} loc={p[3]} speed={sp/1e6:.2f}MB/s {src} priv={e['private'][:6]} psk={bool(e['preshared'])}")
