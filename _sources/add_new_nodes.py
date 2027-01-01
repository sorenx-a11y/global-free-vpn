import sys,os,json,collections
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
C=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn"
NAMES={"AR":"阿根廷","AU":"澳大利亚","AT":"奥地利","BA":"波黑","CA":"加拿大","CY":"塞浦路斯","CZ":"捷克","FR":"法国","DE":"德国","HK":"中国香港","IS":"冰岛","ID":"印度尼西亚","IE":"爱尔兰","IT":"意大利","JP":"日本","KE":"肯尼亚","LU":"卢森堡","NL":"荷兰","NZ":"新西兰","MK":"北马其顿","NO":"挪威","PA":"巴拿马","PL":"波兰","RU":"俄罗斯","ZA":"南非","SE":"瑞典","CH":"瑞士","TW":"中国台湾","GB":"英国","US":"美国","UA":"乌克兰","VN":"越南","SG":"新加坡"}
FLAGS={k:''.join(chr(0x1F1E6+ord(c)-65) for c in k) for k in NAMES}
def cc_from_flag(flag):
    if len(flag)>=2:
        try: return chr(ord(flag[0])-0x1F1E6+65)+chr(ord(flag[1])-0x1F1E6+65)
        except Exception: pass
    return ""
selected=json.load(open(os.path.join(B,"selected_nodes.json"),encoding="utf-8"))
existing=[]
for r in selected:
    cc=r.get("cc") or ""
    name=NAMES.get(cc,r.get("name",cc))
    existing.append({
        "cc":cc,"name":name,"flag":r.get("flag") or FLAGS.get(cc,""),"host":r["host"],"port":int(r["port"]),
        "private":r["private"],"public":r["public"],"preshared":r["preshared"],
        "address":r["address"],"mtu":int(r["mtu"]),"speed_bps":float(r["speed_bps"]), "key":(r["host"],int(r["port"]),r["private"],r["public"])
    })
seen={e["key"] for e in existing}
# new entries
new_entries={e["idx"]:e for e in json.load(open(os.path.join(B,"new_entries.json"),encoding="utf-8"))}
combined=json.load(open(os.path.join(B,"combined_hosts.json"),encoding="utf-8"))
host_meta={}
for h in combined:
    cc=cc_from_flag(h.get("flag",""))
    if cc: host_meta[h["host"]]=(cc,NAMES.get(cc,h.get("country",cc)))
fallback={"46.199.75.107":("CY","塞浦路斯"),"89.187.165.99":("CH","瑞士"),"199.217.104.228":("US","美国"),"116.206.228.180":("AU","澳大利亚"),"103.108.95.228":("AU","澳大利亚"),"103.77.232.76":("AU","澳大利亚")}
def num(s):
    try: return float(s)
    except: return 0.0
added=[]
for ln in open(os.path.join(B,"new_results.tsv"),encoding="utf-8",errors="replace"):
    p=ln.rstrip("\n").split("\t"); p+=[""]*(14-len(p))
    e=new_entries.get(p[0])
    if not e: continue
    ok=False; sp=0.0
    if p[6]=="200" and num(p[7])>=900000: ok=True; sp=max(sp,num(p[9]))
    if p[10]=="200" and num(p[11])>=900000: ok=True; sp=max(sp,num(p[13]))
    if not ok: continue
    k=(e["host"],int(e["port"]),e["private"],e["public"])
    if k in seen: continue
    seen.add(k)
    cc,name=host_meta.get(e["host"]) or fallback.get(e["host"],(None,None))
    if not cc:
        print("no cc for",e["host"],e["label"]); continue
    added.append({
        "cc":cc,"name":name,"flag":FLAGS.get(cc,""),"host":e["host"],"port":int(e["port"]),
        "private":e["private"],"public":e["public"],"preshared":e.get("preshared",""),
        "address":e.get("address") or "100.80.234.177/32","mtu":int(e.get("mtu") or 1280),
        "speed_bps":sp,"key":k
    })
    print("ADD",p[0],cc,name,e["host"],e["port"],f"{sp/1e6:.2f}MB/s",e["label"][:40])
allnodes=existing+added
by=collections.defaultdict(list)
for e in allnodes: by[e["cc"]].append(e)
# generate stable grouping sorted by cc code arbitrary? preserve selected order? use order of first appearance in existing then added
order=[]; seen_cc=set()
for e in allnodes:
    if e["cc"] not in seen_cc: seen_cc.add(e["cc"]); order.append(e["cc"])
lines=["import Foundation","","/// 公共免费 WireGuard 节点（Windscribe 公开配置，非 WARP）。","/// 已通过 WSL 内核 WireGuard 实测：握手成功 + 出口地区校验 + 下载测速。","enum FreeNodes {"]
lines.append("    static let all: [ServerRegion] = [")
for cc in order:
    items=sorted(by[cc], key=lambda x:-x["speed_bps"])
    for n,e in enumerate(items,1):
        name=f"{e['name']} {n}"
        rid=f"free_{cc.lower()}_{n}"
        speed=f"{e['speed_bps']/1e6:.2f} MB/s"
        def esc(s): return s.replace("\\","\\\\").replace('"','\\"')
        lines.append(f'        ServerRegion(id: "{rid}", name: "{esc(name)}", flag: "{e["flag"]}", host: "{e["host"]}", port: {e["port"]},')
        lines.append(f'                     staticPrivateKey: "{esc(e["private"])}", staticPublicKey: "{esc(e["public"])}", staticPresharedKey: "{esc(e["preshared"])}",')
        lines.append(f'                     staticAddress: "{esc(e["address"])}", staticMTU: {e["mtu"]}, speedText: "{speed}"),')
lines.append("    ]")
lines.append("}")
open(os.path.join(C,"xtool","Sources","GlassVPN","FreeNodes.swift"),"w",encoding="utf-8",newline="\n").write("\n".join(lines)+"\n")
print("TOTAL",len(allnodes),"added",len(added),"countries",len(order))
for cc in order: print(cc,len(by[cc]))
