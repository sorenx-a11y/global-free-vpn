#!/usr/bin/env bash
set -u
BASE="/mnt/c/Users/tzx/Documents/deepseek-harness/default-workspace/glassvpn/_sources"
DIR="${1:-$BASE/warp_all_confs}"
OUT="${2:-$BASE/warp_all_results.tsv}"
N=12
BYTES=200000
: > "$OUT"
cleanup() {
  for i in $(seq 0 $((N-1))); do
    sudo -n ip netns exec ns$i wg-quick down /tmp/ns$i.conf >/dev/null 2>&1 || true
    sudo -n ip netns del ns$i >/dev/null 2>&1 || true
    sudo -n ip link del vh$i >/dev/null 2>&1 || true
  done
  sudo -n nft delete table ip wgtestnat >/dev/null 2>&1 || true
}
trap cleanup EXIT

sudo -n sysctl -qw net.ipv4.ip_forward=1
sudo -n nft 'add table ip wgtestnat'
sudo -n nft 'add chain ip wgtestnat postrouting { type nat hook postrouting priority srcnat; }'
sudo -n nft 'add rule ip wgtestnat postrouting ip saddr 10.210.0.0/16 oifname "eth0" masquerade'
for i in $(seq 0 $((N-1))); do
  sudo -n ip netns add ns$i
  sudo -n ip link add vh$i type veth peer name vn$i
  sudo -n ip link set vn$i netns ns$i
  sudo -n ip addr add 10.210.$i.1/30 dev vh$i
  sudo -n ip link set vh$i up
  sudo -n ip netns exec ns$i ip addr add 10.210.$i.2/30 dev vn$i
  sudo -n ip netns exec ns$i ip link set lo up
  sudo -n ip netns exec ns$i ip link set vn$i up
  sudo -n ip netns exec ns$i ip route add default via 10.210.$i.1
done

files=("$DIR"/*.conf)
total=${#files[@]}
start=0
while [ "$start" -lt "$total" ]; do
  for i in $(seq 0 $((N-1))); do
    idx=$((start+i))
    if [ "$idx" -lt "$total" ]; then
      cp "${files[$idx]}" /tmp/ns$i.conf
      chmod 600 /tmp/ns$i.conf
      sudo -n ip netns exec ns$i wg-quick up /tmp/ns$i.conf >/dev/null 2>&1 &
    fi
  done
  wait
  sleep 1.2
  for i in $(seq 0 $((N-1))); do
    idx=$((start+i))
    if [ "$idx" -lt "$total" ]; then
      base=$(basename "${files[$idx]}" .conf)
      (sudo -n ip netns exec ns$i timeout 10 curl --noproxy '*' --resolve speed.cloudflare.com:443:172.66.0.218 -sS -o /dev/null -w '%{http_code}|%{size_download}|%{time_total}|%{speed_download}' --max-time 8 "https://speed.cloudflare.com/__down?bytes=$BYTES" > /tmp/nsout$i 2>/dev/null; echo "$base|$(cat /tmp/nsout$i)" >> "$OUT") &
    fi
  done
  wait
  for i in $(seq 0 $((N-1))); do
    idx=$((start+i))
    if [ "$idx" -lt "$total" ]; then
      sudo -n ip netns exec ns$i wg-quick down /tmp/ns$i.conf >/dev/null 2>&1 &
    fi
  done
  wait
  start=$((start+N))
  echo "batch $start/$total" >&2
done
echo "ALL DONE $(wc -l < "$OUT")" >&2
