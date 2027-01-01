import sys, os, json, collections
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
entries={e["idx"]:e for e in json.load(open(os.path.join(B,"working_speed_entries.json"),encoding="utf-8"))}

def load_results(path):
    rows={}
    for ln in open(path,encoding="utf-8",errors="replace"):
        p=ln.rstrip("\n").split("\t"); p+=[""]*(14-len(p)); rows[p[0]]=p
    return rows
orig=load_results(os.path.join(B,"work_results.tsv"))
retry=load_results(os.path.join(B,"retry_results.tsv"))
rows=dict(orig); rows.update(retry)

def num(s):
    try: return float(s)
    except Exception: return 0.0

valid=[]
for idx,row in rows.items():
    e=entries.get(idx)
    if not e: continue
    hs_ok = row[2] not in ("","0")
    if not hs_ok: continue
    # valid full download only
    cf_ok = row[6]=="200" and num(row[7])>=900000
    ovh_ok = row[10]=="200" and num(row[11])>=900000
    if not (cf_ok or ovh_ok): continue
    best = 0.0; src=""
    if cf_ok and num(row[9])>best: best=num(row[9]); src="cloudflare-3MB"
    if ovh_ok and num(row[13])>best: best=num(row[13]); src="ovh-1MB"
    # actual exit country from trace, fallback label
    eff_cc = row[3].strip() or e["cc"]
    valid.append({
        "idx":idx, "cc":eff_cc, "name":e["name"], "flag":e["flag"], "speed_bps":best,
        "speed_src":src, "exit":row[3].strip(), "colo":row[4].strip(),
        "label_cc":e["cc"], "label_name":e["name"],
        "host":e["host"], "port":e["port"], "public":e["public"], "preshared":e["preshared"],
        "private":e["private"], "address":e["address"], "mtu":e["mtu"],
    })

# include names for exit countries missing from label map
extra_names={"SG":"新加坡","GB":"英国","MK":"北马其顿","AU":"澳大利亚","US":"美国","CH":"瑞士","CY":"塞浦路斯","HK":"中国香港","LU":"卢森堡","NZ":"新西兰","ZA":"南非","ID":"印度尼西亚"}
extra_flags={"SG":"🇸🇬","GB":"🇬🇧","MK":"🇲🇰","AU":"🇦🇺","US":"🇺🇸","CH":"🇨🇭","CY":"🇨🇾","HK":"🇭🇰","LU":"🇱🇺","NZ":"🇳🇿","ZA":"🇿🇦","ID":"🇮🇩"}
for v in valid:
    if v["exit"]:
        v["cc"]=v["exit"]
        v["flag"]=extra_flags.get(v["cc"], v["flag"])
        v["name"]=extra_names.get(v["cc"], v["name"])
    else:
        v["name"]=extra_names.get(v["cc"], v["name"])
        v["flag"]=extra_flags.get(v["cc"], v["flag"])

byc=collections.defaultdict(list)
for v in valid: byc[v["cc"]].append(v)
selected=[]
for cc,items in sorted(byc.items(), key=lambda kv:(-len(kv[1]),kv[0])):
    items.sort(key=lambda x:-x["speed_bps"])
    chosen=[]; used_hosts=set()
    for it in items:
        if it["host"] in used_hosts: continue
        chosen.append(it); used_hosts.add(it["host"])
        if len(chosen)>=3: break
    if len(chosen)<3:
        for it in items:
            if any(it["idx"]==c["idx"] for c in chosen): continue
            if it["host"] in used_hosts:  # only fill if same host (fewer than 3 hosts)
                chosen.append(it)
            if len(chosen)>=3: break
    selected.extend(chosen)
    print(f"=== {items[0]['flag']} {items[0]['name']} ({cc}) selected {len(chosen)} / valid {len(items)} ===")
    for it in chosen:
        print(f"   {it['idx']} {it['host']}:{it['port']} speed={it['speed_bps']/1e6:.2f}MB/s via {it['speed_src']} exit={it['exit'] or '-'} label={it['label_name']}")

json.dump(selected, open(os.path.join(B,"selected_nodes.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1)
print("TOTAL selected", len(selected), "countries", len(set(x["cc"] for x in selected)))
