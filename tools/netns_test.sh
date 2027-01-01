#!/usr/bin/env bash
set -u
NS="tns"
VH="tv0"
VN="tv1"
CONF="/mnt/c/Users/tzx/Documents/deepseek-harness/default-workspace/glassvpn/_sources/warp_speed_confs/000.conf"
sudo -n ip netns del "$NS" >/dev/null 2>&1 || true
sudo -n ip link del "$VH" >/dev/null 2>&1 || true
sudo -n nft delete table ip wgtestnat >/dev/null 2>&1 || true
sudo -n ip netns add "$NS"
sudo -n ip link add "$VH" type veth peer name "$VN"
sudo -n ip link set "$VN" netns "$NS"
sudo -n ip addr add 10.200.0.1/30 dev "$VH"
sudo -n ip link set "$VH" up
sudo -n ip netns exec "$NS" ip addr add 10.200.0.2/30 dev "$VN"
sudo -n ip netns exec "$NS" ip link set lo up
sudo -n ip netns exec "$NS" ip link set "$VN" up
sudo -n ip netns exec "$NS" ip route add default via 10.200.0.1
sudo -n sysctl -qw net.ipv4.ip_forward=1
sudo -n nft 'add table ip wgtestnat'
sudo -n nft 'add chain ip wgtestnat postrouting { type nat hook postrouting priority srcnat; }'
sudo -n nft 'add rule ip wgtestnat postrouting ip saddr 10.200.0.0/30 oifname "eth0" masquerade'
echo "== ns plain internet =="
sudo -n ip netns exec "$NS" timeout 8 curl --noproxy '*' -sS https://1.1.1.1/cdn-cgi/trace | head -3
echo "== ns wg up =="
cp "$CONF" /tmp/nswg.conf
chmod 600 /tmp/nswg.conf
sudo -n ip netns exec "$NS" wg-quick up /tmp/nswg.conf 2>&1 | tail -4
sleep 2
sudo -n ip netns exec "$NS" wg show 2>&1 | tail -6
echo "== ns wg curl =="
sudo -n ip netns exec "$NS" timeout 12 curl --noproxy '*' --resolve speed.cloudflare.com:443:172.66.0.218 -sS -o /dev/null -w 'code=%{http_code} bytes=%{size_download} time=%{time_total} speed=%{speed_download}\n' --max-time 9 'https://speed.cloudflare.com/__down?bytes=1000000'
echo "== cleanup =="
sudo -n ip netns exec "$NS" wg-quick down /tmp/nswg.conf >/dev/null 2>&1 || true
sudo -n ip netns del "$NS" >/dev/null 2>&1 || true
sudo -n ip link del "$VH" >/dev/null 2>&1 || true
sudo -n nft delete table ip wgtestnat >/dev/null 2>&1 || true
