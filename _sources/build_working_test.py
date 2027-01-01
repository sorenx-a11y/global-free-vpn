import sys, os, json, collections
sys.stdout.reconfigure(encoding="utf-8")
BASE=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
hosts=json.load(open(os.path.join(BASE,"combined_hosts.json"),encoding="utf-8"))
by_pub={h["public"]:h for h in hosts}
country_names={
 "AR":"阿根廷","AU":"澳大利亚","AT":"奥地利","BA":"波黑","CA":"加拿大","CY":"塞浦路斯","CZ":"捷克",
 "FR":"法国","DE":"德国","HK":"中国香港","IS":"冰岛","ID":"印度尼西亚","IE":"爱尔兰","IT":"意大利",
 "JP":"日本","KE":"肯尼亚","LU":"卢森堡","NL":"荷兰","NZ":"新西兰","MK":"北马其顿","NO":"挪威",
 "PA":"巴拿马","PL":"波兰","RU":"俄罗斯","ZA":"南非","SE":"瑞典","CH":"瑞士","TW":"中国台湾",
 "GB":"英国","US":"美国","UA":"乌克兰","VN":"越南"
}
def code_from_flag(flag):
    if len(flag)>=2:
        try:
            return chr(ord(flag[0])-0x1F1E6+65)+chr(ord(flag[1])-0x1F1E6+65)
        except Exception: return ""
    return ""

working=[]
for port in [80,443,65142,51820]:
    fp=os.path.join(BASE,f"handshakes_p{port}.txt")
    if not os.path.exists(fp): continue
    for ln in open(fp):
        pub=ln.strip()
        h=by_pub.get(pub)
        if not h: continue
        cc=code_from_flag(h.get("flag",""))
        working.append({
            "host":h["host"],"port":port,"public":h["public"],"preshared":h["preshared"],
            "private":h["private"],"address":h["address"],"mtu":h["mtu"],
            "flag":h.get("flag",""),"cc":cc,"name":country_names.get(cc,cc or h.get("country","")),
            "raw_country":h.get("country",""),"src":h.get("src","")
        })
# dedupe host+port
seen=set(); uniq=[]
for e in working:
    k=(e["host"],e["port"])
    if k in seen: continue
    seen.add(k); uniq.append(e)
print("working host:port", len(uniq), "hosts", len(set(e["host"] for e in uniq)))
byc=collections.defaultdict(list)
for e in uniq: byc[(e["cc"],e["name"])].append(e)
for (cc,name),items in sorted(byc.items(), key=lambda kv:(-len(kv[1]),kv[0][0])):
    print(f"{cc} {name}: {len(items)} -> " + ", ".join(f"{x['host']}:{x['port']}" for x in items))

td=os.path.join(BASE,"speed_work"); os.makedirs(td,exist_ok=True)
for f in os.listdir(td): os.remove(os.path.join(td,f))
for i,e in enumerate(uniq):
    e["idx"]=f"{i:03d}"
    lines=[
        "[Interface]",f"PrivateKey = {e['private']}",f"Address = {e['address']}",f"MTU = {e['mtu']}",
        "","[Peer]",f"PresharedKey = {e['preshared']}",f"PublicKey = {e['public']}",
        "AllowedIPs = 0.0.0.0/0",f"Endpoint = {e['host']}:{e['port']}","PersistentKeepalive = 25",""
    ]
    open(os.path.join(td,f"{i:03d}.conf"),"w",encoding="utf-8",newline="\n").write("\n".join(lines))
json.dump(uniq, open(os.path.join(BASE,"working_speed_entries.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1)
print("confs", len(uniq))
