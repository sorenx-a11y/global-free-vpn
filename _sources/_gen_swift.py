import json,sys,collections,os
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn"
sel=json.load(open(os.path.join(B,"_sources","selected_nodes.json"),encoding="utf-8"))
by=collections.defaultdict(list)
for r in sel: by[r["cc"]].append(r)
lines=["import Foundation","","/// 公共免费 WireGuard 节点（来源：BIKPOB/-、behnam7596/Sub 公开列出的 Windscribe 免费配置）。","/// 已通过 WSL 内核 WireGuard 实测：握手成功 + 出口地区校验 + 下载测速。","enum FreeNodes {"]
lines.append("    static let all: [ServerRegion] = [")
idx_by_cc=collections.Counter()
for cc,items in sorted(by.items(), key=lambda kv:(-len(kv[1]),kv[0])):
    items.sort(key=lambda x:-x["speed_bps"])
    for r in items:
        idx_by_cc[cc]+=1
        n=idx_by_cc[cc]
        name=f"{r['name']} {n}"
        speed=f"{r['speed_bps']/1e6:.2f} MB/s"
        rid=f"free_{cc.lower()}_{n}"
        def esc(s): return s.replace("\\","\\\\").replace('"','\\"')
        lines.append(f'        ServerRegion(id: "{rid}", name: "{esc(name)}", flag: "{r["flag"]}", host: "{r["host"]}", port: {r["port"]},')
        lines.append(f'                     staticPrivateKey: "{esc(r["private"])}", staticPublicKey: "{esc(r["public"])}", staticPresharedKey: "{esc(r["preshared"])}",')
        lines.append(f'                     staticAddress: "{esc(r["address"])}", staticMTU: {int(r["mtu"])}, speedText: "{speed}"),')
lines.append("    ]")
lines.append("}")
out=os.path.join(B,"xtool","Sources","GlassVPN","FreeNodes.swift")
open(out,"w",encoding="utf-8",newline="\n").write("\n".join(lines)+"\n")
print("wrote",out,"nodes",len(sel),"countries",len(by))
print("\n".join(lines[:14]))
