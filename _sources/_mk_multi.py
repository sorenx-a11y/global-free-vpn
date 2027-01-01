import json,sys,os
sys.stdout.reconfigure(encoding="utf-8")
B=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources"
d=json.load(open(B+r"\wind_entries.json",encoding="utf-8"))
by={e["idx"]:e for e in d}
pick=[3,9,10,14,24,26,27,31,33,0,1]
lines=["[Interface]","PrivateKey = "+by[pick[0]]["private"],"Address = "+by[pick[0]]["address"],"MTU = 1280","Table = off"]
for i in pick:
    e=by[i]
    lines+=["","[Peer]","PublicKey = "+e["public"],"PresharedKey = "+e["preshared"],"AllowedIPs = 0.0.0.0/0",f"Endpoint = {e['host']}:{e['port']}","PersistentKeepalive = 25"]
open(B+r"\multi_wind.conf","w",encoding="utf-8",newline="\n").write("\n".join(lines)+"\n")
print("wrote multi with",len(pick),"peers")
