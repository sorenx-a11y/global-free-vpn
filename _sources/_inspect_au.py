import sys, os, json, collections
sys.stdout.reconfigure(encoding="utf-8")
BASE=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
for fn in sorted(os.listdir(BASE)):
    if not fn.startswith("au1rxx_"): continue
    cc=fn[len("au1rxx_"):-5]
    try: data=json.load(open(os.path.join(BASE,fn),encoding="utf-8"))
    except Exception as e: print(cc,"JSON ERR",e); continue
    outs = data.get("outbounds") if isinstance(data,dict) else data
    if not isinstance(outs,list): print(cc, "unexpected keys", list(data)[:10] if isinstance(data,dict) else type(data)); continue
    types=collections.Counter(o.get("type") for o in outs if isinstance(o,dict))
    wg=[o for o in outs if isinstance(o,dict) and o.get("type")=="wireguard"]
    print(cc, "outbounds", len(outs), "types", types.most_common(5), "wg", len(wg))
    if wg:
        o=wg[0]
        print("   keys:", list(o.keys()))
        for k in ("tag","server","server_port","local_address","mtu"):
            if k in o: print("   ",k,"=",o[k])
        print("    peer public key prefix:", str(o.get("peer_public_key",""))[:12])
        tags=[x.get("tag","") for x in wg[:10]]
        print("    tags:", tags)
